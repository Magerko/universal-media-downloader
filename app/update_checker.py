import logging
import subprocess
import sys
import shutil
from typing import Optional

from packaging import version
from PyQt6.QtCore import QObject, QUrl, pyqtSignal, QRunnable
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QMessageBox

from . import paths
from .logutil import scrub
from .ydl_options import requests_proxies
from .version import __version__, RELEASES_API, RELEASES_PAGE

logger = logging.getLogger(__name__)

SKIPPED_YTDLP_KEY = 'skipped_ytdlp_version'
SKIPPED_APP_KEY = 'skipped_app_version'
# Reasons passed through check_failed besides a plain error message.
RATE_LIMITED = 'rate_limited'
NOT_FOUND = 'not_found'


def is_frozen() -> bool:
    return bool(getattr(sys, 'frozen', False))


def parse_version(text) -> Optional[version.Version]:
    """Lenient parse: release tags look like "v1.2.0", yt-dlp ones like "2026.10.26"."""
    try:
        return version.parse(str(text).strip().lstrip('vV'))
    except version.InvalidVersion:
        return None


def is_newer(latest, current) -> bool:
    latest_v, current_v = parse_version(latest), parse_version(current)
    if latest_v is None or current_v is None:
        return False
    return latest_v > current_v


def should_offer(latest, current, skipped=None) -> bool:
    """True if the user should be told about `latest`.

    A skipped version stays silent, but a newer one than it is offered again.
    """
    if not is_newer(latest, current):
        return False
    if skipped:
        skipped_v, latest_v = parse_version(skipped), parse_version(latest)
        if skipped_v is not None and latest_v is not None and latest_v <= skipped_v:
            return False
    return True


def release_from_api(data) -> Optional[tuple]:
    """(version, page url) out of a GitHub "latest release" response, or None."""
    tag = str((data or {}).get('tag_name') or '').strip()
    if not tag or parse_version(tag) is None:
        return None
    url = str(data.get('html_url') or '')
    # The reply is only used to open a page, so refuse anything that is not GitHub.
    if not url.startswith('https://github.com/'):
        url = RELEASES_PAGE
    return tag.lstrip('vV'), url


class UpdateSignals(QObject):
    update_available = pyqtSignal(str, str)  # current_version, latest_version
    app_update_available = pyqtSignal(str, str, str)  # current, latest, release page
    update_completed = pyqtSignal(bool, str)  # success, message
    no_update_needed = pyqtSignal()
    check_failed = pyqtSignal(str)  # error message


class UpdateCheckWorker(QRunnable):
    def __init__(self, settings=None):
        super().__init__()
        self.signals = UpdateSignals()
        self.settings = settings

    def _proxies(self):
        return requests_proxies(self.settings) if self.settings is not None else None

    def run(self):
        try:
            if is_frozen():
                self._check_app_release()
            else:
                self._check_ytdlp()
        except Exception as e:
            logger.error(f"Failed to check for updates: {e}")
            self.signals.check_failed.emit(str(e))

    def _check_ytdlp(self):
        import yt_dlp
        import requests
        current_version = yt_dlp.version.__version__
        response = requests.get(
            'https://pypi.org/pypi/yt-dlp/json',
            timeout=10,
            proxies=self._proxies(),
            headers={'User-Agent': f'UniversalMediaDownloader/{__version__}'}
        )
        response.raise_for_status()
        latest_version = response.json()['info']['version']
        logger.info(f"yt-dlp version check: current={current_version}, latest={latest_version}")
        if is_newer(latest_version, current_version):
            self.signals.update_available.emit(current_version, latest_version)
        else:
            self.signals.no_update_needed.emit()

    def _check_app_release(self):
        # A packaged build carries its own yt-dlp inside the bundle, so the
        # PyPI version is irrelevant here: a fresh yt-dlp only reaches the
        # user inside a new release of the app itself.
        import requests
        response = requests.get(
            RELEASES_API,
            timeout=10,
            proxies=self._proxies(),
            headers={'User-Agent': f'UniversalMediaDownloader/{__version__}',
                     'Accept': 'application/vnd.github+json'}
        )
        if response.status_code == 404:
            # No release is published (or the repository moved): that says
            # nothing about whether this copy is current.
            self.signals.check_failed.emit(NOT_FOUND)
            return
        if response.status_code in (403, 429):
            self.signals.check_failed.emit(RATE_LIMITED)
            return
        response.raise_for_status()
        release = release_from_api(response.json())
        logger.info(f"App version check: current={__version__}, latest={release}")
        if release and is_newer(release[0], __version__):
            self.signals.app_update_available.emit(__version__, release[0], release[1])
        else:
            self.signals.no_update_needed.emit()


