"""Local-only memory and provider transport contracts (no network calls)."""
import json
import unittest
from io import BytesIO
from unittest.mock import Mock, patch
from urllib.request import ProxyHandler

from notx import agent, providers


class ProviderPrivacyTests(unittest.TestCase):
    def test_local_configuration_and_runtime_accept_loopback(self):
        urls = ("", "http://127.0.0.1:8080/v1", "https://[::1]:444/v1")
        for url in urls:
            with self.subTest(url=url):
                saved = providers.validate_provider("local", "demo", url)
                reply = {"choices": [{"message": {"content": "ok"}}]}
                with patch.object(providers, "_post_json", return_value=reply) as send:
                    self.assertEqual(providers.chat_completion({"provider": vars(saved)}, []), "ok")
                base = url or providers.DEFAULT_BASE_URLS["local"]
                self.assertEqual(send.call_args.args[0], base + "/chat/completions")

    def test_remote_endpoint_is_not_a_local_provider(self):
        settings = {"name": "local", "model": "demo", "base_url": "https://provider.example/v1"}
        with self.assertRaisesRegex(ValueError, "loopback"):
            providers.validate_provider(**settings)
        with patch.object(providers, "_post_json") as send:
            with self.assertRaisesRegex(RuntimeError, "loopback"):
                providers.chat_completion({"provider": settings}, [{"role": "user", "content": "Hi"}])
            send.assert_not_called()

    def test_local_transport_disables_environment_proxy(self):
        cases = (("http://127.0.0.1:8080/v1", True), ("https://[::1]:444/v1", True),
                 ("https://provider.example/v1", False))
        for url, direct in cases:
            with self.subTest(url=url), patch.dict("os.environ", {"HTTPS_PROXY": "http://proxy.example:3128"}):
                opener = Mock()
                opener.open.return_value = BytesIO(b'{"ok":true}')
                with patch.object(providers.urllib.request, "build_opener", return_value=opener) as build:
                    self.assertEqual(providers._post_json(url, {}, {}, 5), {"ok": True})
                handlers = [h for h in build.call_args.args if isinstance(h, ProxyHandler)]
                self.assertEqual([h.proxies for h in handlers], [{}] if direct else [])

    def test_notes_are_only_loaded_for_explicit_local_provider(self):
        cases = (("openai", True, False), ("anthropic", True, False), ("xai", True, False),
                 ("custom", True, False), ("local", False, False), ("local", True, True))
        for provider, memory, include_notes in cases:
            cfg = {"provider": {"name": provider, "model": "demo"}, "memory": {"enabled": memory}}
            with self.subTest(provider=provider, memory=memory), patch.object(agent, "require_running"), \
                    patch.object(agent, "load_config", return_value=cfg), \
                    patch.object(agent, "list_notes", return_value=[{"text": "private fixture"}]) as notes, \
                    patch.object(agent, "chat_completion", return_value="ok") as chat:
                self.assertEqual(agent.respond("Hi"), "ok")
                self.assertEqual(notes.call_count, int(include_notes))
                messages = chat.call_args.args[1]
                self.assertEqual("private fixture" in json.dumps(messages), include_notes)
                self.assertEqual(messages[-1], {"role": "user", "content": "Hi"})

class ProviderHistoryPrivacy(unittest.TestCase):
    def test_cli_history_from_a_different_provider_is_not_forwarded(self):
        local = {"provider": {"name": "local", "model": "alpha"}}
        cloud = {"provider": {"name": "openai", "model": "beta"}}
        history = [{"role": "assistant", "content": "local-context fixture"}]
        with patch.object(agent, "load_config", return_value=cloud), \
             patch.object(agent, "require_running"), \
             patch.object(agent, "chat_completion", return_value="ok") as transport:
            self.assertEqual(agent.respond("Hello", history, history_scope=agent.provider_history_scope(local)), "ok")
            self.assertNotIn(history[0], transport.call_args.args[1])
            self.assertEqual(agent.respond("Hello", history, history_scope=agent.provider_history_scope(cloud)), "ok")
            self.assertIn(history[0], transport.call_args.args[1])
