"""yt-dlp options that both the info fetch and the download share.

Kept free of Qt so it can be tested with a plain stand-in for QSettings.
"""
import logging
import os
import re

logger = logging.getLogger(__name__)


def cookie_options(settings) -> dict:
    opts = {}
    if not settings.value('use_cookies', False, type=bool):
        return opts
    if settings.value('cookie_source_type', 'file') == 'file':
        cookie_file = settings.value('cookies_path', '')
        if cookie_file and os.path.exists(cookie_file):
            opts['cookiefile'] = cookie_file
    else:
        browser = settings.value('cookie_browser', settings.value('cookie_source', 'none'))
        if browser and browser != 'none':
            opts['cookiesfrombrowser'] = (browser,)
    return opts


def common_options(settings) -> dict:
    opts = {
        # EJS support for YouTube (requires Deno runtime)
        'enable_js': True,
        'remote_components': {'ejs:github': True},
    }
    opts.update(cookie_options(settings))
    # Off unless the user asks: it used to be forced on for every request,
    # which silently lets anyone on the network read or alter the traffic.
    if settings.value('ignore_ssl_errors', False, type=bool):
        opts['nocheckcertificate'] = True
    # An empty value must stay unset: yt-dlp reads proxy='' as "go direct" and
    # would then ignore the system proxy settings.
    proxy = str(settings.value('proxy_url', '') or '').strip()
    if proxy:
        opts['proxy'] = proxy
    return opts


def speed_limit_bytes(settings) -> int:
    """Per-download cap in bytes per second; 0 means unlimited."""
    try:
        kbps = int(settings.value('speed_limit_kbps', 0))
    except (TypeError, ValueError):
        return 0
    return max(0, kbps) * 1024


def download_options(settings) -> dict:
    opts = common_options(settings)
    limit = speed_limit_bytes(settings)
    if limit:
        opts['ratelimit'] = limit
    return opts


DEFAULT_SUBTITLE_LANGS = 'en,ru,uk'


def parse_subtitle_langs(text) -> list:
    """Language codes from a free-form "en, ru;uk" string, in order, no repeats.

    An empty or missing value falls back to the defaults so that switching
    subtitles on never results in an empty language list.
    """
    seen = []
    for code in re.split(r'[,;\s]+', str(text or '')):
        if code and code not in seen:
            seen.append(code)
    if not seen:
        return parse_subtitle_langs(DEFAULT_SUBTITLE_LANGS)
    return seen


def subtitle_options(settings) -> dict:
    if not settings.value('subtitles_enabled', False, type=bool):
        return {}
    langs = parse_subtitle_langs(settings.value('subtitle_langs', DEFAULT_SUBTITLE_LANGS))
    return {'writesubtitles': True, 'subtitleslangs': langs}
