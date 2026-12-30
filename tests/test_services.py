"""Service-layer tests: business rules and permissions against a real database."""
from app.db import get_db
from app.errors import AuthError, NotFound, PermissionDenied, ValidationError
from app.repositories.ksb_repository import KsbRepository
from app.repositories.log_repository import LogRepository
from app.repositories.review_repository import ReviewRepository
from app.repositories.user_repository import UserRepository
from app.services.admin_service import AdminService
from app.services.auth_service import AuthService
from app.services.log_service import LogService
from app.services.review_service import ReviewService
from tests.base import PASSWORD, AppTestCase

ENTRY = {"entry_date": "2026-01-02", "hours": "1", "activity_type": "Study",
         "description": "Some study time", "ksb_ids": ["1"]}


class ServiceTests(AppTestCase):
    def setUp(self):
        super().setUp()
        self.mentor_id = self.make_user("Mia Mentor", "mia@x.test", "mentor")
        self.sam_id = self.make_user("Sam", "sam@x.test", mentor_id=self.mentor_id)
        self.other_id = self.make_user("Other", "other@x.test")
        self.admin_id = self.make_user("Ada Admin", "ada@x.test", "admin")

    def services(self):
        db = get_db()
        users, ksbs = UserRepository(db), KsbRepository(db)
        return users, LogService(LogRepository(db), ksbs, users), ReviewService(ReviewRepository(db), users)

    def test_register_rejects_duplicate_email(self):
        with self.app.app_context():
            auth = AuthService(UserRepository(get_db()))
            data = {"name": "New Person", "email": "SAM@x.test", "password": "abcdefg1", "confirm_password": "abcdefg1"}
            with self.assertRaises(ValidationError) as ctx:
                auth.register(data)
            self.assertIn("email", ctx.exception.errors)
            self.assertNotIn("password", ctx.exception.values)

    def test_authenticate(self):
        with self.app.app_context():
            auth = AuthService(UserRepository(get_db()))
            self.assertEqual(auth.authenticate({"email": "sam@x.test", "password": PASSWORD})["name"], "Sam")
            with self.assertRaises(AuthError):
                auth.authenticate({"email": "sam@x.test", "password": "wrong"})
            with self.assertRaises(AuthError):
                auth.authenticate({"email": "nobody@x.test", "password": PASSWORD})

    def test_only_owner_can_edit_or_delete(self):
        with self.app.app_context():
            users, logs, _ = self.services()
            sam, other = users.get_by_id(self.sam_id), users.get_by_id(self.other_id)
            entry_id = logs.create(sam, ENTRY)
            with self.assertRaises(PermissionDenied):
                logs.update(other, entry_id, ENTRY)
            with self.assertRaises(PermissionDenied):
                logs.delete(other, entry_id)
            logs.delete(sam, entry_id)
            with self.assertRaises(NotFound):
                logs.get_owned(sam, entry_id)

    def test_visibility_owner_assigned_mentor_only(self):
        with self.app.app_context():
            users, logs, _ = self.services()
            sam = users.get_by_id(self.sam_id)
            entry_id = logs.create(sam, ENTRY)
            self.assertTrue(logs.get_visible(users.get_by_id(self.mentor_id), entry_id))
            with self.assertRaises(PermissionDenied):
                logs.get_visible(users.get_by_id(self.other_id), entry_id)
            with self.assertRaises(PermissionDenied):
                logs.get_visible(users.get_by_id(self.admin_id), entry_id)

    def test_search_filters_and_pagination(self):
        with self.app.app_context():
            users, logs, _ = self.services()
            sam = users.get_by_id(self.sam_id)
            for i in range(10):
                logs.create(sam, dict(ENTRY, description=f"Entry number {i} 100%"))
            page1 = logs.search(sam["id"], {})
            self.assertEqual((page1["total"], page1["pages"], len(page1["entries"])), (10, 2, 8))
            self.assertEqual(len(logs.search(sam["id"], {}, page=99)["entries"]), 2)
            self.assertEqual(logs.search(sam["id"], {"q": "100%"})["total"], 10)
            self.assertEqual(logs.search(sam["id"], {"q": "%"})["total"], 10)  # escaped, still literal
            self.assertEqual(logs.search(sam["id"], {"activity_type": "Workshop"})["total"], 0)
            self.assertEqual(logs.search(sam["id"], {"activity_type": "'; DROP TABLE users;--"})["total"], 10)

    def test_csv_export_neutralises_formulas(self):
        with self.app.app_context():
            users, logs, _ = self.services()
            sam = users.get_by_id(self.sam_id)
            logs.create(sam, dict(ENTRY, description="=HYPERLINK(\"http://evil\")"))
            rows = logs.export_rows(sam["id"])
            self.assertEqual(rows[0][0], "Date")
            self.assertTrue(rows[1][3].startswith("'="))

    def test_mentor_can_only_review_own_mentee(self):
        with self.app.app_context():
            users, _, reviews = self.services()
            mentor = users.get_by_id(self.mentor_id)
            data = {"review_date": "2026-01-02", "rating": "4", "comments": "Solid progress so far."}
            self.assertTrue(reviews.add(mentor, self.sam_id, data))
            with self.assertRaises(PermissionDenied):
                reviews.add(mentor, self.other_id, data)
            with self.assertRaises(NotFound):
                reviews.add(mentor, 9999, data)
            with self.assertRaises(ValidationError):
                reviews.add(mentor, self.sam_id, dict(data, rating="9"))

    def test_last_admin_is_protected(self):
        with self.app.app_context():
            users = UserRepository(get_db())
            admin_service = AdminService(users)
            ada = users.get_by_id(self.admin_id)
            with self.assertRaises(ValidationError):
                admin_service.delete_user(ada, self.admin_id)
            with self.assertRaises(ValidationError):
                admin_service.update_user(ada, self.admin_id, {"name": "Ada Admin", "role": "apprentice"})
            second = self.make_user("Second Admin", "second@x.test", "admin")
            admin_service.delete_user(ada, second)  # allowed: another admin remains
            self.assertIsNone(users.get_by_id(second))
