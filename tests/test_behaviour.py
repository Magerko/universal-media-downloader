import json
import os
import tempfile

from PyQt6.QtCore import QThreadPool

from app.download_manager import DownloadManager
from app.download_task import DownloadTask as T
from app.history_tab import HistoryManager
from app.threads import DownloadWorker
from app.ydl_options import (DEFAULT_SUBTITLE_LANGS, common_options, download_options,
                             parse_subtitle_langs, subtitle_options)
from .conftest import FakeSettings, StubTranslator


def test_certificates_are_verified_unless_the_user_opts_out():
    assert 'nocheckcertificate' not in common_options(FakeSettings())
    assert common_options(FakeSettings(ignore_ssl_errors=True))['nocheckcertificate'] is True


def test_empty_proxy_is_not_passed_to_ytdlp():
    # proxy='' would mean "connect directly" and override the system proxy.
    assert 'proxy' not in common_options(FakeSettings(proxy_url=''))
    assert 'proxy' not in common_options(FakeSettings(proxy_url='   '))
    assert common_options(FakeSettings(proxy_url=' socks5://1.2.3.4:1080 '))['proxy'] == 'socks5://1.2.3.4:1080'


def test_speed_limit():
    assert 'ratelimit' not in download_options(FakeSettings())
    assert download_options(FakeSettings(speed_limit_kbps=500))['ratelimit'] == 500 * 1024
    assert 'ratelimit' not in download_options(FakeSettings(speed_limit_kbps='oops'))
    assert 'ratelimit' not in common_options(FakeSettings(speed_limit_kbps=500))


def test_subtitle_languages():
    assert parse_subtitle_langs('en, ru;uk  fr') == ['en', 'ru', 'uk', 'fr']
    assert parse_subtitle_langs('en,en,EN') == ['en', 'EN']
    assert parse_subtitle_langs('') == parse_subtitle_langs(DEFAULT_SUBTITLE_LANGS)
    assert parse_subtitle_langs(None) == ['en', 'ru', 'uk']
    assert subtitle_options(FakeSettings()) == {}
    opts = subtitle_options(FakeSettings(subtitles_enabled=True, subtitle_langs='zh, es'))
    assert opts == {'writesubtitles': True, 'subtitleslangs': ['zh', 'es']}


class _FakeYDL:
    def __init__(self, error, fail_without_subs=False):
        self.params = {'writesubtitles': True}
        self.error = error
        self.fail_without_subs = fail_without_subs
        self.calls = 0

    def download(self, urls):
        self.calls += 1
        if self.params.get('writesubtitles') or self.fail_without_subs:
            raise Exception(self.error)


def _worker():
    task = T('https://example.com/v')
    return DownloadWorker(task, None, None, StubTranslator('en')), task


def test_subtitle_failure_retries_without_subtitles_and_warns():
    worker, task = _worker()
    ydl = _FakeYDL("ERROR: The extracted extension ('ru.Ru AUTO') is unusual and will be skipped")
    worker._download_with_retry(ydl)
    assert ydl.calls == 2
    assert ydl.params['writesubtitles'] is False
    assert 'subtitles skipped' in task.warning_message


def test_other_errors_are_not_swallowed():
    worker, task = _worker()
    ydl = _FakeYDL('HTTP Error 404: Not Found', fail_without_subs=True)
    ydl.params['writesubtitles'] = False
    try:
        worker._download_with_retry(ydl)
    except Exception as e:
        assert '404' in str(e)
    else:
        raise AssertionError('error was swallowed')
    assert ydl.calls == 1
    assert task.warning_message == ''


def test_a_failure_that_remains_without_subtitles_is_raised():
    worker, _ = _worker()
    ydl = _FakeYDL('unsafe file extension: x', fail_without_subs=True)
    try:
        worker._download_with_retry(ydl)
    except Exception:
        pass
    else:
        raise AssertionError('error was swallowed')
    assert ydl.calls == 2


def test_retry_failed_requeues_only_failed_tasks(qapp):
    manager = DownloadManager(FakeSettings(), None, QThreadPool(), StubTranslator('en'))
    started, fetched = [], []
    manager.start_task = started.append
    manager.fetch_video_info = fetched.append

    failed = T('a'); failed.video_id = '1'; failed.set_status(T.Status.ERROR)
    no_info = T('b'); no_info.set_status(T.Status.ERROR)
    waiting = T('c'); waiting.video_id = '3'; waiting.set_status(T.Status.PENDING)
    done = T('d'); done.video_id = '4'; done.set_status(T.Status.COMPLETED)
    manager.tasks = [failed, no_info, waiting, done]

    assert manager.retry_failed() == 2
    assert started == [failed]
    assert fetched == [no_info]
    assert failed.status == T.Status.PENDING
    assert no_info.status == T.Status.FETCHING_INFO
    assert waiting.status == T.Status.PENDING
    assert done.status == T.Status.COMPLETED


