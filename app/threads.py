import os
import traceback
import logging
import glob
import subprocess
import shutil
import sys
import time
import socket
import threading
import hashlib
import yt_dlp
from PyQt6.QtCore import QRunnable, pyqtSignal, QObject
from PyQt6.QtGui import QPixmap, QImage
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .paths import default_download_dir
from .ydl_options import (TempFiles, common_options, download_options, requests_proxies,
                          subtitle_options)
from .logutil import safe_url, scrub
from .timecode import format_timecode

logger = logging.getLogger(__name__)

# Global HTTP session with connection pooling and retries
_http_session = None


def get_http_session():
    """Get or create a global HTTP session with connection pooling."""
    global _http_session
    if _http_session is None:
        _http_session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(
            pool_connections=10,
            pool_maxsize=20,
            max_retries=retry_strategy
        )
        _http_session.mount("http://", adapter)
        _http_session.mount("https://", adapter)
        _http_session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    return _http_session


# Thumbnail cache (in-memory LRU cache)
class ThumbnailCache:
    """Simple LRU cache for thumbnails."""
    def __init__(self, max_size=100):
        self._cache = {}
        self._order = []
        self._max_size = max_size
        # Several thumbnail workers read and write this at once.
        self._lock = threading.Lock()

    def _get_key(self, url):
        return hashlib.md5(url.encode()).hexdigest()

    def get(self, url):
        key = self._get_key(url)
        with self._lock:
            if key in self._cache:
                # Move to end (most recently used)
                self._order.remove(key)
                self._order.append(key)
                return self._cache[key]
        return None

    def set(self, url, pixmap):
        key = self._get_key(url)
        with self._lock:
            if key in self._cache:
                self._order.remove(key)
            elif len(self._cache) >= self._max_size:
                # Remove oldest
                oldest = self._order.pop(0)
                del self._cache[oldest]
            self._cache[key] = pixmap
            self._order.append(key)

    def clear(self):
        with self._lock:
            self._cache.clear()
            self._order.clear()


# Global thumbnail cache
thumbnail_cache = ThumbnailCache(max_size=100)


class WorkerSignals(QObject):
    info_fetched = pyqtSignal(dict)
    playlist_fetched = pyqtSignal(dict)
    finished = pyqtSignal()
    error = pyqtSignal(str)
    progress = pyqtSignal(int, str)
    thumbnail_loaded = pyqtSignal(QPixmap)


class InfoWorker(QRunnable):
    def __init__(self, url, settings):
        super().__init__()
        self.url = url
        self.settings = settings
        self.signals = WorkerSignals()

    def run(self):
        temp = TempFiles()
        try:
            ydl_opts = {
                'quiet': True,
                'skip_download': True,
                # Плоский разбор: ссылки с названиями без опроса каждого
                # видео. На одиночную ссылку не влияет.
                'extract_flat': 'in_playlist',
            }
            ydl_opts.update(common_options(self.settings, temp))
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
                if info.get('_type') == 'playlist':
                    # entries бывает генератором — разворачиваем в потоке.
                    info = dict(info, entries=[e for e in (info.get('entries') or []) if e])
                    self.signals.playlist_fetched.emit(info)
                else:
                    self.signals.info_fetched.emit(info)
        except Exception as e:
            logger.error(f"InfoWorker error for {safe_url(self.url)}: {scrub(e)}")
            self.signals.error.emit(str(e))
        finally:
            temp.close()


def is_certificate_error(message):
    lowered = str(message).lower()
    return 'certificate_verify_failed' in lowered or 'certificate verify failed' in lowered


def is_ip_block_error(message):
    """TikTok's answer when the post is unavailable for the user's IP.

    yt-dlp used to report the raw status code; the current extractor names the
    reason. Both mean the same: the site, not the app, refused this network.
    """
    lowered = str(message).lower()
    return ('your ip address is blocked from accessing this post' in lowered
            or 'status code 10204' in lowered)


