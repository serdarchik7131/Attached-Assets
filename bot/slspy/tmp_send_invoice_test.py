import sys
sys.path.append('.')
import asyncio
from erp_bot.database.repository import ProductRepo, CartRepo, OrderRepo, STORE
from erp_bot.database.models import Category, User
from erp_bot.utils.excel_templates import export_invoice
from erp_bot.config import config
from aiogram import Bot
from aiogram.types import BufferedInputFile
import io

async def run():
    session = None
    prod_repo = ProductRepo(session)
    cart_repo = CartRepo(session)
    order_repo = OrderRepo(session)

    # Setup sample product and user
    STORE.categories[1] = Category(id=1, name='TestCat')
    p = await prod_repo.create(category_id=1, name='AutoSendProd', price=15000.0, min_order_qty=1, stock=50)
    user_id = 54321
    STORE.users[user_id] = User(telegram_id=user_id, full_name='Auto Tester', username='autotester')
    await cart_repo.set_quantity(user_id, p.id, 2)
    items = await cart_repo.get_cart(user_id)

    order = await order_repo.create_from_cart(user_id, list(items), comment='Auto send test', contact_phone='+998901112233', latitude=41.3, longitude=69.28)
    print('Created order', order.order_number)

    xlsx = export_invoice(order)
    bio = io.BytesIO(xlsx)
    bio.name = f"nakladnoy_{order.order_number}.xlsx"
    data_bytes = bio.getvalue()

    if not config.ADMIN_IDS:
        print('No ADMIN_IDS configured; aborting send')
        return

    bot = Bot(token=config.BOT_TOKEN)
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(admin_id, f"Test: yangi zakaz #{order.order_number} — kelayotgan faylni tekshiring.")
            file = BufferedInputFile(data_bytes, filename=bio.name)
            await bot.send_document(admin_id, document=file)
            print('Sent to', admin_id)
            
        except Exception as e:
            print('Failed to send to', admin_id, e)
    await bot.session.close()

asyncio.run(run())
