"""Public job-board feeds: Greenhouse, Lever and Ashby.

All three publish free, unauthenticated JSON for every company that uses them.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from ..models import Opportunity
from ..util import get_json, html_to_text

log = logging.getLogger("radar")


def greenhouse(slug: str, org: str) -> list[Opportunity]:
    data = get_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs", params={"content": "true"})
    out = []
    for j in (data or {}).get("jobs", []):
        locs = [(j.get("location") or {}).get("name", "")]
        locs += [o.get("location") or o.get("name") or "" for o in j.get("offices") or []]
        out.append(Opportunity(
            id=f"greenhouse:{slug}:{j['id']}",
            title=j.get("title", ""),
            org=j.get("company_name") or org,
            url=j.get("absolute_url", ""),
            source="greenhouse",
            location=" / ".join(dict.fromkeys(l for l in locs if l)),
            posted=(j.get("first_published") or j.get("updated_at") or "")[:10],
            description=html_to_text(j.get("content")),
            deadline=(j.get("application_deadline") or "")[:10],
        ))
    return out


def lever(slug: str, org: str) -> list[Opportunity]:
    data = get_json(f"https://api.lever.co/v0/postings/{slug}", params={"mode": "json"})
    out = []
    for j in data if isinstance(data, list) else []:
        cats = j.get("categories") or {}
        locs = [cats.get("location") or ""] + list(cats.get("allLocations") or [])
        if j.get("workplaceType") == "remote":
            locs.append("Remote")
        posted = ""
        if j.get("createdAt"):
            posted = datetime.fromtimestamp(j["createdAt"] / 1000, tz=timezone.utc).date().isoformat()
        out.append(Opportunity(
            id=f"lever:{slug}:{j['id']}",
            title=j.get("text", ""),
            org=org,
            url=j.get("hostedUrl", ""),
            source="lever",
            location=" / ".join(dict.fromkeys(l for l in locs if l)),
            posted=posted,
            description=j.get("descriptionPlain") or html_to_text(j.get("description")),
        ))
    return out


def ashby(slug: str, org: str) -> list[Opportunity]:
    data = get_json(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
    out = []
    for j in (data or {}).get("jobs", []):
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""]
        locs += [s.get("location", "") for s in j.get("secondaryLocations") or [] if isinstance(s, dict)]
        if j.get("isRemote"):
            locs.append("Remote")
        out.append(Opportunity(
            id=f"ashby:{slug}:{j['id']}",
            title=j.get("title", ""),
            org=org,
            url=j.get("jobUrl", ""),
            source="ashby",
            location=" / ".join(dict.fromkeys(l for l in locs if l)),
            posted=(j.get("publishedAt") or "")[:10],
            description=j.get("descriptionPlain") or html_to_text(j.get("descriptionHtml")),
        ))
    return out


FETCHERS = {"greenhouse": greenhouse, "lever": lever, "ashby": ashby}


def fetch_all(companies: dict) -> list[Opportunity]:
    """companies = {"greenhouse": {slug: name}, "lever": {...}, "ashby": {...}}"""
    tasks = [(kind, slug, name) for kind, boards in companies.items() if kind in FETCHERS
             for slug, name in (boards or {}).items()]

    def run(t):
        kind, slug, name = t
        try:
            jobs = FETCHERS[kind](slug, name)
            log.info("%-10s %-32s %4d jobs", kind, slug, len(jobs))
            return jobs
        except Exception as e:  # one broken board shouldn't kill the run
            log.warning("%s/%s failed: %s", kind, slug, e)
            return []

    with ThreadPoolExecutor(max_workers=12) as ex:
        return [job for jobs in ex.map(run, tasks) for job in jobs]
