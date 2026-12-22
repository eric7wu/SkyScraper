import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from cli import main
from services import AirportDataError


class CommandLineTests(unittest.TestCase):
    def test_exit_option(self):
        output = StringIO()
        with patch("builtins.input", side_effect=["", "0"]), redirect_stdout(output):
            main()

        self.assertIn("Exiting...", output.getvalue())

    def test_unknown_action_keeps_running(self):
        output = StringIO()
        with patch(
            "builtins.input", side_effect=["KJFK", "unknown", "KJFK", "0"]
        ), redirect_stdout(output):
            main()

        self.assertIn("No command found.", output.getvalue())
        self.assertIn("Exiting...", output.getvalue())

    @patch("cli.get_runway_data", side_effect=AirportDataError("offline"))
    def test_source_error_is_reported_to_user(self, get_runway_data):
        output = StringIO()
        with patch(
            "builtins.input", side_effect=["KJFK", "2", "KJFK", "0"]
        ), redirect_stdout(output):
            main()

        get_runway_data.assert_called_once_with("KJFK")
        self.assertIn("Could not retrieve airport data: offline", output.getvalue())


if __name__ == "__main__":
    unittest.main()
