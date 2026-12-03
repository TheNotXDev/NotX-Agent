import pytest

from notx.discord_bot import run_discord_bot
from notx.telegram_bot import run_telegram_bot


@pytest.mark.parametrize(
    "runner",
    [run_discord_bot, run_telegram_bot],
)
def test_deferred_messaging_adapters_fail_closed(runner):
    with pytest.raises(RuntimeError, match="deferred and unavailable in NotX V1"):
        runner()
