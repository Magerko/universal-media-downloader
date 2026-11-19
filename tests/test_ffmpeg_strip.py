import subprocess

import pytest

from app import paths
from app.download_task import DownloadTask
from app.threads import DownloadWorker
from .conftest import StubTranslator

FFMPEG = paths.ffmpeg_path()
pytestmark = pytest.mark.skipif(FFMPEG is None, reason='ffmpeg is not installed')


def _streams(path):
    out = subprocess.run([FFMPEG, '-hide_banner', '-i', path], capture_output=True, text=True,
                         stdin=subprocess.DEVNULL).stderr
    return [line for line in out.splitlines() if 'Stream #' in line]


def test_video_only_removes_the_audio_without_hanging(tmp_path):
    source = tmp_path / 'in.mp4'
    subprocess.run([FFMPEG, '-y', '-hide_banner', '-loglevel', 'error',
                    '-f', 'lavfi', '-i', 'testsrc=duration=2:size=160x120:rate=10',
                    '-f', 'lavfi', '-i', 'sine=duration=2', '-shortest', str(source)],
                   check=True, stdin=subprocess.DEVNULL, timeout=60)
    assert any('Audio' in s for s in _streams(str(source)))

    worker = DownloadWorker(DownloadTask('https://example.com/v'), None, FFMPEG, StubTranslator('en'))
    worker._force_video_only(str(source))

    streams = _streams(str(source))
    assert streams and not any('Audio' in s for s in streams)
