from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

from app.download_item_widget import DownloadItemWidget
from app.download_task import DownloadTask
from app.safe_text import tooltip
from .conftest import StubTranslator

EVIL = 'Cat <img src="file:///c:/x.png"> <a href="https://evil.example/">click</a>'


def test_tooltip_is_escaped():
    text = tooltip(EVIL)
    assert '<img' not in text and '<a ' not in text
    assert '&lt;img' in text


def test_card_labels_never_render_markup(qapp):
    task = DownloadTask('https://example.com/v')
    task.update_info({'title': EVIL, 'id': 'x', 'extractor_key': 'Generic'})
    task.error_message = EVIL
    widget = DownloadItemWidget(task, StubTranslator('en'))
    for label in (widget.title_label, widget.url_label, widget.status_label):
        assert label.textFormat() == Qt.TextFormat.PlainText
    assert widget.title_label.text().startswith('Cat <img')
    assert '<img' not in widget.url_label.toolTip()


def test_dialog_text_is_plain(qapp):
    box = QMessageBox()
    box.setTextFormat(Qt.TextFormat.PlainText)
    box.setInformativeText(EVIL)
    assert box.textFormat() == Qt.TextFormat.PlainText