class UpdateWorker(QRunnable):
    def __init__(self):
        super().__init__()
        self.signals = UpdateSignals()

    def run(self):
        try:
            # In a frozen build sys.executable is this application, not a Python
            # interpreter: running it with "-m pip" would launch a second copy of
            # the GUI. The UI never offers this button there; this is a guard.
            if is_frozen():
                logger.info('Skipping pip update: running from a frozen build')
                self.signals.update_completed.emit(False, 'frozen build')
                return

            python_exe = sys.executable
            result = subprocess.run(
                [python_exe, '-m', 'pip', 'install', '-U', 'yt-dlp[curl-cffi]'],
                capture_output=True,
                text=True,
                timeout=120,
                **paths.subprocess_kwargs()
            )

            if result.returncode == 0:
                logger.info("yt-dlp updated successfully")
                self.signals.update_completed.emit(True, "yt-dlp updated successfully!")
            else:
                error_msg = result.stderr or result.stdout
                logger.error(f"yt-dlp update failed: {scrub(error_msg)}")
                self.signals.update_completed.emit(False, f"Update failed: {error_msg[:200]}")

        except subprocess.TimeoutExpired:
            self.signals.update_completed.emit(False, "Update timed out")
        except Exception as e:
            logger.error(f"Failed to update yt-dlp: {e}")
            self.signals.update_completed.emit(False, str(e))


