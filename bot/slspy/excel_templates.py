"""
Excel shablon generatori — adminlar yuklab oladigan namuna fayllar.
Har bir operatsiya uchun to'ldirilgan misol qatorlari bilan.
"""
import io
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ── Rang konstantalari ───────────────────────────────────────────
HEADER_FILL   = PatternFill("solid", fgColor="1E6F50")   # to'q yashil
EXAMPLE_FILL  = PatternFill("solid", fgColor="E8F5E9")   # och yashil
REQUIRED_FILL = PatternFill("solid", fgColor="FFF9C4")   # sariq (majburiy)
WHITE_FILL    = PatternFill("solid", fgColor="FFFFFF")
HEADER_FONT   = Font(bold=True, color="FFFFFF", size=11)
TITLE_FONT    = Font(bold=True, size=13)
NOTE_FONT     = Font(italic=True, color="666666", size=9)

THIN = Side(style="thin", color="BBBBBB")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center")
LEFT   = Alignment(horizontal="left",   vertical="center", wrap_text=True)


def _auto_width(ws):
    """Ustun kengliklarini avtomatik moslashtirish."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            if cell.value:
                max_len = max(max_len, len(str(cell.value)))
        ws.column_dimensions[col_letter].width = min(max(max_len + 4, 12), 40)


def _header_row(ws, headers: list[tuple[str, str]], row: int = 1):
    """
    headers = [(ustun_nomi, maslahat), ...]
    Birinchi qatorga rang va shrift qo'yadi.
    """
    for col_i, (name, hint) in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col_i, value=name)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CENTER
        cell.border = BORDER
        if hint:
            ws.cell(row=row + 1, column=col_i, value=f"({hint})")
            ws.cell(row=row + 1, column=col_i).font = NOTE_FONT
            ws.cell(row=row + 1, column=col_i).alignment = LEFT


def _example_rows(ws, data: list[list], start_row: int):
    """Ma'lumot qatorlarini ranglab yozadi."""
    for r_i, row_data in enumerate(data):
        fill = EXAMPLE_FILL if r_i % 2 == 0 else WHITE_FILL
        for c_i, value in enumerate(row_data, start=1):
            cell = ws.cell(row=start_row + r_i, column=c_i, value=value)
            cell.fill = fill
            cell.border = BORDER
            cell.alignment = LEFT


# ════════════════════════════════════════════════
# 1. MAHSULOT IMPORT SHABLONI
# ════════════════════════════════════════════════
def template_product_import() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Mahsulotlar"
    ws.row_dimensions[1].height = 22
    ws.row_dimensions[2].height = 14

    headers = [
        ("kategoriya",  "majburiy – kategoriya nomi"),
        ("nom",         "majburiy – mahsulot nomi"),
        ("narx",        "majburiy – faqat raqam"),
        ("qoldiq",      "ixtiyoriy – boshlang'ich qoldiq"),
        ("min_zakaz",   "ixtiyoriy – minimal zakaz (default 1)"),
        ("tavsif",      "ixtiyoriy – qisqa tavsif"),
        ("rasm_url",    "ixtiyoriy – rasm URL (https://...) yoki Telegram file_id"),
    ]
    _header_row(ws, headers)
    _example_rows(ws, [
        ["Ichimliklar", "Coca-Cola 1L", 8500,  100, 6,  "Gaz li ichimlik",    "https://example.com/coca.jpg"],
        ["Ichimliklar", "Pepsi 1L",     8000,   50, 6,  "Gaz li ichimlik",    ""],
        ["Oziq-ovqat",  "Guruch 1kg",   12000, 200, 10, "Premium guruch",     "https://example.com/rice.jpg"],
        ["Oziq-ovqat",  "Un 2kg",       15000,  80, 5,  "",                   ""],
    ], start_row=3)
    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 2. PRIXOD (KIRIM) SHABLONI
# ════════════════════════════════════════════════
def template_prixod() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Prixod"

    headers = [
        ("mahsulot_id",  "majburiy – bazadagi ID"),
        ("mahsulot_nom", "ma'lumot uchun (ishlatilmaydi)"),
        ("miqdor",       "majburiy – qabul qilingan miqdor"),
        ("narx_tushish", "ixtiyoriy – kelish narxi"),
        ("sana",         "ixtiyoriy – YYYY-MM-DD"),
        ("izoh",         "ixtiyoriy – yetkazuvchi, partiya va h.k."),
    ]
    _header_row(ws, headers)
    _example_rows(ws, [
        [1, "Coca-Cola 1L", 500, 6000, "2025-05-25", "Yetkazuvchi: Jamshid"],
        [2, "Pepsi 1L",     300, 5500, "2025-05-25", ""],
        [3, "Guruch 1kg",   1000, 9000, "",          "Yangi partiya"],
    ], start_row=3)
    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 3. INVENTARIZATSIYA SHABLONI
