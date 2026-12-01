import database as db
from services.menu_data import MENU
from services.menu_extra import EXTRA

CATEGORY_ORDER = [
    "🍔 Fast food",
    "🍲 Milliy taomlar",
    "🥤 Ichimliklar",
    "🍰 Shirinliklar",
    "🥗 Salatlar",
    "🥫 Souslar",
    "🍞 Non",
    "🍵 Choy",
]

PRODUCT_IMAGES = {
    "Burger": "burger.jpg",
    "Cheeseburger": "cheezburger.jpg",
    "Double Burger": "burger.jpg",
    "Chicken Burger": "chicken burger.jpg",
    "Lavash": "standart lavash.jpg",
    "Mini Lavash": "mini lavash.jpg",
    "Big Lavash": "katta lavash.jpg",
    "Donar": "donar.jpg",
    "Hot-dog": "hot dog.jpg",
    "Corn Dog": "corn dog.jpg",
    "Club Sandwich": "club.jpg",
    "Pizza": "pica.jpg",
    "Mini Pizza": "mini pica.jpg",
    "Fri kartoshka": "free potato.jpg",
    "Nuggets": "nuggets.jpg",
    "Onion Rings": "onion rings.jpg",
    "Osh (palov)": "osh.jpg",
    "Norin": "norin.jpg",
    "Manti": "manti.jpg",
    "Chuchvara": "chuchvara.jpg",
    "Lag‘mon": "lagmon.jpg",
    "Qozon kabob": "qozon kabop.jpg",
    "Shashlik": "shashlik.jpg",
    "Dimlama": "dimlama.jpg",
    "Mastava": "mastava.jpg",
    "Sho‘rva": "shorva.jpg",
    "Tuxum barak": "tuxum barak.jpg",
    "Somsa": "somsa.jpg",
    "Gumma": "gumma.jpg",
    "Beshbarmoq": "besh barmoq.jpg",
    "Hasip": "hasip.jpg",
    "Strips": "stock/17.jpg",
    "To‘y oshi": "osh.jpg",
    "Moshxo‘rda": "stock/30.jpg",
    "Coca-Cola": "stock/36.jpg",
    "Pepsi": "stock/37.jpg",
    "Fanta": "stock/38.jpg",
    "Sprite": "stock/39.jpg",
    "7UP": "stock/40.jpg",
    "Red Bull": "stock/41.jpg",
    "Suv": "stock/43.jpg",
    "Ice Tea": "stock/44.jpg",
    "Sharbat": "stock/45.jpg",
    "Ayran": "stock/48.jpg",
    "Choy": "stock/49.jpg",
    "Ko‘k choy": "stock/49.jpg",
    "Qahva": "stock/50.jpg",
    "Cappuccino": "stock/51.jpg",
    "Latte": "stock/52.jpg",
    "Milkshake": "stock/53.jpg",
    "Medovik": "stock/54.jpg",
    "Napoleon": "stock/55.jpg",
    "Cheesecake": "stock/56.jpg",
    "Tiramisu": "stock/57.jpg",
    "Donut": "stock/58.jpg",
    "Muffin": "stock/59.jpg",
    "Brownie": "stock/60.jpg",
    "Muzqaymoq": "stock/61.jpg",
    "Baklava": "stock/62.jpg",
    "Chak-chak": "stock/63.jpg",
    "Pishloqli fri": "stock/65.jpeg",
    "Salatlar": "stock/68.jpg",
    "Sezar salati": "stock/68.jpg",
    "Achchiq-chuchuk": "stock/69.jpg",
    "Non": "stock/70.jpg",
}

# Chegirmali narx va o'rtacha reyting bilan mahsulot so'rovi
SELECT = """SELECT p.*, c.name AS category,
    p.price * (100 - p.discount) / 100 AS final_price,
    (SELECT ROUND(AVG(stars), 1) FROM ratings r WHERE r.product_id = p.id) AS rating
    FROM products p JOIN categories c ON c.id = p.category_id
    WHERE p.active = 1 AND c.active = 1 """


