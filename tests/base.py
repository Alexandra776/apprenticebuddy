"""Shared test fixtures: a fresh temporary database for every test."""
import os
import re
import shutil
import tempfile
import unittest

from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db
from app.repositories.ksb_repository import KsbRepository
from app.repositories.user_repository import UserRepository

PASSWORD = "Passw0rd!"


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.app = create_app({
            "TESTING": True,
            "DATABASE": os.path.join(self.tmp, "test.db"),
            "AUTO_SEED": False,
            "LOG_TO_FILE": False,
            "SECRET_KEY": "test-key",
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            ksbs = KsbRepository(get_db())
            ksbs.create("K1", "Test knowledge", "Knowledge")
            ksbs.create("S1", "Test skill", "Skill")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def make_user(self, name, email, role="apprentice", mentor_id=None):
        with self.app.app_context():
            return UserRepository(get_db()).create(
                name, email, generate_password_hash(PASSWORD), role, mentor_id
            )

    def token(self, client, path="/login"):
        page = client.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', page).group(1)

    def login(self, email):
        client = self.app.test_client()
        client.post("/login", data={
            "email": email, "password": PASSWORD, "csrf_token": self.token(client),
        })
        return client

    def post(self, client, path, data, token_from="/dashboard"):
        data = dict(data, csrf_token=self.token(client, token_from))
        return client.post(path, data=data)
