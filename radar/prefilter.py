"""Cheap keyword filters applied before Claude sees anything, to keep costs down."""
from __future__ import annotations

from .models import Opportunity
from .util import norm_words

# Sources that are already pre-selected by their own query/keywords.
SKIP_TITLE_FILTER = {"hn", "web"}


def _starts_word(term: str, padded: str) -> bool:
    """True if `term` appears in `padded` starting at a word boundary ("ml" hits "ai ml", not "html")."""
    return " " + norm_words(term).strip() in padded


def keep(op: Opportunity, filters: dict) -> bool:
    title = norm_words(op.title)
    if any(_starts_word(x, title) for x in filters.get("title_exclude", [])):
        return False
    if op.source not in SKIP_TITLE_FILTER:
        inc = filters.get("title_include", [])
        if inc and not any(_starts_word(x, title) for x in inc):
            return False
        loc_inc = filters.get("location_include", [])
        if loc_inc and op.location:
            loc = op.location.lower()
            if not any(x.lower() in loc for x in loc_inc):
                return False
    return True


def apply(ops: list[Opportunity], filters: dict) -> list[Opportunity]:
    return [o for o in ops if keep(o, filters)]
