"""
Zakaz rasmiylashtirish (Checkout) — FSM orqali.
"""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, BufferedInputFile

from erp_bot.config import config
from erp_bot.database.models import User
from erp_bot.database.repository import CartRepo, OrderRepo, ProductRepo, SettingRepo, UserRepo
from erp_bot.keyboards.keyboards import (
    kb_cart,
    kb_checkout_confirm,
    kb_main_menu,
    kb_request_contact,
    kb_request_location,
    kb_skip_or_cancel,
)
from erp_bot.states.states import CheckoutStates
from erp_bot.utils.formatters import format_cart, format_order
from erp_bot.utils.excel_templates import export_orders, export_invoice
import io

router = Router()


def _normalize_phone(text: str) -> str | None:
    phone = "+" + "".join(ch for ch in text if ch.isdigit())
    if 8 <= len(phone) - 1 <= 15:
        return phone
    return None


def callback_data_is(value: str):
    return lambda call: getattr(call, "data", None) == value


@router.callback_query(callback_data_is("checkout"))
async def checkout_start(call: CallbackQuery, state: FSMContext, session, db_user: User):
    cart_repo = CartRepo(session)
    product_repo = ProductRepo(session)
    items = await cart_repo.get_cart(db_user.id)
    if not items:
        await call.answer("Savatcha bo'sh!", show_alert=True)
        return

    lines = ["🛒 <b>Savatcha:</b>"]
    total = 0.0
    for item in items:
        product = await product_repo.get_by_id(item.product_id)
        if not product:
            continue
        line_price = product.price * item.quantity
        total += line_price
        lines.append(
            f"• {product.name} — {item.quantity} x {product.price:,.0f} = {line_price:,.0f} so'm"
        )
    lines.append(f"\n💰 Jami: {total:,.0f} so'm")
    cart_summary = "\n".join(lines)

    if config.MIN_ORDER_TOTAL and total < config.MIN_ORDER_TOTAL:
        await call.answer(
            f"⚠️ Minimal zakaz summasi {config.MIN_ORDER_TOTAL:,.0f} so'm bo'lishi kerak."
            f"\nHozirgi summa: {total:,.0f} so'm",
            show_alert=True,
        )
        await call.message.answer(
            "Sizning savatchangizda hali minimal summa yetmayapti."
            "\nIltimos, savatchaga qo'shimcha mahsulotlar qo'shing.",
            reply_markup=kb_cart(has_items=True),
        )
        return

    await state.update_data(cart_summary=cart_summary, cart_total=total)
    await call.message.answer(
        "💬 Zakazga izoh qoldiring (ixtiyoriy):\n"
        "Yoki <b>O'tkazib yuborish</b> tugmasini bosing.",
        reply_markup=kb_skip_or_cancel(),
    )
    await state.set_state(CheckoutStates.waiting_comment)
    await call.answer()


@router.message(CheckoutStates.waiting_comment, F.text == "⏭ O'tkazib yuborish")
async def checkout_skip_comment(message: Message, state: FSMContext):
    await state.update_data(comment=None)
    await message.answer(
        "📱 Kontakt raqamingizni yuboring (majburiy):",
        reply_markup=kb_request_contact(),
    )
    await state.set_state(CheckoutStates.waiting_contact)


@router.message(CheckoutStates.waiting_comment, F.text)
async def checkout_comment(message: Message, state: FSMContext):
    await state.update_data(comment=message.text)
    await message.answer(
        "📱 Kontakt raqamingizni yuboring (majburiy):",
        reply_markup=kb_request_contact(),
    )
    await state.set_state(CheckoutStates.waiting_contact)


@router.message(CheckoutStates.waiting_contact, F.contact)
async def checkout_contact(message: Message, state: FSMContext):
    await state.update_data(phone=message.contact.phone_number)
    await message.answer(
        "📍 Lokatsiyangizni yuboring (majburiy):",
        reply_markup=kb_request_location(),
    )
    await state.set_state(CheckoutStates.waiting_location)


@router.message(CheckoutStates.waiting_contact, F.text)
async def checkout_contact_text(message: Message, state: FSMContext):
    phone = _normalize_phone(message.text)
    if not phone:
        return await checkout_wrong_contact(message)

    await state.update_data(phone=phone)
    await message.answer(
        "📍 Lokatsiyangizni yuborish (majburiy):",
        reply_markup=kb_request_location(),
    )
    await state.set_state(CheckoutStates.waiting_location)


@router.message(CheckoutStates.waiting_contact)
async def checkout_wrong_contact(message: Message):
    await message.answer(
        "⚠️ Iltimos, tugma orqali telefon raqamingizni yuboring.",
        reply_markup=kb_request_contact(),
    )


