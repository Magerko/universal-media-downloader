import os
import json
import logging
from PyQt6.QtCore import QObject, QLocale, pyqtSignal

from .paths import resource_path

logger = logging.getLogger(__name__)

# Code -> the language's own name, as shown in the language picker. EN, RU, UK
# and ZH are the maintained set; FR and ES came from contributors.
LANGUAGES = (
    ('en', 'English'),
    ('ru', 'Русский'),
    ('uk', 'Українська'),
    ('zh', '简体中文'),
    ('fr', 'Français'),
    ('es', 'Español'),
)
DEFAULT_LANGUAGE = 'en'


def pick_language(locale_name, supported=None):
    """Maps a locale such as "ru_RU" or "zh-Hans-CN" to a supported code.

    Anything unknown falls back to English.
    """
    supported = supported or [code for code, _ in LANGUAGES]
    base = str(locale_name or '').replace('-', '_').split('_')[0].lower()
    return base if base in supported else DEFAULT_LANGUAGE


def system_language():
    return pick_language(QLocale.system().name())


class Translator(QObject):
    language_changed = pyqtSignal()

    def __init__(self, project_root=None, parent=None):
        super().__init__(parent)
        # project_root is kept for callers that still pass it, but resource
        # lookup now goes through resource_path so it works in a frozen build.
        self.project_root = project_root
        self.current_language = DEFAULT_LANGUAGE
        self.translations = {}
        # English backs up any key a contributed language is missing.
        self.fallback_translations = {}
        self.load_translations()

    def _read_json(self, path):
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f'Ошибка чтения файла перевода: {path} - {e}')
        else:
            logger.warning(f'Не найден файл перевода: {path}')
        return {}

    def load_translations(self):
        data = self._read_json(resource_path('assets', f'{self.current_language}.json'))
        if not data:
            data = self._read_json(resource_path('assets', 'en.json'))
        self.translations = data or {}
        if self.current_language == DEFAULT_LANGUAGE:
            self.fallback_translations = {}
        else:
            self.fallback_translations = self._read_json(
                resource_path('assets', f'{DEFAULT_LANGUAGE}.json'))

    def translate(self, key: str, fallback: str = None) -> str:
        if not isinstance(key, str):
            return fallback or str(key)
        if key in self.translations:
            return self.translations[key]
        lk = key.lower()
        if lk in self.translations:
            return self.translations[lk]
        if key in self.fallback_translations:
            return self.fallback_translations[key]
        return fallback or key

    def set_language(self, language_code: str):
        if self.current_language != language_code:
            self.current_language = language_code
            self.load_translations()
            self.language_changed.emit()
        else:
            self.load_translations()
