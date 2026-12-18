import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
from unittest import TestCase, skipIf, skipUnless
from unittest.mock import Mock, patch

from notx import terminal


class TerminalPlatformPolicyTests(TestCase):
    def setUp(self):
        for name, result in (
            ("require_running", None),
            ("is_stopped", False),
            ("load_config", {"access": {"mode": "full"}}),
        ):
            mocked = patch.object(terminal, name, return_value=result)
            mocked.start()
            self.addCleanup(mocked.stop)

    def test_windows_refused_before_process_creation(self):
        with patch.object(terminal, "os", SimpleNamespace(name="nt")), \
                patch.object(terminal.subprocess, "Popen") as popen:
            with self.assertRaisesRegex(PermissionError, "disabled on Windows"):
                terminal.run_command(["example-command"], confirmed=True)
            popen.assert_not_called()

    def test_posix_still_starts_new_session_and_forwards_exit_code(self):
        command = ["example-command"]
        mock_process = Mock(returncode=7, poll=Mock(return_value=7))
        with patch.object(terminal, "os", SimpleNamespace(name="posix")), \
                patch.object(terminal.subprocess, "Popen", return_value=mock_process) as popen:
            self.assertEqual(terminal.run_command(command, confirmed=True), 7)
            popen.assert_called_once_with(command, start_new_session=True)

class TerminalEntryPointTests(TestCase):
    """Run the actual CLI against a fresh temporary profile and no AI provider."""

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.env = dict(os.environ, HOME=home.name, USERPROFILE=home.name,
                        NOTX_HOME=str(Path(home.name) / "notx"),
                        PYTHONDONTWRITEBYTECODE="1",
                        PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"))

    def cli(self, *args, input=""):
        return subprocess.run([sys.executable, "-m", "notx", *args], input=input,
                              text=True, capture_output=True, env=self.env, timeout=15)

    def test_resume_on_closed_input_retains_stop_until_both_confirmations(self):
        self.assertEqual(self.cli("stop").returncode, 0)
        for answers in ("", "y\n"):
            with self.subTest(answers=answers):
                result = self.cli("resume", input=answers)
                self.assertEqual(result.returncode, 1)
                self.assertIn("Still stopped.", result.stdout)
                self.assertEqual(result.stderr, "")
                self.assertTrue(json.loads(self.cli("status").stdout)["emergency_stop"])
        self.assertEqual(self.cli("resume", input="y\ny\n").returncode, 0)
        self.assertFalse(json.loads(self.cli("status").stdout)["emergency_stop"])

    @skipIf(os.name == "nt", "Windows intentionally disables all terminal commands")
    def test_terminal_on_closed_input_cancels_without_starting(self):
        self.assertEqual(self.cli("acc", "full").returncode, 0)
        result = self.cli("terminal", "--", "notx-test-nonexistent-placeholder")
        self.assertEqual(result.returncode, 1)
        self.assertIn("Cancelled.", result.stdout)
        self.assertEqual(result.stderr, "")

    @skipUnless(os.name == "nt", "Requires a native Windows Python runtime")
    def test_native_windows_cli_refuses_terminal_even_with_confirmation(self):
        self.assertEqual(self.cli("acc", "full").returncode, 0)
        result = self.cli("terminal", "--", "notx-test-nonexistent-placeholder", input="y\n")
        self.assertEqual(result.returncode, 2)
        self.assertIn("disabled on Windows", result.stderr)
        self.assertNotIn("Run this command", result.stdout)