# ════════════════════════════════════════════════
def template_inventarizatsiya() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Inventarizatsiya"

    headers = [
        ("mahsulot_id",      "majburiy – ID"),
        ("mahsulot_nom",     "ma'lumot uchun"),
        ("tizim_qoldig'i",   "bot to'ldiradi (bo'sh qoldiring)"),
        ("haqiqiy_qoldiq",   "majburiy – sanab chiqilgan miqdor"),
        ("farq",             "bot hisoblaydi (bo'sh qoldiring)"),
        ("izoh",             "ixtiyoriy"),
    ]
    _header_row(ws, headers)
    _example_rows(ws, [
        [1, "Coca-Cola 1L", "", 95, "", "Singan 5 ta"],
        [2, "Pepsi 1L",     "", 48, "", ""],
        [3, "Guruch 1kg",   "", 198, "", ""],
    ], start_row=3)
    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 4. NARX YANGILASH SHABLONI
# ════════════════════════════════════════════════
def template_narx_yangilash() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Narx yangilash"

    headers = [
        ("mahsulot_id",   "majburiy – ID"),
        ("mahsulot_nom",  "ma'lumot uchun"),
        ("yangi_narx",    "agar to'ldirilsa narxni o'zgartiradi"),
        ("chegirma_%",    "ixtiyoriy – 0-100 orasida"),
        ("izoh",          "ixtiyoriy"),
    ]
    _header_row(ws, headers)
    _example_rows(ws, [
        [1, "Coca-Cola 1L", 9000, "",  "Narx oshdi"],
        [2, "Pepsi 1L",     "",   10, "10% chegirma"],
        [3, "Guruch 1kg",   11000, 5, "Chegirma bilan yangi narx"],
    ], start_row=3)
    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 5. SPISAT (CHIQIM) SHABLONI
# ════════════════════════════════════════════════
def template_spisat() -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Spisat"

    headers = [
        ("mahsulot_id",  "majburiy – ID"),
        ("mahsulot_nom", "ma'lumot uchun"),
        ("miqdor",       "majburiy – chiqarilgan miqdor"),
        ("sabab",        "majburiy – yaroqsiz/yo'qolgan/eskirgan"),
        ("sana",         "ixtiyoriy – YYYY-MM-DD"),
        ("izoh",         "ixtiyoriy"),
    ]
    _header_row(ws, headers)
    _example_rows(ws, [
        [1, "Coca-Cola 1L", 5,  "yaroqsiz", "2025-05-20", "Muddati o'tgan"],
        [2, "Pepsi 1L",     2,  "yo'qolgan","",            ""],
        [3, "Guruch 1kg",   10, "shikastlangan", "",       "Nam tegdi"],
    ], start_row=3)
    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 6. EXPORT: mahsulotlar + qoldiq
