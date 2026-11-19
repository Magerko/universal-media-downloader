import time

from app.single_instance import SingleInstance


def test_second_instance_is_refused_and_activates_the_first(qapp, tmp_path):
    first = SingleInstance(str(tmp_path), name='UMD-test')
    second = SingleInstance(str(tmp_path), name='UMD-test')
    assert first.acquire()
    assert not second.acquire()

    activated = []
    assert first.listen(lambda: activated.append(True))
    assert second.notify_existing()
    deadline = time.monotonic() + 3
    while not activated and time.monotonic() < deadline:
        qapp.processEvents()
        time.sleep(0.02)
    assert activated == [True]

    first.release()
    assert second.acquire()          # the lock is free again after a clean exit
    second.release()


def test_notify_fails_when_nobody_listens(qapp, tmp_path):
    assert not SingleInstance(str(tmp_path), name='UMD-test-nobody').notify_existing()
