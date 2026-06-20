"""
ERP Bot — asosiy ishga tushirish fayli.
"""
import asyncio
import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from erp_bot.config import config
from erp_bot.database.engine import init_db
from erp_bot.handlers import register_all_handlers
from erp_bot.init_data import seed_store
from erp_bot.middlewares import DbSessionMiddleware, UserMiddleware

logger = logging.getLogger(__name__)


async def health_server() -> None:
    """Replit deployment health check uchun oddiy HTTP server."""
    port = int(os.getenv("PORT", "8443"))

    async def healthz(request):
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/healthz", healthz)
    app.router.add_get("/", healthz)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Health server started on port {port}")


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s: %(message)s",
    )

    if not config.BOT_TOKEN:
        raise ValueError("BOT_TOKEN ko'rsatilmagan!")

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

    await bot.delete_webhook(drop_pending_updates=True)

    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    dp.update.middleware(DbSessionMiddleware())
    dp.update.middleware(UserMiddleware())

    register_all_handlers(dp)

    # Health server va bot polling ni parallel ishlatamiz
    await health_server()

    logger.info(f"Bot ishga tushdi. Adminlar: {config.ADMIN_IDS}")
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        logger.info("Bot to'xtatildi.")


if __name__ == "__main__":
    asyncio.run(main())