async def seed():
    number = sum(len(items.split(";")) for items in MENU.values())
    if await db.fetchone("SELECT 1 FROM categories"):
        for category, items in EXTRA.items():
            await db.execute("INSERT OR IGNORE INTO categories(name, active) VALUES(?,1)", category)
            cid = (await db.fetchone(
                "SELECT id FROM categories WHERE name=?", category))["id"]
            for item in items.split(";"):
                name, price = item.rsplit(":", 1)
                number += 1
                exists = await db.fetchone(
                    "SELECT id FROM products WHERE name=?", name)
                if exists:
                    await db.execute(
                        "UPDATE products SET category_id=?, price=?, "
                        "image=CASE WHEN image LIKE 'images/real_extra/%' "
                        "THEN image ELSE ? END, active=1 WHERE id=?",
                        cid, int(price), f"images/{number}.png", exists["id"])
                else:
                    await db.execute(
                        "INSERT INTO products(category_id,name,description,price,image,active)"
                        " VALUES(?,?,?,?,?,1)",
                        cid, name, f"{name}: buyurtma asosida tayyorlab beramiz.",
                        int(price), f"images/{number}.png")
        for items in MENU.values():
            for item in items.split(";"):
                name, _ = item.rsplit(":", 1)
                image = PRODUCT_IMAGES.get(name)
                image_path = f"images/{image}" if image else None
                await db.execute(
                    "UPDATE products SET image=? WHERE name=? "
                    "AND (image IS NULL OR image NOT LIKE 'images/olov/%')",
                    image_path,
                    name,
                )
        return
    for category, items in MENU.items():
        cid = await db.execute("INSERT INTO categories(name) VALUES(?)", category)
        for item in items.split(";"):
            name, price = item.rsplit(":", 1)
            image = PRODUCT_IMAGES.get(name)
            await db.execute(
                "INSERT INTO products(category_id, name, description, price, image) VALUES(?,?,?,?,?)",
                cid, name, f"{name}: buyurtma asosida tayyorlab beramiz.", int(price),
                f"images/{image}" if image else None,
            )


async def categories(only_active=True):
    where = "WHERE active = 1" if only_active else ""
    rows = await db.fetch(f"SELECT * FROM categories {where}")
    rank = {name: i for i, name in enumerate(CATEGORY_ORDER)}
    return sorted(rows, key=lambda row: (
        rank.get(row["name"], len(rank)),
        row["name"].casefold(),
    ))


async def by_category(cid):
    return await db.fetch(
        SELECT + "AND p.category_id = ? ORDER BY p.name COLLATE NOCASE",
        cid,
    )


async def get(pid):
    return await db.fetchone(SELECT + "AND p.id = ?", pid)


async def search(text):
    # SQLite LOWER faqat lotin harflarini biladi, shuning uchun Python'da qidiramiz
    def norm(s):
        for ch in "‘’ʻʼ`":
            s = s.replace(ch, "'")
        return s.casefold()

    needle = norm(text.strip())
    rows = await db.fetch(SELECT + "ORDER BY p.name")
    return [r for r in rows if needle and needle in norm(r["name"])][:30]


async def top():
    return await db.fetch(
        SELECT.replace("WHERE", """JOIN (SELECT i.product_id, SUM(i.qty) AS sold FROM order_items i
            JOIN orders o ON o.id = i.order_id WHERE o.status = 'done'
            GROUP BY i.product_id) s ON s.product_id = p.id WHERE""")
        + "ORDER BY s.sold DESC LIMIT 10")


async def discounted():
    return await db.fetch(SELECT + "AND p.discount > 0 ORDER BY p.discount DESC LIMIT 30")


async def favorites(uid):
    return await db.fetch(
        SELECT + "AND p.id IN (SELECT product_id FROM favorites WHERE user_id = ?)", uid)


async def toggle_favorite(uid, pid):
    if await db.fetchone("SELECT 1 FROM favorites WHERE user_id=? AND product_id=?", uid, pid):
        await db.execute("DELETE FROM favorites WHERE user_id=? AND product_id=?", uid, pid)
        return False
    await db.execute("INSERT INTO favorites VALUES(?,?)", uid, pid)
    return True


async def rate(uid, pid, stars):
    """Faqat yetkazilgan buyurtmadagi mahsulotni baholash mumkin."""
    bought = await db.fetchone(
        "SELECT 1 FROM orders o JOIN order_items i ON i.order_id=o.id "
        "WHERE o.user_id=? AND i.product_id=? AND o.status='done'", uid, pid)
    if not bought or not 1 <= stars <= 5:
        return False
    await db.execute("INSERT OR REPLACE INTO ratings VALUES(?,?,?)", uid, pid, stars)
    return True


EDITABLE = {"name", "description", "price", "discount", "file_id", "category_id", "active"}


async def update(pid, field, value):
    if field not in EDITABLE:
        raise ValueError(field)
    await db.execute(f"UPDATE products SET {field}=? WHERE id=?", value, pid)


async def create(cid, name, description, price, file_id=None):
    return await db.execute(
        "INSERT INTO products(category_id, name, description, price, file_id) VALUES(?,?,?,?,?)",
        cid, name, description, price, file_id)
