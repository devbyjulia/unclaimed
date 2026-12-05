"""Scholarship data models for Unclaimed.

Kept deliberately small. Assumes clean, complete data (best case).
Eligibility fields are written so they can be compared directly against a
student profile.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Annotated
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, model_validator

import places

# Rejects "" and whitespace-only strings (e.g. an unfilled template entry).
NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class EducationLevel(str, Enum):
    HIGH_SCHOOL = "high school"
    UNDERGRADUATE = "undergraduate"
    GRADUATE = "graduate"


class ClassStanding(str, Enum):
    """Year within the education level (high school or college)."""

    FRESHMAN = "freshman"
    SOPHOMORE = "sophomore"
    JUNIOR = "junior"
    SENIOR = "senior"


class Tag(str, Enum):
    """Approved scholarship tags."""

    SCHOOL_SPECIFIC = "school-specific"
    NO_ESSAY = "no essay"
    ROLLING = "rolling"
    FIRST_GENERATION = "first-generation"
    AMOUNT_VARIES = "amount varies"
    NICHE = "niche"
    PORTAL = "portal"


class LocationScope(str, Enum):
    """How wide a location is, narrowest first (the order is used for ranking)."""

    AREA = "area"        # part of a city, e.g. a neighborhood or district
    CITY = "city"
    COUNTY = "county"
    REGION = "region"    # North, Central or South
    STATE = "state"


# Each scope's lookup table: place name -> the place one level up.
_PARENT: dict[LocationScope, dict[str, str]] = {
    LocationScope.AREA: places.AREA_TO_CITY,
    LocationScope.CITY: places.CITY_TO_COUNTY,
    LocationScope.COUNTY: places.COUNTY_TO_REGION,
    LocationScope.REGION: places.REGION_TO_STATE,
}
_SCOPES = list(LocationScope)


class Location(BaseModel):
    """One place, at one level of the hierarchy.

    Names must appear in places.py. Conventions: state = two-letter code
    ("FL"); region = "North", "Central" or "South"; county = full name
    ("Palm Beach County"); city = city name ("Boca Raton"); area = the area's
    common name plus its city ("Downtown West Palm Beach").
    """

    model_config = ConfigDict(frozen=True)  # hashable, so chains can be sets

    scope: LocationScope
    name: NonEmptyStr

    @model_validator(mode="after")
    def _known_place(self) -> Location:
        known = places.STATES if self.scope is LocationScope.STATE else _PARENT[self.scope]
        if self.name not in known:
            raise ValueError(f"unknown {self.scope.value} {self.name!r}: add it to places.py")
        return self

    def chain(self) -> list[Location]:
        """This place and every place containing it, narrowest first."""
        out = [self]
        while (loc := out[-1]).scope is not LocationScope.STATE:
            parent = _SCOPES[_SCOPES.index(loc.scope) + 1]
            out.append(Location(scope=parent, name=_PARENT[loc.scope][loc.name]))
        return out


class Eligibility(BaseModel):
    """Who can apply. Empty / None = open to everyone on that criterion."""

    education_levels: list[EducationLevel] = []
    class_standing: list[ClassStanding] = []  # e.g. ["junior", "senior"]; empty = any year
    states: list[str] = []              # two-letter codes, e.g. ["OH", "PA"]
    institutions: list[str] = []        # school-specific awards, e.g. ["Palm Beach State College"]
    min_gpa: float | None = Field(default=None, ge=0, le=4.0)  # unweighted, 4.0 scale
    min_credits: int | None = Field(default=None, ge=0)        # per term, e.g. 12 = full-time
    fields_of_study: list[str] = []     # e.g. ["nursing", "computer science"]
    requires_financial_need: bool = False
    requires_fafsa: bool = False        # must have a FAFSA on file
    # Location gates, checked against Scholarship.location. False = location
    # only affects ranking (e.g. a school-specific award at a campus).
    requires_lives_in: bool = False           # student must live inside a location tag
    requires_attends_school_in: bool = False  # student's school must be inside one
    other_requirements: list[str] = []  # free text: "first-gen", "veteran family", ...


class Scholarship(BaseModel):
    # Permanent: written into the data file, never regenerated. Used as the
    # app's card key, so it must be unique.
    id: UUID
    name: NonEmptyStr
    provider: NonEmptyStr               # who offers it, e.g. "Rotary Club of Dayton"
    # Most specific place(s) the award is tied to; several tags = any of them.
    # Empty = no location listed.
    location: list[Location] = []
    description: str
    # Whole US dollars per year. None = varies / not listed. No default, so the
    # key must still be present (a template left at 0 fails validation).
    amount: int | None = Field(gt=0)
    award_years: int = Field(default=1, ge=1)  # total value = amount * award_years
    covers: list[str] = []              # e.g. ["tuition", "fees", "books"]; empty = unrestricted
    deadline: date | None = None        # None = unknown / not listed
    url: HttpUrl | None = None
    renewable: bool = False
    renewal_requirements: list[str] = []  # e.g. ["Maintain 3.5 cumulative GPA"]
    eligibility: Eligibility = Eligibility()
    tags: list[Tag] = []                # e.g. ["no essay", "rolling"]
    # Who last checked this entry against its source, and when. No defaults,
    # so the keys must be present; null = not verified yet.
    verified_by: NonEmptyStr | None
    last_verified: date | None

    @model_validator(mode="after")
    def _gates_have_location(self) -> Scholarship:
        e = self.eligibility
        if (e.requires_lives_in or e.requires_attends_school_in) and not self.location:
            raise ValueError("a lives-in or attends-school-in requirement needs a location tag")
        return self


class StudentProfile(BaseModel):
    """A student to match against. Fields mirror ``Eligibility``.

    ``None`` means "not known yet" (e.g. a senior who hasn't picked a college).
    Unknown values never exclude a scholarship; the student verifies instead.
    """

    id: UUID = Field(default_factory=uuid4)
    name: str
    education_level: EducationLevel
    class_standing: ClassStanding | None = None  # leave None for graduate students
    state: str                         # two-letter code, e.g. "FL"
    gpa: float = Field(ge=0, le=4.0)    # unweighted, 4.0 scale
    institution: str | None = None      # attending or committed to
    # Most specific known place, ideally an area or city.
    lives_in: Location | None = None
    attends_school_in: Location | None = None  # current school (high school for seniors)
    credits_per_term: int | None = Field(default=None, ge=0)
    fields_of_study: list[str] = []
    has_financial_need: bool = False
    completed_fafsa: bool | None = None  # None = not answered yet
