"""Application version and the places it is published.

The version lives here only. Release tags (vX.Y.Z) must match it; the build
workflow checks that.
"""

__version__ = '1.2.0'

GITHUB_REPO = 'Magerko/universal-media-downloader'
RELEASES_API = f'https://api.github.com/repos/{GITHUB_REPO}/releases/latest'
RELEASES_PAGE = f'https://github.com/{GITHUB_REPO}/releases/latest'
