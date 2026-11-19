import pytest

from app import update_checker
from app.update_checker import (SKIPPED_APP_KEY, SKIPPED_YTDLP_KEY, UpdateChecker, is_newer,
                                parse_version, release_from_api, should_offer)
from app.version import RELEASES_PAGE, __version__
from .conftest import FakeSettings, StubTranslator


@pytest.mark.parametrize('latest, current, expected', [
    ('2026.11.1', '2026.10.26', True),
    ('2026.10.26', '2026.10.26', False),
    ('2026.10.25', '2026.10.26', False),
    ('2026.10.26.232815', '2026.10.26', True),
    ('v1.2.0', '1.1.0', True),
    ('v1.1.0', '1.1.0', False),
    ('garbage', '1.1.0', False),
    ('1.2.0', 'garbage', False),
])
def test_is_newer(latest, current, expected):
    assert is_newer(latest, current) is expected


def test_skipped_version_stays_silent_but_a_newer_one_does_not():
    assert should_offer('2026.11.1', '2026.10.26', skipped=None)
    assert not should_offer('2026.11.1', '2026.10.26', skipped='2026.11.1')
    assert not should_offer('2026.11.1', '2026.10.26', skipped='2026.11.5')
    assert should_offer('2026.11.2', '2026.10.26', skipped='2026.11.1')
    assert not should_offer('2026.10.26', '2026.10.26', skipped=None)


def test_release_from_api():
    ok = release_from_api({'tag_name': 'v1.2.0',
                           'html_url': 'https://github.com/Magerko/universal-media-downloader/releases/tag/v1.2.0'})
    assert ok == ('1.2.0', 'https://github.com/Magerko/universal-media-downloader/releases/tag/v1.2.0')
    # A link that does not point at GitHub is replaced, never opened.
    assert release_from_api({'tag_name': 'v1.2.0', 'html_url': 'http://evil.example/x'})[1] == RELEASES_PAGE
    assert release_from_api({'tag_name': 'nightly-foo'}) is None
    assert release_from_api({}) is None
    assert release_from_api(None) is None


class _NoDialog:
    def __init__(self, *args, **kwargs):
        raise AssertionError('a dialog was shown')


def _checker(settings):
    return UpdateChecker(None, StubTranslator('en'), settings, None)


def test_silent_check_does_not_prompt_for_a_skipped_ytdlp_version(monkeypatch):
    monkeypatch.setattr(update_checker, 'QMessageBox', _NoDialog)
    checker = _checker(FakeSettings(**{SKIPPED_YTDLP_KEY: '2026.11.1'}))
    checker._silent = True
    checker._on_update_available('2026.10.26', '2026.11.1')


def test_silent_check_does_not_prompt_for_a_skipped_app_release(monkeypatch):
    monkeypatch.setattr(update_checker, 'QMessageBox', _NoDialog)
    checker = _checker(FakeSettings(**{SKIPPED_APP_KEY: '9.9.9'}))
    checker._silent = True
    checker._on_app_update_available(__version__, '9.9.9', RELEASES_PAGE)


def test_skip_is_remembered():
    settings = FakeSettings()
    _checker(settings)._remember_skip(SKIPPED_YTDLP_KEY, '2026.11.1')
    assert settings.value(SKIPPED_YTDLP_KEY, '', type=str) == '2026.11.1'


# --- the packaged-build branch: the app checks its own GitHub releases -------

class _Reply:
    def __init__(self, status=200, payload=None):
        self.status_code, self._payload = status, payload or {}

    def raise_for_status(self):
        if self.status_code >= 400:
            import requests
            raise requests.HTTPError(f'{self.status_code}')

    def json(self):
        return self._payload


def _frozen_check(monkeypatch, reply=None, error=None, current='1.2.0'):
    import requests

    def fake_get(url, **kwargs):
        if error:
            raise error
        return reply

    monkeypatch.setattr(requests, 'get', fake_get)
    monkeypatch.setattr(update_checker, '__version__', current)
    monkeypatch.setattr(update_checker, 'is_frozen', lambda: True)
    worker = update_checker.UpdateCheckWorker(FakeSettings())
    events = []
    worker.signals.app_update_available.connect(lambda *a: events.append(('update', a)))
    worker.signals.no_update_needed.connect(lambda: events.append(('current',)))
    worker.signals.check_failed.connect(lambda e: events.append(('failed', e)))
    worker.run()                      # the frozen branch, including its error handling
    return events


def test_frozen_check_finds_a_newer_release(qapp, monkeypatch):
    reply = _Reply(200, {'tag_name': 'v1.3.0', 'html_url': RELEASES_PAGE})
    assert _frozen_check(monkeypatch, reply) == [('update', ('1.2.0', '1.3.0', RELEASES_PAGE))]


def test_frozen_check_reports_the_latest_version(qapp, monkeypatch):
    reply = _Reply(200, {'tag_name': 'v1.2.0', 'html_url': RELEASES_PAGE})
    assert _frozen_check(monkeypatch, reply) == [('current',)]


def test_frozen_check_distinguishes_rate_limit_not_found_and_network_failure(qapp, monkeypatch):
    assert _frozen_check(monkeypatch, _Reply(403)) == [('failed', update_checker.RATE_LIMITED)]
    assert _frozen_check(monkeypatch, _Reply(429)) == [('failed', update_checker.RATE_LIMITED)]
    # 404 is not "you have the latest version".
    assert _frozen_check(monkeypatch, _Reply(404)) == [('failed', update_checker.NOT_FOUND)]
    import requests
    events = _frozen_check(monkeypatch, error=requests.ConnectionError('no network'))
    assert events and events[0][0] == 'failed' and 'no network' in events[0][1]


@pytest.mark.parametrize('reason, key', [
    (update_checker.RATE_LIMITED, 'update_check_rate_limited'),
    (update_checker.NOT_FOUND, 'update_check_not_found'),
    ('connection refused', 'update_check_failed'),
])
def test_manual_check_shows_a_message_for_each_failure(monkeypatch, reason, key):
    shown = []
    monkeypatch.setattr(update_checker.QMessageBox, 'warning',
                        staticmethod(lambda parent, title, text: shown.append(text)))
    checker = _checker(FakeSettings())
    checker._silent = False
    checker._on_check_failed(reason)
    assert shown == [StubTranslator('en').translate(key)]


def test_silent_check_stays_quiet_on_failure(monkeypatch):
    monkeypatch.setattr(update_checker.QMessageBox, 'warning', _NoDialog)
    checker = _checker(FakeSettings())
    checker._silent = True
    checker._on_check_failed(update_checker.RATE_LIMITED)
