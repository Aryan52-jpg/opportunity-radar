from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Opportunity:
    """One job, program or lead found by a source."""

    id: str                 # stable unique id, e.g. "ashby:openai:<uuid>"
    title: str
    org: str
    url: str
    source: str             # greenhouse | lever | ashby | hn | web
    location: str = ""
    posted: str = ""        # ISO date if known
    description: str = ""   # plain text, may be long
    # Filled in by the scorer
    score: int | None = None
    why: str = ""
    deadline: str = ""
    extra: dict = field(default_factory=dict)
