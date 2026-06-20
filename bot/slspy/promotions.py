"""
Aksiyalar (Promotions) — skidka va bonus qoidalar.
"""
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Filter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from erp_bot.config import config
from erp_bot.database.models import PromoType
from erp_bot.database.repository import ProductRepo, PromotionRepo
from erp_bot.keyboards.keyboards import (
    kb_admin_panel,
    kb_admin_promotions_menu,
    kb_cancel,
    kb_promos_list,
    kb_select_product_for_promo,
)
from erp_bot.states.states import AdminAddBonusStates, AdminAddDiscountStates
from erp_bot.utils.formatters import format_promotion

router = Router()


def callback_data_is(value: str):
    return lambda call: getattr(call, "data", None) == value


def callback_data_startswith(prefix: str):
    return lambda call: isinstance(getattr(call, "data", None), str) and call.data.startswith(prefix)


class IsAdmin(Filter):
    async def __call__(self, message: Message) -> bool:
        return config.is_admin(message.from_user.id, message.from_user.username)


class IsAdminCB(Filter):
    async def __call__(self, call: CallbackQuery) -> bool:
        return config.is_admin(call.from_user.id, call.from_user.username)


router.message.filter(IsAdmin())
router.callback_query.filter(IsAdminCB())


# ═══════════════════════════════════════════════
# AKSIYALAR BOSH MENYU
# ═══════════════════════════════════════════════
@router.message(F.text == "🎁 Aksiyalar")
async def promos_main(message: Message):
    await message.answer(
        "🎁 <b>Aksiyalar boshqaruvi</b>\n\n"
        "• <b>Skidka</b> — mahsulotga vaqtinchalik foizli chegirma\n"
        "• <b>Bonus</b> — N ta olsa, qo'shimcha mahsulot bepul",
        reply_markup=kb_admin_promotions_menu(),
    )


@router.callback_query(callback_data_is("promo_back"))
async def promo_back(call: CallbackQuery):
    await call.message.answer("🎁 <b>Aksiyalar</b>", reply_markup=kb_admin_promotions_menu())
    await call.answer()


# ═══════════════════════════════════════════════
# BARCHA AKSIYALAR RO'YXATI
# ═══════════════════════════════════════════════
@router.callback_query(callback_data_is("promo_list"))
async def promos_list(call: CallbackQuery, session):
    repo = PromotionRepo(session)
    prod_repo = ProductRepo(session)
    promos = await repo.get_all()
    products = await prod_repo.get_all_active()
    prod_map = {p.id: p.name for p in products}

    if not promos:
        await call.message.answer("📋 Aksiyalar yo'q.")
        await call.answer()
        return

    active = [p for p in promos if p.is_active]
    inactive = [p for p in promos if not p.is_active]

    text = f"📋 <b>Aksiyalar ro'yxati</b> ({len(active)} faol / {len(inactive)} nofaol):\n\n"
    for p in promos[:15]:
        text += format_promotion(p, prod_map) + "\n\n"

    await call.message.answer(
        text,
        reply_markup=kb_promos_list(active),
    )
    await call.answer()


# ═══════════════════════════════════════════════
# SKIDKA QO'SHISH
# ═══════════════════════════════════════════════
@router.callback_query(callback_data_is("promo_add_discount"))
async def promo_add_discount_start(call: CallbackQuery, state: FSMContext, session):
    prod_repo = ProductRepo(session)
    products = await prod_repo.get_all_active()
    if not products:
        await call.answer("Mahsulotlar yo'q", show_alert=True)
        return
    await call.message.answer(
        "🔖 <b>Skidka qo'shish</b>\n\nMahsulotni tanlang:",
        reply_markup=kb_select_product_for_promo(products, prefix="disc_prod"),
    )
    await state.set_state(AdminAddDiscountStates.choose_product)
    await call.answer()