class UpdateChecker(QObject):
    def __init__(self, parent, translator, settings, thread_pool):
        super().__init__(parent)
        self.parent = parent
        self.translator = translator
        self.settings = settings
        self.thread_pool = thread_pool
        self._silent = True

    def check_for_updates(self, silent=False):
        """Look for a newer yt-dlp (from source) or a newer app release (packaged).

        silent=True is the startup check: it says nothing unless there is
        something new the user has not skipped. A manual check ignores skips.
        """
        self._silent = silent
        worker = UpdateCheckWorker(self.settings)
        worker.signals.update_available.connect(self._on_update_available)
        worker.signals.app_update_available.connect(self._on_app_update_available)
        worker.signals.no_update_needed.connect(self._on_no_update)
        worker.signals.check_failed.connect(self._on_check_failed)
        self.thread_pool.start(worker)

    def _skipped(self, key):
        return self.settings.value(key, '', type=str)

    def _remember_skip(self, key, value):
        self.settings.setValue(key, value)
        self.settings.sync()

    def _on_update_available(self, current_version, latest_version):
        if self._silent and not should_offer(
                latest_version, current_version, self._skipped(SKIPPED_YTDLP_KEY)):
            logger.info(f'yt-dlp {latest_version} was skipped by the user')
            return

        msg = QMessageBox(self.parent)
        msg.setWindowTitle(self.translator.translate('update_available', 'Update Available'))
        msg.setText(self.translator.translate('ytdlp_update_message').format(
            current=current_version, latest=latest_version))
        msg.setIcon(QMessageBox.Icon.Information)

        update_btn = msg.addButton(
            self.translator.translate('update_now', 'Update Now'),
            QMessageBox.ButtonRole.AcceptRole
        )
        msg.addButton(
            self.translator.translate('remind_later', 'Remind Later'),
            QMessageBox.ButtonRole.RejectRole
        )
        skip_btn = msg.addButton(
            self.translator.translate('skip_version', 'Skip This Version'),
            QMessageBox.ButtonRole.DestructiveRole
        )

        msg.exec()

        if msg.clickedButton() == update_btn:
            self._perform_update()
        elif msg.clickedButton() == skip_btn:
            self._remember_skip(SKIPPED_YTDLP_KEY, latest_version)

    def _on_app_update_available(self, current_version, latest_version, url):
        if self._silent and not should_offer(
                latest_version, current_version, self._skipped(SKIPPED_APP_KEY)):
            logger.info(f'App release {latest_version} was skipped by the user')
            return

        msg = QMessageBox(self.parent)
        msg.setWindowTitle(self.translator.translate('update_available', 'Update Available'))
        msg.setText(self.translator.translate('app_update_message').format(
            current=current_version, latest=latest_version))
        msg.setIcon(QMessageBox.Icon.Information)

        download_btn = msg.addButton(
            self.translator.translate('app_update_download'),
            QMessageBox.ButtonRole.AcceptRole
        )
        msg.addButton(
            self.translator.translate('remind_later', 'Remind Later'),
            QMessageBox.ButtonRole.RejectRole
        )
        skip_btn = msg.addButton(
            self.translator.translate('skip_version', 'Skip This Version'),
            QMessageBox.ButtonRole.DestructiveRole
        )

        msg.exec()

        if msg.clickedButton() == download_btn:
            QDesktopServices.openUrl(QUrl(url))
        elif msg.clickedButton() == skip_btn:
            self._remember_skip(SKIPPED_APP_KEY, latest_version)

    def _on_no_update(self):
        if not self._silent:
            key = 'app_up_to_date' if is_frozen() else 'ytdlp_up_to_date'
            QMessageBox.information(
                self.parent,
                self.translator.translate('no_updates', 'No Updates'),
                self.translator.translate(key)
            )

    def _on_check_failed(self, error):
        logger.warning(f"Update check failed: {error}")
        if not self._silent:
            key = {RATE_LIMITED: 'update_check_rate_limited',
                   NOT_FOUND: 'update_check_not_found'}.get(error, 'update_check_failed')
            QMessageBox.warning(
                self.parent,
                self.translator.translate('update_failed', 'Update Failed'),
                self.translator.translate(key))

    def _perform_update(self):
        # Show progress dialog
        from PyQt6.QtWidgets import QProgressDialog
        progress = QProgressDialog(
            self.translator.translate('updating_ytdlp', 'Updating yt-dlp...'),
            None, 0, 0, self.parent
        )
        progress.setWindowTitle(self.translator.translate('updating', 'Updating'))
        progress.setModal(True)
        progress.show()

        worker = UpdateWorker()
        worker.signals.update_completed.connect(
            lambda success, msg: self._on_update_completed(success, msg, progress)
        )
        self.thread_pool.start(worker)

    def _on_update_completed(self, success, message, progress_dialog):
        progress_dialog.close()

        if success:
            msg = QMessageBox(self.parent)
            msg.setWindowTitle(self.translator.translate('update_complete', 'Update Complete'))
            msg.setText(self.translator.translate('restart_required'))
            msg.setIcon(QMessageBox.Icon.Information)
            msg.exec()
        else:
            QMessageBox.warning(
                self.parent,
                self.translator.translate('update_failed', 'Update Failed'),
                message
            )

    def check_deno_installed(self):
        """Check if Deno is installed and return version or None."""
        try:
            deno_path = shutil.which('deno')
            if deno_path:
                result = subprocess.run(
                    [deno_path, '--version'],
                    capture_output=True,
                    text=True,
                    timeout=5,
                    **paths.subprocess_kwargs()
                )
                if result.returncode == 0:
                    # Parse version from output like "deno 2.1.0"
                    for line in result.stdout.split('\n'):
                        if line.startswith('deno'):
                            return line.split()[1]
            return None
        except Exception as e:
            logger.debug(f"Deno check failed: {e}")
            return None

    def show_deno_warning(self):
        """Show warning if Deno is not installed."""
        deno_version = self.check_deno_installed()
        if deno_version is None:
            msg = QMessageBox(self.parent)
            msg.setWindowTitle(self.translator.translate('deno_required', 'Deno Required'))
            msg.setText(self.translator.translate('deno_not_found_message'))
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.exec()
            return False
        return True
