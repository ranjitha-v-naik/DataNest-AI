import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ["DATANEST_SECRET_KEY"] = "test-only-secret-key-never-use-in-production"

from backend import database
from backend import auth


class DataNestDatabaseTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        self.path_patch = patch.object(database, "DATABASE_PATH", self.db_path)
        self.path_patch.start()
        database.initialize_database()

    def tearDown(self):
        self.path_patch.stop()
        self.temp_dir.cleanup()

    def test_password_hashing(self):
        stored = database.hash_password("StrongPassword123")
        self.assertNotEqual(stored, "StrongPassword123")
        self.assertTrue(database.verify_password("StrongPassword123", stored))
        self.assertFalse(database.verify_password("WrongPassword", stored))

    def test_password_salts_are_unique(self):
        first = database.hash_password("SamePassword123")
        second = database.hash_password("SamePassword123")
        self.assertNotEqual(first, second)

    def test_user_registration_and_login(self):
        user_id = database.create_user(
            "Test User", "TEST@example.com", "StrongPassword123"
        )
        self.assertGreater(user_id, 0)
        user = database.authenticate_user(
            "test@example.com", "StrongPassword123"
        )
        self.assertIsNotNone(user)
        self.assertEqual(user["email"], "test@example.com")

    def test_wrong_password_is_rejected(self):
        database.create_user("Test User", "test@example.com", "Correct123")
        self.assertIsNone(
            database.authenticate_user("test@example.com", "Wrong123")
        )

    def test_default_theme_and_theme_update(self):
        user_id = database.create_user(
            "Test User", "test@example.com", "Password123"
        )
        self.assertEqual(database.get_user_theme(user_id), "Light")
        database.update_user_theme(user_id, "Dark")
        self.assertEqual(database.get_user_theme(user_id), "Dark")

    def test_invalid_theme_is_rejected(self):
        user_id = database.create_user(
            "Test User", "test@example.com", "Password123"
        )
        with self.assertRaises(ValueError):
            database.update_user_theme(user_id, "Invalid")

    def test_login_rate_limit(self):
        email = "test@example.com"
        for _ in range(5):
            database.record_login_attempt(email, False)
        self.assertTrue(database.is_login_rate_limited(email))

    def test_successful_login_does_not_count_as_failure(self):
        email = "test@example.com"
        for _ in range(4):
            database.record_login_attempt(email, False)
        database.record_login_attempt(email, True)
        self.assertFalse(database.is_login_rate_limited(email))


class DataNestAuthenticationTests(unittest.TestCase):

    def test_access_token_round_trip(self):
        token = auth.create_access_token(123)
        self.assertEqual(auth.verify_access_token(token), 123)

    def test_invalid_token_is_rejected(self):
        self.assertIsNone(auth.verify_access_token("invalid-token"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
