"""
Katalog va savatcha handlerlari (klient).
"""
from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from erp_bot.database.models import User
from erp_bot.database.repository import CartRepo, CategoryRepo, ProductRepo, PromotionRepo, UnitRepo
from erp_bot.keyboards.keyboards import (
    kb_cart,
    kb_categories,
    kb_main_menu,
    kb_product_card,
    kb_products,
)
from erp_bot.config import config
from erp_bot.utils.formatters import format_cart, format_product

router = Router()


def callback_data_is(value: str):
    return lambda call: getattr(call, "data", None) == value


def callback_data_startswith(prefix: str):
    return lambda call: isinstance(getattr(call, "data", None), str) and call.data.startswith(prefix)


# ─────────────────────────────────────────────
# KATALOG
# ─────────────────────────────────────────────
@router.message(F.text == "🛍 Katalog")
async def show_catalog(message: Message, session, db_user: User):
    repo = CategoryRepo(session)
    cats = await repo.get_all_active()
    if not cats:
        await message.answer("📂 Hozircha kategoriyalar yo'q.")
        return
    await message.answer(
        "📂 <b>Kategoriyalar:</b>\nQuyidagilardan birini tanlang:",
        reply_markup=kb_categories(list(cats)),
    )


@router.callback_query(callback_data_is("categories"))
async def cb_categories(call: CallbackQuery, session):
    repo = CategoryRepo(session)
    cats = await repo.get_all_active()
    if not cats:
        await call.answer("Kategoriyalar yo'q", show_alert=True)
        return
    try:
        await call.message.edit_text(
            "📂 <b>Kategoriyalar:</b>",
            reply_markup=kb_categories(list(cats)),
        )
    except Exception:
        try:
            await call.message.delete()
        except Exception:
            pass
        await call.message.answer(
            "📂 <b>Kategoriyalar:</b>",
            reply_markup=kb_categories(list(cats)),
        )
    await call.answer()


@router.callback_query(callback_data_startswith("cat:"))
async def cb_category_products(call: CallbackQuery, session):
    cat_id = int(call.data.split(":")[1])
    prod_repo = ProductRepo(session)
    cat_repo = CategoryRepo(session)
    promo_repo = PromotionRepo(session)

    products = await prod_repo.get_by_category(cat_id)
    category = await cat_repo.get_by_id(cat_id)

    if not products:
        await call.answer("Bu kategoriyada mahsulot yo'q", show_alert=True)
        return

    # Mark products with active discounts
    lines = [f"📦 <b>{category.name}</b>\nMahsulotni tanlang:"]
    has_promo = False
    for p in products:
        disc = await promo_repo.get_active_discount_for_product(p.id)
        if disc:
            has_promo = True
            break
    if has_promo:
        lines.append("🔥 — Aksiya narxi mavjud")

    text = "\n".join(lines)
    try:
        await call.message.edit_text(
            text,
            reply_markup=kb_products(list(products), cat_id),
        )
    except Exception:
        try:
            await call.message.delete()
        except Exception:
            pass
        await call.message.answer(
            text,
            reply_markup=kb_products(list(products), cat_id),
        )
    await call.answer()


@router.callback_query(callback_data_startswith("prod:"))
async def cb_product_detail(call: CallbackQuery, session, db_user: User):
    prod_id = int(call.data.split(":")[1])
    prod_repo = ProductRepo(session)
    cart_repo = CartRepo(session)
    promo_repo = PromotionRepo(session)
    unit_repo = UnitRepo(session)

    product = await prod_repo.get_by_id(prod_id)
    if not product:
        await call.answer("Mahsulot topilmadi", show_alert=True)
        return

    cart_item = await cart_repo.get_item(db_user.id, prod_id)
    qty_in_cart = cart_item.quantity if cart_item else 0

    discount = await promo_repo.get_active_discount_for_product(prod_id)
    bonuses = await promo_repo.get_active_bonuses_for_product(prod_id)

    unit = await unit_repo.get_by_id(product.unit_id) if product.unit_id else None
    unit_short = unit.short_name if unit else "ta"

    text = format_product(product, unit_short=unit_short, discount=discount)

    # Show bonus info
    if bonuses:
        text += "\n\n🎁 <b>Bonus aksiyalar:</b>"
        for b in bonuses:
            bonus_prod = await prod_repo.get_by_id(b.bonus_product_id or 0)
            bonus_name = bonus_prod.name if bonus_prod else "mahsulot"
            text += f"\n  • {b.buy_qty} ta olsangiz → {b.bonus_qty} ta <b>{bonus_name}</b> bepul!"

    if product.photo_file_id:
        try:
            await call.message.delete()
            await call.message.answer_photo(
                photo=product.photo_file_id,
                caption=text,
                reply_markup=kb_product_card(product, qty_in_cart, discount_pct=discount.discount_pct if discount else None),
            )
        except Exception:
            try:
                await call.message.edit_text(text, reply_markup=kb_product_card(product, qty_in_cart, discount_pct=discount.discount_pct if discount else None))
            except Exception:
                try:
                    await call.message.delete()
                except Exception:
                    pass
                await call.message.answer(text, reply_markup=kb_product_card(product, qty_in_cart, discount_pct=discount.discount_pct if discount else None))
    else:
        try:
            await call.message.edit_text(text, reply_markup=kb_product_card(product, qty_in_cart, discount_pct=discount.discount_pct if discount else None))
        except Exception:
            try:
                await call.message.delete()
            except Exception:
                pass
            await call.message.answer(text, reply_markup=kb_product_card(product, qty_in_cart, discount_pct=discount.discount_pct if discount else None))

    await call.answer()


