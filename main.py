import sys
import logging
import traceback
import os
from logging.handlers import RotatingFileHandler
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QSettings
from app.main_window import MainWindow
from app.translation import Translator, system_language
from app.theme_manager import ThemeManager
from app import paths
from app.single_instance import SingleInstance


def setup_logging():
    # Must not write beside the executable: in a frozen build that is a
    # temporary folder, and under Program Files it raises PermissionError -
    # here, before QApplication exists, so the user would see nothing at all.
    log_dir = paths.logs_dir()
    log_file = os.path.join(log_dir, 'app.log')
    # A rotating file keeps app.log from growing without bound, and INFO keeps
    # yt-dlp and urllib3 chatter out of it; UMD_DEBUG=1 brings DEBUG back.
    handler = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s'))
    logging.basicConfig(
        handlers=[handler],
        level=logging.DEBUG if os.environ.get('UMD_DEBUG') == '1' else logging.INFO,
    )


def excepthook(exc_type, exc_value, exc_tb):
    tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    logging.critical(f"Unhandled exception:\n{tb_text}")
    sys.__excepthook__(exc_type, exc_value, exc_tb)


def main():
    setup_logging()
    sys.excepthook = excepthook
    logger = logging.getLogger(__name__)

    try:
        app = QApplication(sys.argv)

        settings = QSettings('Magerko', 'UniversalMediaDownloader')

        translator = Translator()
        saved_language = settings.value('language', '') or system_language()
        translator.set_language(saved_language)

        instance = SingleInstance(paths.user_data_dir())
        if not instance.acquire():
            # Another copy owns the history file: ask it to come forward
            # instead of opening a second window.
            if not instance.notify_existing():
                QMessageBox.information(None, translator.translate('app_title'),
                                        translator.translate('already_running'))
            sys.exit(0)

        icon_path = paths.resource_path('assets', 'icon.png')
        if os.path.exists(icon_path):
            app.setWindowIcon(QIcon(icon_path))
        else:
            logger.warning(f'Иконка не найдена по пути: {icon_path}')

        window = MainWindow(translator, settings)

        theme_manager = ThemeManager(window.settings)
        theme_manager.apply_theme()

        def bring_to_front():
            logger.info('Another copy was started; bringing this window forward')
            window.showNormal()
            window.raise_()
            window.activateWindow()

        instance.listen(bring_to_front)
        app.aboutToQuit.connect(instance.release)
        window.show()

        sys.exit(app.exec())

    except Exception:
        logger.exception('Произошла фатальная ошибка при запуске приложения.')
        traceback.print_exc()
        # Without this the process reported success after failing to start,
        # which hides the crash from anything that checks the exit code.
        sys.exit(1)


if __name__ == '__main__':
    main()
