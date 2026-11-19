"""Helpers for writing user-supplied data to the log."""
import re
from urllib.parse import urlsplit


def safe_url(url) -> str:
    """The URL without credentials, query string and fragment.

    Links people paste often carry session tokens, signed parameters or
    user:password@, and app.log is the file they are asked to attach to bug
    reports.
    """
    text = str(url or '').strip()
    try:
        parts = urlsplit(text)
    except ValueError:
        return '<unparsable url>'
    if not parts.scheme or not parts.netloc:
        return text.split('?', 1)[0].split('#', 1)[0]
    try:
        host = parts.hostname or ''
        if parts.port:
            host = f'{host}:{parts.port}'
    except ValueError:
        return '<unparsable url>'
    return f'{parts.scheme}://{host}{parts.path}'


_URL_IN_TEXT = re.compile(r'https?://[^\s\'")<>]+')


def scrub(text) -> str:
    """`text` with every URL inside it reduced by safe_url (error messages
    and tracebacks from yt-dlp quote the full link, query and all)."""
    return _URL_IN_TEXT.sub(lambda m: safe_url(m.group(0)), str(text))
