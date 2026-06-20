from __future__ import annotations

from datetime import datetime

from ..database.models import CartItem, Order, Product, Promotion, PromoType


def format_product(product: Product, unit_short: str = "ta", discount: Promotion | None = None) -> str:
    price_line = f"💰 Narx: {product.price:,.0f} so'm"
    if discount and discount.discount_pct:
        discounted = round(product.price * (1 - discount.discount_pct / 100))
        price_line = (
            f"💰 Narx: <s>{product.price:,.0f}</s> → "
            f"<b>{discounted:,.0f} so'm</b> 🔥 (-{discount.discount_pct:.0f}%)"
        )
        if discount.ends_at:
            price_line += f"\n⏰ Aksiya: {discount.ends_at.strftime('%d.%m.%Y %H:%M')} gacha"

    return (
        f"📦 <b>{product.name}</b>\n"
        f"{price_line}\n"
        f"📦 Qoldiq: {product.stock:.0f} {unit_short}\n"
        f"⚠️ Min zakaz: {product.min_order_qty} {unit_short}"
        + (f"\n📋 {product.description}" if product.description else "")
    )


def format_cart(items: list[CartItem]) -> str:
    if not items:
        return "🛒 Savatcha bo'sh."
    lines = ["🛒 <b>Savatcha:</b>"]
    for item in items:
        lines.append(f"• mahsulot #{item.product_id} x{item.quantity}")
    return "\n".join(lines)


def format_order(order: Order) -> str:
    lines = [
        f"📦 <b>Zakaz #{order.order_number}</b>",
        f"💰 Jami: {order.total_amount:,.0f} so'm",
        f"📌 Holat: {order.status.value}",
    ]
    if order.comment:
        lines.append(f"💬 Izoh: {order.comment}")
    return "\n".join(lines)


def format_stock_summary(summary: dict) -> str:
    lines = [
        "🏭 <b>Sklad xisoboti</b>\n",
        f"📦 Jami mahsulot turlari: <b>{summary['total_products']}</b>",
        f"🔢 Umumiy miqdor: <b>{summary['total_qty']:,.0f} ta</b>",
        f"💰 Umumiy qiymat: <b>{summary['total_value']:,.0f} so'm</b>",
    ]

    if summary["out_of_stock"]:
        lines.append(f"\n❌ <b>Tugagan ({len(summary['out_of_stock'])} ta):</b>")
        for p in summary["out_of_stock"][:10]:
            lines.append(f"  • {p.name}")
        if len(summary["out_of_stock"]) > 10:
            lines.append(f"  ... va yana {len(summary['out_of_stock']) - 10} ta")

    if summary["low_stock"]:
        lines.append(f"\n⚠️ <b>Kam qoldiq ({len(summary['low_stock'])} ta):</b>")
        for p in summary["low_stock"][:10]:
            lines.append(f"  • {p.name}: {p.stock:.0f} ta")

    return "\n".join(lines)


def format_stock_list(summary: dict) -> str:
    products = summary["all_products"]
    if not products:
        return "📦 Mahsulotlar yo'q."

    lines = ["📋 <b>To'liq sklad ro'yxati:</b>\n"]
    for p in products:
        icon = "✅" if p.stock > p.min_order_qty else ("⚠️" if p.stock > 0 else "❌")
        lines.append(
            f"{icon} <b>{p.name}</b>\n"
            f"   Qoldiq: {p.stock:.0f} ta | Narx: {p.price:,.0f} so'm | "
            f"Summa: {p.stock * p.price:,.0f} so'm"
        )
    return "\n".join(lines)


def format_promotion(promo: Promotion, products: dict) -> str:
    prod_name = products.get(promo.product_id, f"#{promo.product_id}")
    if promo.promo_type == PromoType.DISCOUNT:
        start = promo.starts_at.strftime("%d.%m.%Y") if promo.starts_at else "—"
        end = promo.ends_at.strftime("%d.%m.%Y") if promo.ends_at else "Muddatsiz"
        status = "✅ Faol" if promo.is_active else "❌ Nofaol"
        return (
            f"🔖 <b>Skidka #{promo.id}</b>\n"
            f"📦 Mahsulot: {prod_name}\n"
            f"💸 Chegirma: <b>{promo.discount_pct:.0f}%</b>\n"
            f"📅 Muddat: {start} — {end}\n"
            f"📌 Holat: {status}"
        )
    else:
        bonus_name = products.get(promo.bonus_product_id or 0, f"#{promo.bonus_product_id}")
        status = "✅ Faol" if promo.is_active else "❌ Nofaol"
        return (
            f"🎁 <b>Bonus #{promo.id}</b>\n"
            f"📦 Mahsulot: {prod_name}\n"
            f"🛒 Shart: <b>{promo.buy_qty} ta</b> olsa\n"
            f"🎁 Bonus: <b>{promo.bonus_qty} ta {bonus_name}</b>\n"
            f"📌 Holat: {status}"
        )
