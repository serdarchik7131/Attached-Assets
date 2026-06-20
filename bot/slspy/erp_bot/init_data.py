"""
Bot ishga tushganda in-memory STORE ni 106 ta mahsulot bilan to'ldiradi.
Kategoriyalar va mahsulotlar bir marta yuklanadi.
"""
from __future__ import annotations

from .database.models import Category, Product
from .database.repository import STORE


def seed_store() -> None:
    """Agar STORE bo'sh bo'lsa, kategoriya va mahsulotlarni yuklaydi."""
    if STORE.categories:
        return  # Already seeded

    # ── Kategoriyalar ──────────────────────────────
    cat_names = [
        "🌾 Un va don mahsulotlari",
        "🍚 Makkaron va guruch",
        "🫙 Yog' va sos",
        "🍬 Shakar va shirinliklar",
        "🍵 Choy va kofe",
        "🥫 Konservalar",
        "🥛 Sut mahsulotlari",
        "🥩 Go'sht va kolbasa",
        "🥤 Gazlangan ichimliklar",
        "💧 Suv va sharbatlar",
        "🧴 Gigiena mahsulotlari",
        "🧹 Uy kimyosi",
        "🌶️ Ziravorlar",
        "🍞 Non mahsulotlari",
        "🥜 Quruq mevalar",
        "👶 Go'daklar mahsulotlari",
        "🥦 Meva va sabzavotlar",
        "🍦 Muzqaymoq",
    ]
    for name in cat_names:
        cat = Category(id=STORE._next_category_id, name=name)
        STORE.categories[cat.id] = cat
        STORE._next_category_id += 1

    # Kategoriya ID larini nomi orqali topish
    def cid(keyword: str) -> int:
        for c in STORE.categories.values():
            if keyword.lower() in c.name.lower():
                return c.id
        return 1

    # Unit ID larini short_name orqali topish
    def uid(short: str) -> int | None:
        for u in STORE.units.values():
            if u.short_name == short:
                return u.id
        return None

    # ── Mahsulotlar ────────────────────────────────
    products_data = [
        # === UN VA DON MAHSULOTLARI ===
        ("Bug'doy uni (yuqori nav)", cid("Un"), 4500, 25, 500, uid("kg")),
        ("Bug'doy uni (1-nav)", cid("Un"), 4000, 25, 800, uid("kg")),
        ("Jo'xori uni", cid("Un"), 3800, 10, 200, uid("kg")),
        ("Manqa (semolina)", cid("Un"), 5200, 5, 300, uid("kg")),
        ("Kepak (otrubo)", cid("Un"), 1800, 10, 400, uid("kg")),

        # === MAKKARON VA GURUCH ===
        ("Guruch Lazgi", cid("Makkaron"), 12000, 5, 600, uid("kg")),
        ("Guruch Devzira", cid("Makkaron"), 18000, 5, 400, uid("kg")),
        ("Guruch Krasnodar", cid("Makkaron"), 10000, 5, 500, uid("kg")),
        ("Makkaron Makfa (500g)", cid("Makkaron"), 8500, 10, 1000, uid("pak")),
        ("Makkaron Baraka (400g)", cid("Makkaron"), 7000, 10, 800, uid("pak")),
        ("Makkaron Xurmo (400g)", cid("Makkaron"), 6500, 10, 700, uid("pak")),
        ("Bulgur", cid("Makkaron"), 9000, 5, 200, uid("kg")),
        ("Grechixa (qorajavdar)", cid("Makkaron"), 11000, 5, 300, uid("kg")),

        # === YOG' VA SOS ===
        ("Paxta yog'i (1l)", cid("Yog'"), 22000, 5, 500, uid("l")),
        ("Sariyog' (1kg)", cid("Yog'"), 35000, 3, 200, uid("kg")),
        ("Oleyna zig'ir yog'i (1l)", cid("Yog'"), 24000, 5, 400, uid("l")),
        ("Zeytun yog'i Borges (1l)", cid("Yog'"), 75000, 2, 100, uid("l")),
        ("Mayonez Yurochka (900g)", cid("Yog'"), 18000, 5, 300, uid("kg")),
        ("Ketchup Heinz (570g)", cid("Yog'"), 18000, 6, 200, uid("g")),
        ("Ketchup Pomodoro (500g)", cid("Yog'"), 8000, 6, 400, uid("g")),
        ("Tomat pasta Xumo (500g)", cid("Yog'"), 6500, 12, 500, uid("g")),

        # === SHAKAR VA SHIRINLIKLAR ===
        ("Oq shakar (1kg)", cid("Shakar"), 8500, 25, 1000, uid("kg")),
        ("Qand (1kg)", cid("Shakar"), 9000, 10, 500, uid("kg")),
        ("Asil asal (1kg)", cid("Shakar"), 55000, 2, 150, uid("kg")),
        ("Alpen Gold shokolad (100g)", cid("Shakar"), 12000, 12, 300, uid("g")),
        ("Nestle shokolad (100g)", cid("Shakar"), 14000, 12, 250, uid("g")),
        ("Karamel konfet (1kg)", cid("Shakar"), 25000, 5, 200, uid("kg")),
        ("Jubilee pechene (134g)", cid("Shakar"), 8500, 12, 400, uid("g")),
        ("Milka vafli (200g)", cid("Shakar"), 7000, 20, 300, uid("g")),
        ("Toshkent halvasi (1kg)", cid("Shakar"), 22000, 3, 150, uid("kg")),

        # === CHOY VA KOFE ===
        ("Lipton choy (25 paket)", cid("Choy"), 22000, 6, 500, uid("ta")),
        ("Ahmad Tea (25 paket)", cid("Choy"), 20000, 6, 400, uid("ta")),
        ("Ko'k choy Damla (100g)", cid("Choy"), 15000, 12, 600, uid("g")),
        ("Qora choy Iste'dod (100g)", cid("Choy"), 12000, 12, 500, uid("g")),
        ("Nescafe Classic (95g)", cid("Choy"), 28000, 6, 300, uid("g")),
        ("Nescafe 3in1 (20 paket)", cid("Choy"), 18000, 10, 400, uid("ta")),
        ("MacCoffee Cappuccino (20 pak)", cid("Choy"), 20000, 10, 300, uid("ta")),

        # === KONSERVALAR ===
        ("Soya loviya konservasi", cid("Konserva"), 8500, 12, 400, uid("ta")),
        ("Tomat soki konserva (500ml)", cid("Konserva"), 5500, 12, 500, uid("ta")),
        ("Aralash sabzavot konserva", cid("Konserva"), 9000, 12, 300, uid("ta")),
        ("Sardina konserva Riga Gold", cid("Konserva"), 12000, 12, 400, uid("ta")),
        ("Tuna konserva Fancy Fish", cid("Konserva"), 18000, 6, 200, uid("ta")),
        ("Tushonka konserva (525g)", cid("Konserva"), 22000, 6, 300, uid("ta")),

        # === SUT MAHSULOTLARI ===
        ("Pioma sut 3.2% (1l)", cid("Sut"), 8500, 12, 500, uid("l")),
        ("Qorovul sut 2.5% (1l)", cid("Sut"), 8000, 12, 400, uid("l")),
        ("Pioma qatiq (500g)", cid("Sut"), 7000, 12, 300, uid("g")),
        ("Rossiyskiy pishloq (1kg)", cid("Sut"), 65000, 1, 100, uid("kg")),
        ("Kefir 2.5% (1l)", cid("Sut"), 9000, 6, 200, uid("l")),
        ("Smetana 20% (400g)", cid("Sut"), 12000, 6, 200, uid("g")),
        ("Suzma/Tvorog (1kg)", cid("Sut"), 18000, 2, 150, uid("kg")),

        # === GAZLANGAN ICHIMLIKLAR ===
        ("Coca-Cola (1.5l)", cid("Gazlangan"), 9000, 6, 500, uid("l")),
        ("Pepsi Cola (1.5l)", cid("Gazlangan"), 8500, 6, 400, uid("l")),
        ("Fanta Apelsin (1.5l)", cid("Gazlangan"), 8500, 6, 400, uid("l")),
        ("Sprite (1.5l)", cid("Gazlangan"), 8500, 6, 300, uid("l")),
        ("Zam Zam kola (2l)", cid("Gazlangan"), 7000, 6, 600, uid("l")),
        ("Hayat gazli suv (1.5l)", cid("Gazlangan"), 4500, 12, 800, uid("l")),
        ("Red Bull (250ml)", cid("Gazlangan"), 15000, 12, 200, uid("ml")),

        # === SUV VA SHARBATLAR ===
        ("Bon Aqua toza suv (1.5l)", cid("Suv"), 3500, 12, 1000, uid("l")),
        ("Nestle toza suv (1.5l)", cid("Suv"), 3800, 12, 800, uid("l")),
        ("Gallon suv 19l", cid("Suv"), 20000, 1, 200, uid("ta")),
        ("Rich apelsin sharbati (1l)", cid("Suv"), 10000, 6, 400, uid("l")),
        ("Dobry sharbat (1l)", cid("Suv"), 9000, 6, 400, uid("l")),
        ("J7 sharbat (1l)", cid("Suv"), 11000, 6, 300, uid("l")),

        # === GIGIENA MAHSULOTLARI ===
        ("Head&Shoulders shampun (400ml)", cid("Gigiena"), 28000, 6, 300, uid("ml")),
        ("Pantene shampun (400ml)", cid("Gigiena"), 25000, 6, 300, uid("ml")),
        ("Colgate tish pastasi (150ml)", cid("Gigiena"), 12000, 12, 500, uid("ml")),
        ("Blend-a-Med tish pastasi (100ml)", cid("Gigiena"), 13000, 12, 400, uid("ml")),
        ("Duru sovun (90g)", cid("Gigiena"), 5500, 24, 600, uid("g")),
        ("Safeguard sovun (90g)", cid("Gigiena"), 6000, 24, 500, uid("g")),
        ("Rexona dezodorant (150ml)", cid("Gigiena"), 18000, 6, 300, uid("ml")),
        ("Gillette stanak", cid("Gigiena"), 5000, 12, 400, uid("ta")),
        ("Oral-B tish cho'tkasi", cid("Gigiena"), 8000, 12, 300, uid("ta")),
        ("Huggies pampers (54 dona)", cid("Gigiena"), 65000, 4, 200, uid("ta")),

        # === UY KIMYOSI ===
        ("Ariel kir kukuni (3kg)", cid("Uy kimyosi"), 35000, 4, 300, uid("kg")),
        ("Tide kir kukuni (3kg)", cid("Uy kimyosi"), 32000, 4, 400, uid("kg")),
        ("Fairy idish yuvish (500ml)", cid("Uy kimyosi"), 14000, 6, 400, uid("ml")),
        ("AOS idish yuvish (500ml)", cid("Uy kimyosi"), 8000, 6, 500, uid("ml")),
        ("Mister Proper pol yuvish (1l)", cid("Uy kimyosi"), 12000, 6, 300, uid("ml")),
        ("Persil kir geli (1.5l)", cid("Uy kimyosi"), 38000, 4, 200, uid("l")),
        ("Domestos hojatxona tozalagich", cid("Uy kimyosi"), 12000, 6, 300, uid("ml")),

        # === ZIRAVORLAR ===
        ("Osh ziravorlari (100g)", cid("Ziravor"), 4500, 20, 500, uid("g")),
        ("Qora murch (50g)", cid("Ziravor"), 8000, 12, 300, uid("g")),
        ("Qizil murch paprika (100g)", cid("Ziravor"), 6000, 12, 400, uid("g")),
        ("Osh tuzi (1kg)", cid("Ziravor"), 2000, 20, 1000, uid("kg")),
        ("Sirka 9% (1l)", cid("Ziravor"), 5000, 12, 400, uid("l")),
        ("Zira (100g)", cid("Ziravor"), 12000, 12, 300, uid("g")),

        # === NON MAHSULOTLARI ===
        ("Oq non (lepyoshka)", cid("Non"), 3500, 10, 200, uid("ta")),
        ("Tost noni (500g)", cid("Non"), 8000, 6, 200, uid("ta")),
        ("Qovoqli non", cid("Non"), 4000, 10, 150, uid("ta")),
        ("Kirieshki (40g)", cid("Non"), 4500, 24, 400, uid("g")),

        # === QURUQ MEVALAR ===
        ("Qovoq urug'i (1kg)", cid("Quruq"), 35000, 2, 150, uid("kg")),
        ("Yeryong'oq (1kg)", cid("Quruq"), 22000, 5, 200, uid("kg")),
        ("Bodom (1kg)", cid("Quruq"), 65000, 2, 100, uid("kg")),
        ("Mayiz katta (1kg)", cid("Quruq"), 28000, 3, 200, uid("kg")),
        ("Quruq anjir (1kg)", cid("Quruq"), 45000, 2, 100, uid("kg")),
        ("Quruq o'rik (1kg)", cid("Quruq"), 30000, 3, 150, uid("kg")),
        ("Quruq xurmo (1kg)", cid("Quruq"), 38000, 2, 100, uid("kg")),

        # === GO'DAKLAR MAHSULOTLARI ===
        ("Nan sut aralashmasi (400g)", cid("Go'daklar"), 95000, 2, 100, uid("g")),
        ("Nutrilon (400g)", cid("Go'daklar"), 120000, 2, 80, uid("g")),
        ("Agusha go'dak ovqati (200g)", cid("Go'daklar"), 7500, 12, 200, uid("g")),
        ("Go'dak suvi Agusha (0.33l)", cid("Go'daklar"), 5000, 6, 200, uid("l")),

        # === GO'SHT VA KOLBASA ===
        ("Mol go'shti suyaksiz (1kg)", cid("Go'sht"), 85000, 1, 200, uid("kg")),
        ("Tovuq but (1kg)", cid("Go'sht"), 32000, 3, 300, uid("kg")),
        ("Tovuq filesi (1kg)", cid("Go'sht"), 48000, 2, 250, uid("kg")),
        ("Doktorskaya kolbasa (1kg)", cid("Go'sht"), 65000, 1, 150, uid("kg")),
        ("Sosiska (1kg)", cid("Go'sht"), 45000, 2, 200, uid("kg")),

        # === MEVA VA SABZAVOTLAR ===
        ("Pomidor (1kg)", cid("Meva"), 6000, 5, 300, uid("kg")),
        ("Bodring (1kg)", cid("Meva"), 5000, 5, 400, uid("kg")),
        ("Kartoshka (1kg)", cid("Meva"), 3500, 10, 1000, uid("kg")),
        ("Piyoz (1kg)", cid("Meva"), 2500, 10, 800, uid("kg")),
        ("Sabzi (1kg)", cid("Meva"), 3000, 10, 600, uid("kg")),

        # === MUZQAYMOQ ===
        ("Plombir mahalliy (100g)", cid("Muzqaymoq"), 5000, 20, 200, uid("g")),
        ("Frisolato shokoladli (90g)", cid("Muzqaymoq"), 6500, 20, 150, uid("g")),
    ]

    for name, cat_id, price, min_qty, stock, unit_id in products_data:
        p = Product(
            id=STORE._next_product_id,
            category_id=cat_id,
            name=name,
            price=float(price),
            min_order_qty=min_qty,
            stock=float(stock),
            unit_id=unit_id,
        )
        STORE._next_product_id += 1
        STORE.products[p.id] = p