def test_history_ids_stay_unique_and_writes_are_deferred(qapp):
    with tempfile.TemporaryDirectory() as directory:
        history = HistoryManager(directory, autosave=False)
        first = history.add_entry('u1', 't', 'p', 'completed')
        second = history.add_entry('u2', 't', 'p', 'error')
        assert not os.path.exists(history.history_file)

        history.remove_entry(first['id'])
        third = history.add_entry('u3', 't', 'p', 'completed')
        assert third['id'] not in (first['id'], second['id'])

        history.flush()
        with open(history.history_file, encoding='utf-8') as f:
            assert len(json.load(f)) == 2
        assert os.listdir(directory) == ['history.json']


def test_duplicate_ids_from_a_1_0_0_file_are_renumbered(qapp):
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, 'history.json')
        legacy = [{'id': 3, 'url': 'c'}, {'id': 2, 'url': 'b2'}, {'id': 3, 'url': 'c-old'},
                  {'id': 2, 'url': 'b'}, {'url': 'no-id'}]
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(legacy, f)
        history = HistoryManager(directory)
        ids = [e['id'] for e in history.get_all()]
        assert len(set(ids)) == len(ids) == 5
        history.remove_entry(history.get_all()[0]['id'])
        assert len(history.get_all()) == 4


def test_a_broken_history_file_is_kept_aside(qapp):
    with tempfile.TemporaryDirectory() as directory:
        path = os.path.join(directory, 'history.json')
        with open(path, 'w', encoding='utf-8') as f:
            f.write('{"truncated": ')
        history = HistoryManager(directory)
        assert history.get_all() == []
        assert os.path.exists(path + '.bad')
        history.add_entry('u', 't', 'p', 'completed')
        with open(path + '.bad', encoding='utf-8') as f:
            assert f.read() == '{"truncated": '


def test_system_certificate_store_option(monkeypatch):
    import sys as _sys
    monkeypatch.setattr(_sys, 'platform', 'win32')
    assert common_options(FakeSettings())['compat_opts'] == ['no-certifi']
    assert 'compat_opts' not in common_options(FakeSettings(use_system_certs=False))
    monkeypatch.setattr(_sys, 'platform', 'linux')
    assert 'compat_opts' not in common_options(FakeSettings())
    assert common_options(FakeSettings(use_system_certs=True))['compat_opts'] == ['no-certifi']


def test_certificate_errors_get_a_hint(qapp):
    from app.threads import is_certificate_error
    error = '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate'
    assert is_certificate_error(error)
    assert not is_certificate_error('HTTP Error 404')
    worker, task = _worker()
    task.platform = 'Generic'
    assert 'Trust the system certificate store' in worker._explain_error(error)
    assert worker._explain_error('HTTP Error 404') == 'HTTP Error 404'


def test_certificate_error_while_fetching_info_is_explained(qapp):
    manager = DownloadManager(FakeSettings(), None, QThreadPool(), StubTranslator('en'))
    task = T('u')
    manager.on_info_error(task, 'CERTIFICATE_VERIFY_FAILED')
    assert 'system certificate store' in task.error_message


def test_tiktok_ip_block_is_recognised(qapp):
    from app.threads import is_ip_block_error
    assert is_ip_block_error(
        'ERROR: [TikTok] 771570933494830210: Your IP address is blocked from accessing this post')
    # Older yt-dlp releases reported the same refusal as a raw status code.
    assert is_ip_block_error('ERROR: [TikTok] 771570933494830210: Video not available, status code 10204')
    assert not is_ip_block_error('HTTP Error 404: Not Found')
    worker, task = _worker()
    task.platform = 'TikTok'
    explained = worker._explain_error(
        'ERROR: [TikTok] 771570933494830210: Your IP address is blocked from accessing this post')
    assert 'IP address is blocked' in explained
    assert 'proxy' in explained.lower()


def test_ip_block_while_fetching_info_is_explained(qapp, translator):
    manager = DownloadManager(FakeSettings(), None, QThreadPool(), translator)
    task = T('u')
    manager.on_info_error(
        task, 'ERROR: [TikTok] 771570933494830210: Your IP address is blocked from accessing this post')
    assert translator.translate('ip_blocked_hint') in task.error_message
    assert task.error_message.startswith(translator.translate('error_getting_info'))

    ordinary = T('v')
    manager.on_info_error(ordinary, 'HTTP Error 404: Not Found')
    assert translator.translate('ip_blocked_hint') not in ordinary.error_message


def test_retry_failed_starts_the_download_after_the_info_arrives(qapp):
    manager = DownloadManager(FakeSettings(), None, QThreadPool(), StubTranslator('en'))
    started, begun = [], []
    manager.start_task = started.append
    manager._begin_downloads = begun.append
    manager.fetch_video_info = lambda task: None
    task = T('u')
    task.set_status(T.Status.ERROR)
    manager.tasks = [task]
    manager.retry_failed()
    assert task.auto_start
    manager.on_info_fetched(task, {'title': 't', 'id': '1', 'extractor_key': 'Generic'})
    assert begun == [[task]] and not task.auto_start
    # An ordinary info fetch does not start anything by itself.
    plain = T('p')
    manager.on_info_fetched(plain, {'title': 't', 'id': '2', 'extractor_key': 'Generic'})
    assert begun == [[task]] and started == []
