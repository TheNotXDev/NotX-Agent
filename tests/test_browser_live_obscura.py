import os

import pytest

from notx import browser


@pytest.mark.skipif(not os.environ.get("NOTX_OBSCURA_PATH"), reason="Live Obscura binary is not installed in this test environment.")
def test_pinned_obscura_mcp_can_navigate_and_snapshot():
    config = {"browser": {"executable": os.environ["NOTX_OBSCURA_PATH"]}}
    with browser.browser_session_scope():
        navigation = browser.navigate({"url": "https://example.com", "waitUntil": "domcontentloaded"}, config)
        snapshot = browser.snapshot({"max_chars": 4000}, config)
        assert "example.com" in (navigation + snapshot).lower()
        assert "Example Domain" in snapshot
