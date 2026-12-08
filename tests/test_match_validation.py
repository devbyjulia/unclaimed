import sys
import unittest
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching import MatchStatus, check, find_matches, is_open
from models import EducationLevel, Eligibility, Location, LocationScope, Scholarship, StudentProfile
from run_matches import load_profiles, load_scholarships


AS_OF = date(2026, 12, 6)

EXPECTED_MATCHES = {
    "Maya Torres": {
        "Presidential Honors College Scholarship": "full",
    },
    "Jordan Ellis": {
        "Presidential Honors College Scholarship": "partial",
    },
    "Marcus Reed": {},
    "Sam Nguyen": {},
    "Priya Shah": {
        "Kevin and Michelle Clark Scholarship": "full",
    },
    "Elena Brooks": {
        "Student Success Grant": "full",
        "St. Thomas MSN Transfer Grant": "partial",
    },
    "Andre Baptiste": {
        "Lynn University Grant": "full",
        "Lynn Athletic Scholarship": "full",
    },
}

SCHOLARSHIP_NAMES = {
    "Presidential Honors College Scholarship",
    "Lynn University Grant",
    "Kevin and Michelle Clark Scholarship",
    "Student Success Grant",
    "Lynn Athletic Scholarship",
    "St. Thomas MSN Transfer Grant",
}


def outcomes_for(
    student: StudentProfile,
    scholarships: list[Scholarship],
) -> dict[str, str]:
    matches = {
        match.scholarship.id: match.status.value
        for match in find_matches(student, scholarships, today=AS_OF)
    }
    outcomes: dict[str, str] = {}
    for scholarship in scholarships:
        if not is_open(scholarship, AS_OF):
            outcome = "past deadline"
        else:
            outcome = matches.get(scholarship.id, "excluded")
        outcomes[scholarship.name] = outcome
    return outcomes


def make_scholarship(
    name: str,
    *,
    deadline: date | None,
    amount: int,
    location: list[Location],
    eligibility: Eligibility | None = None,
) -> Scholarship:
    return Scholarship(
        id=uuid4(),
        name=name,
        provider="Example Provider",
        location=location,
        description="Example award.",
        amount=amount,
        deadline=deadline,
        eligibility=eligibility or Eligibility(),
        verified_by=None,
        last_verified=None,
    )


class DemoOutcomeValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.profiles = load_profiles()
        cls.scholarships = load_scholarships()

    def test_demo_profile_outcomes_match_hand_written_answer_key(self) -> None:
        self.assertEqual({profile.name for profile in self.profiles}, set(EXPECTED_MATCHES))
        self.assertEqual({scholarship.name for scholarship in self.scholarships}, SCHOLARSHIP_NAMES)
        self.assertEqual(len(self.profiles) * len(self.scholarships), 42)

        wrong = []
        missed = []
        for profile in self.profiles:
            expected = {name: "excluded" for name in SCHOLARSHIP_NAMES}
            expected.update(EXPECTED_MATCHES[profile.name])
            actual = outcomes_for(profile, self.scholarships)
            for name in sorted(SCHOLARSHIP_NAMES):
                if name not in actual:
                    missed.append((profile.name, name))
                elif actual[name] != expected[name]:
                    wrong.append((profile.name, name, expected[name], actual[name]))
                print(f"{profile.name} | {name} | {actual.get(name, 'MISSING')}")
            with self.subTest(profile=profile.name):
                self.assertEqual(actual, expected)

        print(
            f"V-01 demo answer key: {len(wrong)} wrong, {len(missed)} missed "
            f"out of {len(self.profiles) * len(self.scholarships)} pairs"
        )
        self.assertEqual(wrong, [])
        self.assertEqual(missed, [])

    def test_each_record_is_counted_in_exactly_one_outcome_category(self) -> None:
        profiles_to_check = list(self.profiles)
        boundary_cases = (
            ("Presidential Honors College Scholarship", "Maya Torres"),
            ("Kevin and Michelle Clark Scholarship", "Priya Shah"),
            ("Lynn Athletic Scholarship", "Andre Baptiste"),
        )
        scholarships_by_name = {s.name: s for s in self.scholarships}
        profiles_by_name = {p.name: p for p in self.profiles}
        for scholarship_name, profile_name in boundary_cases:
            scholarship = scholarships_by_name[scholarship_name]
            profile = profiles_by_name[profile_name]
            threshold = scholarship.eligibility.min_gpa
            self.assertIsNotNone(threshold)
            profiles_to_check.extend(
                (
                    profile.model_copy(update={"gpa": threshold}),
                    profile.model_copy(update={"gpa": threshold - 0.01}),
                )
            )

        categories = {"full", "partial", "excluded", "past deadline"}
        total_pairs = 0
        for profile in profiles_to_check:
            with self.subTest(profile=profile.name, gpa=profile.gpa):
                outcomes = outcomes_for(profile, self.scholarships)
                self.assertEqual(set(outcomes.values()) - categories, set())
                counts = Counter(outcomes.values())
                self.assertEqual(sum(counts.values()), len(self.scholarships))
                total_pairs += sum(counts.values())
                print(
                    f"{profile.name} (GPA {profile.gpa:g}) | "
                    f"Full={counts['full']}, Partial={counts['partial']}, "
                    f"Excluded={counts['excluded']}, Past deadline={counts['past deadline']} "
                    f"| total={sum(counts.values())}"
                )
        print(
            f"V-02 outcome counts: {total_pairs} profile-scholarship pairs counted "
            f"({len(self.scholarships)} records per profile run)"
        )

    def test_gpa_at_threshold_passes_and_just_below_is_excluded(self) -> None:
        scholarships_by_name = {s.name: s for s in self.scholarships}
        profiles_by_name = {p.name: p for p in self.profiles}
        cases = (
            ("Presidential Honors College Scholarship", "Maya Torres"),
            ("Kevin and Michelle Clark Scholarship", "Priya Shah"),
            ("Lynn Athletic Scholarship", "Andre Baptiste"),
        )

        results = []
        for scholarship_name, profile_name in cases:
            scholarship = scholarships_by_name[scholarship_name]
            profile = profiles_by_name[profile_name]
            threshold = scholarship.eligibility.min_gpa
            self.assertIsNotNone(threshold)

            at_threshold = check(profile.model_copy(update={"gpa": threshold}), scholarship)
            below_threshold = check(
                profile.model_copy(update={"gpa": threshold - 0.01}),
                scholarship,
            )

            at_result = at_threshold.status.value if at_threshold else "excluded"
            below_result = below_threshold.status.value if below_threshold else "excluded"
            results.append((scholarship_name, threshold, at_result, below_result))
            print(
                f"{scholarship_name} | GPA {threshold:g}: {at_result}; "
                f"GPA {threshold - 0.01:g}: {below_result}"
            )
            with self.subTest(scholarship=scholarship_name):
                self.assertIsNotNone(at_threshold)
                self.assertIs(at_threshold.status, MatchStatus.FULL)
                self.assertIsNone(below_threshold)
        print(f"V-01 GPA boundary checks: {len(results)} thresholds, 2 cases each")