@router.callback_query(AdminAddDiscountStates.choose_product, callback_data_startswith("disc_prod:"))
async def promo_discount_choose_pct(call: CallbackQuery, state: FSMContext):
    prod_id = int(call.data.split(":")[1])
    await state.update_data(product_id=prod_id)
    await call.message.answer(
        "💸 Chegirma foizini kiriting (masalan: <code>15</code> = 15%):",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminAddDiscountStates.enter_pct)
    await call.answer()


@router.message(AdminAddDiscountStates.enter_pct)
async def promo_discount_enter_start(message: Message, state: FSMContext):
    try:
        pct = float(message.text.strip().replace(",", ".").replace("%", ""))
        if not (1 <= pct <= 99):
            raise ValueError
    except ValueError:
        await message.answer("⚠️ 1 dan 99 gacha raqam kiriting. Masalan: 20")
        return
    await state.update_data(discount_pct=pct)
    await message.answer(
        "📅 Boshlanish sanasini kiriting (masalan: <code>01.06.2025</code>)\n"
        "Yoki hozirdan boshlash uchun <code>/now</code> yozing:"
    )
    await state.set_state(AdminAddDiscountStates.enter_start)


@router.message(AdminAddDiscountStates.enter_start)
async def promo_discount_enter_end(message: Message, state: FSMContext):
    text = message.text.strip()
    if text == "/now":
        starts_at = datetime.utcnow()
    else:
        try:
            starts_at = datetime.strptime(text, "%d.%m.%Y")
        except ValueError:
            await message.answer("⚠️ Format: <code>DD.MM.YYYY</code>. Masalan: 01.06.2025")
            return
    await state.update_data(starts_at=starts_at)
    await message.answer(
        "📅 Tugash sanasini kiriting (masalan: <code>30.06.2025</code>)\n"
        "Muddatsiz aksiya uchun <code>/noend</code> yozing:"
    )
    await state.set_state(AdminAddDiscountStates.enter_end)


@router.message(AdminAddDiscountStates.enter_end)
async def promo_discount_save(message: Message, state: FSMContext, session):
    text = message.text.strip()
    if text == "/noend":
        ends_at = None
    else:
        try:
            ends_at = datetime.strptime(text, "%d.%m.%Y")
            ends_at = ends_at.replace(hour=23, minute=59, second=59)
        except ValueError:
            await message.answer("⚠️ Format: <code>DD.MM.YYYY</code>. Yoki /noend (muddatsiz)")
            return

    data = await state.get_data()
    prod_repo = ProductRepo(session)
    promo_repo = PromotionRepo(session)

    product = await prod_repo.get_by_id(data["product_id"])
    promo = await promo_repo.create_discount(
        product_id=data["product_id"],
        discount_pct=data["discount_pct"],
        starts_at=data["starts_at"],
        ends_at=ends_at,
    )

    start_str = data["starts_at"].strftime("%d.%m.%Y")
    end_str = ends_at.strftime("%d.%m.%Y") if ends_at else "Muddatsiz"
    discounted_price = round(product.price * (1 - data["discount_pct"] / 100))

    await state.clear()
    await message.answer(
        f"✅ <b>Skidka qo'shildi!</b>\n\n"
        f"📦 Mahsulot: <b>{product.name}</b>\n"
        f"💸 Chegirma: <b>{data['discount_pct']:.0f}%</b>\n"
        f"💰 Aksiya narxi: <b>{discounted_price:,.0f} so'm</b>\n"
        f"📅 Muddat: {start_str} — {end_str}\n"
        f"🆔 Aksiya ID: #{promo.id}",
        reply_markup=kb_admin_panel(),
    )


# ═══════════════════════════════════════════════
# BONUS QO'SHISH
# ═══════════════════════════════════════════════
@router.callback_query(callback_data_is("promo_add_bonus"))
async def promo_add_bonus_start(call: CallbackQuery, state: FSMContext, session):
    prod_repo = ProductRepo(session)
    products = await prod_repo.get_all_active()
    if not products:
        await call.answer("Mahsulotlar yo'q", show_alert=True)
        return
    await call.message.answer(
        "🎁 <b>Bonus qoidasi qo'shish</b>\n\n"
        "Qaysi mahsulotni sotib olsa bonus berilsin?",
        reply_markup=kb_select_product_for_promo(products, prefix="bonus_prod"),
    )
    await state.set_state(AdminAddBonusStates.choose_product)
    await call.answer()


