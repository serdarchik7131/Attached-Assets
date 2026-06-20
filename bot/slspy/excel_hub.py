"""
Excel Hub — barcha Excel operatsiyalari shu yerda:
  📥 Import:  mahsulot, prixod, inventarizatsiya, narx yangilash, spisat
  📤 Export:  mahsulotlar, zakazlar, sklad tarixi
  📋 Shablon: har bir operatsiya uchun namuna .xlsx yuklab olish
"""
import io
import logging
from datetime import datetime
from typing import Optional

import aiohttp

import pandas as pd
from aiogram import F, Router
from aiogram.filters import Filter
from aiogram.fsm.context import FSMContext
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    Message,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

from erp_bot.config import config
from erp_bot.database.repository import (
    CategoryRepo,
    OrderRepo,
    ProductRepo,
    SettingRepo,
    StockRepo,
    UserRepo,
)
from erp_bot.keyboards.keyboards import kb_admin_panel, kb_cancel
from erp_bot.states.states import AdminExcelImportStates
from erp_bot.utils.excel_templates import (
    export_orders,
    export_products,
    export_stock_operations,
    template_inventarizatsiya,
    template_narx_yangilash,
    template_prixod,
    template_product_import,
    template_spisat,
)

logger = logging.getLogger(__name__)
router = Router()


def callback_data_is(value: str):
    return lambda call: getattr(call, "data", None) == value


def callback_data_startswith(prefix: str):
    return lambda call: isinstance(getattr(call, "data", None), str) and call.data.startswith(prefix)


class IsAdmin(Filter):
    async def __call__(self, event) -> bool:
        user = getattr(event, "from_user", None)
        uid = getattr(user, "id", None)
        username = getattr(user, "username", None)
        return config.is_admin(uid, username) if uid else False


router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())


# ══════════════════════════════════════════════════════
# ASOSIY EXCEL MENYU
# ══════════════════════════════════════════════════════
def kb_excel_menu():
    b = InlineKeyboardBuilder()
    b.button(text="📥 Mahsulot import",       callback_data="xl:import:product")
    b.button(text="📥 Prixod (kirim)",         callback_data="xl:import:prixod")
    b.button(text="📥 Inventarizatsiya",       callback_data="xl:import:inventory")
    b.button(text="📥 Narx yangilash",         callback_data="xl:import:price")
    b.button(text="📥 Spisat (chiqim)",        callback_data="xl:import:spisat")
    b.button(text="─────────────────",         callback_data="xl:noop")
    b.button(text="📤 Mahsulotlarni export",   callback_data="xl:export:products")
    b.button(text="📤 Zakazlar export",        callback_data="xl:export:orders")
    b.button(text="📤 Sklad tarixi export",    callback_data="xl:export:stock")
    b.button(text="─────────────────",         callback_data="xl:noop")
    b.button(text="📋 Prixod shabloni",        callback_data="xl:tmpl:prixod")
    b.button(text="📋 Inventarizatsiya tmpl",  callback_data="xl:tmpl:inventory")
    b.button(text="📋 Narx yangilash tmpl",    callback_data="xl:tmpl:price")
    b.button(text="📋 Spisat shabloni",        callback_data="xl:tmpl:spisat")
    b.button(text="📋 Mahsulot import tmpl",   callback_data="xl:tmpl:product")
    b.adjust(2)
    return b.as_markup()


@router.message(F.text == "📊 Excel Import")
async def excel_hub_main(message: Message):
    await message.answer(
        "📊 <b>Excel boshqaruv markazi</b>\n\n"
        "Barcha import/export operatsiyalarini shu yerdan bajaring.\n"
        "Shablon yuklab, to'ldirib, qayta yuboring:",
        reply_markup=kb_excel_menu(),
    )


@router.callback_query(callback_data_is("xl:noop"))
async def noop(call: CallbackQuery):
    await call.answer()