@router.message(CheckoutStates.waiting_location, F.location)
async def checkout_location(message: Message, state: FSMContext, session, db_user: User):
    await state.update_data(
        lat=message.location.latitude,
        lon=message.location.longitude,
    )
    data = await state.get_data()

    # Yakuniy ko'rsatish
    summary = data.get("cart_summary", "")
    comment = data.get("comment")
    comment_text = f"\n💬 Izoh: {comment}" if comment else ""

    await message.answer(
        f"{summary}{comment_text}\n\n"
        f"📍 Lokatsiya qabul qilindi.\n\n"
        f"✅ <b>Zakazni tasdiqlaysizmi?</b>",
        reply_markup=kb_checkout_confirm(),
    )
    await state.set_state(CheckoutStates.confirm)


@router.message(CheckoutStates.waiting_location)
async def checkout_wrong_location(message: Message):
    await message.answer(
        "⚠️ Iltimos, tugma orqali lokatsiyangizni yuboring.",
        reply_markup=kb_request_location(),
    )


@router.callback_query(CheckoutStates.confirm, callback_data_is("order_confirm"))
async def checkout_confirm(call: CallbackQuery, state: FSMContext, session, db_user: User):
    data = await state.get_data()
    cart_repo = CartRepo(session)
    order_repo = OrderRepo(session)
    setting_repo = SettingRepo(session)

    items = await cart_repo.get_cart(db_user.id)
    if not items:
        await call.answer("Savatcha bo'sh!", show_alert=True)
        await state.clear()
        return

    # Zakaz yaratish
    order = await order_repo.create_from_cart(
        user_id=db_user.id,
        cart_items=list(items),
        comment=data.get("comment"),
        contact_phone=data.get("phone"),
        latitude=data.get("lat"),
        longitude=data.get("lon"),
    )

    # Savatni tozalash
    await cart_repo.clear(db_user.id)
    await state.clear()

    is_admin = db_user.is_admin
    await call.message.answer(
        f"🎉 <b>Zakazingiz qabul qilindi!</b>\n\n"
        f"📦 Zakaz #{order.order_number}\n"
        f"💰 Jami: {order.total_amount:,.0f} so'm\n\n"
        f"Tez orada siz bilan bog'lanamiz!",
        reply_markup=kb_main_menu(is_admin=is_admin),
    )

    # G'olib tekshiruvi
    winner_n = await setting_repo.get_winner_every_n()
    if order.order_number % winner_n == 0:
        user_repo = UserRepo(session)
        await user_repo.mark_winner(db_user.id)

        await call.message.answer(
            f"🏆 <b>TABRIKLAYMIZ!</b>\n\n"
            f"Siz <b>{order.order_number}-zakaz</b> bergan maxsus mijoz sifatida "
            f"g'olib deb topildingiz! 🎊\n\n"
            f"Tez orada admin siz bilan bog'lanadi."
        )

        # Adminga xabar — yuborish faqat Excel (nakladnoy), yozma xabar jo'natilmaydi
        for admin_id in config.ADMIN_IDS:
            try:
                xlsx = export_invoice(order)
                file = BufferedInputFile(xlsx, filename=f"nakladnoy_{order.order_number}.xlsx")
                await call.bot.send_document(admin_id, document=file)
            except Exception:
                pass

    # Adminga yangi zakaz xabari
    for admin_id in config.ADMIN_IDS:
        try:
            xlsx = export_invoice(order)
            file = BufferedInputFile(xlsx, filename=f"nakladnoy_{order.order_number}.xlsx")
            await call.bot.send_document(admin_id, document=file)
        except Exception:
            pass

    await call.answer()


@router.callback_query(CheckoutStates.confirm, callback_data_is("order_cancel"))
async def checkout_cancel_order(call: CallbackQuery, state: FSMContext, db_user: User):
    await state.clear()
    is_admin = db_user.is_admin
    await call.message.answer(
        "❌ Zakaz bekor qilindi.",
        reply_markup=kb_main_menu(is_admin=is_admin),
    )
    await call.answer()


@router.message(F.text == "📦 Zakazlarim")
async def show_orders(message: Message, session, db_user: User):
    if not db_user.is_registered:
        await message.answer("⚠️ Avval ro'yxatdan o'ting. /start")
        return
    order_repo = OrderRepo(session)
    orders = await order_repo.get_user_orders(db_user.id)
    if not orders:
        await message.answer("📦 Sizda hali zakazlar yo'q.")
        return
    for order in orders[:5]:
        await message.answer(format_order(order))
