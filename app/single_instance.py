"""Only one copy of the app may run per user.

Two copies each keep the history in memory and write it back, so the second
one to save used to erase what the first had recorded.
"""
import getpass
import os

from PyQt6.QtCore import QLockFile
from PyQt6.QtNetwork import QLocalServer, QLocalSocket


class SingleInstance:
    def __init__(self, data_dir, name='UniversalMediaDownloader'):
        os.makedirs(data_dir, exist_ok=True)
        self._lock = QLockFile(os.path.join(data_dir, 'app.lock'))
        # A crashed copy leaves a lock behind; QLockFile checks that the owning
        # process is really gone before treating it as stale.
        self._lock.setStaleLockTime(0)
        self._server_name = f'{name}-{getpass.getuser()}'
        self._server = None

    def acquire(self) -> bool:
        return self._lock.tryLock(200)

    def notify_existing(self) -> bool:
        """Asks the running copy to bring its window forward."""
        socket = QLocalSocket()
        socket.connectToServer(self._server_name)
        if not socket.waitForConnected(1000):
            return False
        socket.write(b'show')
        socket.flush()
        socket.waitForBytesWritten(1000)
        socket.disconnectFromServer()
        return True

    def listen(self, on_activate):
        """Call on_activate() whenever another copy is started."""
        QLocalServer.removeServer(self._server_name)
        self._server = QLocalServer()
        self._server.newConnection.connect(lambda: self._accept(on_activate))
        return self._server.listen(self._server_name)

    def _accept(self, on_activate):
        while self._server.hasPendingConnections():
            connection = self._server.nextPendingConnection()
            connection.waitForReadyRead(200)
            connection.readAll()
            connection.disconnectFromServer()
            on_activate()

    def release(self):
        if self._server is not None:
            self._server.close()
        self._lock.unlock()
