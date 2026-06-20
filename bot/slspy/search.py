"""
Mahsulot qidiruv handlerlari — /qidir buyrug'i va oddiy matn orqali.
"""
import difflib

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.state import default_state
from aiogram.types import InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from erp_bot.database.models import Product, User
from erp_bot.database.repository import STORE

router = Router()

_RESERVED = {
    "🛍 katalog", "🛒 savatcha", "📦 zakazlarim", "👤 profil",
    "⚙️ admin panel", "🏠 asosiy menyu", "❌ bekor qilish",
    "⏭ o'tkazib yuborish", "📱 telefon raqamni yuborish",
    "📍 lokatsiyani yuborish",
}


def _score(name: str, query: str) -> float:
    name_l = name.lower()
    query_l = query.lower()
    if name_l == query_l:
        return 1.0
    if name_l.startswith(query_l):
        return 0.9
    if query_l in name_l:
        pos = name_l.index(query_l)
        return 0.7 - (pos / len(name_l)) * 0.1
    ratio = difflib.SequenceMatcher(None, query_l, name_l).ratio()
    return ratio * 0.5


def _search_products(query: str, limit: int = 12) -> list[Product]:
    query_l = query.lower().strip()
    scored = []
    for p in STORE.products.values():
        if not p.is_active:
            continue
        score = _score(p.name, query_l)
        if score > 0.15:
            scored.append((score, p))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [p for _, p in scored[:limit]]


def _kb_results(products: list[Product]) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in products:
        b.button(text=f"{p.name} — {p.price:,.0f} so'm", callback_data=f"prod:{p.id}")
    b.adjust(1)
    return b.as_markup()


async def _do_search(message: Message, query: str) -> None:
    query = query.strip()
    if not query:
        await message.answer(
            "🔍 Qidiruv uchun mahsulot nomini yozing.\n"
            "Masalan: <code>/qidir sut</code>"
        )
        return

    results = _search_products(query)
    if not results:
        await message.answer(
            f"🔍 <b>«{query}»</b> bo'yicha hech narsa topilmadi.\n"
            "Boshqa so'z bilan urinib ko'ring."
        )
        return

    text = f"🔍 <b>«{query}»</b> — {len(results)} ta natija:"
    await message.answer(text, reply_markup=_kb_results(results))


@router.message(Command("qidir"))
async def cmd_qidir(message: Message, session, db_user: User):
    query = (message.text or "").removeprefix("/qidir").strip()
    await _do_search(message, query)


@router.message(StateFilter(default_state), F.text)
async def text_search(message: Message, session, db_user: User):
    text = (message.text or "").strip()
    if text.lower() in _RESERVED:
        return
    if text.startswith("/"):
        return
    await _do_search(message, text)