# ─────────────────────────────────────────────
# SAVATCHA
# ─────────────────────────────────────────────
@router.callback_query(callback_data_startswith("cart_inc:"))
async def cb_cart_increase(call: CallbackQuery, session, db_user: User):
    prod_id = int(call.data.split(":")[1])
    prod_repo = ProductRepo(session)
    cart_repo = CartRepo(session)
    promo_repo = PromotionRepo(session)

    product = await prod_repo.get_by_id(prod_id)
    if not product:
        await call.answer("Mahsulot topilmadi", show_alert=True)
        return

    cart_item = await cart_repo.get_item(db_user.id, prod_id)
    current_qty = cart_item.quantity if cart_item else 0

    new_qty = current_qty + 1
    if current_qty == 0 and new_qty < product.min_order_qty:
        new_qty = product.min_order_qty

    await cart_repo.set_quantity(db_user.id, prod_id, new_qty)
    discount = await promo_repo.get_active_discount_for_product(prod_id)
    await call.message.edit_reply_markup(
        reply_markup=kb_product_card(product, new_qty, discount_pct=discount.discount_pct if discount else None)
    )
    msg = f"✅ Savatga qo'shildi: {new_qty} ta"
    if discount:
        msg += f" 🔥 (-{discount.discount_pct:.0f}%)"
    await call.answer(msg)


@router.callback_query(callback_data_startswith("cart_dec:"))
async def cb_cart_decrease(call: CallbackQuery, session, db_user: User):
    prod_id = int(call.data.split(":")[1])
    prod_repo = ProductRepo(session)
    cart_repo = CartRepo(session)
    promo_repo = PromotionRepo(session)

    product = await prod_repo.get_by_id(prod_id)
    cart_item = await cart_repo.get_item(db_user.id, prod_id)
    if not cart_item:
        await call.answer("Savatchada yo'q", show_alert=True)
        return

    new_qty = max(0, cart_item.quantity - 1)
    await cart_repo.set_quantity(db_user.id, prod_id, new_qty)
    discount = await promo_repo.get_active_discount_for_product(prod_id)
    await call.message.edit_reply_markup(
        reply_markup=kb_product_card(product, new_qty, discount_pct=discount.discount_pct if discount else None)
    )
    msg = f"➖ {new_qty} ta" if new_qty > 0 else "🗑 Savatchadan olib tashlandi"
    await call.answer(msg)


@router.message(F.text == "🛒 Savatcha")
async def show_cart(message: Message, session, db_user: User):
    cart_repo = CartRepo(session)
    prod_repo = ProductRepo(session)
    promo_repo = PromotionRepo(session)
    unit_repo = UnitRepo(session)

    items = await cart_repo.get_cart(db_user.id)
    if not items:
        await message.answer("🛒 Savatcha bo'sh.", reply_markup=kb_cart(has_items=False))
        return

    lines = ["🛒 <b>Savatcha:</b>\n"]
    total = 0.0
    for item in items:
        product = await prod_repo.get_by_id(item.product_id)
        if not product:
            continue
        unit = await unit_repo.get_by_id(product.unit_id) if product.unit_id else None
        unit_short = unit.short_name if unit else "ta"
        discount = await promo_repo.get_active_discount_for_product(item.product_id)
        unit_price = product.price
        if discount and discount.discount_pct:
            unit_price = round(product.price * (1 - discount.discount_pct / 100))
        line_total = unit_price * item.quantity
        total += line_total
        disc_label = f" 🔥-{discount.discount_pct:.0f}%" if discount else ""
        lines.append(
            f"• <b>{product.name}</b>{disc_label}\n"
            f"  {item.quantity} {unit_short} × {unit_price:,.0f} = <b>{line_total:,.0f} so'm</b>"
        )

    lines.append(f"\n💰 <b>Jami: {total:,.0f} so'm</b>")
    await message.answer("\n".join(lines), reply_markup=kb_cart(has_items=True))


@router.callback_query(callback_data_is("cart_clear"))
async def cb_cart_clear(call: CallbackQuery, session, db_user: User):
    cart_repo = CartRepo(session)
    await cart_repo.clear(db_user.id)
    await call.message.edit_text(
        "🗑 Savatcha tozalandi.",
        reply_markup=kb_cart(has_items=False),
    )
    await call.answer("✅ Savatcha tozalandi")
