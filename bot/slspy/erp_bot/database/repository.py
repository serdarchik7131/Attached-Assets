from __future__ import annotations

from datetime import datetime

from .models import (
    CartItem, Category, Order, OrderItem, OrderStatus,
    Product, Promotion, PromoType, Setting, StockOperation,
    Unit, User, UserRole,
)


class _Store:
    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self.categories: dict[int, Category] = {}
        self.units: dict[int, Unit] = {}
        self.products: dict[int, Product] = {}
        self.cart: dict[tuple[int, int], CartItem] = {}
        self.orders: dict[int, Order] = {}
        self.stock_ops: dict[int, StockOperation] = {}
        self.settings: dict[str, Setting] = {}
        self.promotions: dict[int, Promotion] = {}
        self._next_category_id = 1
        self._next_unit_id = 1
        self._next_product_id = 1
        self._next_order_id = 1
        self._next_stock_id = 1
        self._next_promo_id = 1

        # Default units
        self._init_units()

    def _init_units(self) -> None:
        defaults = [
            ("Dona", "ta"),
            ("Kilogram", "kg"),
            ("Gramm", "g"),
            ("Litr", "l"),
            ("Millilitr", "ml"),
            ("Quti", "quti"),
            ("Paket", "pak"),
            ("Metr", "m"),
            ("Juft", "juft"),
            ("Karobka", "krb"),
        ]
        for name, short in defaults:
            u = Unit(id=self._next_unit_id, name=name, short_name=short)
            self.units[u.id] = u
            self._next_unit_id += 1


STORE = _Store()


def _ensure_default_settings() -> None:
    STORE.settings.setdefault("winner_every_n", Setting("winner_every_n", 10))


class UserRepo:
    def __init__(self, session):
        self.session = session

    async def get_by_id(self, telegram_id: int) -> User | None:
        return STORE.users.get(telegram_id)

    async def get_or_create(self, telegram_id: int, full_name: str, username: str | None = None) -> User:
        user = STORE.users.get(telegram_id)
        if user is None:
            user = User(telegram_id=telegram_id, full_name=full_name, username=username)
            STORE.users[telegram_id] = user
        elif full_name and user.full_name != full_name:
            user.full_name = full_name
        if username and user.username != username:
            user.username = username
        return user

    async def update_registration(self, telegram_id: int, phone: str) -> None:
        user = await self.get_or_create(telegram_id, full_name="")
        user.phone = phone
        user.is_registered = True

    async def set_role(self, telegram_id: int, role: UserRole) -> None:
        user = await self.get_or_create(telegram_id, full_name="")
        user.role = role

    async def mark_winner(self, telegram_id: int) -> None:
        user = await self.get_or_create(telegram_id, full_name="")
        user.is_winner = True


class UnitRepo:
    def __init__(self, session):
        self.session = session

    async def get_all(self) -> list[Unit]:
        return list(STORE.units.values())

    async def get_by_id(self, unit_id: int) -> Unit | None:
        return STORE.units.get(unit_id)

    async def create(self, name: str, short_name: str) -> Unit:
        unit = Unit(id=STORE._next_unit_id, name=name, short_name=short_name)
        STORE._next_unit_id += 1
        STORE.units[unit.id] = unit
        return unit

    async def delete(self, unit_id: int) -> bool:
        return STORE.units.pop(unit_id, None) is not None


class CategoryRepo:
    def __init__(self, session):
        self.session = session

    async def get_all(self) -> list[Category]:
        return list(STORE.categories.values())

    async def get_all_active(self) -> list[Category]:
        return [c for c in STORE.categories.values() if c.is_active]

    async def get_by_id(self, category_id: int) -> Category | None:
        return STORE.categories.get(category_id)

    async def get_by_name(self, name: str) -> Category | None:
        for category in STORE.categories.values():
            if category.name.lower() == name.lower():
                return category
        return None

    async def create(self, name: str) -> Category:
        cat = Category(id=STORE._next_category_id, name=name)
        STORE._next_category_id += 1
        STORE.categories[cat.id] = cat
        return cat

    async def deactivate(self, category_id: int) -> None:
        cat = STORE.categories.get(category_id)
        if cat:
            cat.is_active = False