class FixedDateOrderingTests(unittest.TestCase):
    def test_deadlines_status_locality_and_ties_have_stable_order(self) -> None:
        today = date(2026, 12, 6)
        city = Location(scope=LocationScope.CITY, name="Boca Raton")
        county = Location(scope=LocationScope.COUNTY, name="Palm Beach County")
        state = Location(scope=LocationScope.STATE, name="FL")
        student = StudentProfile(
            name="Example Student",
            education_level=EducationLevel.UNDERGRADUATE,
            state="FL",
            gpa=3.5,
            lives_in=city,
        )
        scholarships = [
            make_scholarship(
                "expired", deadline=today - timedelta(days=1), amount=100_000, location=[city]
            ),
            make_scholarship(
                "same-day-low", deadline=today, amount=1_000, location=[city]
            ),
            make_scholarship(
                "same-day-high", deadline=today, amount=2_000, location=[city]
            ),
            make_scholarship(
                "later-city", deadline=today + timedelta(days=3), amount=1_000, location=[city]
            ),
            make_scholarship(
                "undated-city", deadline=None, amount=100_000, location=[city]
            ),
            make_scholarship(
                "county-today", deadline=today, amount=100_000, location=[county]
            ),
            make_scholarship(
                "state-today", deadline=today, amount=100_000, location=[state]
            ),
            make_scholarship(
                "no-location-today", deadline=today, amount=100_000, location=[]
            ),
            make_scholarship(
                "partial-city-today",
                deadline=today,
                amount=100_000,
                location=[city],
                eligibility=Eligibility(institutions=["Other University"]),
            ),
        ]

        expected = [
            "same-day-high",
            "same-day-low",
            "later-city",
            "undated-city",
            "county-today",
            "state-today",
            "no-location-today",
            "partial-city-today",
        ]
        first_run = [m.scholarship.name for m in find_matches(student, scholarships, today)]
        second_run = [m.scholarship.name for m in find_matches(student, scholarships, today)]

        print(f"V-07 first run order: {first_run}")
        print(f"V-07 second run order: {second_run}")
        print(
            f"V-07 expired dropped: {'expired' not in first_run}; "
            f"same-day retained: {'same-day-high' in first_run}"
        )
        self.assertEqual(first_run, expected)
        self.assertEqual(second_run, expected)