# ══════════════════════════════════════════════════════
# SHABLON YUBORISH
# ══════════════════════════════════════════════════════
TEMPLATE_MAP = {
    "product":   (template_product_import,   "mahsulot_import_shablon.xlsx"),
    "prixod":    (template_prixod,            "prixod_shablon.xlsx"),
    "inventory": (template_inventarizatsiya,  "inventarizatsiya_shablon.xlsx"),
    "price":     (template_narx_yangilash,    "narx_yangilash_shablon.xlsx"),
    "spisat":    (template_spisat,            "spisat_shablon.xlsx"),
}

@router.callback_query(callback_data_startswith("xl:tmpl:"))
async def send_template(call: CallbackQuery):
    key = call.data.split(":")[2]
    if key not in TEMPLATE_MAP:
        await call.answer("Noma'lum shablon", show_alert=True)
        return
    gen_fn, filename = TEMPLATE_MAP[key]
    data = gen_fn()
    await call.message.answer_document(
        BufferedInputFile(data, filename=filename),
        caption=f"📋 <b>{filename}</b>\n\nYuklab oling, to'ldiring va qayta yuboring.",
    )
    await call.answer()


# ══════════════════════════════════════════════════════
# IMPORT — FAYL SO'RASH
# ══════════════════════════════════════════════════════
IMPORT_LABELS = {
    "product":   "📥 Mahsulot import",
    "prixod":    "📥 Prixod (kirim)",
    "inventory": "📥 Inventarizatsiya",
    "price":     "📥 Narx yangilash",
    "spisat":    "📥 Spisat (chiqim)",
}

@router.callback_query(callback_data_startswith("xl:import:"))
async def import_ask_file(call: CallbackQuery, state: FSMContext):
    op = call.data.split(":")[2]
    await state.update_data(xl_op=op)
    await call.message.answer(
        f"<b>{IMPORT_LABELS.get(op, op)}</b>\n\n"
        f"Shablon kerakmi? → <code>/tmpl_{op}</code>\n\n"
        f"To'ldirilgan <b>.xlsx</b> faylni yuboring:",
        reply_markup=kb_cancel(),
    )
    await state.set_state(AdminExcelImportStates.waiting_file)
    await call.answer()


# ══════════════════════════════════════════════════════
# IMPORT — FAYLNI QAYTA ISHLASH
# ══════════════════════════════════════════════════════
@router.message(AdminExcelImportStates.waiting_file, F.document)
async def process_import_file(message: Message, state: FSMContext, session):
    data   = await state.get_data()
    op     = data.get("xl_op", "product")
    doc    = message.document

    if not doc.file_name.lower().endswith(".xlsx"):
        await message.answer("⚠️ Faqat <b>.xlsx</b> fayl qabul qilinadi.")
        return
    if doc.file_size > 15 * 1024 * 1024:
        await message.answer("⚠️ Fayl 15 MB dan kichik bo'lishi kerak.")
        return

    await message.answer("⏳ Fayl o'qilmoqda...")

    file  = await message.bot.get_file(doc.file_id)
    raw   = await message.bot.download_file(file.file_path)
    content = raw.read()

    try:
        df = pd.read_excel(io.BytesIO(content), engine="openpyxl")
    except Exception as e:
        await message.answer(f"❌ Faylni o'qib bo'lmadi: {e}")
        await state.clear()
        return

    df.columns = [str(c).strip().lower() for c in df.columns]
    # izoh satrini (agar bo'lsa) o'chirish
    df = df.dropna(how="all")
    if len(df) > 0 and str(df.iloc[0, 0]).startswith("("):
        df = df.iloc[1:].reset_index(drop=True)

    handlers = {
        "product":   _import_products,
        "prixod":    _import_prixod,
        "inventory": _import_inventory,
        "price":     _import_price,
        "spisat":    _import_spisat,
    }
    fn = handlers.get(op)
    if not fn:
        await message.answer("❌ Noma'lum operatsiya turi.")
        await state.clear()
        return

    result_text = await fn(df, session, message.from_user.id, message.bot)
    await state.clear()
    await message.answer(result_text, reply_markup=kb_admin_panel())


@router.message(AdminExcelImportStates.waiting_file)
async def wrong_import_file(message: Message):
    await message.answer("⚠️ Iltimos, <b>.xlsx</b> faylni yuboring.", reply_markup=kb_cancel())


