from PyQt6.QtCore import QThreadPool

from app.download_manager import DownloadManager
from app.download_task import DownloadTask as T
from app.threads import DownloadWorker
from .conftest import FakeSettings, StubTranslator


def _manager():
    return DownloadManager(FakeSettings(parallel_downloads=2), None, QThreadPool(), StubTranslator('en'))


def test_completed_status_arrives_after_the_final_progress(qapp):
    events = []
    task = T('u')
    task.progress_updated.connect(lambda p, t: events.append(('progress', p, t)))
    task.status_changed.connect(lambda s: events.append(('status', s)))
    task.set_completed('f.mp4')
    # The card writes its "Completed" text on the status change, so nothing may
    # overwrite it afterwards.
    assert events[-1] == ('status', T.Status.COMPLETED)
    assert events[0][0] == 'progress'


def test_a_stopped_task_can_be_restarted_with_a_fresh_stop_flag(qapp):
    task = T('u')
    task.request_stop()
    task.set_status(T.Status.STOPPED)
    assert task.is_stop_requested()
    task.warning_message = 'old'
    task.reset_for_retry()
    assert not task.is_stop_requested()
    assert task.warning_message == ''
    assert task.status == T.Status.PENDING

    worker = DownloadWorker(task, FakeSettings(), None, StubTranslator('en'))
    worker.progress_hook({'status': 'downloading', 'downloaded_bytes': 1, 'total_bytes': 10})


def test_restart_waits_for_the_old_worker_to_finish(qapp):
    manager = _manager()
    started = []
    manager.start_task = started.append
    task = T('u'); task.video_id = '1'
    task.set_status(T.Status.STOPPED)
    manager.tasks = [task]
    manager._workers[task] = object()          # the old worker is still running
    manager.active_downloads = 1

    manager.start_or_retry_task(task)
    assert started == []                       # no second writer yet
    assert task.status == T.Status.STOPPED

    manager.on_task_finished(task)             # the old worker is done
    assert started == [task]
    assert task.status == T.Status.PENDING


def test_an_error_releases_the_slot_once(qapp):
    manager = _manager()
    task = T('u'); task.video_id = '1'
    manager.tasks = [task]
    manager.active_downloads = 2
    manager._workers[task] = object()
    manager.on_task_error(task, 'boom')
    manager.on_task_finished(task)             # what the finished signal does
    assert manager.active_downloads == 1
    assert task.status == T.Status.ERROR
