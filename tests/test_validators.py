"""Unit tests for the pure validation functions."""
import unittest
from datetime import date

from app.validators import (validate_log_entry, validate_registration,
                            validate_review, validate_user_update)

TODAY = date(2026, 6, 15)
VALID_ENTRY = {
    "entry_date": "2026-06-10", "hours": "2.5", "activity_type": "Study",
    "description": "Read about SQL joins", "ksb_ids": ["1"],
}


class RegistrationTests(unittest.TestCase):
    def good(self, **changes):
        data = {"name": "Sam Carter", "email": "Sam@Example.com", "password": "abcdefg1",
                "confirm_password": "abcdefg1", "mentor_id": ""}
        data.update(changes)
        return validate_registration(data, {7})

    def test_valid_registration_normalises_email(self):
        cleaned, errors = self.good()
        self.assertEqual(errors, {})
        self.assertEqual(cleaned["email"], "sam@example.com")

    def test_rejects_bad_email_and_short_name(self):
        _, errors = self.good(email="not-an-email", name="S")
        self.assertIn("email", errors)
        self.assertIn("name", errors)

    def test_password_rules(self):
        self.assertIn("password", self.good(password="short1", confirm_password="short1")[1])
        self.assertIn("password", self.good(password="lettersonly", confirm_password="lettersonly")[1])
        self.assertIn("confirm_password", self.good(confirm_password="different1")[1])

    def test_unknown_mentor_rejected(self):
        self.assertIn("mentor_id", self.good(mentor_id="99")[1])
        self.assertEqual(self.good(mentor_id="7")[1], {})


class LogEntryTests(unittest.TestCase):
    def check(self, **changes):
        return validate_log_entry(dict(VALID_ENTRY, **changes), {1, 2}, today=TODAY)

    def test_valid_entry(self):
        cleaned, errors = self.check()
        self.assertEqual(errors, {})
        self.assertEqual(cleaned["hours"], 2.5)
        self.assertEqual(cleaned["ksb_ids"], [1])

    def test_future_and_old_dates_rejected(self):
        self.assertIn("entry_date", self.check(entry_date="2026-06-16")[1])
        self.assertIn("entry_date", self.check(entry_date="2024-01-01")[1])
        self.assertIn("entry_date", self.check(entry_date="31/12/2025")[1])

    def test_hours_boundaries(self):
        for bad in ("0", "-1", "12.5", "abc", ""):
            self.assertIn("hours", self.check(hours=bad)[1], bad)
        for good in ("0.25", "12"):
            self.assertNotIn("hours", self.check(hours=good)[1], good)

    def test_activity_description_and_ksbs(self):
        self.assertIn("activity_type", self.check(activity_type="Napping")[1])
        self.assertIn("description", self.check(description="hi")[1])
        self.assertIn("ksb_ids", self.check(ksb_ids=[])[1])
        self.assertIn("ksb_ids", self.check(ksb_ids=["99"])[1])
        self.assertIn("ksb_ids", self.check(ksb_ids=["x"])[1])

    def test_duplicate_ksbs_are_collapsed(self):
        self.assertEqual(self.check(ksb_ids=["1", "1", "2"])[0]["ksb_ids"], [1, 2])


class ReviewAndUserTests(unittest.TestCase):
    def test_review_rules(self):
        ok = {"review_date": "2026-06-01", "rating": "4", "comments": "Good progress overall."}
        self.assertEqual(validate_review(ok, today=TODAY)[1], {})
        self.assertIn("rating", validate_review(dict(ok, rating="6"), today=TODAY)[1])
        self.assertIn("comments", validate_review(dict(ok, comments="ok"), today=TODAY)[1])
        self.assertIn("review_date", validate_review(dict(ok, review_date="2027-01-01"), today=TODAY)[1])

    def test_only_apprentices_keep_a_mentor(self):
        cleaned, errors = validate_user_update(
            {"name": "Pat Lee", "role": "mentor", "mentor_id": "3"}, {3})
        self.assertEqual(errors, {})
        self.assertIsNone(cleaned["mentor_id"])

    def test_invalid_role(self):
        self.assertIn("role", validate_user_update({"name": "Pat Lee", "role": "boss"}, set())[1])


if __name__ == "__main__":
    unittest.main()
