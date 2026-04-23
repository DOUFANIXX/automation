import shutil
import unittest
from pathlib import Path

from app import create_app


TEST_ROOT = Path(".tmp-tests")


class AppFactoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        TEST_ROOT.mkdir(exist_ok=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(TEST_ROOT, ignore_errors=True)

    def setUp(self):
        self.temp_dir = TEST_ROOT / self._testMethodName
        shutil.rmtree(self.temp_dir, ignore_errors=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        instance_path = self.temp_dir
        self.app = create_app(
            {
                "TESTING": True,
                "INSTANCE_PATH": instance_path,
                "DATABASE_PATH": instance_path / "test.sqlite3",
                "LOG_DIR": instance_path / "logs",
                "SECRET_KEY": "test-secret",
                "BOOTSTRAP_ADMIN_PASSWORD": "StrongPass123",
                "SCAN_TARGETS_FILE": Path("config/scan_targets.json"),
                "SWITCH_INVENTORY_SEED_FILE": Path("config/switch_inventory.seed.json"),
                "HT_SWITCH_INVENTORY_SEED_FILE": Path("config/ht_switch_inventory.seed.json"),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _login_as_bootstrap_admin(self):
        with self.client.session_transaction() as session:
            session["user_id"] = 1
            session["role"] = "admin"

    def test_healthcheck(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ok", response.get_data(as_text=True))

    def test_readiness_check(self):
        response = self.client.get("/readyz")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ready", response.get_data(as_text=True))

    def test_login_page_loads(self):
        response = self.client.get("/auth/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Network Operations Console", response.get_data(as_text=True))

    def test_audit_page_loads_for_authenticated_user(self):
        self._login_as_bootstrap_admin()
        response = self.client.get("/audit/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Audit Log", response.get_data(as_text=True))

    def test_settings_page_loads_for_authenticated_user(self):
        self._login_as_bootstrap_admin()
        response = self.client.get("/settings/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Settings and Control", response.get_data(as_text=True))

    def test_jobs_page_loads_for_authenticated_user(self):
        self._login_as_bootstrap_admin()
        response = self.client.get("/jobs/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Background Jobs", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
