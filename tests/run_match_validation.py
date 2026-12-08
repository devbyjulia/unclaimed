"""Run one match-validation check and print report-ready results.

From the repository root:
    .venv\\Scripts\\python.exe run_match_validation.py V-01
"""

from __future__ import annotations

import argparse
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests.test_match_validation import (
    DemoOutcomeValidationTests,
    FixedDateOrderingTests,
)

VALIDATIONS = {
    "V-01": (
        (DemoOutcomeValidationTests, "test_demo_profile_outcomes_match_hand_written_answer_key"),
        (DemoOutcomeValidationTests, "test_gpa_at_threshold_passes_and_just_below_is_excluded"),
    ),
    "V-02": (
        (DemoOutcomeValidationTests, "test_each_record_is_counted_in_exactly_one_outcome_category"),
    ),
    "V-07": (
        (FixedDateOrderingTests, "test_deadlines_status_locality_and_ties_have_stable_order"),
    ),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation_id", choices=VALIDATIONS)
    validation_id = parser.parse_args().validation_id

    suite = unittest.TestSuite(
        test_class(method_name)
        for test_class, method_name in VALIDATIONS[validation_id]
    )
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    print(f"\n{validation_id}: {'PASS' if result.wasSuccessful() else 'FAIL'}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
