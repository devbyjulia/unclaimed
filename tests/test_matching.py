import sys
import unittest
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from matching import check
from models import EducationLevel, Eligibility, Scholarship, StudentProfile


def match_with(eligibility: Eligibility):
    student = StudentProfile(
        name="Example Student",
        education_level=EducationLevel.UNDERGRADUATE,
        state="FL",
        gpa=3.5,
    )
    scholarship = Scholarship(
        id=uuid4(),
        name="Example Scholarship",
        provider="Example Provider",
        description="For eligible students.",
        amount=1000,
        verified_by=None,
        last_verified=None,
        eligibility=eligibility,
    )
    return check(student, scholarship)


class SatisfiedRequirementsTests(unittest.TestCase):
    def test_unrestricted_scholarship_has_no_satisfied_requirements(self) -> None:
        match = match_with(Eligibility())

        self.assertIsNotNone(match)
        self.assertEqual(match.satisfied, [])

    def test_only_configured_requirement_is_reported_as_satisfied(self) -> None:
        match = match_with(Eligibility(states=["FL"]))

        self.assertIsNotNone(match)
        self.assertEqual(match.satisfied, ["State"])


if __name__ == "__main__":
    unittest.main()
