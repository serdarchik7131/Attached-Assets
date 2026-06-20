import sys
sys.path.append('.')
import asyncio
from erp_bot.database.repository import ProductRepo, CartRepo, OrderRepo, STORE
from erp_bot.database.models import Category, User
from erp_bot.utils.excel_templates import export_invoice

async def run():
    session = None
    prod_repo = ProductRepo(session)
    cart_repo = CartRepo(session)
    order_repo = OrderRepo(session)

    # Setup
    STORE.categories[1] = Category(id=1, name='TestCat')
    p = await prod_repo.create(category_id=1, name='TestProd', price=10000.0, min_order_qty=1, stock=100)
    user_id = 12345
    STORE.users[user_id] = User(telegram_id=user_id, full_name='Tester')
    await cart_repo.set_quantity(user_id, p.id, 2)
    items = await cart_repo.get_cart(user_id)

    order = await order_repo.create_from_cart(user_id, list(items), comment='Test invoice', contact_phone='+998901234567', latitude=41.3123, longitude=69.2787)
    print('Created order', order.order_number, 'total', order.total_amount)

    xlsx = export_invoice(order)
    out = 'tmp_nakladnoy_test.xlsx'
    with open(out, 'wb') as f:
        f.write(xlsx)
    print('Saved invoice to', out)

asyncio.run(run())
