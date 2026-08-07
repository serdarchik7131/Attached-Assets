"""Barcha klaviaturalar — Reply va Inline."""
from aiogram.types import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder
from erp_bot.database.models import Category, Order, OrderStatus, Product, Promotion, PromoType


def kb_remove() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()

def kb_main_menu(is_admin: bool = False) -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    b.row(KeyboardButton(text="🛍 Katalog"), KeyboardButton(text="🛒 Savatcha"))
    b.row(KeyboardButton(text="📦 Zakazlarim"), KeyboardButton(text="👤 Profil"))
    if is_admin:
        b.row(KeyboardButton(text="⚙️ Admin Panel"))
    return b.as_markup(resize_keyboard=True)

def kb_cancel() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True,
    )

def kb_skip_or_cancel() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="⏭ O'tkazib yuborish")],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True,
    )

def kb_request_contact() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True, one_time_keyboard=True,
    )

def kb_request_location() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📍 Lokatsiyani yuborish", request_location=True)],
            [KeyboardButton(text="❌ Bekor qilish")],
        ],
        resize_keyboard=True, one_time_keyboard=True,
    )

def kb_categories(categories: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for cat in categories:
        b.button(text=cat.name, callback_data=f"cat:{cat.id}")
    b.adjust(2)
    return b.as_markup()

def kb_product_card(product, qty_in_cart: int = 0, discount_pct: float | None = None) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    count_label = f"🛒 {qty_in_cart} ta" if qty_in_cart > 0 else "0️⃣  ta"
    b.row(
        InlineKeyboardButton(text="➖", callback_data=f"cart_dec:{product.id}"),
        InlineKeyboardButton(text=count_label, callback_data=f"cart_info:{product.id}"),
        InlineKeyboardButton(text="➕", callback_data=f"cart_inc:{product.id}"),
    )
    b.row(InlineKeyboardButton(text="◀️ Orqaga", callback_data=f"cat:{product.category_id}"))
    return b.as_markup()

def kb_products(products: list, category_id: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in products:
        b.button(text=f"{p.name} — {p.price:,.0f} so'm", callback_data=f"prod:{p.id}")
    b.adjust(1)
    b.row(InlineKeyboardButton(text="◀️ Kategoriyalar", callback_data="categories"))
    return b.as_markup()

def kb_cart(has_items: bool = True) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if has_items:
        b.row(InlineKeyboardButton(text="✅ Rasmiylashtirish", callback_data="checkout"))
        b.row(InlineKeyboardButton(text="🗑 Savatni tozalash", callback_data="cart_clear"))
    b.row(InlineKeyboardButton(text="🛍 Davom etish", callback_data="categories"))
    return b.as_markup()

def kb_checkout_confirm() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="order_confirm"),
        InlineKeyboardButton(text="❌ Bekor", callback_data="order_cancel"),
    )
    return b.as_markup()

def kb_order_status(status: OrderStatus) -> str:
    return {
        OrderStatus.PENDING:   "⏳ Kutilmoqda",
        OrderStatus.ACCEPTED:  "✅ Qabul qilindi",
        OrderStatus.CANCELLED: "❌ Bekor qilindi",
        OrderStatus.DELIVERED: "🚀 Yetkazildi",
    }.get(status, status.value)

def kb_admin_panel() -> ReplyKeyboardMarkup:
    b = ReplyKeyboardBuilder()
    b.row(KeyboardButton(text="📦 Mahsulotlar"), KeyboardButton(text="📂 Kategoriyalar"))
    b.row(KeyboardButton(text="💲 Narxlarni o'zgartirish"), KeyboardButton(text="📊 Hisobotlar"))
    b.row(KeyboardButton(text="🏭 Sklad"), KeyboardButton(text="💰 Kassa"))
    b.row(KeyboardButton(text="🎁 Aksiyalar"), KeyboardButton(text="📏 O'lchov turlari"))
    b.row(KeyboardButton(text="📊 Excel Import"), KeyboardButton(text="🏆 G'olib sozlama"))
    b.row(KeyboardButton(text="📋 Kutayotgan zakazlar"))
    b.row(KeyboardButton(text="🏠 Asosiy menyu"))
    return b.as_markup(resize_keyboard=True)

