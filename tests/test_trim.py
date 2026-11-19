import subprocess

import pytest

from app import paths
from app.download_task import DownloadTask
from app.threads import DownloadWorker
from .conftest import StubTranslator

FFMPEG = paths.ffmpeg_path()
pytestmark = pytest.mark.skipif(FFMPEG is None, reason='ffmpeg is not installed')


def _clip(tmp_path):
    path = tmp_path / 'in.mp4'
    subprocess.run([FFMPEG, '-y', '-hide_banner', '-loglevel', 'error',
                    '-f', 'lavfi', '-i', 'testsrc=duration=3:size=160x120:rate=10', str(path)],
                   check=True, stdin=subprocess.DEVNULL, timeout=60)
    return path


def _worker(start, end):
    task = DownloadTask('https://example.com/v')
    task.clip_start, task.clip_end = start, end
    return DownloadWorker(task, None, FFMPEG, StubTranslator('en'))


def test_a_cut_past_the_end_is_an_error_not_an_empty_file(tmp_path):
    path = _clip(tmp_path)
    with pytest.raises(RuntimeError, match='starts after the end of the video'):
        _worker(60.0, 90.0)._cut_clip(str(path))
    assert path.exists() and not (tmp_path / 'in.cut.mp4').exists()


def test_a_valid_cut_still_works(tmp_path):
    path = _clip(tmp_path)
    _worker(0.5, 1.5)._cut_clip(str(path))
    assert path.stat().st_size > 0
