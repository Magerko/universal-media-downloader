import os
import re

from app.version import __version__
from .conftest import ROOT


def test_version_is_semver():
    assert re.fullmatch(r'\d+\.\d+\.\d+', __version__)


def test_pyproject_version_matches_app_version():
    with open(os.path.join(ROOT, 'pyproject.toml'), encoding='utf-8') as f:
        match = re.search(r'^version\s*=\s*"([^"]+)"', f.read(), re.M)
    assert match and match.group(1) == __version__
