import os

from app.download_task import DownloadTask
from app.threads import DownloadWorker
from .conftest import StubTranslator

FOREIGN = ('Old finished video [abc].mp4', 'Old finished video [abc].en.vtt',
           'Other running download [zzz].f137.mp4.part', 'Other [zzz].mp4.ytdl', 'Unrelated.mp4')


def _folder(tmp_path):
    for name in FOREIGN:
        (tmp_path / name).write_bytes(b'x')
    return str(tmp_path)


def _worker(video_id):
    task = DownloadTask('https://example.com/v')
    task.video_id = video_id
    return DownloadWorker(task, None, None, StubTranslator('en'))


def test_stopping_does_not_delete_foreign_files(tmp_path):
    folder = _folder(tmp_path)
    for video_id in ('abc', None):
        _worker(video_id)._cleanup_incomplete(folder)
        assert sorted(os.listdir(folder)) == sorted(FOREIGN)


def test_only_files_this_worker_wrote_are_removed(tmp_path):
    folder = _folder(tmp_path)
    part = tmp_path / 'New [n1].f137.mp4.part'
    sidecar = tmp_path / 'New [n1].f137.mp4.part.ytdl'
    fragment = tmp_path / 'New [n1].f137.mp4.part-Frag3'
    for p in (part, sidecar, fragment):
        p.write_bytes(b'x')

    worker = _worker('n1')
    worker.progress_hook({'status': 'downloading', 'tmpfilename': str(part),
                          'filename': str(tmp_path / 'New [n1].f137.mp4'),
                          'downloaded_bytes': 1, 'total_bytes': 10})
    worker._cleanup_incomplete(folder)

    assert sorted(os.listdir(folder)) == sorted(FOREIGN)


def test_a_file_yt_dlp_found_already_downloaded_is_kept(tmp_path):
    folder = _folder(tmp_path)
    worker = _worker('abc')
    # No "downloading" report first: yt-dlp saw the finished file on disk.
    worker.progress_hook({'status': 'finished', 'filename': str(tmp_path / 'Old finished video [abc].mp4')})
    worker._cleanup_incomplete(folder)
    assert sorted(os.listdir(folder)) == sorted(FOREIGN)


def test_a_file_written_by_this_worker_is_removed_when_the_download_fails(tmp_path):
    video = tmp_path / 'Video [n2].f137.mp4'
    video.write_bytes(b'x')
    worker = _worker('n2')
    worker.progress_hook({'status': 'downloading', 'filename': str(video), 'downloaded_bytes': 1,
                          'total_bytes': 10})
    worker.progress_hook({'status': 'finished', 'filename': str(video)})
    worker._cleanup_incomplete(str(tmp_path))
    assert not video.exists()
