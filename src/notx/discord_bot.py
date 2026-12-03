"""Legacy Discord adapter retained for reference; disabled and not part of NotX V1."""
from __future__ import annotations
import asyncio
import os
import time
from collections import OrderedDict
from .agent import respond
from .config import load_config
from .safety import require_running

MAX_DISCORD_MESSAGE_CHARS = 1_800
MAX_HISTORY_MESSAGES = 12
MIN_SECONDS_BETWEEN_USER_MESSAGES = 2.0


def _discord_settings():
    config = load_config()
    settings = config.get("discord", {})
    if not isinstance(settings, dict):
        raise RuntimeError("Discord configuration must be a JSON object.")
    token = os.environ.get("NOTX_DISCORD_TOKEN", "").strip() or str(settings.get("token", "")).strip()
    if not token:
        raise RuntimeError("Discord integration is deferred and unavailable in NotX V1.")
    raw_users = settings.get("allowed_user_ids", [])
    raw_channels = settings.get("allowed_channel_ids", [])
    if not isinstance(raw_users, list) or not raw_users or not isinstance(raw_channels, list):
        raise RuntimeError("Configure a non-empty allowed Discord user ID list and a channel ID list.")
    def parse_ids(values):
        parsed = set()
        for value in values:
            if isinstance(value, bool):
                raise ValueError
            if isinstance(value, int):
                identifier = value
            elif isinstance(value, str) and value.isdecimal():
                identifier = int(value)
            else:
                raise ValueError
            if not 0 < identifier <= 18_446_744_073_709_551_615:
                raise ValueError
            parsed.add(identifier)
        return parsed

    try:
        users = parse_ids(raw_users)
        channels = parse_ids(raw_channels)
    except ValueError:
        raise RuntimeError("Discord allowlist IDs must be valid positive numeric Discord IDs.") from None
    return token, users, channels


def run_discord_bot() -> None:
    raise RuntimeError("Discord integration is deferred and unavailable in NotX V1.")
    require_running()
    try:
        import discord
        from discord.ext import commands
    except ImportError:
        raise RuntimeError("Discord integration is deferred and unavailable in NotX V1.") from None

    token, allowed_users, allowed_channels = _discord_settings()
    intents = discord.Intents.default()
    intents.message_content = True
    bot = commands.Bot(command_prefix="!", intents=intents, help_command=None)
    histories = OrderedDict()
    last_message_at = {}

    @bot.event
    async def on_ready():
        print(f"NotX Discord connected as {bot.user}; user allowlist is active.")

    @bot.event
    async def on_message(message):
        if message.author.bot or not message.content.startswith("!notx "):
            return
        if message.author.id not in allowed_users:
            return
        if allowed_channels and message.channel.id not in allowed_channels:
            return
        prompt = message.content[6:].strip()
        if not prompt:
            await message.reply("Usage: !notx <message>", mention_author=False)
            return
        if len(prompt) > 12_000:
            await message.reply("Message too long. Limit: 12,000 characters.", mention_author=False)
            return
        now = time.monotonic()
        previous = last_message_at.get(message.author.id, 0.0)
        if now - previous < MIN_SECONDS_BETWEEN_USER_MESSAGES:
            await message.reply("Please wait before sending another request.", mention_author=False)
            return
        last_message_at[message.author.id] = now
        try:
            require_running()
            session_key = (message.channel.id, message.author.id)
            history = histories.setdefault(session_key, [])
            histories.move_to_end(session_key)
            while len(histories) > 100:
                histories.popitem(last=False)
            async with message.channel.typing():
                answer = await asyncio.to_thread(respond, prompt, history)
            history.extend([{"role": "user", "content": prompt}, {"role": "assistant", "content": answer}])
            del history[:-MAX_HISTORY_MESSAGES]
            await message.reply(
                answer[:MAX_DISCORD_MESSAGE_CHARS],
                mention_author=False,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except (RuntimeError, ValueError):
            await message.reply(
                "NotX could not complete that request. Check the local terminal logs.",
                mention_author=False,
            )

    try:
        bot.run(token, log_handler=None)
    except discord.LoginFailure:
        raise RuntimeError("Discord integration is deferred and unavailable in NotX V1.") from None
