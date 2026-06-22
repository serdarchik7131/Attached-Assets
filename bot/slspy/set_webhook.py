"""
Telegram webhook URL ni o'rnatish uchun yordamchi skript.
PythonAnywhere Bash konsolida bir marta ishga tushiring:
  python set_webhook.py
"""
import asyncio
import os
from aiogram import Bot

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
# PythonAnywhere URL: https://SIZNING_USERNAME.pythonanywhere.com
WEBHOOK_URL = os.environ.get("WEBHOOK_URL", "")

if not BOT_TOKEN or not WEBHOOK_URL:
    print("❌ TELEGRAM_BOT_TOKEN va WEBHOOK_URL ni environment variable sifatida o'rnating.")
    exit(1)


async def main():
    bot = Bot(token=BOT_TOKEN)
    full_url = f"{WEBHOOK_URL.rstrip('/')}/webhook"
    await bot.set_webhook(full_url, drop_pending_updates=True)
    info = await bot.get_webhook_info()
    print(f"✅ Webhook o'rnatildi: {info.url}")
    await bot.session.close()


asyncio.run(main())
