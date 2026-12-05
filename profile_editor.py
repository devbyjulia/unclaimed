"""Convert between a StudentProfile and the sidebar's widget values.

No Streamlit here, so it can be tested on its own. Each widget key is
"p_" + the StudentProfile field it edits. Name and state aren't editable:
they always come from the saved profile.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import places
from models import EducationLevel, Location, LocationScope, Scholarship, StudentProfile

# "Other" = the student's school or field isn't listed. Unlike leaving it
# empty, it never matches, so school- or field-specific awards are excluded.
OTHER = "other"

EDITABLE_FIELDS = (
    "education_level", "class_standing", "gpa", "institution", "lives_in",
    "attends_school_in", "credits_per_term", "fields_of_study",
    "has_financial_need", "completed_fafsa",
)
WIDGET_KEYS = tuple(f"p_{f}" for f in EDITABLE_FIELDS)


def institution_options(scholarships: list[Scholarship], profiles: list[StudentProfile]) -> list[str]:
    """Every institution a scholarship or demo profile names, then "Other"."""
    names = {i for s in scholarships for i in s.eligibility.institutions}
    names |= {p.institution for p in profiles if p.institution}
    return sorted(names - {OTHER}) + [OTHER]


def field_options(scholarships: list[Scholarship], profiles: list[StudentProfile]) -> list[str]:
    """Every field of study a scholarship or demo profile names, then "Other"."""
    fields = {f for s in scholarships for f in s.eligibility.fields_of_study}
    fields |= {f for p in profiles for f in p.fields_of_study}
    return sorted(fields - {OTHER}, key=str.lower) + [OTHER]


def location_options() -> list[Location]:
    """Every area and city in places.py, alphabetical."""
    locs = [Location(scope=LocationScope.AREA, name=a) for a in places.AREA_TO_CITY]
    locs += [Location(scope=LocationScope.CITY, name=c) for c in places.CITY_TO_COUNTY]
    return sorted(locs, key=lambda loc: loc.name)


def to_widget_values(p: StudentProfile) -> dict[str, Any]:
    """Widget key -> value, for loading a profile into the sidebar."""
    values = {f"p_{f}": getattr(p, f) for f in EDITABLE_FIELDS}
    values["p_fields_of_study"] = list(p.fields_of_study)
    return values


def from_widget_values(saved: StudentProfile, values: Mapping[str, Any]) -> StudentProfile:
    """Build a validated profile from the saved one plus the sidebar's values."""
    data = saved.model_dump()
    data.update({f: values[f"p_{f}"] for f in EDITABLE_FIELDS})
    if data["education_level"] == EducationLevel.GRADUATE:
        data["class_standing"] = None  # graduate students have no class standing
    return StudentProfile.model_validate(data)
