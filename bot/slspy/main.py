"""
ERP Bot — asosiy ishga tushirish fayli.
Polling (local/Replit) va Webhook rejimlarini qo'llab-quvvatlaydi.
"""
import asyncio
import logging
import os

import aiohttp
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from erp_bot.config import config
from erp_bot.database.engine import init_db
from erp_bot.handlers import register_all_handlers
from erp_bot.init_data import seed_store
from erp_bot.middlewares import DbSessionMiddleware, UserMiddleware

logger = logging.getLogger(__name__)

WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = os.getenv("WEBHOOK_URL", "").rstrip("/")
PORT = int(os.getenv("PORT", "7860"))


async def _keep_alive() -> None:
    """Har 5 daqiqada o'z health endpointiga ping — foydalanuvchiga ko'rinmaydi."""
    ping_url = f"{WEBHOOK_URL}/healthz" if WEBHOOK_URL else f"http://localhost:{PORT}/healthz"
    await asyncio.sleep(60)  # Birinchi ping 1 daqiqadan keyin
    while True:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(ping_url, timeout=aiohttp.ClientTimeout(total=10)):
                    pass
        except Exception:
            pass  # Xato bo'lsa ham jim davom etsin
        await asyncio.sleep(300)  # 5 daqiqa


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    )

    if not config.BOT_TOKEN:
        raise ValueError("TELEGRAM_BOT_TOKEN ko'rsatilmagan!")

    logger.info("Initializing database...")
    await init_db()
    logger.info("Database ready.")

    logger.info("Seeding in-memory store...")
    seed_store()
    from erp_bot.database.repository import STORE
    logger.info(
        f"Store seeded: {len(STORE.categories)} categories, "
        f"{len(STORE.products)} products, {len(STORE.units)} units"
    )

    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    dp.update.middleware(DbSessionMiddleware())
    dp.update.middleware(UserMiddleware())
    register_all_handlers(dp)

    logger.info(f"Bot ishga tushdi. Adminlar: {config.ADMIN_IDS}")

    if WEBHOOK_URL:
        # ── Webhook rejimi ──
        full_webhook_url = f"{WEBHOOK_URL}{WEBHOOK_PATH}"
        logger.info(f"Webhook rejimi: {full_webhook_url}")

        await bot.delete_webhook(drop_pending_updates=True)
        await bot.set_webhook(full_webhook_url)

        app = web.Application()

        async def healthz(request):
            return web.Response(text="ok")

        app.router.add_get("/healthz", healthz)
        app.router.add_get("/", healthz)

        SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
        setup_application(app, dp, bot=bot)

        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, "0.0.0.0", PORT)
        await site.start()
        logger.info(f"Webhook server port {PORT} da ishlamoqda")

        # Keep-alive background task — jim ishlaydi
        asyncio.create_task(_keep_alive())

        await asyncio.Event().wait()

    else:
        # ── Polling rejimi ──
        logger.info(f"Polling rejimi, health server port {PORT}")

        async def healthz(request):
            return web.Response(text="ok")

        health_app = web.Application()
        health_app.router.add_get("/healthz", healthz)
        health_app.router.add_get("/", healthz)
        runner = web.AppRunner(health_app)
        await runner.setup()
        await web.TCPSite(runner, "0.0.0.0", PORT).start()

        # Keep-alive background task — jim ishlaydi
        asyncio.create_task(_keep_alive())

        await bot.delete_webhook(drop_pending_updates=True)
        try:
            await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
        finally:
            await bot.session.close()
            logger.info("Bot to'xtatildi.")


if __name__ == "__main__":
    asyncio.run(main())
