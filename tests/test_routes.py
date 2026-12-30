"""End-to-end tests through Flask's test client."""
from tests.base import PASSWORD, AppTestCase

ENTRY = {"entry_date": "2026-01-02", "hours": "1.5", "activity_type": "Study",
         "description": "Practised SQL joins", "ksb_ids": ["1", "2"]}


class AccessControlTests(AppTestCase):
    def test_anonymous_redirected_to_login(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_unknown_page_returns_custom_404(self):
        response = self.client.get("/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertIn("Page not found", response.get_data(as_text=True))

    def test_apprentice_cannot_open_admin_pages(self):
        self.make_user("Sam", "sam@x.test")
        client = self.login("sam@x.test")
        self.assertEqual(client.get("/admin/users").status_code, 403)
        self.assertEqual(client.get("/mentor/mentees/1").status_code, 403)

    def test_post_without_csrf_token_is_rejected(self):
        self.make_user("Sam", "sam@x.test")
        response = self.client.post("/login", data={"email": "sam@x.test", "password": PASSWORD})
        self.assertEqual(response.status_code, 400)


class AuthFlowTests(AppTestCase):
    def test_register_then_login(self):
        data = {"name": "New Apprentice", "email": "new@x.test", "password": "abcdefg1",
                "confirm_password": "abcdefg1", "mentor_id": ""}
        response = self.post(self.client, "/register", data, token_from="/register")
        self.assertEqual(response.status_code, 302)
        response = self.post(self.client, "/login", {"email": "new@x.test", "password": "abcdefg1"}, "/login")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.client.get("/dashboard").status_code, 200)

    def test_bad_registration_shows_field_errors(self):
        response = self.post(self.client, "/register", {"name": "A", "email": "bad", "password": "x"}, "/register")
        body = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Enter a valid email address.", body)

    def test_wrong_password_shows_message_not_stack_trace(self):
        self.make_user("Sam", "sam@x.test")
        response = self.post(self.client, "/login", {"email": "sam@x.test", "password": "nope"}, "/login")
        self.assertIn("Email or password is incorrect.", response.get_data(as_text=True))

    def test_open_redirect_is_blocked(self):
        self.make_user("Sam", "sam@x.test")
        response = self.post(self.client, "/login?next=//evil.example",
                             {"email": "sam@x.test", "password": PASSWORD}, "/login")
        self.assertNotIn("evil.example", response.headers["Location"])

    def test_logout_requires_post(self):
        self.make_user("Sam", "sam@x.test")
        client = self.login("sam@x.test")
        self.assertEqual(client.get("/logout").status_code, 405)


class LogFlowTests(AppTestCase):
    def test_create_view_edit_delete_entry(self):
        self.make_user("Sam", "sam@x.test")
        client = self.login("sam@x.test")
        created = self.post(client, "/logs/new", ENTRY, "/logs/new")
        self.assertEqual(created.status_code, 302)
        entry_url = created.headers["Location"]
        self.assertIn("Practised SQL joins", client.get(entry_url).get_data(as_text=True))

        edited = self.post(client, entry_url + "/edit", dict(ENTRY, description="Updated text here"), "/logs/new")
        self.assertEqual(edited.status_code, 302)
        self.assertIn("Updated text here", client.get("/logs/").get_data(as_text=True))

        deleted = self.post(client, entry_url + "/delete", {}, "/logs/new")
        self.assertEqual(deleted.status_code, 302)
        self.assertEqual(client.get(entry_url).status_code, 404)

    def test_invalid_entry_is_not_saved_and_explains_why(self):
        self.make_user("Sam", "sam@x.test")
        client = self.login("sam@x.test")
        response = self.post(client, "/logs/new", dict(ENTRY, hours="99", ksb_ids=[]), "/logs/new")
        body = response.get_data(as_text=True)
        self.assertIn("Hours must be between 0.25 and 12.", body)
        self.assertIn("Select at least one KSB", body)
        self.assertIn("No entries match", client.get("/logs/").get_data(as_text=True))

    def test_user_cannot_touch_someone_elses_entry(self):
        self.make_user("Sam", "sam@x.test")
        self.make_user("Other", "other@x.test")
        sam, other = self.login("sam@x.test"), self.login("other@x.test")
        entry_url = self.post(sam, "/logs/new", ENTRY, "/logs/new").headers["Location"]
        self.assertEqual(other.get(entry_url).status_code, 403)
        self.assertEqual(other.get(entry_url + "/edit").status_code, 403)
        self.assertEqual(self.post(other, entry_url + "/delete", {}, "/logs/new").status_code, 403)
        self.assertEqual(sam.get(entry_url).status_code, 200)

    def test_csv_export(self):
        self.make_user("Sam", "sam@x.test")
        client = self.login("sam@x.test")
        self.post(client, "/logs/new", ENTRY, "/logs/new")
        response = client.get("/logs/export.csv")
        self.assertEqual(response.mimetype, "text/csv")
        self.assertIn("Practised SQL joins", response.get_data(as_text=True))

    def test_malicious_html_is_escaped(self):
        self.make_user("Sam", "sam@x.test")
        client = self.login("sam@x.test")
        url = self.post(client, "/logs/new", dict(ENTRY, description="<script>alert(1)</script>"), "/logs/new").headers["Location"]
        body = client.get(url).get_data(as_text=True)
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)


class MentorAndAdminTests(AppTestCase):
    def test_mentor_reviews_mentee_and_mentee_sees_it(self):
        mentor_id = self.make_user("Mia", "mia@x.test", "mentor")
        sam_id = self.make_user("Sam", "sam@x.test", mentor_id=mentor_id)
        mentor, sam = self.login("mia@x.test"), self.login("sam@x.test")
        response = self.post(mentor, f"/mentor/mentees/{sam_id}/review",
                             {"review_date": "2026-01-02", "rating": "5", "comments": "Excellent reflective notes."},
                             f"/mentor/mentees/{sam_id}/review")
        self.assertEqual(response.status_code, 302)
        self.assertIn("Excellent reflective notes.", sam.get("/reviews").get_data(as_text=True))

    def test_mentor_cannot_open_unassigned_apprentice(self):
        self.make_user("Mia", "mia@x.test", "mentor")
        stranger_id = self.make_user("Stranger", "s@x.test")
        mentor = self.login("mia@x.test")
        self.assertEqual(mentor.get(f"/mentor/mentees/{stranger_id}").status_code, 403)

    def test_admin_changes_role_and_cannot_delete_self(self):
        admin_id = self.make_user("Ada", "ada@x.test", "admin")
        sam_id = self.make_user("Sam", "sam@x.test")
        admin = self.login("ada@x.test")
        response = self.post(admin, f"/admin/users/{sam_id}/edit",
                             {"name": "Sam", "role": "mentor", "mentor_id": ""}, "/admin/users")
        self.assertEqual(response.status_code, 302)
        self.assertIn("Mentor", admin.get("/admin/users").get_data(as_text=True))
        response = self.post(admin, f"/admin/users/{admin_id}/delete", {}, "/admin/users")
        follow = admin.get(response.headers["Location"]).get_data(as_text=True)
        self.assertIn("You cannot delete your own account.", follow)
