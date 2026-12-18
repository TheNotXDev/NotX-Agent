"""Gateway credential visibility at the public CLI entry point (no network)."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from notx import cli, config, gateway


class GatewayPrivacyTests(TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        home = Path(self.stack.enter_context(TemporaryDirectory()))
        self.stack.enter_context(patch.object(config, "CONFIG_DIR", home))
        self.stack.enter_context(patch.object(config, "CONFIG_FILE", home / "config.json"))

    def invoke(self, args, stdin_tty=False, stdout_tty=False):
        stdin, stdout, stderr = StringIO(), StringIO(), StringIO()
        with patch.object(stdin, "isatty", return_value=stdin_tty), patch.object(stdout, "isatty", return_value=stdout_tty):
            with patch.object(cli.sys, "stdin", stdin), redirect_stdout(stdout), redirect_stderr(stderr):
                code = cli.main(["gateway", *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def test_start_without_logging_token(self):
        for host, display, server in (
            ("127.0.0.1", "127.0.0.1", "BoundedThreadingHTTPServer"),
            ("::1", "[::1]", "IPv6ThreadingHTTPServer"),
        ):
            with self.subTest(host=host), patch.object(gateway, server), patch.object(gateway.secrets, "token_urlsafe", return_value="synthetic-only"):
                code, stdout, stderr = self.invoke(["--host", host])
                self.assertEqual(code, 0)
                self.assertEqual(config.load_config()["gateway"]["api_token"], "synthetic-only")
                self.assertNotIn("synthetic-only", stdout + stderr)
                self.assertIn(f"http://{display}:8765", stdout)

    def test_rejects_redirection_without_reading_token_or_starting(self):
        with patch.object(cli, "load_config") as read, patch.object(gateway, "serve") as serve:
            for in_tty, out_tty in ((True, False), (False, True), (False, False)):
                with self.subTest(stdin=in_tty, stdout=out_tty):
                    code, stdout, _ = self.invoke(["--show-token"], in_tty, out_tty)
                    self.assertEqual((code, stdout), (2, ""))
            read.assert_not_called()
            serve.assert_not_called()

    def test_private_terminal_retrieves_only_existing_token(self):
        with patch.object(gateway, "serve") as serve:
            code, stdout, _ = self.invoke(["--show-token"], True, True)
            self.assertEqual((code, stdout), (2, ""))
            self.assertFalse(config.CONFIG_FILE.exists())
            config.update_config(lambda cfg: cfg["gateway"].update(api_token="synthetic-only"))
            code, stdout, _ = self.invoke(["--show-token"], True, True)
            self.assertEqual((code, stdout), (0, "synthetic-only\n"))
            serve.assert_not_called()
