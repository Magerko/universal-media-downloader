import glob
import os
import re

import pytest

from app.translation import LANGUAGES, pick_language
from .conftest import ASSETS, LANGS, ROOT, load_language

PLACEHOLDER = re.compile(r'\{[^}]*\}')


def test_language_table_matches_files():
    assert tuple(code for code, _ in LANGUAGES) == LANGS
    for code in LANGS:
        assert os.path.isfile(os.path.join(ASSETS, f'{code}.json'))


@pytest.mark.parametrize('code', [c for c in LANGS if c != 'en'])
def test_every_key_present_in_every_language(code):
    en, other = load_language('en'), load_language(code)
    assert sorted(set(en) - set(other)) == [], f'{code} lacks keys'
    assert sorted(set(other) - set(en)) == [], f'{code} has keys English does not'


@pytest.mark.parametrize('code', [c for c in LANGS if c != 'en'])
def test_placeholders_match_english(code):
    en, other = load_language('en'), load_language(code)
    for key, text in en.items():
        assert sorted(PLACEHOLDER.findall(text)) == sorted(PLACEHOLDER.findall(other[key])), \
            f'{code}: placeholders of {key!r} differ from English'


@pytest.mark.parametrize('code', LANGS)
def test_no_empty_strings(code):
    assert [k for k, v in load_language(code).items() if not str(v).strip()] == []


def _literal_keys():
    keys = set()
    pattern = re.compile(r"translate\(\s*'([^']+)'")
    for path in glob.glob(os.path.join(ROOT, 'app', '*.py')):
        with open(path, encoding='utf-8') as f:
            keys.update(pattern.findall(f.read()))
    return keys


def test_every_key_used_in_code_exists():
    en = {k.lower() for k in load_language('en')}
    assert sorted(k for k in _literal_keys() if k.lower() not in en) == []


@pytest.mark.parametrize('locale, expected', [
    ('ru_RU', 'ru'), ('uk_UA', 'uk'), ('zh_CN', 'zh'), ('zh-Hans-CN', 'zh'),
    ('fr_FR', 'fr'), ('de_DE', 'en'), ('', 'en'), ('C', 'en'),
])
def test_pick_language(locale, expected):
    assert pick_language(locale) == expected
