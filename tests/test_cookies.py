import glob
import os
import tempfile
import threading

import pytest
import yt_dlp

from app.ydl_options import TempFiles, common_options
from .conftest import FakeSettings

N = 40


@pytest.fixture
def cookie_file(tmp_path):
    path = tmp_path / 'cookies.txt'
    lines = ['# Netscape HTTP Cookie File']
    lines += [f'.youtube.com\tTRUE\t/\tTRUE\t2000000000\tC{i}\t{"v" * 200}{i}' for i in range(N)]
    path.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return str(path)


def _settings(path):
    return FakeSettings(use_cookies=True, cookie_source_type='file', cookies_path=path)


def test_each_worker_gets_its_own_copy_and_the_original_is_untouched(cookie_file):
    before = open(cookie_file, 'rb').read()
    seen, errors = [], []

    def worker():
        for _ in range(15):
            temp = TempFiles()
            try:
                opts = common_options(_settings(cookie_file), temp)
                assert opts['cookiefile'] != cookie_file
                with yt_dlp.YoutubeDL({**opts, 'quiet': True, 'no_warnings': True}) as ydl:
                    seen.append(len(ydl.cookiejar))
            except Exception as e:  # pragma: no cover - the failure is the assertion below
                errors.append(repr(e))
            finally:
                temp.close()

    threads = [threading.Thread(target=worker) for _ in range(6)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    assert set(seen) == {N}
    assert open(cookie_file, 'rb').read() == before


def test_copies_are_removed(cookie_file, tmp_path, monkeypatch):
    scratch = tmp_path / 'scratch'
    scratch.mkdir()
    monkeypatch.setattr(tempfile, 'tempdir', str(scratch))
    temp = TempFiles()
    copy = common_options(_settings(cookie_file), temp)['cookiefile']
    assert os.path.isfile(copy)
    temp.close()
    assert not os.path.exists(copy)
    assert not glob.glob(str(scratch / 'umd-cookies-*'))


def test_cookie_file_without_cleanup_is_refused(cookie_file):
    with pytest.raises(ValueError):
        common_options(_settings(cookie_file))