THUMBNAIL_MAX_BYTES = 5 * 1024 * 1024
THUMBNAIL_DEADLINE = 20.0


class ThumbnailWorker(QRunnable):
    def __init__(self, url, task, settings=None):
        super().__init__()
        self.url = url
        self.task = task
        self.settings = settings
        self.signals = WorkerSignals()
        self._cancelled = False
        self._response = None

    @staticmethod
    def _shut_socket(response):
        """Breaks a read blocked in another thread.

        Closing the response from outside would wait for the reader's lock, so I
        shut the socket down instead; the blocked recv then fails at once.
        """
        try:
            connection = getattr(response.raw, '_connection', None)
            sock = getattr(connection, 'sock', None)
            if sock is not None:
                sock.shutdown(socket.SHUT_RDWR)
        except Exception:
            pass

    def cancel(self):
        self._cancelled = True
        if self._response is not None:
            self._shut_socket(self._response)

    def _download(self):
        """Fetches the image body, refusing anything large or slow.

        The URL comes from a site's metadata, so neither its size nor its speed
        can be trusted. A server that sends a byte every few seconds beats any
        per-read timeout and keeps a read blocked for hours, so a watchdog cuts
        the connection when the overall deadline passes.
        """
        if not self.url.lower().startswith(('http://', 'https://')):
            raise ValueError('not an http(s) thumbnail URL')
        proxies = requests_proxies(self.settings) if self.settings is not None else None
        deadline = time.monotonic() + THUMBNAIL_DEADLINE
        with get_http_session().get(self.url, timeout=(5, 10), stream=True, proxies=proxies) as response:
            self._response = response
            watchdog = threading.Timer(max(0.1, deadline - time.monotonic()),
                                       self._shut_socket, args=(response,))
            watchdog.daemon = True
            watchdog.start()
            try:
                if self._cancelled:
                    raise RuntimeError('thumbnail load cancelled')
                response.raise_for_status()
                declared = response.headers.get('Content-Length')
                if declared and declared.isdigit() and int(declared) > THUMBNAIL_MAX_BYTES:
                    raise ValueError('thumbnail is too large')
                body = bytearray()
                for chunk in response.iter_content(chunk_size=8192):
                    body.extend(chunk)
                    if len(body) > THUMBNAIL_MAX_BYTES:
                        raise ValueError('thumbnail is too large')
                    if time.monotonic() > deadline:
                        raise TimeoutError('thumbnail download took too long')
                if self._cancelled or time.monotonic() > deadline:
                    # A cut connection can look like a clean end of the body.
                    raise TimeoutError('thumbnail download was interrupted')
            finally:
                watchdog.cancel()
                self._response = None
        return bytes(body)

    def run(self):
        # `finished` is emitted on every path: the manager counts running
        # thumbnail workers by it, and a missed signal used to freeze loading
        # after five failures.
        try:
            cached = thumbnail_cache.get(self.url)
            if cached is not None:
                self.signals.thumbnail_loaded.emit(cached)
                return

            image = QImage()
            image.loadFromData(self._download())
            if not image.isNull():
                pixmap = QPixmap.fromImage(image)
                thumbnail_cache.set(self.url, pixmap)
                self.signals.thumbnail_loaded.emit(pixmap)
        except Exception as e:
            logger.debug(f"Failed to load thumbnail from {safe_url(self.url)}: {e}")
        finally:
            self.signals.finished.emit()


