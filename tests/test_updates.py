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
