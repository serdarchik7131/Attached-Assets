"""
Admin panel handlerlari.
"""
from difflib import SequenceMatcher

from aiogram import F, Router
from aiogram.filters import Filter
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from erp_bot.config import config
from erp_bot.database.models import OrderStatus, User
from erp_bot.database.repository import (
    CategoryRepo, OrderRepo, ProductRepo, SettingRepo, StockRepo, UnitRepo,
)
from erp_bot.keyboards.keyboards import (
    kb_admin_categories_menu,
    kb_admin_order,
    kb_admin_panel,
    kb_admin_products_menu,
    kb_admin_reports,
    kb_admin_stock_menu,
    kb_admin_units_menu,
    kb_cancel,
    kb_edit_product_fields,
    kb_main_menu,
    kb_select_category,
    kb_select_product,
    kb_select_unit,
    kb_select_unit_for_del,
    kb_skip_or_cancel,
)
from erp_bot.states.states import (
    AdminAddCategoryStates,
    AdminAddProductStates,
    AdminEditProductStates,
    AdminPriceStates,
    AdminStockIncomeStates,
    AdminStockWriteoffStates,
    AdminWinnerSettingStates,
    AdminAddUnitStates,
)
from erp_bot.utils.formatters import format_order, format_product, format_stock_summary, format_stock_list

router = Router()


def callback_data_is(value: str):
    return lambda call: getattr(call, "data", None) == value


def callback_data_startswith(prefix: str):
    return lambda call: isinstance(getattr(call, "data", None), str) and call.data.startswith(prefix)


def _money(value: float) -> str:
    return f"{value:,.0f}".replace(",", " ") + " so'm"


# ─── Admin filter ───────────────────────────────
class IsAdmin(Filter):
    async def __call__(self, message: Message) -> bool:
        return config.is_admin(message.from_user.id, message.from_user.username)


class IsAdminCB(Filter):
    async def __call__(self, call: CallbackQuery) -> bool:
        return config.is_admin(call.from_user.id, call.from_user.username)


router.message.filter(IsAdmin())
router.callback_query.filter(IsAdminCB())


# ─── Admin Panel ────────────────────────────────
@router.message(F.text == "⚙️ Admin Panel")
async def admin_panel(message: Message):
    await message.answer("⚙️ <b>Admin Panel</b>", reply_markup=kb_admin_panel())


