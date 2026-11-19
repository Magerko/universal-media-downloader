"""Helpers for writing user-supplied data to the log."""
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
    host = parts.hostname or ''
    if parts.port:
        host = f'{host}:{parts.port}'
    return f'{parts.scheme}://{host}{parts.path}'