# ── Rasm URL → Telegram file_id ─────────────────────
async def _get_file_id_from_url(url: str, bot, admin_id: int) -> Optional[str]:
    """Rasm URL dan Telegram file_id oladi: yuklab, adminga yuborib, o'chiradi."""
    try:
        timeout = aiohttp.ClientTimeout(total=20)
        async with aiohttp.ClientSession(timeout=timeout) as http:
            async with http.get(url) as resp:
                if resp.status != 200:
                    logger.warning(f"Rasm yuklab bo'lmadi ({resp.status}): {url}")
                    return None
                content_type = resp.headers.get("Content-Type", "")
                if not any(t in content_type for t in ("image/", "jpeg", "png", "webp", "gif")):
                    logger.warning(f"Rasm emas ({content_type}): {url}")
                    return None
                data = await resp.read()

        from aiogram.types import BufferedInputFile
        ext = "jpg"
        if "png" in content_type:
            ext = "png"
        elif "webp" in content_type:
            ext = "webp"
        elif "gif" in content_type:
            ext = "gif"

        msg = await bot.send_photo(
            chat_id=admin_id,
            photo=BufferedInputFile(data, filename=f"product.{ext}"),
            disable_notification=True,
        )
        file_id = msg.photo[-1].file_id
        try:
            await bot.delete_message(chat_id=admin_id, message_id=msg.message_id)
        except Exception:
            pass
        return file_id
    except Exception as e:
        logger.warning(f"file_id olishda xato ({url}): {e}")
        return None


# ── 1. Mahsulot import ──────────────────────────────
async def _import_products(df: pd.DataFrame, session, admin_id: int, bot=None) -> str:
    REQUIRED = {"kategoriya", "nom", "narx"}
    missing = REQUIRED - set(df.columns)
    if missing:
        return f"❌ Ustunlar topilmadi: <code>{', '.join(missing)}</code>"

    cat_repo   = CategoryRepo(session)
    prod_repo  = ProductRepo(session)
    stock_repo = StockRepo(session)
    added = errors = 0
    img_ok = img_fail = 0

    for idx, row in df.iterrows():
        rn = idx + 3
        try:
            cat_name  = str(row["kategoriya"]).strip()
            prod_name = str(row["nom"]).strip()
            price     = float(str(row["narx"]).replace(" ", "").replace(",", "."))
            qoldiq    = float(row.get("qoldiq") or 0)
            min_zak   = int(row.get("min_zakaz") or 1)
            tavsif    = _str_or_none(row, "tavsif")

            # rasm_url yoki eski rasm ustuni
            rasm_raw = _str_or_none(row, "rasm_url") or _str_or_none(row, "rasm")
            photo_file_id: Optional[str] = None

            if rasm_raw:
                if rasm_raw.startswith("http://") or rasm_raw.startswith("https://"):
                    # URL dan yuklab olamiz
                    if bot:
                        fid = await _get_file_id_from_url(rasm_raw, bot, admin_id)
                        if fid:
                            photo_file_id = fid
                            img_ok += 1
                        else:
                            img_fail += 1
                    else:
                        img_fail += 1
                else:
                    # Telegram file_id to'g'ridan
                    photo_file_id = rasm_raw
                    img_ok += 1

            cat = await cat_repo.get_by_name(cat_name) or await cat_repo.create(cat_name)
            product = await prod_repo.create(
                category_id=cat.id, name=prod_name, price=price,
                min_order_qty=min_zak, stock=0.0,
                photo_file_id=photo_file_id, description=tavsif,
            )
            added += 1
            if qoldiq > 0:
                await stock_repo.income(product.id, qoldiq, "Excel import", admin_id)
        except Exception as e:
            logger.warning(f"product import row {rn}: {e}")
            errors += 1

    img_line = ""
    if img_ok or img_fail:
        img_line = f"\n🖼 Rasmlar: ✅ {img_ok} yuklandi"
        if img_fail:
            img_line += f", ❌ {img_fail} yuklenmadi"

    return (
        f"✅ <b>Mahsulot import yakunlandi</b>\n\n"
        f"➕ Yangi: <b>{added}</b>\n"
        f"❌ Xatolar: <b>{errors}</b>"
        f"{img_line}"
    )