@router.message(F.text == "🏠 Asosiy menyu")
async def back_to_main(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("🏠 Asosiy menyu", reply_markup=kb_main_menu(is_admin=True))


# ═══════════════════════════════════════════════
# KATEGORIYALAR
# ═══════════════════════════════════════════════
@router.message(F.text == "📂 Kategoriyalar")
async def admin_categories(message: Message, session):
    repo = CategoryRepo(session)
    cats = await repo.get_all()
    text = "📂 <b>Kategoriyalar:</b>\n\n"
    for c in cats:
        status = "✅" if c.is_active else "❌"
        text += f"{status} {c.name} (id:{c.id})\n"
    if not cats:
        text += "Hozircha yo'q."
    await message.answer(text, reply_markup=kb_admin_categories_menu())


@router.callback_query(callback_data_is("admin_add_category"))
async def admin_add_category_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer("📝 Yangi kategoriya nomini kiriting:", reply_markup=kb_cancel())
    await state.set_state(AdminAddCategoryStates.enter_name)
    await call.answer()


@router.message(AdminAddCategoryStates.enter_name)
async def admin_add_category_name(message: Message, state: FSMContext, session):
    repo = CategoryRepo(session)
    existing = await repo.get_by_name(message.text.strip())
    if existing:
        await message.answer("⚠️ Bu nom allaqachon mavjud. Boshqa nom kiriting:")
        return
    cat = await repo.create(message.text.strip())
    await state.clear()
    await message.answer(
        f"✅ Kategoriya qo'shildi: <b>{cat.name}</b>",
        reply_markup=kb_admin_panel(),
    )


@router.callback_query(callback_data_is("admin_del_category"))
async def admin_del_category(call: CallbackQuery, session):
    repo = CategoryRepo(session)
    cats = await repo.get_all_active()
    if not cats:
        await call.answer("Faol kategoriyalar yo'q", show_alert=True)
        return
    await call.message.answer(
        "🗑 O'chirish uchun kategoriyani tanlang:",
        reply_markup=kb_select_category(list(cats), prefix="del_cat"),
    )
    await call.answer()


@router.callback_query(callback_data_startswith("del_cat:"))
async def admin_deactivate_category(call: CallbackQuery, session):
    cat_id = int(call.data.split(":")[1])
    repo = CategoryRepo(session)
    cat = await repo.get_by_id(cat_id)
    await repo.deactivate(cat_id)
    await call.message.edit_text(f"✅ <b>{cat.name}</b> kategoriyasi o'chirildi.")
    await call.answer()


# ═══════════════════════════════════════════════
# MAHSULOTLAR
# ═══════════════════════════════════════════════
@router.message(F.text == "📦 Mahsulotlar")
async def admin_products(message: Message):
    await message.answer("📦 <b>Mahsulot boshqaruvi</b>", reply_markup=kb_admin_products_menu())


# ── Mahsulot qo'shish ───────────────────────────
@router.callback_query(callback_data_is("admin_add_product"))
async def admin_add_product_start(call: CallbackQuery, state: FSMContext, session):
    repo = CategoryRepo(session)
    cats = await repo.get_all_active()
    if not cats:
        await call.answer("Avval kategoriya qo'shing!", show_alert=True)
        return
    await call.message.answer(
        "📂 Kategoriyani tanlang:", reply_markup=kb_select_category(list(cats), prefix="sel_cat")
    )
    await state.set_state(AdminAddProductStates.choose_category)
    await call.answer()


@router.callback_query(AdminAddProductStates.choose_category, callback_data_startswith("sel_cat:"))
async def admin_add_product_category(call: CallbackQuery, state: FSMContext):
    cat_id = int(call.data.split(":")[1])
    await state.update_data(category_id=cat_id)
    await call.message.answer("📝 Mahsulot nomini kiriting:", reply_markup=kb_cancel())
    await state.set_state(AdminAddProductStates.enter_name)
    await call.answer()


@router.message(AdminAddProductStates.enter_name)
async def admin_add_product_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip())
    await message.answer("💰 Narxini kiriting (so'mda, faqat raqam):")
    await state.set_state(AdminAddProductStates.enter_price)


@router.message(AdminAddProductStates.enter_price)
async def admin_add_product_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.replace(",", ".").replace(" ", ""))
    except ValueError:
        await message.answer("⚠️ Faqat raqam kiriting. Masalan: 15000")
        return
    await state.update_data(price=price)
    await message.answer("📦 Minimal zakaz miqdorini kiriting (ta):")
    await state.set_state(AdminAddProductStates.enter_min_qty)


@router.message(AdminAddProductStates.enter_min_qty)
async def admin_add_product_min_qty(message: Message, state: FSMContext):
    try:
        qty = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Butun son kiriting. Masalan: 5")
        return
    await state.update_data(min_order_qty=qty)
    await message.answer("🏭 Boshlang'ich qoldiqni kiriting (0 bo'lishi mumkin):")
    await state.set_state(AdminAddProductStates.enter_stock)