def kb_admin_products_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="➕ Yangi mahsulot",  callback_data="admin_add_product")
    b.button(text="✏️ Tahrirlash",       callback_data="admin_edit_product")
    b.button(text="🗑 O'chirish",        callback_data="admin_del_product")
    b.adjust(1)
    return b.as_markup()

def kb_admin_categories_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="➕ Kategoriya qo'shish", callback_data="admin_add_category")
    b.button(text="🗑 O'chirish",            callback_data="admin_del_category")
    b.adjust(1)
    return b.as_markup()

def kb_admin_stock_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📊 Sklad xisoboti",    callback_data="admin_stock_summary")
    b.button(text="📥 Prixod (Kirim)",    callback_data="admin_stock_income")
    b.button(text="📤 Spisat (Chiqim)",   callback_data="admin_stock_writeoff")
    b.button(text="📋 To'liq ro'yxat",    callback_data="admin_stock_list")
    b.adjust(2)
    return b.as_markup()


def kb_admin_reports() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="📅 Bugungi hisobot", callback_data="report:today")
    b.button(text="📈 Umumiy hisobot", callback_data="report:all")
    b.adjust(1)
    return b.as_markup()

def kb_admin_units_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="➕ Yangi o'lchov turi", callback_data="admin_add_unit")
    b.button(text="🗑 O'chirish",          callback_data="admin_del_unit")
    b.adjust(1)
    return b.as_markup()

def kb_admin_promotions_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    b.button(text="🔖 Skidka qo'shish",   callback_data="promo_add_discount")
    b.button(text="🎁 Bonus qo'shish",     callback_data="promo_add_bonus")
    b.button(text="📋 Barcha aksiyalar",   callback_data="promo_list")
    b.adjust(1)
    return b.as_markup()

def kb_select_product(products: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in products:
        b.button(text=f"{p.name} (qoldiq: {p.stock:.0f})", callback_data=f"sel_prod:{p.id}")
    b.adjust(1)
    return b.as_markup()

def kb_select_product_for_promo(products: list, prefix: str = "promo_prod") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in products:
        b.button(text=p.name, callback_data=f"{prefix}:{p.id}")
    b.adjust(1)
    return b.as_markup()

def kb_select_category(categories: list, prefix: str = "sel_cat") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for c in categories:
        b.button(text=c.name, callback_data=f"{prefix}:{c.id}")
    b.adjust(2)
    return b.as_markup()

def kb_select_unit(units: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for u in units:
        b.button(text=f"{u.name} ({u.short_name})", callback_data=f"sel_unit:{u.id}")
    b.button(text="⏭ O'tkazib yuborish", callback_data="sel_unit:0")
    b.adjust(2)
    return b.as_markup()

def kb_select_unit_for_del(units: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for u in units:
        b.button(text=f"🗑 {u.name} ({u.short_name})", callback_data=f"del_unit:{u.id}")
    b.adjust(1)
    return b.as_markup()

def kb_promos_list(promos: list) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for p in promos:
        icon = "🔖" if p.promo_type == PromoType.DISCOUNT else "🎁"
        label = f"{icon} #{p.id} — mahsulot {p.product_id}"
        b.button(text=label, callback_data=f"promo_del:{p.id}")
    b.button(text="🔙 Orqaga", callback_data="promo_back")
    b.adjust(1)
    return b.as_markup()

def kb_edit_product_fields() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for label, cb in [
        ("📝 Nom",         "field:name"),
        ("💰 Narx",        "field:price"),
        ("📦 Min zakaz",   "field:min_order_qty"),
        ("📏 O'lchov turi","field:unit"),
        ("🖼 Rasm",        "field:photo"),
        ("📋 Tavsif",      "field:description"),
    ]:
        b.button(text=label, callback_data=cb)
    b.adjust(2)
    return b.as_markup()

def kb_admin_order(order) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if order.status == OrderStatus.PENDING:
        b.row(
            InlineKeyboardButton(text="✅ Qabul",  callback_data=f"ord_accept:{order.id}"),
            InlineKeyboardButton(text="❌ Bekor",  callback_data=f"ord_cancel:{order.id}"),
        )
        b.row(InlineKeyboardButton(text="🚀 Yetkazildi", callback_data=f"ord_deliver:{order.id}"))
    return b.as_markup()