@router.callback_query(AdminAddBonusStates.choose_product, callback_data_startswith("bonus_prod:"))
async def promo_bonus_choose_qty(call: CallbackQuery, state: FSMContext):
    prod_id = int(call.data.split(":")[1])
    await state.update_data(product_id=prod_id)
    await call.message.answer(
        "🔢 Nechta sotib olsa bonus beriladi?\n"
        "Masalan: <code>5</code> (5 ta olsa)",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminAddBonusStates.enter_buy_qty)
    await call.answer()


@router.message(AdminAddBonusStates.enter_buy_qty)
async def promo_bonus_choose_bonus_product(message: Message, state: FSMContext, session):
    try:
        qty = int(message.text.strip())
        if qty < 1:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Musbat butun son kiriting. Masalan: 5")
        return
    await state.update_data(buy_qty=qty)
    prod_repo = ProductRepo(session)
    products = await prod_repo.get_all_active()
    await message.answer(
        "🎁 Bonus sifatida qaysi mahsulotni bering?",
        reply_markup=kb_select_product_for_promo(products, prefix="bonus_gift"),
    )
    await state.set_state(AdminAddBonusStates.choose_bonus_product)


@router.callback_query(AdminAddBonusStates.choose_bonus_product, callback_data_startswith("bonus_gift:"))
async def promo_bonus_choose_bonus_qty(call: CallbackQuery, state: FSMContext):
    bonus_prod_id = int(call.data.split(":")[1])
    await state.update_data(bonus_product_id=bonus_prod_id)
    await call.message.answer(
        "🔢 Nechta bonus bering?\n"
        "Masalan: <code>1</code>",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminAddBonusStates.enter_bonus_qty)
    await call.answer()


@router.message(AdminAddBonusStates.enter_bonus_qty)
async def promo_bonus_save(message: Message, state: FSMContext, session):
    try:
        bonus_qty = int(message.text.strip())
        if bonus_qty < 1:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Musbat butun son kiriting. Masalan: 1")
        return

    data = await state.get_data()
    prod_repo = ProductRepo(session)
    promo_repo = PromotionRepo(session)

    product = await prod_repo.get_by_id(data["product_id"])
    bonus_product = await prod_repo.get_by_id(data["bonus_product_id"])

    promo = await promo_repo.create_bonus(
        product_id=data["product_id"],
        buy_qty=data["buy_qty"],
        bonus_product_id=data["bonus_product_id"],
        bonus_qty=bonus_qty,
    )

    await state.clear()
    await message.answer(
        f"✅ <b>Bonus qoidasi qo'shildi!</b>\n\n"
        f"🛒 {product.name} — <b>{data['buy_qty']} ta</b> olsa\n"
        f"🎁 Bonus: <b>{bonus_qty} ta {bonus_product.name}</b>\n"
        f"🆔 Aksiya ID: #{promo.id}",
        reply_markup=kb_admin_panel(),
    )


# ═══════════════════════════════════════════════
# AKSIYANI O'CHIRISH
# ═══════════════════════════════════════════════
@router.callback_query(callback_data_startswith("promo_del:"))
async def promo_deactivate(call: CallbackQuery, session):
    promo_id = int(call.data.split(":")[1])
    repo = PromotionRepo(session)
    promo = await repo.get_by_id(promo_id)
    if not promo:
        await call.answer("Topilmadi", show_alert=True)
        return
    await repo.deactivate(promo_id)
    icon = "🔖" if promo.promo_type == PromoType.DISCOUNT else "🎁"
    await call.message.answer(
        f"✅ {icon} Aksiya #{promo_id} nofaol qilindi.",
        reply_markup=kb_admin_panel(),
    )
    await call.answer("✅ O'chirildi")
