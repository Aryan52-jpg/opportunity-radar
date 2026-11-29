"""Daily run: fetch -> filter -> dedupe -> score -> report -> email."""
from __future__ import annotations

import argparse
import logging
import os
from datetime import date
from pathlib import Path

import yaml

from . import mailer, prefilter, report
from .scorer import Scorer, heuristic_score
from .sources import ats, hn, web
from .store import SeenStore

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("radar")


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def load_env_file(path: Path) -> None:
    """Minimal .env loader for local runs (doesn't override real env vars)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_profile(config_dir: Path) -> dict:
    secret = os.environ.get("RADAR_PROFILE")
    if secret:
        log.info("using profile from RADAR_PROFILE env var")
        profile = yaml.safe_load(secret) or {}
        # Keep the default filters if the secret profile doesn't define its own.
        profile.setdefault("filters", load_yaml(config_dir / "profile.yaml").get("filters", {}))
        return profile
    return load_yaml(config_dir / "profile.yaml")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Find fresh AI opportunities that fit your profile.")
    p.add_argument("--config", type=Path, default=ROOT / "config")
    p.add_argument("--out", type=Path, default=ROOT / "output")
    p.add_argument("--state", type=Path, default=ROOT / "data" / "seen.json")
    p.add_argument("--sources", default="ats,hn,web", help="comma list of: ats,hn,web")
    p.add_argument("--no-llm", action="store_true", help="skip Claude; use keyword scoring")
    p.add_argument("--no-email", action="store_true")
    p.add_argument("--all", action="store_true", help="include already-seen items (don't dedupe)")
    p.add_argument("--limit", type=int, default=300, help="max items sent to Claude per run")
    p.add_argument("--model", default=None, help="Claude model id (default: claude-opus-5-5)")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)-7s %(message)s", datefmt="%H:%M:%S")
    load_env_file(ROOT / ".env")

    profile = load_profile(args.config)
    sources = set(args.sources.split(","))

    # 1. Fetch
    found = []
    if "ats" in sources:
        found += ats.fetch_all(load_yaml(args.config / "companies.yaml"))
    if "hn" in sources:
        found += hn.fetch()
    if "web" in sources:
        found += web.fetch(load_yaml(args.config / "searches.yaml"))
    log.info("fetched %d items", len(found))

    # 2. Cheap keyword filter, 3. drop already-seen
    filtered = prefilter.apply(found, profile.get("filters", {}))
    store = SeenStore(args.state)
    fresh = filtered if args.all else [o for o in filtered if store.is_new(o.id)]
    log.info("after filters: %d, new since last run: %d", len(filtered), len(fresh))

    # Newest first, then cap what goes to Claude
    fresh.sort(key=lambda o: o.posted or "", reverse=True)
    if len(fresh) > args.limit:
        log.info("capping to %d newest items (rest will be picked up next run)", args.limit)
        fresh = fresh[:args.limit]

    # 4. Score
    if fresh:
        if args.no_llm:
            heuristic_score(fresh, profile)
        else:
            Scorer(profile, model=args.model).score(fresh)

    min_score = int(profile.get("min_score", 6))
    # fresh is already newest-first; a stable sort by score keeps that order within each score
    picked = sorted((o for o in fresh if (o.score or 0) >= min_score), key=lambda o: -(o.score or 0))
    log.info("%d items scored >= %d", len(picked), min_score)

    # 5. Report
    today = date.today().isoformat()
    xlsx = report.write_excel(picked, args.out / f"opportunities-{today}.xlsx", profile.get("college", ""))
    summary = report.markdown_summary(picked)
    (args.out / "summary.md").write_text(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(summary + "\n")
    log.info("report: %s", xlsx)

    # 6. Email
    if not args.no_email and picked:
        mailer.send(f"Opportunity Radar: {len(picked)} new for {today}", summary, xlsx)

    # Only mark as seen what was actually evaluated, so capped items come back next run.
    store.mark(o.id for o in fresh)
    store.save()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
