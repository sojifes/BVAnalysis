"""Server API client + BV extraction helpers.

The trigger regex is intentionally strict: we only treat clipboard text as a
Bilibili link if it contains `bilibili.com/video/`, `b23.tv/`, or a BV token at
a non-alphanumeric boundary. This avoids false positives from random base64
substrings in resolved CDN URLs.
"""
import re
import requests

# BV at a non-alphanumeric boundary (or string edge)
BV_BOUNDARY = re.compile(r'(?<![a-zA-Z0-9])(BV[a-zA-Z0-9]{10})(?![a-zA-Z0-9])')
B23_RE = re.compile(r'https?://b23\.tv/[A-Za-z0-9]+', re.I)
BILI_VIDEO_RE = re.compile(r'https?://(?:www\.)?bilibili\.com/video/BV[a-zA-Z0-9]{10}', re.I)
PAGE_RE = re.compile(r'[?&]p=(\d+)')


def extract_bv(text: str):
    if not text:
        return None
    m = BV_BOUNDARY.search(text)
    return m.group(1) if m else None


def extract_page(text: str) -> int:
    """Extract `?p=N` (1-based). Returns 1 if no page param present."""
    if not text:
        return 1
    m = PAGE_RE.search(text)
    if not m:
        return 1
    try:
        return max(1, int(m.group(1)))
    except ValueError:
        return 1


def looks_like_bilibili(text: str) -> bool:
    if not text:
        return False
    if BV_BOUNDARY.search(text):
        return True
    return bool(B23_RE.search(text) or BILI_VIDEO_RE.search(text))


class APIClient:
    """Thin HTTP wrapper around the BVAnalysis Flask server."""

    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip('/')
        self._sess = requests.Session()
        self._sess.headers['User-Agent'] = 'PiggyBVClient/1.0'

    def parse(self, input_text: str, timeout: float = 12):
        r = self._sess.get(
            f'{self.base_url}/api/parse',
            params={'input': input_text},
            timeout=timeout,
        )
        r.raise_for_status()
        return r.json()

    def get_url(self, bvid: str, p: int = 1, timeout: float = 12):
        r = self._sess.get(
            f'{self.base_url}/api/url',
            params={'bvid': bvid, 'p': p},
            timeout=timeout,
        )
        r.raise_for_status()
        return r.json()


def resolve_short(url: str, timeout: float = 5):
    """Follow a b23.tv redirect to get the underlying bilibili.com URL.

    Returns the Location header (or None) without downloading the body.
    """
    try:
        r = requests.head(
            url,
            allow_redirects=False,
            timeout=timeout,
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'},
        )
        loc = r.headers.get('Location')
        if loc and 'bilibili.com/video' in loc:
            return loc
    except Exception:
        pass
    return None