# ════════════════════════════════════════════════
def export_products(products, categories: dict) -> bytes:
    """
    products: list[Product ORM objects]
    categories: {id: name}
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Mahsulotlar"

    ws.cell(1,1,"ERP Bot — Mahsulotlar ro'yxati").font = TITLE_FONT
    ws.merge_cells("A1:G1")

    headers = [
        ("ID",""), ("Kategoriya",""), ("Nom",""), ("Narx",""),
        ("Min zakaz",""), ("Qoldiq",""), ("Faol",""),
    ]
    _header_row(ws, headers, row=2)

    for r, p in enumerate(products, start=3):
        row_data = [
            p.id,
            categories.get(p.category_id, "—"),
            p.name,
            p.price,
            p.min_order_qty,
            p.stock,
            "Ha" if p.is_active else "Yo'q",
        ]
        fill = EXAMPLE_FILL if r % 2 == 0 else WHITE_FILL
        for c, val in enumerate(row_data, start=1):
            cell = ws.cell(row=r, column=c, value=val)
            cell.fill = fill
            cell.border = BORDER
            cell.alignment = LEFT

    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 7. EXPORT: zakazlar tarixi
# ════════════════════════════════════════════════
def export_orders(orders, include_items: bool = True) -> bytes:
    wb = openpyxl.Workbook()

    # --- 1-sheet: zakazlar ---
    ws1 = wb.active
    ws1.title = "Zakazlar"
    ws1.cell(1,1,"ERP Bot — Zakazlar hisoboti").font = TITLE_FONT
    ws1.merge_cells("A1:G1")

    _header_row(ws1, [
        ("Zakaz #",""), ("Mijoz",""), ("Telefon",""), ("Summa",""),
        ("Holat",""), ("Sana",""), ("Izoh",""),
    ], row=2)

    for r, o in enumerate(orders, start=3):
        fill = EXAMPLE_FILL if r % 2 == 0 else WHITE_FILL
        for c, val in enumerate([
            o.order_number,
            o.user.full_name if o.user else "—",
            o.contact_phone or "—",
            o.total_amount,
            o.status.value,
            o.created_at.strftime("%Y-%m-%d %H:%M") if o.created_at else "",
            o.comment or "",
        ], start=1):
            cell = ws1.cell(row=r, column=c, value=val)
            cell.fill = fill; cell.border = BORDER; cell.alignment = LEFT

    _auto_width(ws1)

    # --- 2-sheet: zakaz elementlari ---
    if include_items:
        ws2 = wb.create_sheet("Elementlar")
        _header_row(ws2, [
            ("Zakaz #",""), ("Mahsulot nomi",""), ("Miqdor",""),
            ("Birlik narxi",""), ("Jami",""),
        ])
        r = 2
        for o in orders:
            for item in (o.items or []):
                fill = EXAMPLE_FILL if r % 2 == 0 else WHITE_FILL
                for c, val in enumerate([
                    o.order_number,
                    item.product_name,
                    item.quantity,
                    item.unit_price,
                    item.unit_price * item.quantity,
                ], start=1):
                    cell = ws2.cell(row=r, column=c, value=val)
                    cell.fill = fill; cell.border = BORDER; cell.alignment = LEFT
                r += 1
        _auto_width(ws2)

    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


def export_invoice(order) -> bytes:
    """Generate a single-order invoice/waybill (nakladnoy) as XLSX bytes.

    Layout:
    - Header: ERP Bot — Nakladnoy
    - Meta rows: Nakladnoy #, Sana, Mijoz, Telefon, Lokatsiya (if any)
    - Table: № | Mahsulot nomi | Miqdor | Birlik narxi | Jami
    - Summary row with total
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Zakaz_{order.order_number}"

    ws.cell(1, 1, "ERP BOT — NAKLADNOY / INVOICE").font = TITLE_FONT
    ws.merge_cells("A1:E1")

    # Meta
    ws.cell(2, 1, "Nakladnoy #:" )
    ws.cell(2, 2, order.order_number)
    ws.cell(3, 1, "Sana:")
    ws.cell(3, 2, order.created_at.strftime("%Y-%m-%d %H:%M") if order.created_at else "")
    ws.cell(4, 1, "Mijoz:")
    ws.cell(4, 2, order.user.full_name if order.user else "—")
    ws.cell(5, 1, "Telefon:")
    ws.cell(5, 2, order.contact_phone or "—")
    if getattr(order, "latitude", None) and getattr(order, "longitude", None):
        ws.cell(6, 1, "Lokatsiya:")
        ws.cell(6, 2, f"https://maps.google.com/?q={order.latitude},{order.longitude}")

    # Table header
    headers = [("№", ""), ("Mahsulot nomi", ""), ("Miqdor", ""), ("Birlik narxi", ""), ("Jami", "")]
    _header_row(ws, headers, row=8)

    # Items
    start = 9
    for idx, item in enumerate(order.items or [], start=1):
        r = start + idx - 1
        values = [idx, item.product_name, item.quantity, item.unit_price, item.quantity * item.unit_price]
        fill = EXAMPLE_FILL if r % 2 == 0 else WHITE_FILL
        for c, val in enumerate(values, start=1):
            cell = ws.cell(row=r, column=c, value=val)
            cell.fill = fill; cell.border = BORDER; cell.alignment = LEFT

    # Total row
    total_row = start + max(len(order.items or []), 0)
    ws.cell(total_row, 4, "Jami:")
    ws.cell(total_row, 5, order.total_amount)

    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


# ════════════════════════════════════════════════
# 8. EXPORT: sklad operatsiyalari
# ════════════════════════════════════════════════
def export_stock_operations(operations, products: dict) -> bytes:
    """products: {id: name}"""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sklad operatsiyalari"
    ws.cell(1,1,"ERP Bot — Sklad harakatlari").font = TITLE_FONT
    ws.merge_cells("A1:F1")

    _header_row(ws, [
        ("Sana",""), ("Mahsulot",""), ("Tur",""),
        ("Miqdor",""), ("Izoh",""), ("Bajaruvchi",""),
    ], row=2)

    type_labels = {"income": "Prixod", "writeoff": "Spisat", "sale": "Sotuv"}

    for r, op in enumerate(operations, start=3):
        fill = EXAMPLE_FILL if r % 2 == 0 else WHITE_FILL
        for c, val in enumerate([
            op.created_at.strftime("%Y-%m-%d %H:%M") if op.created_at else "",
            products.get(op.product_id, f"ID:{op.product_id}"),
            type_labels.get(op.operation_type.value, op.operation_type.value),
            op.quantity,
            op.note or "",
            op.performed_by or "—",
        ], start=1):
            cell = ws.cell(row=r, column=c, value=val)
            cell.fill = fill; cell.border = BORDER; cell.alignment = LEFT

    _auto_width(ws)
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()
