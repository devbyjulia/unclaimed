"""Match a student to scholarships and rank the results.

Each scholarship gets one of three statuses:
- FULL:       the student meets every checked criterion.
- PARTIAL:    nothing rules it out, but the profile is missing info a
              criterion needs. ``Match.missing`` names those profile fields.
- (excluded): the student fails a criterion; it's left out of the results.

The matcher keeps no state. When a student fills in a missing field, call
``find_matches`` again: a PARTIAL becomes FULL or drops out on its own.

Location: a scholarship can require the student to live in, or attend school
in, one of its location tags. Outside every tag excludes; unknown (or known
only more broadly than the tag) is partial. Without those requirements,
location only affects ranking.

Ranking: FULL before PARTIAL. Within each group, the most local come first:
the narrowest level the scholarship's location and the student's home or
school share (area, then city, county, region, state; nothing shared last).
Within each locality, confirmed future deadlines come first (soonest first), then scholarships with no deadline listed.
Ties, and the whole undated group, are broken by total value, largest first.
Scholarships whose deadline has passed are dropped.

``other_requirements`` is free text and isn't checked here.
The student must confirm it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum

from models import Location, LocationScope, Scholarship, StudentProfile

_SCOPES = list(LocationScope)  # narrowest first


class MatchStatus(str, Enum):
    FULL = "full"
    PARTIAL = "partial"


@dataclass
class Match:
    scholarship: Scholarship
    status: MatchStatus
    satisfied: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    # Narrowest level the scholarship and student share (city = same city).
    # None = no location to compare on either side.
    locality: LocationScope | None = None


class _Fit(Enum):
    INSIDE = "inside"
    TOO_BROAD = "too broad"  # student's place contains a tag, e.g. city vs. area tag
    OUTSIDE = "outside"


def _fit(place: Location, tags: list[Location]) -> _Fit:
    """Where a student's place falls relative to a scholarship's location tags."""
    chain = set(place.chain())
    if any(t in chain for t in tags):
        return _Fit.INSIDE
    if any(place in t.chain() for t in tags):
        return _Fit.TOO_BROAD
    return _Fit.OUTSIDE


def locality(student: StudentProfile, s: Scholarship) -> LocationScope | None:
    """Narrowest level shared by any location tag and the student's home or school."""
    chains = [set(p.chain()) for p in (student.lives_in, student.attends_school_in) if p]
    best: LocationScope | None = None
    for tag in s.location:
        shared = next((p for p in tag.chain() if any(p in c for c in chains)), None)
        if shared and (best is None or _SCOPES.index(shared.scope) < _SCOPES.index(best)):
            best = shared.scope
    return best


def _norm(values: list[str]) -> set[str]:
    return {v.strip().lower() for v in values}


def check(student: StudentProfile, s: Scholarship) -> Match | None:
    """Return a Match (FULL or PARTIAL), or None if the student is ruled out."""
    e = s.eligibility
    missing: list[str] = []
    satisfied: list[str] = []

    # Required profile fields: always known, so these either pass or exclude.
    if e.education_levels and student.education_level not in e.education_levels:
        return None
    elif e.education_levels and student.education_level in e.education_levels:
        satisfied.append("Education level")
    
    if e.states and student.state.strip().lower() not in _norm(e.states):
        return None
    elif e.states and student.state.strip().lower() in _norm(e.states):
        satisfied.append("State")
    
    if e.min_gpa is not None and student.gpa < e.min_gpa:
        return None
    elif e.min_gpa is not None and student.gpa >= e.min_gpa:
        satisfied.append("GPA")
    
    if e.requires_financial_need and not student.has_financial_need:
        return None
    elif e.requires_financial_need and student.has_financial_need:
        satisfied.append("Financial need")

    # Optional profile fields. Unknown means partial, not excluded.
    if e.class_standing:
        if student.class_standing is None:
            missing.append("Class standing")
        elif student.class_standing not in e.class_standing:
            return None
        elif student.class_standing is not None and student.class_standing in e.class_standing:
            satisfied.append("Class standing")
    
    if e.institutions:
        if student.institution is None:
            missing.append("Institution")
        elif student.institution.strip().lower() not in _norm(e.institutions):
            return None
        elif student.institution is not None and student.institution.strip().lower() in _norm(e.institutions):
            satisfied.append("Institution")

    if e.min_credits is not None:
        if student.credits_per_term is None:
            missing.append("Credits per term")
        elif student.credits_per_term < e.min_credits:
            return None
        elif student.credits_per_term is not None and student.credits_per_term >= e.min_credits:
            satisfied.append("Credits per term")

    if e.fields_of_study:
        if not student.fields_of_study:
            missing.append("Field(s) of study")
        elif not _norm(e.fields_of_study) & _norm(student.fields_of_study):
            return None
        elif student.fields_of_study and _norm(e.fields_of_study) & _norm(student.fields_of_study):
            satisfied.append("Field(s) of study")

    # Location gates. Unknown, or known only more broadly than the
    # scholarship's tag (a city for an area award), means partial.
    for required, place, label in (
        (e.requires_lives_in, student.lives_in, "Lives in"),
        (e.requires_attends_school_in, student.attends_school_in, "Attends school in"),
    ):
        if not required:
            continue
        fit = _fit(place, s.location) if place else _Fit.TOO_BROAD
        if fit is _Fit.OUTSIDE:
            return None
        elif fit is _Fit.TOO_BROAD:
            missing.append(label)
        else:
            satisfied.append(label)

    # FAFSA never excludes: a student who hasn't filed can still file.
    # Unanswered (None) or not yet filed (False) both leave it PARTIAL.
    if e.requires_fafsa and student.completed_fafsa is not True:
        missing.append("Completed FAFSA")
    elif e.requires_fafsa and student.completed_fafsa is True:
        satisfied.append("Completed FAFSA")

    status = MatchStatus.PARTIAL if missing else MatchStatus.FULL
    return Match(s, status, satisfied, missing, locality(student, s))


def is_open(s: Scholarship, today: date) -> bool:
    return s.deadline is None or s.deadline >= today


def total_value(s: Scholarship) -> int:
    # Unknown amounts count as $0, so they rank after known amounts.
    return (s.amount or 0) * s.award_years


def sort_key(m: Match) -> tuple[bool, int, bool, date, int]:
    s = m.scholarship
    # False sorts before True: FULL before PARTIAL, dated before undated.
    # Locality: narrowest shared level first; no shared location last.
    return (
        m.status is MatchStatus.PARTIAL,
        _SCOPES.index(m.locality) if m.locality else len(_SCOPES),
        s.deadline is None,
        s.deadline or date.max,
        -total_value(s),
    )


def find_matches(
    student: StudentProfile,
    scholarships: list[Scholarship],
    today: date | None = None,
) -> list[Match]:
    today = today or date.today()
    matches = [
        m for s in scholarships
        if is_open(s, today) and (m := check(student, s)) is not None
    ]
    return sorted(matches, key=sort_key)


def missing_fields(matches: list[Match]) -> dict[str, int]:
    """How many partial matches each missing profile field would resolve."""
    counts: dict[str, int] = {}
    for m in matches:
        for f in m.missing:
            counts[f] = counts.get(f, 0) + 1
    return dict(sorted(counts.items(), key=lambda kv: -kv[1]))
