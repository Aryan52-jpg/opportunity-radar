"""Open-web search through Tavily, for openings that aren't on watched job boards."""
from __future__ import annotations

import hashlib
import logging
import os
from urllib.parse import urlparse

from ..models import Opportunity
from ..util import post_json

log = logging.getLogger("radar")


def fetch(cfg: dict) -> list[Opportunity]:
    key = os.environ.get("TAVILY_API_KEY")
    if not key:
        log.info("web        skipped (no TAVILY_API_KEY)")
        return []
    out: dict[str, Opportunity] = {}
    for q in cfg.get("queries", []):
        data = post_json(
            "https://api.tavily.com/search",
            {"query": q, "max_results": cfg.get("max_results", 8),
             "time_range": cfg.get("time_range", "week"), "search_depth": "basic"},
            headers={"Authorization": f"Bearer {key}"},
        )
        results = (data or {}).get("results", [])
        log.info("web        %-55.55s %3d results", q, len(results))
        for r in results:
            url = r.get("url", "")
            if not url or url in out:
                continue
            host = urlparse(url).netloc.removeprefix("www.")
            out[url] = Opportunity(
                id="web:" + hashlib.sha1(url.encode()).hexdigest()[:16],
                title=(r.get("title") or url)[:200],
                org=host,
                url=url,
                source="web",
                posted=(r.get("published_date") or "")[:10],
                description=r.get("content") or "",
                extra={"query": q},
            )
    return list(out.values())
