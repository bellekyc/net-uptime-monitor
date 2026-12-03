import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.monitor import append_result, check_target, validate_targets


class ValidateTargetsTests(unittest.TestCase):
    def test_accepts_http_and_tcp_targets(self):
        targets = [
            {"name": "web", "type": "http", "url": "https://example.com"},
            {"name": "ssh", "type": "tcp", "host": "example.com", "port": 22},
        ]

        self.assertEqual(validate_targets(targets), targets)

    def test_rejects_invalid_port(self):
        with self.assertRaisesRegex(ValueError, "port from 1 to 65535"):
            validate_targets([{"name": "ssh", "type": "tcp", "host": "example.com", "port": 70000}])

    def test_rejects_duplicate_names(self):
        target = {"name": "web", "type": "http", "url": "https://example.com"}
        with self.assertRaisesRegex(ValueError, "names must be unique"):
            validate_targets([target, target.copy()])


class CheckTargetTests(unittest.TestCase):
    @patch("src.monitor.urlopen")
    def test_http_success_is_up(self, mocked_urlopen):
        response = MagicMock()
        response.status = 204
        mocked_urlopen.return_value.__enter__.return_value = response

        result = check_target(
            {"name": "web", "type": "http", "url": "https://example.com"},
            timeout=1,
        )

        self.assertEqual(result["status"], "up")
        self.assertEqual(result["details"], "HTTP 204")

    @patch("src.monitor.socket.create_connection")
    def test_tcp_success_is_up(self, mocked_create_connection):
        result = check_target(
            {"name": "ssh", "type": "tcp", "host": "example.com", "port": 22},
            timeout=1,
        )

        self.assertEqual(result["status"], "up")
        self.assertEqual(result["details"], "TCP connection succeeded")
        mocked_create_connection.assert_called_once_with(("example.com", 22), timeout=1)

    @patch("src.monitor.urlopen", side_effect=OSError("connection refused"))
    def test_connection_error_is_down(self, mocked_urlopen):
        result = check_target(
            {"name": "web", "type": "http", "url": "https://example.com"},
            timeout=1,
        )

        self.assertEqual(result["status"], "down")
        self.assertIn("connection refused", result["details"])


class AppendResultTests(unittest.TestCase):
    def test_appends_rows_and_writes_one_header(self):
        result = {
            "timestamp": "2026-01-01T00:00:00+00:00",
            "target": "web",
            "type": "http",
            "status": "up",
            "latency_ms": 12.5,
            "details": "HTTP 200",
        }
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "data" / "uptime.csv"
            append_result(output_path, result)
            append_result(output_path, result)

            with output_path.open(newline="", encoding="utf-8") as output_file:
                rows = list(csv.DictReader(output_file))

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["status"], "up")


if __name__ == "__main__":
    unittest.main()