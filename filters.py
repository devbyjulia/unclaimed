"""Narrow match results to what the student wants to see.

Eligibility is decided in matching.py. Filters only hide results by
preference; they never change a match's status or the ranking.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from matching import Match
from models import LocationScope, Tag

_SCOPES = list(LocationScope)  # narrowest first


@dataclass
class Filters:
    max_locality: LocationScope | None = None  # e.g. COUNTY = my county or closer; None = anywhere
    due_within_days: int | None = None         # None = any deadline
    include_no_deadline: bool = True
    min_amount: int = 0                        # per year
    include_amount_varies: bool = True
    tags: list[Tag] = field(default_factory=list)  # must have every one
    renewable_only: bool = False
    search: str = ""                           # name, provider or description


def _keep(m: Match, f: Filters, today: date) -> bool:
    s = m.scholarship

    if f.max_locality is not None:
        if m.locality is None or _SCOPES.index(m.locality) > _SCOPES.index(f.max_locality):
            return False

    if s.deadline is None:
        if not f.include_no_deadline:
            return False
    elif f.due_within_days is not None and s.deadline > today + timedelta(days=f.due_within_days):
        return False

    if s.amount is None:
        if not f.include_amount_varies:
            return False
    elif s.amount < f.min_amount:
        return False

    if not set(f.tags) <= set(s.tags):
        return False

    if f.renewable_only and not s.renewable:
        return False

    query = f.search.strip().lower()
    if query and query not in f"{s.name} {s.provider} {s.description}".lower():
        return False

    return True


def apply_filters(matches: list[Match], f: Filters, today: date | None = None) -> list[Match]:
    today = today or date.today()
    return [m for m in matches if _keep(m, f, today)]