class ProductRepo:
    def __init__(self, session):
        self.session = session

    async def get_all_active(self) -> list[Product]:
        return [p for p in STORE.products.values() if p.is_active]

    async def get_by_category(self, category_id: int) -> list[Product]:
        return [p for p in STORE.products.values() if p.category_id == category_id and p.is_active]

    async def get_by_id(self, product_id: int) -> Product | None:
        return STORE.products.get(product_id)

    async def create(
        self, category_id: int, name: str, price: float,
        min_order_qty: int = 1, stock: float = 0.0,
        photo_file_id: str | None = None,
        description: str | None = None,
        unit_id: int | None = None,
    ) -> Product:
        product = Product(
            id=STORE._next_product_id,
            category_id=category_id,
            name=name,
            price=price,
            min_order_qty=min_order_qty,
            stock=stock,
            photo_file_id=photo_file_id,
            description=description,
            unit_id=unit_id,
        )
        STORE._next_product_id += 1
        STORE.products[product.id] = product
        return product

    async def update_fields(self, product_id: int, **kwargs) -> Product | None:
        product = STORE.products.get(product_id)
        if not product:
            return None
        for key, value in kwargs.items():
            if hasattr(product, key):
                setattr(product, key, value)
        return product


class CartRepo:
    def __init__(self, session):
        self.session = session

    async def get_item(self, user_id: int, product_id: int) -> CartItem | None:
        return STORE.cart.get((user_id, product_id))

    async def set_quantity(self, user_id: int, product_id: int, quantity: int) -> None:
        if quantity <= 0:
            STORE.cart.pop((user_id, product_id), None)
            return
        STORE.cart[(user_id, product_id)] = CartItem(user_id=user_id, product_id=product_id, quantity=quantity)

    async def get_cart(self, user_id: int) -> list[CartItem]:
        return [item for (uid, _), item in STORE.cart.items() if uid == user_id]

    async def clear(self, user_id: int) -> None:
        for key in list(STORE.cart.keys()):
            if key[0] == user_id:
                STORE.cart.pop(key, None)


class PromotionRepo:
    def __init__(self, session):
        self.session = session

    async def get_all_active(self) -> list[Promotion]:
        now = datetime.utcnow()
        result = []
        for p in STORE.promotions.values():
            if not p.is_active:
                continue
            if p.promo_type == PromoType.DISCOUNT:
                if p.starts_at and p.starts_at > now:
                    continue
                if p.ends_at and p.ends_at < now:
                    continue
            result.append(p)
        return result

    async def get_all(self) -> list[Promotion]:
        return list(STORE.promotions.values())

    async def get_active_discount_for_product(self, product_id: int) -> Promotion | None:
        now = datetime.utcnow()
        for p in STORE.promotions.values():
            if (
                p.is_active
                and p.promo_type == PromoType.DISCOUNT
                and p.product_id == product_id
                and (p.starts_at is None or p.starts_at <= now)
                and (p.ends_at is None or p.ends_at >= now)
            ):
                return p
        return None

    async def get_active_bonuses_for_product(self, product_id: int) -> list[Promotion]:
        return [
            p for p in STORE.promotions.values()
            if p.is_active
            and p.promo_type == PromoType.BONUS
            and p.product_id == product_id
        ]

    async def create_discount(
        self, product_id: int, discount_pct: float,
        starts_at: datetime | None, ends_at: datetime | None,
    ) -> Promotion:
        promo = Promotion(
            id=STORE._next_promo_id,
            promo_type=PromoType.DISCOUNT,
            product_id=product_id,
            discount_pct=discount_pct,
            starts_at=starts_at,
            ends_at=ends_at,
        )
        STORE._next_promo_id += 1
        STORE.promotions[promo.id] = promo
        return promo

    async def create_bonus(
        self, product_id: int, buy_qty: int,
        bonus_product_id: int, bonus_qty: int,
    ) -> Promotion:
        promo = Promotion(
            id=STORE._next_promo_id,
            promo_type=PromoType.BONUS,
            product_id=product_id,
            buy_qty=buy_qty,
            bonus_product_id=bonus_product_id,
            bonus_qty=bonus_qty,
        )
        STORE._next_promo_id += 1
        STORE.promotions[promo.id] = promo
        return promo

    async def deactivate(self, promo_id: int) -> None:
        p = STORE.promotions.get(promo_id)
        if p:
            p.is_active = False

    async def get_by_id(self, promo_id: int) -> Promotion | None:
        return STORE.promotions.get(promo_id)