# ── 2. Prixod import ────────────────────────────────
async def _import_prixod(df: pd.DataFrame, session, admin_id: int, bot=None) -> str:
    if "mahsulot_id" not in df.columns or "miqdor" not in df.columns:
        return "❌ <code>mahsulot_id</code> va <code>miqdor</code> ustunlari kerak."

    stock_repo = StockRepo(session)
    ok = errors = 0

    for idx, row in df.iterrows():
        try:
            pid = int(row["mahsulot_id"])
            qty = float(str(row["miqdor"]).replace(",", "."))
            note = _str_or_none(row, "izoh") or "Excel prixod"
            await stock_repo.income(pid, qty, note, admin_id)
            ok += 1
        except Exception as e:
            logger.warning(f"prixod row {idx+3}: {e}")
            errors += 1

    return (
        f"✅ <b>Prixod yakunlandi</b>\n\n"
        f"📥 Kiritildi: <b>{ok} qator</b>\n"
        f"❌ Xatolar: <b>{errors}</b>"
    )


# ── 3. Inventarizatsiya ─────────────────────────────
async def _import_inventory(df: pd.DataFrame, session, admin_id: int, bot=None) -> str:
    if "mahsulot_id" not in df.columns or "haqiqiy_qoldiq" not in df.columns:
        return "❌ <code>mahsulot_id</code> va <code>haqiqiy_qoldiq</code> kerak."

    prod_repo  = ProductRepo(session)
    stock_repo = StockRepo(session)
    adjusted = errors = 0
    lines = ["📋 <b>Inventarizatsiya natijasi:</b>\n"]

    for idx, row in df.iterrows():
        try:
            pid      = int(row["mahsulot_id"])
            actual   = float(str(row["haqiqiy_qoldiq"]).replace(",", "."))
            note     = _str_or_none(row, "izoh") or "Inventarizatsiya"
            product  = await prod_repo.get_by_id(pid)
            if not product:
                lines.append(f"⚠️ ID {pid}: topilmadi")
                errors += 1
                continue

            diff = actual - product.stock
            if diff > 0:
                await stock_repo.income(pid, diff, note, admin_id)
                sign = "➕"
            elif diff < 0:
                await stock_repo.writeoff(pid, abs(diff), note, admin_id)
                sign = "➖"
            else:
                sign = "✅"

            lines.append(
                f"{sign} <b>{product.name}</b>: "
                f"{product.stock:.0f} → {actual:.0f} "
                f"(farq: {diff:+.0f})"
            )
            adjusted += 1
        except Exception as e:
            logger.warning(f"inventory row {idx+3}: {e}")
            errors += 1

    lines.append(f"\n📊 Jami: {adjusted} mahsulot tekshirildi, {errors} xato")
    return "\n".join(lines)


# ── 4. Narx yangilash ───────────────────────────────
async def _import_price(df: pd.DataFrame, session, admin_id: int, bot=None) -> str:
    if "mahsulot_id" not in df.columns:
        return "❌ <code>mahsulot_id</code> ustuni kerak."

    prod_repo = ProductRepo(session)
    ok = errors = 0

    for idx, row in df.iterrows():
        try:
            pid = int(row["mahsulot_id"])
            product = await prod_repo.get_by_id(pid)
            if not product:
                errors += 1
                continue

            updates = {}
            # Yangi narx to'g'ridan
            if "yangi_narx" in df.columns and pd.notna(row.get("yangi_narx")):
                updates["price"] = float(str(row["yangi_narx"]).replace(",", "."))

            # Chegirma orqali
            if "chegirma_%" in df.columns and pd.notna(row.get("chegirma_%")):
                disc = float(str(row["chegirma_%"]).replace(",", "."))
                base = updates.get("price", product.price)
                updates["price"] = round(base * (1 - disc / 100))

            if updates:
                await prod_repo.update_fields(pid, **updates)
                ok += 1
        except Exception as e:
            logger.warning(f"price row {idx+3}: {e}")
            errors += 1

    return (
        f"✅ <b>Narx yangilash yakunlandi</b>\n\n"
        f"✏️ Yangilandi: <b>{ok}</b>\n"
        f"❌ Xatolar: <b>{errors}</b>"
    )


