"""Showing text from the internet (titles, links, error messages) literally.

Qt labels and tooltips guess whether a string is HTML. A video titled
`<img src="file:///...">` or `<a href=...>` would then be drawn as markup:
local images, clickable links from a stranger.
"""
import html

from PyQt6.QtCore import Qt


def plain_label(label):
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


def tooltip(text) -> str:
    """A tooltip that shows `text` as typed, never as markup."""
    return '<span style="white-space: pre-wrap">' + html.escape(str(text or '')) + '</span>'
