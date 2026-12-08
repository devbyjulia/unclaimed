import json
import sys
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from draft_scholarship import append_draft, parse_response


def valid_response() -> dict:
    return {
        "scholarship": {
            "id": "00000000-0000-0000-0000-000000000000",
            "name": "Example Scholarship",
            "provider": "Example Provider",
            "location": [{"scope": "city", "name": "Boca Raton"}],
            "description": "For eligible students.",
            "amount": 1000,
            "award_years": 1,
            "covers": [],
            "deadline": None,
            "url": "https://example.org/scholarship",
            "renewable": False,
            "renewal_requirements": [],
            "eligibility": {},
            "tags": [],
            "verified_by": "Incorrect generated value",
            "last_verified": "2026-01-01",
        },
        "review_notes": ["Confirm the award amount against the official source."],
    }


class ParseResponseTests(unittest.TestCase):
    def test_parser_overrides_identity_and_verification_claims(self) -> None:
        scholarship, notes = parse_response(json.dumps(valid_response()))

        self.assertNotEqual(str(scholarship.id), "00000000-0000-0000-0000-000000000000")
        self.assertIsNone(scholarship.verified_by)
        self.assertIsNone(scholarship.last_verified)
        self.assertEqual(notes, ["Confirm the award amount against the official source."])

    def test_parser_rejects_invalid_scholarship_fields(self) -> None:
        response = valid_response()
        response["scholarship"]["location"] = [{"scope": "city", "name": "Unknown City"}]

        with self.assertRaises(ValidationError):
            parse_response(json.dumps(response))

    def test_parser_rejects_non_json_output(self) -> None:
        with self.assertRaisesRegex(ValueError, "valid JSON"):
            parse_response("Here is the draft.")


class AppendDraftTests(unittest.TestCase):
    def test_append_keeps_draft_metadata_separate_from_scholarship(self) -> None:
        scholarship, notes = parse_response(json.dumps(valid_response()))
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            production_file = root / "scholarships.json"
            drafts_file = root / "scholarship_drafts.json"
            production_file.write_text("[]", encoding="utf-8")

            append_draft(
                "https://example.org/source",
                "Official scholarship details.",
                scholarship,
                notes,
                drafts_path=drafts_file,
                scholarships_path=production_file,
            )

            draft = json.loads(drafts_file.read_text(encoding="utf-8"))[0]
            self.assertEqual(draft["review_status"], "pending_review")
            self.assertEqual(draft["source_text"], "Official scholarship details.")
            self.assertEqual(draft["source_url"], "https://example.org/source")
            self.assertEqual(draft["review_notes"], notes)
            self.assertEqual(draft["scholarship"]["name"], "Example Scholarship")
            self.assertEqual(production_file.read_text(encoding="utf-8"), "[]")

    def test_append_preserves_manually_updated_review_status(self) -> None:
        scholarship, notes = parse_response(json.dumps(valid_response()))
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            production_file = root / "scholarships.json"
            drafts_file = root / "scholarship_drafts.json"
            production_file.write_text("[]", encoding="utf-8")
            append_draft(
                None,
                "First scholarship details.",
                scholarship,
                notes,
                drafts_path=drafts_file,
                scholarships_path=production_file,
            )
            existing_drafts = json.loads(drafts_file.read_text(encoding="utf-8"))
            existing_drafts[0]["review_status"] = "approved"
            drafts_file.write_text(json.dumps(existing_drafts), encoding="utf-8")

            next_scholarship, next_notes = parse_response(json.dumps(valid_response()))
            append_draft(
                None,
                "Second scholarship details.",
                next_scholarship,
                next_notes,
                drafts_path=drafts_file,
                scholarships_path=production_file,
            )

            saved_drafts = json.loads(drafts_file.read_text(encoding="utf-8"))
            self.assertEqual(saved_drafts[0]["review_status"], "approved")
            self.assertEqual(saved_drafts[1]["review_status"], "pending_review")


if __name__ == "__main__":
    unittest.main()
