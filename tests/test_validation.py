import unittest

from app.utils.validation import is_valid_ip, validate_description, validate_port_name


class ValidationTests(unittest.TestCase):
    def test_ip_validation(self):
        self.assertTrue(is_valid_ip("10.0.0.1"))
        self.assertFalse(is_valid_ip("999.10.10.10"))

    def test_description_validation(self):
        self.assertEqual(validate_description("Customer A / Port 3"), "Customer A / Port 3")
        with self.assertRaises(ValueError):
            validate_description("x")

    def test_port_validation(self):
        self.assertEqual(validate_port_name("GE1/0/9"), "GE1/0/9")
        with self.assertRaises(ValueError):
            validate_port_name("Fa0/1")


if __name__ == "__main__":
    unittest.main()
