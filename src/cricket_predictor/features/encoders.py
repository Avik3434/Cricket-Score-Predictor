"""Name normalization for teams and venues.

Cricsheet spells the same ground several ways over the years (with/without the city,
renamed stadiums). Left alone, one ground becomes several categories and the model
learns each from a handful of matches. Fill the alias dicts after running
`find_venue_alias_candidates` on the full dataset.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

# "name as it appears in the data": "canonical name"
TEAM_ALIASES: dict[str, str] = {}
VENUE_ALIASES: dict[str, str] = {}

UNKNOWN = "Unknown"


def _clean(name: str | None) -> str:
    if name is None or (isinstance(name, float)) or not str(name).strip():
        return UNKNOWN
    return " ".join(str(name).split())


def normalize_team(name: str | None) -> str:
    n = _clean(name)
    return TEAM_ALIASES.get(n, n)


def normalize_venue(name: str | None) -> str:
    n = _clean(name)
    return VENUE_ALIASES.get(n, n)


def find_venue_alias_candidates(venues: Iterable[str]) -> dict[str, list[str]]:
    """Group venue strings that share the same text before the first comma.

    A result like {'wankhede stadium': ['Wankhede Stadium', 'Wankhede Stadium, Mumbai']}
    is a *candidate* for VENUE_ALIASES. Review by hand: two different grounds can share
    a name (e.g. 'National Stadium' in different cities), so this never auto-merges.
    """
    groups: dict[str, set[str]] = defaultdict(set)
    for v in venues:
        v = _clean(v)
        groups[v.split(",")[0].strip().lower()].add(v)
    return {k: sorted(vs) for k, vs in groups.items() if len(vs) > 1}