class DownloadWorker(QRunnable):
    def __init__(self, task, settings, ffmpeg_path, translator):
        super().__init__()
        self.task = task
        self.settings = settings
        self.ffmpeg_path = ffmpeg_path
        self.translator = translator
        self.signals = WorkerSignals()
        self._cancel_requested = False
        self._final_path = None
        self._last_progress_emit = 0.0
        self._owned_paths = set()
        self._written_names = set()

    def cancel(self):
        self._cancel_requested = True
        self.task.request_stop()

    def progress_hook(self, d):
        if self.task.is_stop_requested() or self._cancel_requested:
            raise yt_dlp.utils.DownloadCancelled("Download stopped by user.")
        fn = d.get('filename')
        tmp = d.get('tmpfilename')
        if tmp or fn:
            self.task.update_current_paths(tmpfilename=tmp, filename=fn)
        self._track_paths(d)
        if d['status'] == 'downloading':
            # yt-dlp calls this many times a second per fragment; the card only
            # needs a few repaints a second, and every call is a queued signal.
            now = time.monotonic()
            if now - self._last_progress_emit < 0.25:
                return
            self._last_progress_emit = now
            total_bytes = d.get('total_bytes') or d.get('total_bytes_estimate')
            speed = (d.get('_speed_str') or '').strip()
            eta = (d.get('_eta_str') or '').strip()
            if total_bytes:
                # Загрузку укладываем в 0-90%: остальное занимает обработка.
                raw_percent = d.get('downloaded_bytes', 0) / total_bytes * 100
                percent = int(raw_percent * 0.9)
                parts = [f"{int(raw_percent)}%"]
                if speed:
                    parts.append(speed)
                if eta:
                    parts.append(self.translator.translate('progress_eta_left').format(eta=eta))
                self.task.update_progress(percent, " | ".join(parts))
            else:
                # При обрезке по времени качается участок, и общего размера
                # yt-dlp не знает. Раньше это условие просто не выполнялось, и
                # полоса стояла на нуле без единой подписи — со стороны
                # неотличимо от зависшей программы.
                done = d.get('downloaded_bytes') or 0
                parts = [self.translator.translate('progress_downloaded').format(
                    mb=f'{done / 1048576:.1f}')]
                if speed:
                    parts.append(speed)
                self.task.update_progress(self.task.progress or 1, " | ".join(parts))
        elif d['status'] == 'finished':
            self.task.set_status(self.task.Status.PROCESSING)
            self.task.update_progress(90, self.translator.translate('progress_processing_file'))
            final_path = d.get('filename')
            if final_path:
                self.task.update_current_paths(filename=final_path)

    # yt-dlp зовёт шаги обработки именами своих классов; значения — ключи
    # перевода.
    POSTPROCESSOR_NAMES = {
        'Merger': 'pp_merge',
        'FFmpegMerger': 'pp_merge',
        'VideoRemuxer': 'pp_remux',
        'FFmpegVideoRemuxer': 'pp_remux',
        'VideoConvertor': 'pp_convert',
        'FFmpegVideoConvertor': 'pp_convert',
        'ExtractAudio': 'pp_extract_audio',
        'FFmpegExtractAudio': 'pp_extract_audio',
        'FFmpegMetadata': 'pp_metadata',
        'EmbedThumbnail': 'pp_embed_thumbnail',
        'FFmpegEmbedSubtitle': 'pp_embed_subtitles',
        'FFmpegSubtitlesConvertor': 'pp_convert_subtitles',
        'MoveFiles': 'pp_move_file',
        'MoveFilesAfterDownload': 'pp_move_file',
    }

    def postprocessor_hook(self, d):
        if self.task.is_stop_requested() or self._cancel_requested:
            raise yt_dlp.utils.DownloadCancelled("Download stopped by user during processing.")
        status = d.get('status')
        pp_name = d.get('postprocessor', '')
        if status == 'started':
            # Незнакомое имя оставляем как есть: список растёт с версиями.
            key = self.POSTPROCESSOR_NAMES.get(pp_name)
            readable = self.translator.translate(key) if key else pp_name
            self.task.update_progress(92, f"{readable}...")
        elif status == 'finished':
            self.task.update_progress(98, self.translator.translate('progress_finishing'))

    def _default_save_path(self):
        # Used to be a "downloads" folder beside the code, which lands inside a
        # temporary directory in a frozen build and is unwritable under
        # Program Files.
        return default_download_dir()

    def _track_paths(self, d):
        """Remembers the files this worker itself is writing.

        Only these may be deleted if the download does not finish. Searching
        the folder by video id or by *.part used to remove a finished copy of
        the same video from an earlier run and other downloads' partial files.
        """
        tmp = d.get('tmpfilename')
        if tmp:
            self._owned_paths.add(tmp)
        name = d.get('filename')
        if not name:
            return
        if d.get('status') == 'downloading':
            self._written_names.add(name)
        elif d.get('status') == 'finished' and name in self._written_names:
            # A "finished" report for a name we never saw downloading means
            # yt-dlp found it already on disk: that file is not ours.
            self._owned_paths.add(name)

    def _cleanup_incomplete(self, save_path=None):
        for path in list(self._owned_paths):
            candidates = [path, path + '.ytdl']
            candidates += glob.glob(glob.escape(path) + '-Frag*')
            for candidate in candidates:
                try:
                    if os.path.isfile(candidate):
                        os.remove(candidate)
                except OSError:
                    pass

    def _require_ffmpeg(self):
        if not self.ffmpeg_path:
            raise RuntimeError(self.translator.translate('ffmpeg_required_error'))

    def _strip_audio_copy(self, in_path, out_path):
        self._require_ffmpeg()
        cmd = [
            self.ffmpeg_path, '-y', '-hide_banner', '-loglevel', 'error', '-i', in_path,
            '-map', '0:v', '-c:v', 'copy', '-an', out_path
        ]
        # The shared runner drains stdout and stderr, polls for cancellation and
        # lowers the priority. This function used to open both as PIPEs and read
        # neither until exit, so enough ffmpeg output would block it forever.
        self._run_ffmpeg_with_progress(
            cmd, self.translator.translate('progress_removing_audio').rstrip('.'),
            self._media_duration(in_path), base_pct=98, span_pct=1)

    def _strip_audio_reencode(self, in_path, out_path):
        self._require_ffmpeg()
        cmd = [
            self.ffmpeg_path, '-y', '-i', in_path,
            '-map', '0:v', '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
            '-movflags', '+faststart', '-an', out_path
        ]
        self._run_ffmpeg_with_progress(
            cmd, self.translator.translate('progress_reencoding'),
            self._media_duration(in_path), base_pct=90, span_pct=9)

    def _download_with_retry(self, ydl, attempts: int = 3):
        """Скачивает, переживая временный отказ YouTube.

        YouTube изредка отвечает 403 на уже выданные ссылки: они живут недолго
        и при высокой нагрузке отзываются раньше срока. Проверено на живом
        примере — одна и та же ссылка падала с 403, а через несколько минут
        скачивалась без единой ошибки. Ссылки берутся заново при каждой
        попытке, поэтому повтор обычно и решает дело.
        """
        attempt = 1
        while True:
            try:
                ydl.download([self.task.url])
                return
            except yt_dlp.utils.DownloadCancelled:
                raise
            except Exception as error:
                text = str(error)
                if ydl.params.get('writesubtitles') and self._is_subtitle_error(text):
                    # Subtitles are a bonus: a site with an odd subtitle format
                    # (VK, yt-dlp#17321) must not cost the user the video.
                    logger.warning('Subtitles failed (%s), retrying without them', scrub(text)[:200])
                    ydl.params['writesubtitles'] = False
                    # The extension error means the format cannot be saved at all;
                    # anything else means the subtitles could not be fetched.
                    reason = ('subtitles_skipped_format'
                              if 'extension' in text.lower() else 'subtitles_skipped_failed')
                    self.task.warning_message = self.translator.translate(reason)
                    self.task.update_progress(2, self.translator.translate('subtitles_skipped_progress'))
                    continue
                transient = '403' in text or 'Forbidden' in text or 'timed out' in text
                if not transient or attempt == attempts:
                    raise
                if self.task.is_stop_requested() or self._cancel_requested:
                    raise
                logger.warning('Попытка %d не удалась (%s), повторяю', attempt, scrub(text)[:120])
                self.task.update_progress(
                    2, self.translator.translate('progress_retry').format(
                        attempt=attempt + 1, attempts=attempts))
                time.sleep(3 * attempt)
                attempt += 1

    # yt-dlp reports a subtitle it cannot save as a plain download error, with
    # no dedicated exception class to catch.
    _SUBTITLE_ERROR_MARKERS = ('subtitle', 'unsafe file extension', 'extracted extension')

    @classmethod
    def _is_subtitle_error(cls, message):
        lowered = message.lower()
        return any(marker in lowered for marker in cls._SUBTITLE_ERROR_MARKERS)

    def _cut_clip(self, path):
        """Вырезает выбранный отрезок из уже скачанного файла.

        Скачивать сразу отрезок было бы логичнее, но yt-dlp в этом режиме
        тянет видео через ffmpeg одним соединением, а YouTube его душит: на
        проверке те же 60 секунд качались 226 секунд против трёх при обычной
        загрузке целиком. Поэтому берём файл быстрым путём и режем у себя —
        заодно видно проценты и остаток времени.
        """
        if not os.path.isfile(path):
            return path
        start = self.task.clip_start or 0.0
        end = self.task.clip_end
        base, ext = os.path.splitext(path)
        out_path = base + '.cut' + ext

        # ffmpeg happily "cuts" past the end and writes an empty file, which
        # would then be reported as a completed download.
        total = self._media_duration(path)
        if total is not None and start >= total - 0.05:
            raise RuntimeError(self.translator.translate('trim_out_of_range').format(
                duration=format_timecode(total)))

        cmd = [self.ffmpeg_path, '-y', '-ss', f'{start:.3f}']
        if end is not None:
            cmd += ['-to', f'{end:.3f}']
        # Перекодируем, а не копируем: копирование режет по опорным кадрам и
        # уезжает от заданного момента на несколько секунд.
        cmd += ['-i', path, '-map', '0', '-dn', '-ignore_unknown',
                '-c:v', 'libx264', '-crf', '20', '-preset', 'veryfast',
                '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out_path]

        duration = (end - start) if end is not None else None
        try:
            self._run_ffmpeg_with_progress(
                cmd, self.translator.translate('progress_cutting'), duration,
                base_pct=90, span_pct=9)
        except Exception:
            if os.path.exists(out_path):
                try:
                    os.remove(out_path)
                except Exception:
                    pass
            raise

        if not os.path.isfile(out_path) or os.path.getsize(out_path) == 0:
            if os.path.exists(out_path):
                os.remove(out_path)
            raise RuntimeError(self.translator.translate('trim_empty_result'))

        os.replace(out_path, path)
        return path

    def _convert_to_mp4(self, path):
        """Пережимает видео в mp4 с прогрессом. Возвращает новый путь.

        Ключи те же, что у FFmpegVideoConvertorPP из yt-dlp.
        """
        if not os.path.isfile(path):
            return path
        base, ext = os.path.splitext(path)
        if ext.lower() == '.mp4':
            return path
        out_path = base + '.converting.mp4'
        cmd = [
            self.ffmpeg_path, '-y', '-i', path,
            '-map', '0', '-dn', '-ignore_unknown', '-c:s', 'mov_text',
            '-movflags', '+faststart', out_path,
        ]
        try:
            self._run_ffmpeg_with_progress(
                cmd, self.translator.translate('progress_reencoding'),
                self._media_duration(path), base_pct=90, span_pct=9)
        except Exception:
            if os.path.exists(out_path):
                try:
                    os.remove(out_path)
                except Exception:
                    pass
            raise
        final_path = base + '.mp4'
        os.replace(out_path, final_path)
        # Только после успешного переименования.
        try:
            os.remove(path)
        except Exception:
            pass
        return final_path

    def _force_video_only(self, path):
        if not os.path.isfile(path):
            return
        base, ext = os.path.splitext(path)
        tmp_out = base + '.mute' + ext
        try:
            self._strip_audio_copy(path, tmp_out)
        except Exception:
            # Проверяем отмену перед повторной попыткой с перекодировкой
            if self.task.is_stop_requested() or self._cancel_requested:
                raise yt_dlp.utils.DownloadCancelled("FFmpeg processing cancelled by user.")
            try:
                self._strip_audio_reencode(path, tmp_out)
            except Exception as e:
                if os.path.exists(tmp_out):
                    try:
                        os.remove(tmp_out)
                    except Exception:
                        pass
                raise e
        os.replace(tmp_out, path)

    def _media_duration(self, path):
        """Длительность файла в секундах, или None если определить не вышло."""
        probe = os.path.join(os.path.dirname(self.ffmpeg_path or ''), 'ffprobe.exe')
        if not os.path.isfile(probe):
            probe = 'ffprobe'
        try:
            out = subprocess.run(
                [probe, '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'csv=p=0', path],
                capture_output=True, text=True, stdin=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == 'win32' else 0,
                timeout=15)
            value = float(out.stdout.strip())
            return value if value > 0 else None
        except Exception:
            return None

    def _run_ffmpeg_with_progress(self, cmd, label, duration, base_pct, span_pct):
        """Запускает ffmpeg, переводя -progress в проценты и остаток времени."""
        self._require_ffmpeg()
        cmd = list(cmd) + ['-progress', 'pipe:1', '-nostats']
        creation_flags = 0
        if sys.platform == 'win32':
            creation_flags = 0x00004000 | subprocess.CREATE_NO_WINDOW
        process = subprocess.Popen(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL, creationflags=creation_flags,
            text=True, encoding='utf-8', errors='replace', bufsize=1)

        # stderr читаем параллельно: иначе его буфер переполнится и ffmpeg
        # встанет на записи, пока мы ждём stdout. Дедлок.
        stderr_chunks = []

        def drain_stderr():
            stderr_chunks.append(process.stderr.read())

        stderr_reader = threading.Thread(target=drain_stderr, daemon=True)
        stderr_reader.start()

        started = time.monotonic()
        self.task.update_progress(base_pct, f'{label}...')
        try:
            for line in process.stdout:
                if self.task.is_stop_requested() or self._cancel_requested:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                    raise yt_dlp.utils.DownloadCancelled('FFmpeg processing cancelled by user.')
                if not line.startswith('out_time_us=') or not duration:
                    continue
                try:
                    done = int(line.split('=', 1)[1]) / 1_000_000
                except ValueError:
                    continue
                fraction = max(0.0, min(1.0, done / duration))
                elapsed = time.monotonic() - started
                # По фактической скорости: на разном железе она разная.
                if fraction > 0.01:
                    remaining = elapsed / fraction - elapsed
                    text = self.translator.translate('progress_label_eta').format(
                        label=label, eta=self._format_eta(remaining, self.translator))
                else:
                    text = f'{label}...'
                # pyqtSignal(int, str) — дробное значение уронит emit.
                self.task.update_progress(int(base_pct + span_pct * fraction), text)
        finally:
            process.stdout.close()

        returncode = process.wait()
        stderr_reader.join(timeout=5)
        process.stderr.close()
        if returncode != 0:
            raise subprocess.CalledProcessError(
                returncode, cmd, None, ''.join(c for c in stderr_chunks if c))

    @staticmethod
    def _format_eta(seconds, translator):
        seconds = int(max(0, seconds))
        if seconds < 60:
            return translator.translate('eta_seconds').format(s=seconds)
        minutes, seconds = divmod(seconds, 60)
        if minutes < 60:
            return translator.translate('eta_minutes').format(m=minutes, s=seconds)
        hours, minutes = divmod(minutes, 60)
        return translator.translate('eta_hours').format(h=hours, m=minutes)

    # Признаки того, что YouTube упёрся именно в отсутствие движка JavaScript.
    _JS_FAILURE_MARKERS = (
        'signature', 'nsig', 'javascript', 'js runtime', 'jsinterp',
        'player response', 'unable to extract',
    )

    @staticmethod
    def is_certificate_error(message):
        return is_certificate_error(message)

    def _explain_error(self, message):
        """Дополняет ошибку подсказкой про Deno, если она про JS.

        Сообщения yt-dlp вроде «Signature extraction failed» сами по себе
        ничего не объясняют.
        """
        if is_certificate_error(message):
            return f"{message}\n\n{self.translator.translate('cert_error_hint')}"
        if is_ip_block_error(message):
            return f"{message}\n\n{self.translator.translate('ip_blocked_hint')}"
        lowered = message.lower()
        looks_like_js = any(marker in lowered for marker in self._JS_FAILURE_MARKERS)
        if not looks_like_js or 'youtube' not in (self.task.platform or '').lower():
            return message
        if shutil.which('deno'):
            return message
        return self.translator.translate('deno_hint').format(message=message)

    def _record_final_path(self, path):
        self._final_path = path
        self.task.update_current_paths(filename=path)

    def _video_postprocessors(self):
        """Что делать с контейнером скачанного видео.

        По умолчанию ремукс: FFmpegVideoConvertor внутри yt-dlp работает без
        '-c copy' и пережимает каждый webm целиком, тогда как ремуксер просто
        перекладывает дорожки. Перекодирование — осознанный выбор ради
        совместимости со старой техникой.
        """
        policy = self.settings.value('video_container_policy', 'remux', type=str)
        if policy == 'keep':
            return []
        if policy == 'convert':
            # Перекодируем сами, после загрузки: postprocessor_hook даёт
            # только «начал» и «закончил», без прогресса.
            return []
        # Контейнеры перечислены явно: простое 'mp4' утянуло бы в ремукс и
        # те, чьи кодеки mp4 не принимает. Остальное yt-dlp пропустит.
        return [{'key': 'FFmpegVideoRemuxer', 'preferedformat': 'webm>mp4/mkv>mp4/flv>mp4'}]

    def run(self):
        temp = TempFiles()
        try:
            platform = self.task.platform.lower().replace(' ', '_').replace('(', '').replace(')', '')
            quality_key = f'quality_{platform}'
            chosen_format = self.settings.value(quality_key, 'bestvideo+bestaudio/best')
            save_path = self.settings.value('save_path', '')
            if not save_path or not os.path.isdir(save_path):
                save_path = self._default_save_path()
            self.task.save_path = save_path
            ydl_opts = {
                'outtmpl': os.path.join(save_path, '%(title)s [%(id)s].%(ext)s'),
                'progress_hooks': [self.progress_hook],
                'postprocessor_hooks': [self.postprocessor_hook],
                'quiet': True,
                'noprogress': False,
                'ignoreerrors': False,
                'socket_timeout': 30,
                'retries': 10,
                'fragment_retries': 3,
                # Видео с YouTube приходит кусками. Качая их по одному, упираемся
                # в скорость одного соединения, а YouTube её заметно ограничивает.
                'concurrent_fragment_downloads': 4,
                # Каждая задача — ровно одно видео. Плейлист разворачивается
                # в отдельные задачи заранее, и без этого ключа ссылка вида
                # «видео из плейлиста» утянула бы весь плейлист внутрь одной
                # карточки: с общим прогрессом и одним именем файла на всех.
                'noplaylist': True,
            }
            ydl_opts.update(download_options(self.settings, temp))
            # Only pass ffmpeg_location when we actually have one: handing
            # yt-dlp a None makes it treat "None" as a path instead of falling
            # back to its own discovery.
            if self.ffmpeg_path:
                ydl_opts['ffmpeg_location'] = self.ffmpeg_path

            # Формат, выбранный вручную для этого видео, важнее качества из
            # настроек: настройка задаётся заранее и одна на всю площадку, а
            # здесь человек смотрел на список именно этого ролика.
            if self.task.format_override:
                chosen_format = self.task.format_override

            video_only_mode = chosen_format == 'video_only_stripped'
            if video_only_mode:
                ydl_opts['format'] = 'bestvideo[ext=mp4]/bestvideo/best'
                ydl_opts['postprocessors'] = self._video_postprocessors()
            elif chosen_format in ['bestaudio/best', 'bestaudio'] or str(chosen_format).startswith('bestaudio'):
                ydl_opts['format'] = chosen_format
                ydl_opts['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            else:
                ydl_opts['format'] = chosen_format
                ydl_opts['postprocessors'] = self._video_postprocessors()
            ydl_opts.update(subtitle_options(self.settings))
            # Настоящий путь к готовому файлу приходит из post_hooks: yt-dlp
            # зовёт их последними, уже после всей постобработки, и передаёт
            # info_dict['filepath']. Раньше имя предсказывалось заранее —
            # расширение просто подменялось на mp4, если были постпроцессоры.
            # Предсказание врёт при любом раскладе, кроме перекодирования:
            # при «оставить как есть» файл остаётся webm, при ремуксе mov
            # остаётся mov. Приложение отчитывалось бы о готовности файла,
            # которого нет по указанному пути.
            self._final_path = None
            ydl_opts['post_hooks'] = [self._record_final_path]

            # Между нажатием и первым байтом проходит заметное время: сведения
            # о видео запрашиваются по сети, а YouTube вдобавок режет скорость.
            # Без этой строки карточка всё это время пуста, и программа
            # выглядит зависшей.
            self.task.update_progress(1, self.translator.translate('progress_fetching_info'))

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.task.url, download=False)
                predicted_filepath = ydl.prepare_filename(info)
                if self.task.has_clip and not video_only_mode:
                    # Cheaper to refuse now than after downloading the whole video.
                    known = info.get('duration') or self.task.duration
                    if known and (self.task.clip_start or 0.0) >= known - 0.05:
                        raise RuntimeError(self.translator.translate('trim_out_of_range').format(
                            duration=format_timecode(known)))
                if self.task.is_stop_requested() or self._cancel_requested:
                    raise yt_dlp.utils.DownloadCancelled("Download stopped before start.")
                self.task.update_progress(2, self.translator.translate('progress_starting'))
                self._download_with_retry(ydl)
                # Хук не срабатывает, если файл уже был скачан ранее; тогда
                # опираемся на предсказание, как и раньше.
                final_filepath = self._final_path or predicted_filepath
                if video_only_mode:
                    try:
                        self.task.update_progress(98, self.translator.translate('progress_stripping_audio'))
                        self._force_video_only(final_filepath)
                    except Exception as e:
                        logger.error(f"Strip-audio failed for {safe_url(self.task.url)}: {scrub(e)}")
                        raise
                elif self.task.has_clip:
                    try:
                        final_filepath = self._cut_clip(final_filepath)
                    except yt_dlp.utils.DownloadCancelled:
                        raise
                    except Exception as e:
                        # The full video is already on disk; deleting it for a failed
                        # cut would force the user to download it again.
                        logger.error(f"Clip cut failed for {safe_url(self.task.url)}: {scrub(e)}")
                        self.task.warning_message = self.translator.translate('trim_failed_kept_full')
                elif self.settings.value('video_container_policy', 'remux', type=str) == 'convert':
                    try:
                        final_filepath = self._convert_to_mp4(final_filepath)
                    except Exception as e:
                        logger.error(f"Convert to mp4 failed for {safe_url(self.task.url)}: {scrub(e)}")
                        raise
                if not self.task.is_stop_requested() and not self._cancel_requested:
                    self.task.set_completed(final_filepath)
        except yt_dlp.utils.DownloadCancelled:
            self.task.set_status(self.task.Status.STOPPED)
        except Exception as e:
            logger.error(f"DownloadWorker error for {safe_url(self.task.url)}: {scrub(traceback.format_exc())}")
            self.signals.error.emit(self._explain_error(str(e)))
        finally:
            temp.close()
            if self.task.status != self.task.Status.COMPLETED:
                path = self.task.save_path or self._default_save_path()
                self._cleanup_incomplete(path)
            self.signals.finished.emit()
