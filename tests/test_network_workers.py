import pytest
from PyQt6.QtCore import QThreadPool

from app import threads, update_checker
from app.download_manager import DownloadManager, pool_size
from app.download_task import DownloadTask as T
from app.threads import THUMBNAIL_MAX_BYTES, ThumbnailWorker
from app.ydl_options import requests_proxies
from .conftest import FakeSettings, StubTranslator


class _Response:
    def __init__(self, chunks=(b'x',), headers=None, error=None):
        self.chunks, self.headers, self.error = chunks, headers or {}, error

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def raise_for_status(self):
        if self.error:
            raise self.error

    def iter_content(self, chunk_size):
        yield from self.chunks


class _Session:
    def __init__(self, response):
        self.response, self.calls = response, []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.response


def _run(worker, monkeypatch, response):
    session = _Session(response)
    monkeypatch.setattr(threads, 'get_http_session', lambda: session)
    done = []
    worker.signals.finished.connect(lambda: done.append(True))
    worker.run()
    return session, done


def test_finished_is_emitted_when_the_download_fails(qapp, monkeypatch):
    worker = ThumbnailWorker('http://127.0.0.1:9/t.jpg', T('u'), FakeSettings())
    _, done = _run(worker, monkeypatch, _Response(error=RuntimeError('refused')))
    assert done == [True]


def test_an_oversized_thumbnail_is_refused(qapp, monkeypatch):
    big = [b'x' * 65536] * (THUMBNAIL_MAX_BYTES // 65536 + 2)
    worker = ThumbnailWorker('https://example.com/t.jpg', T('u'), FakeSettings())
    _, done = _run(worker, monkeypatch, _Response(chunks=big))
    assert done == [True]
    declared = ThumbnailWorker('https://example.com/t2.jpg', T('u'), FakeSettings())
    _run(declared, monkeypatch, _Response(headers={'Content-Length': str(THUMBNAIL_MAX_BYTES + 1)}))
    with pytest.raises(ValueError):
        declared._download()


def test_non_http_thumbnail_urls_are_refused(qapp):
    with pytest.raises(ValueError):
        ThumbnailWorker('file:///c:/secret.png', T('u'), FakeSettings())._download()


def test_thumbnails_use_the_configured_proxy(qapp, monkeypatch):
    settings = FakeSettings(proxy_url='socks5://1.2.3.4:1080')
    worker = ThumbnailWorker('https://example.com/t.jpg', T('u'), settings)
    session, _ = _run(worker, monkeypatch, _Response())
    assert session.calls[0][1]['proxies'] == {'http': 'socks5://1.2.3.4:1080',
                                              'https': 'socks5://1.2.3.4:1080'}
    assert requests_proxies(FakeSettings()) is None


def test_failed_thumbnails_do_not_use_up_the_worker_slots(qapp):
    manager = DownloadManager(FakeSettings(), None, QThreadPool(), StubTranslator('en'))
    started = []
    manager.load_thumbnail = lambda url, task: (
        setattr(manager, 'active_thumbnail_workers', manager.active_thumbnail_workers + 1),
        started.append(url))
    tasks = [T(f'u{i}') for i in range(12)]
    for i, task in enumerate(tasks):
        manager.queue_thumbnail_load(f't{i}', task)
    assert len(started) == 5                     # the cap
    for task in tasks[:5]:
        manager.on_thumbnail_finished(task)      # five failures, no pixmap
    assert len(started) == 10                    # the queue keeps moving
    assert manager.active_thumbnail_workers == 5


def test_update_checks_use_the_proxy(monkeypatch):
    seen = []

    class _R:
        status_code = 200

        def raise_for_status(self):
            pass

        def json(self):
            return {'info': {'version': '1'}}

    import requests
    monkeypatch.setattr(requests, 'get', lambda url, **kw: seen.append(kw.get('proxies')) or _R())
    settings = FakeSettings(proxy_url='http://proxy:3128')
    worker = update_checker.UpdateCheckWorker(settings)
    worker._check_ytdlp()
    assert seen == [{'http': 'http://proxy:3128', 'https': 'http://proxy:3128'}]


def test_pool_size_keeps_room_for_info_and_thumbnails():
    assert pool_size(1) == 8 and pool_size(2) == 8 and pool_size(10) == 16
