"""Remembers which opportunities were already reported, so each day only shows new ones."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

KEEP_DAYS = 120


class SeenStore:
    def __init__(self, path: Path):
        self.path = path
        self.seen: dict[str, str] = {}
        if path.exists():
            try:
                self.seen = json.loads(path.read_text())
            except json.JSONDecodeError:
                self.seen = {}

    def is_new(self, op_id: str) -> bool:
        return op_id not in self.seen

    def mark(self, ids) -> None:
        today = date.today().isoformat()
        for i in ids:
            self.seen.setdefault(i, today)

    def save(self) -> None:
        cutoff = (date.today() - timedelta(days=KEEP_DAYS)).isoformat()
        self.seen = {k: v for k, v in self.seen.items() if v >= cutoff}
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.seen, indent=0, sort_keys=True))
