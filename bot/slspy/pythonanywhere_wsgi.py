"""
PythonAnywhere uchun WSGI fayl.
Web app konfiguratsiyasida WSGI fayl yo'li sifatida ko'rsating:
  /home/SIZNING_USERNAME/bot/slspy/pythonanywhere_wsgi.py
"""

import asyncio
import os
import sys
import logging

# bot/slspy papkasini Python path ga qo'shish
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
if THIS_DIR not in sys.path:
    sys.path.insert(0, THIS_DIR)

from flask import Flask, request, abort
from aiogram import Bot, Dispatcher, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from erp_bot.config import config
from erp_bot.database.engine import init_db
from erp_bot.init_data import seed_store
from erp_bot.handlers import register_all_handlers
from erp_bot.middlewares import DbSessionMiddleware, UserMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Bir marta ishga tushirish (modul yuklanganda)
_loop = asyncio.new_event_loop()
asyncio.set_event_loop(_loop)

bot = Bot(
    token=config.BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
dp.update.middleware(DbSessionMiddleware())
dp.update.middleware(UserMiddleware())
register_all_handlers(dp)

def _init():
    _loop.run_until_complete(init_db())
    seed_store()
    logger.info("Bot tayyor.")

_init()

# Flask application
application = Flask(__name__)


@application.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(silent=True)
    if not data:
        abort(400)
    try:
        update = types.Update(**data)
        _loop.run_until_complete(dp.feed_update(bot=bot, update=update))
    except Exception as e:
        logger.error(f"Update xatosi: {e}")
    return "ok", 200


@application.route("/healthz")
@application.route("/")
def healthz():
    return "Bot ishlayapti! ✅", 200


if __name__ == "__main__":
    application.run(debug=False)
