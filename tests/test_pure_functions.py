import pytest

from app.download_manager import DownloadManager
from app.threads import DownloadWorker
from app.timecode import format_timecode, parse_timecode, validate_range


@pytest.mark.parametrize('url, expected', [
    ('  https://kick.com/streamer/videos/abc123-def456  ', 'https://kick.com/video/abc123-def456'),
    ('https://www.kick.com/streamer/videos/0123456789ab', 'https://kick.com/video/0123456789ab'),
    ('https://youtu.be/xyz', 'https://youtu.be/xyz'),
    ('  https://example.com/a  ', 'https://example.com/a'),
])
def test_normalize_url(url, expected):
    # The method does not touch self, so no manager (and no Qt) is needed.
    assert DownloadManager._normalize_url(None, url) == expected


@pytest.mark.parametrize('text, seconds', [
    ('', None), ('   ', None), (None, None),
    ('90', 90.0), ('1:30', 90.0), ('1:02:15', 3735.0), ('90:00', 5400.0),
    ('12.5', 12.5), ('12,5', 12.5), ('1::30', 3630.0),
])
def test_parse_timecode(text, seconds):
    assert parse_timecode(text) == seconds


@pytest.mark.parametrize('text', ['abc', '1:2:3:4', '::', '-5', '1:xx'])
def test_parse_timecode_rejects_garbage(text):
    with pytest.raises(ValueError):
        parse_timecode(text)


def test_format_timecode():
    assert format_timecode(None) == ''
    assert format_timecode(90) == '1:30'
    assert format_timecode(3735) == '1:02:15'
    assert format_timecode(-5) == '0:00'


def test_validate_range():
    assert validate_range(None, None) is None
    assert validate_range(10, 5) == 'end_before_start'
    assert validate_range(100, None, duration=60) == 'start_after_end_of_video'
    assert validate_range(0, 100, duration=60) == 'end_after_end_of_video'
    assert validate_range(0, 60.5, duration=60) is None


def test_format_eta_english():
    from .conftest import StubTranslator
    tr = StubTranslator('en')
    assert DownloadWorker._format_eta(-3, tr) == '0 s'
    assert DownloadWorker._format_eta(59, tr) == '59 s'
    assert DownloadWorker._format_eta(61, tr) == '1 min 01 s'
    assert DownloadWorker._format_eta(3725, tr) == '1 h 02 min'


def test_format_eta_russian_matches_the_old_hardcoded_text():
    from .conftest import StubTranslator
    tr = StubTranslator('ru')
    assert DownloadWorker._format_eta(5, tr) == '5 сек'
    assert DownloadWorker._format_eta(125, tr) == '2 мин 05 сек'
    assert DownloadWorker._format_eta(7260, tr) == '2 ч 01 мин'


def test_format_eta_every_language(translator):
    for seconds in (0, 45, 600, 90000):
        text = DownloadWorker._format_eta(seconds, translator)
        assert text and '{' not in text


@pytest.mark.parametrize('message, expected', [
    ("ERROR: The extracted extension ('ru.Ru AUTO') is unusual and will be skipped", True),
    ("unsafe file extension: 'ru.Ru AUTO'", True),
    ('Unable to download video subtitles for ru', True),
    ('HTTP Error 404: Not Found', False),
    ('Video unavailable', False),
])
def test_is_subtitle_error(message, expected):
    assert DownloadWorker._is_subtitle_error(message) is expected
