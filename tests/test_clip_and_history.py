import json
import os

import pytest

from app import history_tab, paths, threads
from app.download_task import DownloadTask
from app.history_tab import HistoryManager, HistoryTab
from app.threads import DownloadWorker
from .conftest import LANGS, FakeSettings, StubTranslator, load_language


class FakeYDL:
    """Stands in for yt_dlp.YoutubeDL: reports a duration, "downloads" a file."""

    downloads = 0
    duration = 30
    target = None

    def __init__(self, opts):
        self.params = opts

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=False):
        return {'id': 'x', 'title': 't', 'duration': self.duration}

    def prepare_filename(self, info):
        return FakeYDL.target

    def download(self, urls):
        FakeYDL.downloads += 1
        with open(FakeYDL.target, 'wb') as f:
            f.write(b'whole video')


@pytest.fixture
def fake_ydl(monkeypatch, tmp_path):
    FakeYDL.downloads = 0
    FakeYDL.duration = 30
    FakeYDL.target = str(tmp_path / 'video [x].mp4')
    monkeypatch.setattr(threads.yt_dlp, 'YoutubeDL', FakeYDL)
    return FakeYDL


def _run(tmp_path, start, end):
    task = DownloadTask('https://example.com/v')
    task.platform = 'Generic'
    task.clip_start, task.clip_end = start, end
    settings = FakeSettings(save_path=str(tmp_path), video_container_policy='keep')
    worker = DownloadWorker(task, settings, 'ffmpeg', StubTranslator('en'))
    errors = []
    worker.signals.error.connect(errors.append)
    worker.run()
    return task, worker, errors


def test_a_clip_past_the_known_length_fails_before_downloading(qapp, tmp_path, fake_ydl):
    task, _, errors = _run(tmp_path, 500.0, 520.0)
    assert fake_ydl.downloads == 0
    assert errors and 'starts after the end of the video' in errors[0]
    assert os.listdir(tmp_path) == []


def test_a_failed_cut_keeps_the_downloaded_video(qapp, tmp_path, fake_ydl, monkeypatch):
    def broken_cut(self, path):
        raise RuntimeError('ffmpeg exploded')
    monkeypatch.setattr(DownloadWorker, '_cut_clip', broken_cut)
    task, worker, errors = _run(tmp_path, 5.0, 10.0)
    assert not errors
    assert task.status == DownloadTask.Status.COMPLETED
    assert task.warning_message == StubTranslator('en').translate('trim_failed_kept_full')
    assert (tmp_path / 'video [x].mp4').read_bytes() == b'whole video'


def test_trim_warning_exists_in_every_language():
    texts = {code: load_language(code)['trim_failed_kept_full'] for code in LANGS}
    assert all(texts.values()) and len(set(texts.values())) == len(LANGS)


def test_second_broken_history_does_not_overwrite_the_first_bad_file(qapp, tmp_path):
    path = tmp_path / 'history.json'
    for content in ('FIRST{', 'SECOND{', 'THIRD{'):
        path.write_text(content, encoding='utf-8')
        HistoryManager(str(tmp_path))
    kept = sorted(p.name for p in tmp_path.iterdir() if p.name.startswith('history.json.bad'))
    assert len(kept) == 3
    assert (tmp_path / 'history.json.bad').read_text(encoding='utf-8') == 'FIRST{'
    assert sorted(p.read_text(encoding='utf-8') for p in tmp_path.iterdir()) == ['FIRST{', 'SECOND{', 'THIRD{']


BAD_ENTRIES = [
    {'id': 1, 'url': 'http://a', 'title': None, 'platform': None, 'status': None, 'date': None},
    {'id': 2, 'url': None, 'title': 123, 'platform': ['x'], 'status': 5, 'date': 7, 'file_path': 9},
    {'id': 3, 'url': 'http://c', 'title': 'Fine', 'platform': 'YouTube', 'status': 'completed',
     'date': '2026-11-01T10:00:00'},
]


def test_entries_with_wrong_field_types_do_not_break_search(qapp, tmp_path):
    (tmp_path / 'history.json').write_text(json.dumps(BAD_ENTRIES), encoding='utf-8')
    history = HistoryManager(str(tmp_path))
    assert [e['id'] for e in history.search('fine')] == [3]
    assert [e['id'] for e in history.search('123')] == [2]
    assert history.search('nothing-like-this') == []
    entry = history.add_entry('http://d', None, 'p', 'completed')
    assert entry['title'] == ''


def test_history_tab_shows_entries_with_wrong_field_types(qapp, tmp_path, monkeypatch):
    (tmp_path / 'history.json').write_text(json.dumps(BAD_ENTRIES), encoding='utf-8')
    monkeypatch.setattr(paths, 'data_dir', lambda: str(tmp_path))
    tab = HistoryTab(StubTranslator('en'))
    assert tab.table.rowCount() == 3
    tab.search_input.setText('fine')
    assert tab.table.rowCount() == 1
    tab.search_input.setText('')
    assert tab.table.rowCount() == 3


@pytest.mark.parametrize('code', LANGS)
def test_history_title_column_has_its_own_label(qapp, tmp_path, monkeypatch, code):
    monkeypatch.setattr(paths, 'data_dir', lambda: str(tmp_path))
    data = load_language(code)
    assert data['history_column_title'] != data['history_title']
    tab = HistoryTab(StubTranslator(code))
    assert tab.table.horizontalHeaderItem(1).text() == data['history_column_title']


@pytest.mark.parametrize('code', LANGS)
def test_a_long_card_note_wraps_and_asks_the_list_for_more_height(qapp, code):
    from app.download_item_widget import DownloadItemWidget
    translator = StubTranslator(code)
    task = DownloadTask('https://example.com/v')
    task.warning_message = translator.translate('subtitles_skipped_format')
    widget = DownloadItemWidget(task, translator)
    heights = []
    widget.height_needed.connect(heights.append)
    task.set_completed('C:/x.mp4')
    widget.show()
    widget.resize(2000, 200)
    wide = widget.heightForWidth(2000)
    widget.resize(1, 200)
    qapp.processEvents()
    assert widget.status_label.wordWrap()
    assert heights and heights[-1] == widget.heightForWidth(widget.width())
    assert heights[-1] > wide
    widget.close()