class OrderRepo:
    def __init__(self, session):
        self.session = session

    async def get_by_id(self, order_id: int) -> Order | None:
        return STORE.orders.get(order_id)

    async def get_user_orders(self, user_id: int) -> list[Order]:
        return [order for order in STORE.orders.values() if order.user_id == user_id]

    async def get_all_pending(self) -> list[Order]:
        return [order for order in STORE.orders.values() if order.status == OrderStatus.PENDING]

    async def update_status(self, order_id: int, status) -> None:
        order = STORE.orders.get(order_id)
        if order:
            order.status = status

    async def total_revenue(self) -> float:
        return sum(
            order.total_amount for order in STORE.orders.values()
            if order.status in {OrderStatus.ACCEPTED, OrderStatus.DELIVERED}
        )

    async def total_orders_count(self) -> int:
        return len(STORE.orders)

    async def create_from_cart(
        self, user_id: int, cart_items: list[CartItem],
        comment: str | None, contact_phone: str | None,
        latitude: float | None = None, longitude: float | None = None,
    ) -> Order:
        promo_repo = PromotionRepo(None)
        total = 0.0
        items: list[OrderItem] = []
        for item in cart_items:
            product = STORE.products.get(item.product_id)
            if not product:
                continue
            qty = item.quantity
            unit_price = product.price

            # Apply active discount if any
            discount = await promo_repo.get_active_discount_for_product(product.id)
            if discount and discount.discount_pct:
                unit_price = round(unit_price * (1 - discount.discount_pct / 100))

            total += unit_price * qty
            price_label = f"{unit_price:,.0f} so'm"
            if discount:
                price_label += f" (-{discount.discount_pct:.0f}%)"
            items.append(OrderItem(
                product_name=product.name,
                quantity=qty,
                unit_price=unit_price,
            ))

            # Apply bonus rules
            bonuses = await promo_repo.get_active_bonuses_for_product(product.id)
            for bonus in bonuses:
                if bonus.buy_qty and qty >= bonus.buy_qty:
                    bonus_prod = STORE.products.get(bonus.bonus_product_id or 0)
                    if bonus_prod:
                        bq = bonus.bonus_qty or 1
                        items.append(OrderItem(
                            product_name=f"🎁 BONUS: {bonus_prod.name}",
                            quantity=bq,
                            unit_price=0.0,
                        ))

        order = Order(
            id=STORE._next_order_id,
            order_number=STORE._next_order_id,
            user_id=user_id,
            total_amount=total,
            comment=comment,
            contact_phone=contact_phone,
            latitude=latitude,
            longitude=longitude,
            created_at=datetime.utcnow(),
            items=items,
            user=STORE.users.get(user_id),
        )
        STORE._next_order_id += 1
        STORE.orders[order.id] = order
        return order


class StockRepo:
    def __init__(self, session):
        self.session = session

    async def income(self, product_id: int, quantity: float, note: str | None, performed_by: int | None) -> None:
        product = STORE.products.get(product_id)
        if product:
            product.stock += quantity
        STORE._next_stock_id += 1
        STORE.stock_ops[STORE._next_stock_id] = StockOperation(
            id=STORE._next_stock_id,
            product_id=product_id,
            operation_type="income",
            quantity=quantity,
            note=note,
            performed_by=performed_by,
        )

    async def writeoff(self, product_id: int, quantity: float, note: str | None, performed_by: int | None) -> None:
        product = STORE.products.get(product_id)
        if product:
            product.stock = max(0.0, product.stock - quantity)
        STORE._next_stock_id += 1
        STORE.stock_ops[STORE._next_stock_id] = StockOperation(
            id=STORE._next_stock_id,
            product_id=product_id,
            operation_type="writeoff",
            quantity=quantity,
            note=note,
            performed_by=performed_by,
        )

    async def get_summary(self) -> dict:
        products = list(STORE.products.values())
        active = [p for p in products if p.is_active]
        total_qty = sum(p.stock for p in active)
        total_value = sum(p.stock * p.price for p in active)
        out_of_stock = [p for p in active if p.stock <= 0]
        low_stock = [p for p in active if 0 < p.stock <= p.min_order_qty]
        return {
            "total_products": len(active),
            "total_qty": total_qty,
            "total_value": total_value,
            "out_of_stock": out_of_stock,
            "low_stock": low_stock,
            "all_products": sorted(active, key=lambda p: p.stock, reverse=True),
        }


class SettingRepo:
    def __init__(self, session):
        self.session = session

    async def get_winner_every_n(self) -> int:
        _ensure_default_settings()
        return int(STORE.settings["winner_every_n"].value)

    async def set_winner_every_n(self, value: int) -> None:
        _ensure_default_settings()
        STORE.settings["winner_every_n"].value = value
