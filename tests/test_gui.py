import pytest
from PyQt6.QtCore import QSettings, QSize
from PyQt6.QtWidgets import QMessageBox

from app import update_checker
from app.main_window import MainWindow
from app.translation import LANGUAGES, Translator
from app.update_checker import UpdateChecker


@pytest.fixture
def make_window(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(UpdateChecker, 'check_for_updates', lambda self, silent=False: None)
    # Without ffmpeg the window opens a modal warning and nobody is there to close it.
    monkeypatch.setattr(MainWindow, 'check_ffmpeg', lambda self: None)
    windows = []

    def make(language='en', **settings_values):
        settings = QSettings(str(tmp_path / f'{len(windows)}.ini'), QSettings.Format.IniFormat)
        settings.setValue('language', language)
        for key, value in settings_values.items():
            settings.setValue(key, value)
        translator = Translator()
        translator.set_language(language)
        window = MainWindow(translator, settings)
        windows.append(window)
        return window

    yield make
    for window in windows:
        window.close()


def _offscreen():
    from PyQt6.QtGui import QGuiApplication
    return QGuiApplication.platformName() == 'offscreen'


# The offscreen platform has no real fonts, so text widths (and with them this
# check) mean nothing there. Run with QT_QPA_PLATFORM=windows to exercise it.
@pytest.mark.skipif('_offscreen()', reason='needs real fonts: run with QT_QPA_PLATFORM=windows')
@pytest.mark.parametrize('language', [code for code, _ in LANGUAGES])
def test_settings_fit_the_minimum_window_without_horizontal_scrolling(make_window, qapp, language):
    window = make_window(language)
    window.show()
    window.resize(window.minimumSize())
    window.page_stack.setCurrentIndex(2)
    qapp.processEvents()
    scroll = window.page_stack.currentWidget()
    assert window.width() == window.minimumWidth()      # the layout did not push it wider
    assert scroll.horizontalScrollBar().maximum() == 0
    assert window.settings_page.minimumSizeHint().width() <= scroll.viewport().width()


@pytest.mark.parametrize('language', [code for code, _ in LANGUAGES])
def test_the_default_window_size_is_kept(make_window, qapp, language):
    window = make_window(language)
    window.show()
    qapp.processEvents()
    assert (window.width(), window.height()) == (1200, 800)


def test_turning_off_certificate_checks_asks_first(make_window, monkeypatch):
    window = make_window()
    page = window.settings_page
    asked = []

    def decline(*args, **kwargs):
        asked.append(True)
        return QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, 'warning', staticmethod(decline))
    page.ssl_checkbox.setChecked(True)
    assert asked == [True]
    assert not page.ssl_checkbox.isChecked()
    assert window.settings.value('ignore_ssl_errors', False, type=bool) is False

    monkeypatch.setattr(QMessageBox, 'warning',
                        staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
    page.ssl_checkbox.setChecked(True)
    assert window.settings.value('ignore_ssl_errors', False, type=bool) is True


def test_language_picker_lists_the_chinese_variant_by_its_own_name(make_window):
    window = make_window()
    names = [window.language_combo.itemText(i) for i in range(window.language_combo.count())]
    assert '简体中文' in names and 'Chinese' not in names


@pytest.mark.parametrize('system, saved, expected', [
    ('ru_RU', '', 'ru'), ('zh_TW', '', 'zh'), ('de_DE', '', 'en'),
    ('ru_RU', 'fr', 'fr'),                                  # a saved choice wins over the system
])
def test_language_selection_at_startup(qapp, tmp_path, monkeypatch, system, saved, expected):
    from PyQt6.QtCore import QLocale
    from app import translation
    monkeypatch.setattr(QLocale, 'system', staticmethod(lambda: QLocale(system)))
    settings = QSettings(str(tmp_path / 's.ini'), QSettings.Format.IniFormat)
    if saved:
        settings.setValue('language', saved)
    chosen = settings.value('language', '') or translation.system_language()
    assert chosen == expected
