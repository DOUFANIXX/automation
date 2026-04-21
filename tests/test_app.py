import tempfile
import unittest
from pathlib import Path

from app import create_app


class AppFactoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        instance_path = Path(self.temp_dir.name)
        self.app = create_app(
            {
                "TESTING": True,
                "INSTANCE_PATH": instance_path,
                "DATABASE_PATH": instance_path / "test.sqlite3",
                "LOG_DIR": instance_path / "logs",
                "SECRET_KEY": "test-secret",
                "BOOTSTRAP_ADMIN_PASSWORD": "StrongPass123",
                "SCAN_TARGETS_FILE": instance_path / "scan_targets.json",
                "SWITCH_INVENTORY_SEED_FILE": Path("config/switch_inventory.seed.json"),
                "HT_SWITCH_INVENTORY_SEED_FILE": Path("config/ht_switch_inventory.seed.json"),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_healthcheck(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertIn("ok", response.get_data(as_text=True))

    def test_login_page_loads(self):
        response = self.client.get("/auth/login")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Network Operations Console", response.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
