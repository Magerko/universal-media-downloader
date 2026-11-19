import json
import os
import sys

# Must be set before Qt is imported anywhere.
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest  # noqa: E402

ASSETS = os.path.join(ROOT, 'assets')
LANGS = ('en', 'ru', 'uk', 'zh', 'fr', 'es')


def load_language(code):
    with open(os.path.join(ASSETS, f'{code}.json'), encoding='utf-8') as f:
        return json.load(f)


class StubTranslator:
    """Reads the real JSON, so tests see the strings users see."""

    def __init__(self, code='en'):
        self.data = load_language(code)

    def translate(self, key, fallback=None):
        return self.data.get(key, fallback or key)


class FakeSettings:
    """The slice of QSettings the code under test uses."""

    def __init__(self, **values):
        self.values = dict(values)

    def value(self, key, default=None, type=None):
        value = self.values.get(key, default)
        if type is bool and isinstance(value, str):
            return value.lower() == 'true'
        if type is int and value is not None:
            return int(value)
        if type is str and value is None:
            return ''
        return value

    def setValue(self, key, value):
        self.values[key] = value

    def sync(self):
        pass


@pytest.fixture(scope='session')
def qapp():
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture(params=LANGS)
def translator(request):
    return StubTranslator(request.param)