@router.message(AdminAddProductStates.enter_stock)
async def admin_add_product_stock(message: Message, state: FSMContext, session):
    try:
        stock = float(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting.")
        return
    await state.update_data(stock=stock)
    unit_repo = UnitRepo(session)
    units = await unit_repo.get_all()
    await message.answer(
        "📏 O'lchov turini tanlang:",
        reply_markup=kb_select_unit(units),
    )
    await state.set_state(AdminAddProductStates.choose_unit)


@router.callback_query(AdminAddProductStates.choose_unit, callback_data_startswith("sel_unit:"))
async def admin_add_product_unit(call: CallbackQuery, state: FSMContext):
    unit_id_str = call.data.split(":")[1]
    unit_id = int(unit_id_str) if unit_id_str != "0" else None
    await state.update_data(unit_id=unit_id)
    await call.message.answer(
        "🖼 Mahsulot rasmini yuboring.\n"
        "Yoki /skip yozing (rasmsiz saqlash):",
        reply_markup=kb_skip_or_cancel(),
    )
    await state.set_state(AdminAddProductStates.enter_photo)
    await call.answer()


@router.message(AdminAddProductStates.enter_photo, F.photo)
async def admin_add_product_photo(message: Message, state: FSMContext, session):
    file_id = message.photo[-1].file_id
    await state.update_data(photo_file_id=file_id)
    await _save_product(message, state, session)


@router.message(AdminAddProductStates.enter_photo, F.text.in_({"/skip", "⏭ O'tkazib yuborish"}))
async def admin_add_product_no_photo(message: Message, state: FSMContext, session):
    await state.update_data(photo_file_id=None)
    await _save_product(message, state, session)


async def _save_product(message: Message, state: FSMContext, session):
    data = await state.get_data()
    prod_repo = ProductRepo(session)
    unit_repo = UnitRepo(session)
    unit_id = data.get("unit_id")
    product = await prod_repo.create(
        category_id=data["category_id"],
        name=data["name"],
        price=data["price"],
        min_order_qty=data.get("min_order_qty", 1),
        stock=data.get("stock", 0.0),
        photo_file_id=data.get("photo_file_id"),
        unit_id=unit_id,
    )
    unit = await unit_repo.get_by_id(unit_id) if unit_id else None
    unit_short = unit.short_name if unit else "ta"
    await state.clear()
    await message.answer(
        f"✅ Mahsulot qo'shildi!\n\n{format_product(product, unit_short=unit_short)}",
        reply_markup=kb_admin_panel(),
    )


# ── Mahsulot tahrirlash ─────────────────────────
@router.callback_query(callback_data_is("admin_edit_product"))
async def admin_edit_product_start(call: CallbackQuery, state: FSMContext, session):
    repo = ProductRepo(session)
    products = await repo.get_all_active()
    if not products:
        await call.answer("Mahsulotlar yo'q", show_alert=True)
        return
    await call.message.answer(
        "✏️ Tahrirlash uchun mahsulotni tanlang:",
        reply_markup=kb_select_product(list(products)),
    )
    await state.set_state(AdminEditProductStates.choose_product)
    await call.answer()


@router.callback_query(AdminEditProductStates.choose_product, callback_data_startswith("sel_prod:"))
async def admin_edit_choose_field(call: CallbackQuery, state: FSMContext):
    prod_id = int(call.data.split(":")[1])
    await state.update_data(product_id=prod_id)
    await call.message.answer(
        "✏️ Qaysi maydonni o'zgartirmoqchisiz?",
        reply_markup=kb_edit_product_fields(),
    )
    await state.set_state(AdminEditProductStates.choose_field)
    await call.answer()


@router.callback_query(AdminEditProductStates.choose_field, callback_data_startswith("field:"))
async def admin_edit_enter_value(call: CallbackQuery, state: FSMContext, session):
    field = call.data.split(":")[1]
    await state.update_data(field=field)
    if field == "unit":
        unit_repo = UnitRepo(session)
        units = await unit_repo.get_all()
        await call.message.answer(
            "📏 Yangi o'lchov turini tanlang:",
            reply_markup=kb_select_unit(units),
        )
        await state.set_state(AdminEditProductStates.enter_value)
        await call.answer()
        return
    prompts = {
        "name": "📝 Yangi nomni kiriting:",
        "price": "💰 Yangi narxni kiriting (so'm):",
        "min_order_qty": "📦 Yangi minimal miqdorni kiriting:",
        "photo": "🖼 Yangi rasmni yuboring:",
        "description": "📋 Yangi tavsifni kiriting:",
    }
    await call.message.answer(prompts.get(field, "Yangi qiymatni kiriting:"), reply_markup=kb_cancel())
    await state.set_state(AdminEditProductStates.enter_value)
    await call.answer()


@router.callback_query(AdminEditProductStates.enter_value, callback_data_startswith("sel_unit:"))
async def admin_edit_save_unit(call: CallbackQuery, state: FSMContext, session):
    unit_id_str = call.data.split(":")[1]
    unit_id = int(unit_id_str) if unit_id_str != "0" else None
    data = await state.get_data()
    repo = ProductRepo(session)
    await repo.update_fields(data["product_id"], unit_id=unit_id)
    await state.clear()
    await call.message.answer("✅ O'lchov turi yangilandi!", reply_markup=kb_admin_panel())
    await call.answer()


@router.message(AdminEditProductStates.enter_value)
async def admin_edit_save(message: Message, state: FSMContext, session):
    data = await state.get_data()
    field = data["field"]
    prod_id = data["product_id"]
    repo = ProductRepo(session)

    if field == "photo":
        if message.photo:
            await repo.update_fields(prod_id, photo_file_id=message.photo[-1].file_id)
        else:
            await message.answer("⚠️ Rasm yuboring.")
            return
    elif field == "price":
        try:
            val = float(message.text.replace(",", ".").replace(" ", ""))
            await repo.update_fields(prod_id, price=val)
        except ValueError:
            await message.answer("⚠️ Raqam kiriting.")
            return
    elif field == "min_order_qty":
        try:
            val = int(message.text.strip())
            await repo.update_fields(prod_id, min_order_qty=val)
        except ValueError:
            await message.answer("⚠️ Butun son kiriting.")
            return
    else:
        await repo.update_fields(prod_id, **{field: message.text.strip()})

    await state.clear()
    await message.answer("✅ Mahsulot yangilandi!", reply_markup=kb_admin_panel())


# ── Narxlarni tezkor o'zgartirish ─────────────────
@router.message(F.text == "💲 Narxlarni o'zgartirish")
async def admin_price_start(message: Message, state: FSMContext, session):
    repo = ProductRepo(session)
    products = await repo.get_all_active()
    if not products:
        await message.answer("Mahsulotlar yo'q.", reply_markup=kb_admin_panel())
        return
    await message.answer(
        "💲 <b>Narxni o'zgartirish</b>\n\n"
        "Mahsulot nomini yozing.\n"
        "Bot aniq yoki o'xshash mahsulotlarni chiqarib beradi:",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminPriceStates.enter_name)


@router.message(AdminPriceStates.enter_name)
async def admin_price_search(message: Message, state: FSMContext, session):
    search_text = (message.text or "").strip().casefold()
    if not search_text:
        await message.answer("⚠️ Mahsulot nomini yozing:")
        return

    repo = ProductRepo(session)
    products = await repo.get_all_active()
    ranked_products = []
    for product in products:
        product_name = product.name.casefold()
        if search_text in product_name:
            score = 1.0
        else:
            score = SequenceMatcher(None, search_text, product_name).ratio()
        if score >= 0.25:
            ranked_products.append((score, product))

    ranked_products.sort(key=lambda item: item[0], reverse=True)
    matches = [product for _, product in ranked_products[:10]]
    if not matches:
        await message.answer(
            "❌ Bunday yoki o'xshash mahsulot topilmadi.\n"
            "Boshqa nom yozib ko'ring:"
        )
        return

    await message.answer(
        "🔎 Topilgan mahsulotlardan birini tanlang:",
        reply_markup=kb_select_product(matches),
    )
    await state.set_state(AdminPriceStates.choose_product)


@router.callback_query(AdminPriceStates.choose_product, callback_data_startswith("sel_prod:"))
async def admin_price_choose_product(call: CallbackQuery, state: FSMContext, session):
    product_id = int(call.data.split(":")[1])
    repo = ProductRepo(session)
    product = await repo.get_by_id(product_id)
    if not product:
        await call.answer("Mahsulot topilmadi", show_alert=True)
        return
    await state.update_data(product_id=product_id)
    await call.message.answer(
        f"💲 <b>{product.name}</b>\n"
        f"Hozirgi narx: <b>{_money(product.price)}</b>\n\n"
        "Yangi narxni kiriting (faqat raqam):",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminPriceStates.enter_price)
    await call.answer()


@router.message(AdminPriceStates.enter_price)
async def admin_price_save(message: Message, state: FSMContext, session):
    try:
        price = float(message.text.replace(",", ".").replace(" ", ""))
        if price < 0:
            raise ValueError
    except (ValueError, AttributeError):
        await message.answer("⚠️ 0 yoki undan katta narx kiriting. Masalan: 25000")
        return

    data = await state.get_data()
    repo = ProductRepo(session)
    product = await repo.update_fields(data["product_id"], price=price)
    if not product:
        await state.clear()
        await message.answer("⚠️ Mahsulot topilmadi.", reply_markup=kb_admin_panel())
        return

    await state.clear()
    await message.answer(
        f"✅ Narx yangilandi!\n\n"
        f"📦 Mahsulot: <b>{product.name}</b>\n"
        f"💲 Yangi narx: <b>{_money(product.price)}</b>",
        reply_markup=kb_admin_panel(),
    )


# ── Mahsulot o'chirish ──────────────────────────
@router.callback_query(callback_data_is("admin_del_product"))
async def admin_del_product_start(call: CallbackQuery, session):
    repo = ProductRepo(session)
    products = await repo.get_all_active()
    if not products:
        await call.answer("Mahsulotlar yo'q", show_alert=True)
        return
    await call.message.answer(
        "🗑 O'chirish uchun mahsulotni tanlang:",
        reply_markup=kb_select_product(list(products)),
    )
    await call.answer()


# ═══════════════════════════════════════════════
# SKLAD
# ═══════════════════════════════════════════════
@router.message(F.text == "🏭 Sklad")
async def admin_stock(message: Message):
    await message.answer("🏭 <b>Sklad boshqaruvi</b>", reply_markup=kb_admin_stock_menu())


@router.callback_query(callback_data_is("admin_stock_summary"))
async def admin_stock_summary(call: CallbackQuery, session):
    repo = StockRepo(session)
    summary = await repo.get_summary()
    text = format_stock_summary(summary)
    await call.message.answer(text)
    await call.answer()


@router.callback_query(callback_data_is("admin_stock_list"))
async def admin_stock_list(call: CallbackQuery, session):
    repo = StockRepo(session)
    summary = await repo.get_summary()
    text = format_stock_list(summary)
    # Split if too long
    if len(text) > 4000:
        chunks = []
        lines = text.split("\n")
        chunk = ""
        for line in lines:
            if len(chunk) + len(line) > 4000:
                chunks.append(chunk)
                chunk = line + "\n"
            else:
                chunk += line + "\n"
        if chunk:
            chunks.append(chunk)
        for ch in chunks:
            await call.message.answer(ch)
    else:
        await call.message.answer(text)
    await call.answer()


@router.callback_query(callback_data_is("admin_stock_income"))
async def admin_income_start(call: CallbackQuery, state: FSMContext, session):
    repo = ProductRepo(session)
    products = await repo.get_all_active()
    if not products:
        await call.answer("Mahsulotlar yo'q", show_alert=True)
        return
    await call.message.answer(
        "📥 Prixod uchun mahsulotni tanlang:",
        reply_markup=kb_select_product(list(products)),
    )
    await state.set_state(AdminStockIncomeStates.choose_product)
    await call.answer()


@router.callback_query(AdminStockIncomeStates.choose_product, callback_data_startswith("sel_prod:"))
async def admin_income_qty(call: CallbackQuery, state: FSMContext):
    prod_id = int(call.data.split(":")[1])
    await state.update_data(product_id=prod_id)
    await call.message.answer("📥 Kirim miqdorini kiriting:", reply_markup=kb_cancel())
    await state.set_state(AdminStockIncomeStates.enter_quantity)
    await call.answer()


@router.message(AdminStockIncomeStates.enter_quantity)
async def admin_income_note(message: Message, state: FSMContext):
    try:
        qty = float(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting.")
        return
    await state.update_data(quantity=qty)
    await message.answer("📝 Izoh kiriting (ixtiyoriy) yoki /skip:")
    await state.set_state(AdminStockIncomeStates.enter_note)


@router.message(AdminStockIncomeStates.enter_note)
async def admin_income_save(message: Message, state: FSMContext, session):
    data = await state.get_data()
    note = None if message.text == "/skip" else message.text
    stock_repo = StockRepo(session)
    prod_repo = ProductRepo(session)
    await stock_repo.income(
        product_id=data["product_id"],
        quantity=data["quantity"],
        note=note,
        performed_by=message.from_user.id,
    )
    product = await prod_repo.get_by_id(data["product_id"])
    product_name = product.name if product else f"#{data['product_id']}"
    await state.clear()
    await message.answer(
        f"✅ <b>Prixod qilindi!</b>\n\n"
        f"📦 Mahsulot: {product_name}\n"
        f"📥 Kirim: <b>{data['quantity']:.0f} ta</b>\n"
        f"📊 Yangi qoldiq: <b>{product.stock:.0f} ta</b>",
        reply_markup=kb_admin_panel(),
    )


@router.callback_query(callback_data_is("admin_stock_writeoff"))
async def admin_writeoff_start(call: CallbackQuery, state: FSMContext, session):
    repo = ProductRepo(session)
    products = await repo.get_all_active()
    if not products:
        await call.answer("Mahsulotlar yo'q", show_alert=True)
        return
    await call.message.answer(
        "📤 Spisat uchun mahsulotni tanlang:",
        reply_markup=kb_select_product(list(products)),
    )
    await state.set_state(AdminStockWriteoffStates.choose_product)
    await call.answer()


@router.callback_query(AdminStockWriteoffStates.choose_product, callback_data_startswith("sel_prod:"))
async def admin_writeoff_qty(call: CallbackQuery, state: FSMContext):
    prod_id = int(call.data.split(":")[1])
    await state.update_data(product_id=prod_id)
    await call.message.answer("📤 Chiqim miqdorini kiriting:", reply_markup=kb_cancel())
    await state.set_state(AdminStockWriteoffStates.enter_quantity)
    await call.answer()


@router.message(AdminStockWriteoffStates.enter_quantity)
async def admin_writeoff_note(message: Message, state: FSMContext):
    try:
        qty = float(message.text.strip())
    except ValueError:
        await message.answer("⚠️ Raqam kiriting.")
        return
    await state.update_data(quantity=qty)
    await message.answer("📝 Izoh kiriting yoki /skip:")
    await state.set_state(AdminStockWriteoffStates.enter_note)


@router.message(AdminStockWriteoffStates.enter_note)
async def admin_writeoff_save(message: Message, state: FSMContext, session):
    data = await state.get_data()
    note = None if message.text == "/skip" else message.text
    stock_repo = StockRepo(session)
    prod_repo = ProductRepo(session)
    await stock_repo.writeoff(
        product_id=data["product_id"],
        quantity=data["quantity"],
        note=note,
        performed_by=message.from_user.id,
    )
    product = await prod_repo.get_by_id(data["product_id"])
    product_name = product.name if product else f"#{data['product_id']}"
    await state.clear()
    await message.answer(
        f"✅ <b>Spisat qilindi!</b>\n\n"
        f"📦 Mahsulot: {product_name}\n"
        f"📤 Chiqim: <b>{data['quantity']:.0f} ta</b>\n"
        f"📊 Yangi qoldiq: <b>{product.stock:.0f} ta</b>",
        reply_markup=kb_admin_panel(),
    )


# ═══════════════════════════════════════════════
# O'LCHOV TURLARI
# ═══════════════════════════════════════════════
@router.message(F.text == "📏 O'lchov turlari")
async def admin_units(message: Message, session):
    repo = UnitRepo(session)
    units = await repo.get_all()
    text = "📏 <b>O'lchov turlari:</b>\n\n"
    for u in units:
        text += f"• {u.name} — <b>{u.short_name}</b> (id:{u.id})\n"
    if not units:
        text += "Hozircha yo'q."
    await message.answer(text, reply_markup=kb_admin_units_menu())


@router.callback_query(callback_data_is("admin_add_unit"))
async def admin_add_unit_start(call: CallbackQuery, state: FSMContext):
    await call.message.answer(
        "📝 O'lchov turi nomini kiriting:\n"
        "Masalan: <code>Kilogram</code>, <code>Litr</code>, <code>Quti</code>",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminAddUnitStates.enter_name)
    await call.answer()


@router.message(AdminAddUnitStates.enter_name)
async def admin_add_unit_name(message: Message, state: FSMContext):
    await state.update_data(unit_name=message.text.strip())
    await message.answer(
        "📝 Qisqa belgilash (qo'shimcha) kiriting:\n"
        "Masalan: <code>kg</code>, <code>l</code>, <code>quti</code>"
    )
    await state.set_state(AdminAddUnitStates.enter_short)


@router.message(AdminAddUnitStates.enter_short)
async def admin_add_unit_short(message: Message, state: FSMContext, session):
    data = await state.get_data()
    repo = UnitRepo(session)
    unit = await repo.create(
        name=data["unit_name"],
        short_name=message.text.strip(),
    )
    await state.clear()
    await message.answer(
        f"✅ O'lchov turi qo'shildi: <b>{unit.name}</b> ({unit.short_name})",
        reply_markup=kb_admin_panel(),
    )


@router.callback_query(callback_data_is("admin_del_unit"))
async def admin_del_unit_start(call: CallbackQuery, session):
    repo = UnitRepo(session)
    units = await repo.get_all()
    if not units:
        await call.answer("O'lchov turlari yo'q", show_alert=True)
        return
    await call.message.answer(
        "🗑 O'chirish uchun o'lchov turini tanlang:",
        reply_markup=kb_select_unit_for_del(units),
    )
    await call.answer()


@router.callback_query(callback_data_startswith("del_unit:"))
async def admin_del_unit_confirm(call: CallbackQuery, session):
    unit_id = int(call.data.split(":")[1])
    repo = UnitRepo(session)
    unit = await repo.get_by_id(unit_id)
    if not unit:
        await call.answer("Topilmadi", show_alert=True)
        return
    await repo.delete(unit_id)
    await call.message.edit_text(
        f"✅ <b>{unit.name}</b> ({unit.short_name}) o'chirildi."
    )
    await call.answer()


# ═══════════════════════════════════════════════
# HISOBOTLAR VA KASSA
# ═══════════════════════════════════════════════
@router.message(F.text == "📊 Hisobotlar")
async def admin_reports(message: Message):
    await message.answer(
        "📊 <b>Hisobotlar</b>\n\n"
        "Kerakli hisobot turini tanlang:",
        reply_markup=kb_admin_reports(),
    )


def _build_report(orders, title: str) -> str:
    completed = [
        order for order in orders
        if order.status in {OrderStatus.ACCEPTED, OrderStatus.DELIVERED}
    ]
    accepted = sum(order.status == OrderStatus.ACCEPTED for order in orders)
    delivered = sum(order.status == OrderStatus.DELIVERED for order in orders)
    pending = sum(order.status == OrderStatus.PENDING for order in orders)
    cancelled = sum(order.status == OrderStatus.CANCELLED for order in orders)
    revenue = sum(order.total_amount for order in completed)

    product_sales: dict[str, int] = {}
    for order in completed:
        for item in order.items:
            if item.unit_price > 0:
                product_sales[item.product_name] = (
                    product_sales.get(item.product_name, 0) + item.quantity
                )
    top_products = sorted(
        product_sales.items(), key=lambda item: item[1], reverse=True
    )[:5]

    text = (
        f"📊 <b>{title}</b>\n\n"
        f"📦 Jami zakazlar: <b>{len(orders)} ta</b>\n"
        f"✅ Qabul qilingan: <b>{accepted} ta</b>\n"
        f"🚀 Yetkazilgan: <b>{delivered} ta</b>\n"
        f"⏳ Kutilayotgan: <b>{pending} ta</b>\n"
        f"❌ Bekor qilingan: <b>{cancelled} ta</b>\n\n"
        f"💵 Tushum: <b>{_money(revenue)}</b>\n"
    )
    if top_products:
        text += "\n🏆 <b>Eng ko'p sotilgan mahsulotlar:</b>\n"
        text += "\n".join(
            f"{index}. {name} — <b>{quantity} ta</b>"
            for index, (name, quantity) in enumerate(top_products, 1)
        )
    else:
        text += "\n📭 Hozircha yakunlangan savdolar yo'q."
    return text


@router.callback_query(callback_data_is("report:today"))
async def admin_report_today(call: CallbackQuery, session):
    from datetime import date
    from erp_bot.database.repository import STORE

    today = date.today()
    orders = [
        order for order in STORE.orders.values()
        if order.created_at.date() == today
    ]
    await call.message.answer(_build_report(orders, "Bugungi hisobot"))
    await call.answer()


@router.callback_query(callback_data_is("report:all"))
async def admin_report_all(call: CallbackQuery, session):
    from erp_bot.database.repository import STORE

    await call.message.answer(
        _build_report(list(STORE.orders.values()), "Umumiy hisobot")
    )
    await call.answer()


@router.message(F.text == "💰 Kassa")
async def admin_kassa(message: Message, session):
    repo = OrderRepo(session)
    revenue = await repo.total_revenue()
    total = await repo.total_orders_count()
    await message.answer(
        f"💰 <b>Kassa hisoboti</b>\n\n"
        f"📦 Jami zakazlar: <b>{total} ta</b>\n"
        f"💵 Umumiy aylanma: <b>{revenue:,.0f} so'm</b>\n"
        f"(Qabul qilingan va yetkazilgan zakazlar)"
    )


# ═══════════════════════════════════════════════
# KUTAYOTGAN ZAKAZLAR
# ═══════════════════════════════════════════════
@router.message(F.text == "📋 Kutayotgan zakazlar")
async def admin_pending_orders(message: Message, session):
    repo = OrderRepo(session)
    orders = await repo.get_all_pending()
    if not orders:
        await message.answer("✅ Kutayotgan zakaz yo'q.")
        return
    for order in orders:
        text = format_order(order)
        text += f"\n📱 Tel: {order.contact_phone}"
        if order.latitude:
            text += f"\n📍 <a href='https://maps.google.com/?q={order.latitude},{order.longitude}'>Lokatsiya</a>"
        if order.items:
            text += "\n\n🧾 <b>Tarkib:</b>"
            for item in order.items:
                if item.unit_price == 0:
                    text += f"\n  {item.product_name} x{item.quantity}"
                else:
                    text += f"\n  • {item.product_name} x{item.quantity} — {item.unit_price * item.quantity:,.0f} so'm"
        await message.answer(text, reply_markup=kb_admin_order(order))


@router.callback_query(callback_data_startswith("ord_accept:"))
async def admin_accept_order(call: CallbackQuery, session):
    order_id = int(call.data.split(":")[1])
    repo = OrderRepo(session)
    order = await repo.get_by_id(order_id)
    await repo.update_status(order_id, OrderStatus.ACCEPTED)
    await call.message.edit_text(
        call.message.text + "\n\n✅ <b>QABUL QILINDI</b>",
        reply_markup=None,
    )
    try:
        await call.bot.send_message(
            order.user.telegram_id,
            f"✅ Zakazingiz qabul qilindi!\n📦 #{order.order_number}",
        )
    except Exception:
        pass
    await call.answer("✅ Qabul qilindi")


@router.callback_query(callback_data_startswith("ord_cancel:"))
async def admin_cancel_order(call: CallbackQuery, session):
    order_id = int(call.data.split(":")[1])
    repo = OrderRepo(session)
    order = await repo.get_by_id(order_id)
    await repo.update_status(order_id, OrderStatus.CANCELLED)
    await call.message.edit_text(
        call.message.text + "\n\n❌ <b>BEKOR QILINDI</b>",
        reply_markup=None,
    )
    try:
        await call.bot.send_message(
            order.user.telegram_id,
            f"❌ Afsuski, zakazingiz bekor qilindi.\n📦 #{order.order_number}\n"
            f"Batafsil ma'lumot uchun admin bilan bog'laning.",
        )
    except Exception:
        pass
    await call.answer("❌ Bekor qilindi")


@router.callback_query(callback_data_startswith("ord_deliver:"))
async def admin_deliver_order(call: CallbackQuery, session):
    order_id = int(call.data.split(":")[1])
    repo = OrderRepo(session)
    order = await repo.get_by_id(order_id)
    await repo.update_status(order_id, OrderStatus.DELIVERED)
    await call.message.edit_text(
        call.message.text + "\n\n🚀 <b>YETKAZILDI</b>",
        reply_markup=None,
    )
    try:
        await call.bot.send_message(
            order.user.telegram_id,
            f"🚀 Zakazingiz yetkazildi!\n📦 #{order.order_number}\nRahmat!",
        )
    except Exception:
        pass
    await call.answer("🚀 Yetkazildi")


# ═══════════════════════════════════════════════
# G'OLIB SOZLAMA
# ═══════════════════════════════════════════════
@router.message(F.text == "🏆 G'olib sozlama")
async def admin_winner_setting(message: Message, session, state: FSMContext):
    repo = SettingRepo(session)
    current = await repo.get_winner_every_n()
    await message.answer(
        f"🏆 Hozirgi sozlama: har <b>{current}</b>-chi zakaz g'olib.\n\n"
        f"Yangi raqam kiriting:",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminWinnerSettingStates.enter_n)


@router.message(AdminWinnerSettingStates.enter_n)
async def admin_winner_save(message: Message, state: FSMContext, session):
    try:
        n = int(message.text.strip())
        if n < 1:
            raise ValueError
    except ValueError:
        await message.answer("⚠️ Musbat butun son kiriting.")
        return
    repo = SettingRepo(session)
    await repo.set_winner_every_n(n)
    await state.clear()
    await message.answer(
        f"✅ Sozlama saqlandi: har <b>{n}</b>-chi zakaz g'olib hisoblanadi.",
        reply_markup=kb_admin_panel(),
    )
