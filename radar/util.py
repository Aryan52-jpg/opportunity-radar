from __future__ import annotations

import html
import logging
import re
import time

import requests

log = logging.getLogger("radar")

USER_AGENT = "opportunity-radar/0.1 (+https://github.com/Aryan52-jpg/opportunity-radar)"
_session = requests.Session()
_session.headers["User-Agent"] = USER_AGENT
_session.mount("https://", requests.adapters.HTTPAdapter(pool_connections=20, pool_maxsize=20))


def get_json(url: str, *, params: dict | None = None, retries: int = 2, timeout: int = 30):
    """GET a URL and return parsed JSON, retrying transient failures. Returns None on failure."""
    for attempt in range(retries + 1):
        try:
            r = _session.get(url, params=params, timeout=timeout)
            if r.status_code == 404:
                log.warning("404 for %s", url)
                return None
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            if attempt == retries:
                log.warning("giving up on %s: %s", url, e)
                return None
            time.sleep(2 * (attempt + 1))
    return None


def post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 60):
    try:
        r = _session.post(url, json=payload, headers=headers or {}, timeout=timeout)
        r.raise_for_status()
        return r.json()
    except (requests.RequestException, ValueError) as e:
        log.warning("POST %s failed: %s", url, e)
        return None


_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"[ \t\r\f\v]+")
_NL = re.compile(r"\n{3,}")


def html_to_text(s: str | None) -> str:
    if not s:
        return ""
    s = html.unescape(s)            # Greenhouse double-escapes its HTML
    s = re.sub(r"<(br|/p|/li|/h\d|/div)\s*/?>", "\n", s, flags=re.I)
    s = _TAG.sub(" ", s)
    s = html.unescape(s)
    s = _WS.sub(" ", s)
    s = _NL.sub("\n\n", s)
    return s.strip()


def norm_words(s: str) -> str:
    """Lowercase, punctuation -> spaces, padded with spaces, for word-ish substring matching."""
    return " " + re.sub(r"[^a-z0-9.+#]+", " ", s.lower()) + " "