# ── 5. Spisat (chiqim) ──────────────────────────────
async def _import_spisat(df: pd.DataFrame, session, admin_id: int, bot=None) -> str:
    if "mahsulot_id" not in df.columns or "miqdor" not in df.columns:
        return "❌ <code>mahsulot_id</code> va <code>miqdor</code> kerak."

    stock_repo = StockRepo(session)
    ok = errors = 0

    for idx, row in df.iterrows():
        try:
            pid  = int(row["mahsulot_id"])
            qty  = float(str(row["miqdor"]).replace(",", "."))
            note = _str_or_none(row, "izoh") or _str_or_none(row, "sabab") or "Excel spisat"
            await stock_repo.writeoff(pid, qty, note, admin_id)
            ok += 1
        except Exception as e:
            logger.warning(f"spisat row {idx+3}: {e}")
            errors += 1

    return (
        f"✅ <b>Spisat yakunlandi</b>\n\n"
        f"📤 Chiqarildi: <b>{ok} qator</b>\n"
        f"❌ Xatolar: <b>{errors}</b>"
    )


# ══════════════════════════════════════════════════════
# EXPORT
# ══════════════════════════════════════════════════════
@router.callback_query(callback_data_is("xl:export:products"))
async def export_products_handler(call: CallbackQuery, session):
    await call.answer("⏳ Tayyorlanmoqda...")
    prod_repo = ProductRepo(session)
    cat_repo  = CategoryRepo(session)

    products   = await prod_repo.get_all_active()
    categories = {c.id: c.name for c in await cat_repo.get_all()}

    xlsx = export_products(list(products), categories)
    ts   = datetime.now().strftime("%Y%m%d_%H%M")
    await call.message.answer_document(
        BufferedInputFile(xlsx, filename=f"mahsulotlar_{ts}.xlsx"),
        caption=f"📦 Mahsulotlar ro'yxati — {len(products)} ta\n{ts}",
    )


@router.callback_query(callback_data_is("xl:export:orders"))
async def export_orders_handler(call: CallbackQuery, session):
    await call.answer("⏳ Tayyorlanmoqda...")
    order_repo = OrderRepo(session)
    orders = await order_repo.get_all_pending()
    # Barcha zakazlar (tarix bilan)
    from sqlalchemy import select
    from erp_bot.database.models import Order
    from sqlalchemy.orm import selectinload
    result = await session.execute(
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.user))
        .order_by(Order.created_at.desc())
        .limit(5000)
    )
    all_orders = result.scalars().all()

    xlsx = export_orders(list(all_orders))
    ts   = datetime.now().strftime("%Y%m%d_%H%M")
    await call.message.answer_document(
        BufferedInputFile(xlsx, filename=f"zakazlar_{ts}.xlsx"),
        caption=f"📦 Zakazlar ({len(all_orders)} ta) — {ts}",
    )


@router.callback_query(callback_data_is("xl:export:stock"))
async def export_stock_handler(call: CallbackQuery, session):
    await call.answer("⏳ Tayyorlanmoqda...")
    from sqlalchemy import select
    from erp_bot.database.models import StockOperation, Product

    result_ops  = await session.execute(
        select(StockOperation).order_by(StockOperation.created_at.desc()).limit(10000)
    )
    result_prod = await session.execute(select(Product))
    ops      = result_ops.scalars().all()
    prod_map = {p.id: p.name for p in result_prod.scalars().all()}

    xlsx = export_stock_operations(list(ops), prod_map)
    ts   = datetime.now().strftime("%Y%m%d_%H%M")
    await call.message.answer_document(
        BufferedInputFile(xlsx, filename=f"sklad_{ts}.xlsx"),
        caption=f"🏭 Sklad operatsiyalari ({len(ops)} ta) — {ts}",
    )


# ══════════════════════════════════════════════════════
# YORDAMCHI
# ══════════════════════════════════════════════════════
def _str_or_none(row, key: str) -> Optional[str]:
    val = row.get(key)
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return None
    s = str(val).strip()
    return s if s else None
