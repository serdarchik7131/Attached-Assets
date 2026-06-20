import os

# Ensure project root is on sys.path when run from workspace
import sys
sys.path.append('.')

from erp_bot.database.repository import ProductRepo, CartRepo, OrderRepo, STORE
from erp_bot.config import config
import asyncio

async def run_test():
    session = None
    prod_repo = ProductRepo(session)
    cart_repo = CartRepo(session)
    order_repo = OrderRepo(session)

    # Create a category manually in STORE
    from erp_bot.database.models import Category
    STORE.categories[1] = Category(id=1, name='TestCat')

    # Create product
    p = await prod_repo.create(category_id=1, name='TestProd', price=10000.0, min_order_qty=1, stock=100)
    print('Created product:', p)

    # Simulate user and cart
    user_id = 12345
    from erp_bot.database.models import User
    STORE.users[user_id] = User(telegram_id=user_id, full_name='Tester')

    await cart_repo.set_quantity(user_id, p.id, 3)  # total 30000
    items = await cart_repo.get_cart(user_id)
    print('Cart items:', items)

    # Test with MIN_ORDER_TOTAL high
    print('\nTesting with MIN_ORDER_TOTAL =', config.MIN_ORDER_TOTAL)
    total = sum((STORE.products[i.product_id].price * i.quantity) for i in items)
    print('Computed total:', total)
    if config.MIN_ORDER_TOTAL and total < config.MIN_ORDER_TOTAL:
        print('Blocked by MIN_ORDER_TOTAL')
    else:
        order = await order_repo.create_from_cart(user_id, list(items), comment='test', contact_phone='+123')
        print('Order created:', order.order_number, 'total', order.total_amount)

    # Now override MIN_ORDER_TOTAL for test and create order
    config.MIN_ORDER_TOTAL = 0
    print('\nOverriding MIN_ORDER_TOTAL to', config.MIN_ORDER_TOTAL)
    order2 = await order_repo.create_from_cart(user_id, list(items), comment='test2', contact_phone='+123')
    print('Order2 created:', order2.order_number, 'total', order2.total_amount)

asyncio.run(run_test())
