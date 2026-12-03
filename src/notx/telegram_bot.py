"""Legacy Telegram adapter retained for reference; disabled and not part of NotX V1."""
from __future__ import annotations

import asyncio
import os
import time
from collections import OrderedDict

from .agent import respond
from .config import load_config
from .safety import require_running

MAX_MESSAGE_CHARS = 12_000
MAX_REPLY_CHARS = 4_000
MAX_HISTORY_MESSAGES = 12
MIN_SECONDS_BETWEEN_USER_MESSAGES = 2.0


def _telegram_settings():
    config = load_config()
    settings = config.get("telegram", {})
    if not isinstance(settings, dict):
        raise RuntimeError("Telegram configuration must be a JSON object.")
    token = os.environ.get("NOTX_TELEGRAM_TOKEN", "").strip() or str(settings.get("token", "")).strip()
    raw_users = settings.get("allowed_user_ids", [])
    raw_chats = settings.get("allowed_chat_ids", [])
    if not token:
        raise RuntimeError("Telegram integration is deferred and unavailable in NotX V1.")
    if not isinstance(raw_users, list) or not raw_users or not isinstance(raw_chats, list):
        raise RuntimeError("Configure at least one allowed Telegram user ID.")
    def parse(values, *, positive=False):
        result = set()
        for value in values:
            if isinstance(value, bool):
                raise ValueError
            if isinstance(value, int):
                number = value
            elif isinstance(value, str) and value.lstrip("-").isdigit():
                number = int(value)
            else:
                raise ValueError
            if number == 0 or (positive and number < 0):
                raise ValueError
            result.add(number)
        return result
    try:
        return token, parse(raw_users, positive=True), parse(raw_chats)
    except ValueError:
        raise RuntimeError("Telegram allowlist IDs must be non-zero integers.") from None


def run_telegram_bot() -> None:
    raise RuntimeError("Telegram integration is deferred and unavailable in NotX V1.")
    require_running()
    try:
        from telegram import Update
        from telegram.ext import Application, ContextTypes, MessageHandler, filters
    except ImportError:
        raise RuntimeError("Telegram integration is deferred and unavailable in NotX V1.") from None

    token, allowed_users, allowed_chats = _telegram_settings()
    histories = OrderedDict()
    last_message_at = {}

    async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
        message = update.effective_message
        user = update.effective_user
        chat = update.effective_chat
        if message is None or user is None or chat is None or not message.text:
            return
        if user.id not in allowed_users or (allowed_chats and chat.id not in allowed_chats):
            return
        prompt = message.text.strip()
        if not prompt:
            return
        if len(prompt) > MAX_MESSAGE_CHARS:
            await message.reply_text("Message too long. Limit: 12,000 characters.")
            return
        now = time.monotonic()
        previous = last_message_at.get(user.id, 0.0)
        if now - previous < MIN_SECONDS_BETWEEN_USER_MESSAGES:
            await message.reply_text("Please wait before sending another request.")
            return
        last_message_at[user.id] = now
        try:
            require_running()
            key = (chat.id, user.id)
            history = histories.setdefault(key, [])
            histories.move_to_end(key)
            while len(histories) > 100:
                histories.popitem(last=False)
            answer = await asyncio.to_thread(respond, prompt, history)
            history.extend([{"role": "user", "content": prompt}, {"role": "assistant", "content": answer}])
            del history[:-MAX_HISTORY_MESSAGES]
            for offset in range(0, len(answer), MAX_REPLY_CHARS):
                await message.reply_text(answer[offset:offset + MAX_REPLY_CHARS])
        except (RuntimeError, ValueError):
            await message.reply_text("NotX could not complete that request. Check the local terminal logs.")

    application = Application.builder().token(token).build()
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    print("NotX Telegram connected. Allowlisted users only; chat interface cannot execute local tools.")
    application.run_polling()
