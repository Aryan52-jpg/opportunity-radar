"""Hacker News "Ask HN: Who is hiring?" monthly thread, via the free Algolia API."""
from __future__ import annotations

import logging
import re

from ..models import Opportunity
from ..util import get_json, html_to_text, norm_words

log = logging.getLogger("radar")

AI_WORDS = [" ai ", " ml ", " llm", "machine learning", "deep learning", " nlp ", "pytorch",
            "generative", "genai", "rag ", "inference", "research engineer"]
OPEN_WORDS = ["remote", "india", "intern", "new grad", "junior", "entry level", "student"]


def latest_thread_id() -> str | None:
    data = get_json("https://hn.algolia.com/api/v1/search_by_date",
                    params={"tags": "story,author_whoishiring", "hitsPerPage": 5})
    for hit in (data or {}).get("hits", []):
        if "who is hiring" in hit.get("title", "").lower():
            return hit["objectID"]
    return None


def fetch() -> list[Opportunity]:
    tid = latest_thread_id()
    if not tid:
        log.warning("hn: couldn't find the latest Who is hiring thread")
        return []
    thread = get_json(f"https://hn.algolia.com/api/v1/items/{tid}", timeout=60) or {}
    out = []
    for c in thread.get("children") or []:
        text = html_to_text(c.get("text"))
        if not text:
            continue
        low = norm_words(text)
        if not any(w in low for w in AI_WORDS) or not any(w in low for w in OPEN_WORDS):
            continue
        first = text.split("\n", 1)[0]
        parts = [p.strip() for p in re.split(r"\s+\|\s+", first)]
        org = parts[0][:80] if parts else "HN company"
        out.append(Opportunity(
            id=f"hn:{c['id']}",
            title=" | ".join(parts[1:4])[:200] or first[:200],
            org=org,
            url=f"https://news.ycombinator.com/item?id={c['id']}",
            source="hn",
            location=next((p for p in parts if re.search(r"remote|india|onsite|hybrid", p, re.I)), ""),
            posted=(c.get("created_at") or "")[:10],
            description=text,
        ))
    log.info("hn         thread %-25s %4d matching comments", tid, len(out))
    return out
