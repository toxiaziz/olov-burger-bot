from datetime import datetime, timedelta, timezone

import config
import database as db

TZ = timezone(timedelta(hours=5))  # Toshkent vaqti

STATUSES = {
    "new": "🆕 Yangi",
    "accepted": "✅ Qabul qilindi",
    "cooking": "👨‍🍳 Tayyorlanmoqda",
    "delivering": "🚚 Yetkazilmoqda",
    "done": "🏁 Yakunlandi",
    "cancelled": "❌ Bekor qilindi",
}
NEXT = {
    "new": ("accepted", "cancelled"),
    "accepted": ("cooking", "cancelled"),
    "cooking": ("delivering", "cancelled"),
    "delivering": ("done", "cancelled"),
}


async def ensure_user(uid, name):
    await db.execute("INSERT OR IGNORE INTO users(id, name) VALUES(?,?)", uid, name)


async def user(uid):
    return await db.fetchone("SELECT * FROM users WHERE id=?", uid)


async def change_qty(uid, pid, delta):
    row = await db.fetchone("SELECT qty FROM cart WHERE user_id=? AND product_id=?", uid, pid)
    qty = min(99, (row["qty"] if row else 0) + delta)
    if qty <= 0:
        await db.execute("DELETE FROM cart WHERE user_id=? AND product_id=?", uid, pid)
    else:
        await db.execute("INSERT OR REPLACE INTO cart VALUES(?,?,?)", uid, pid, qty)
    return max(qty, 0)


async def clear_cart(uid):
    await db.execute("DELETE FROM cart WHERE user_id=?", uid)
    await db.execute("UPDATE users SET promo=NULL, use_bonus=0 WHERE id=?", uid)


async def promo_valid(uid, code):
    """Promo-kod har bir mijozga bir marta ishlaydi."""
    promo = await db.fetchone("SELECT * FROM promos WHERE code=? AND active=1", code)
    used = await db.fetchone(
        "SELECT 1 FROM orders WHERE user_id=? AND promo=? AND status!='cancelled'", uid, code)
    return promo if promo and not used else None


async def summary(uid):
    items = await db.fetch(
        """SELECT p.id, p.name, c.qty, p.price * (100 - p.discount) / 100 AS price
           FROM cart c JOIN products p ON p.id = c.product_id
           JOIN categories k ON k.id = p.category_id
           WHERE c.user_id = ? AND p.active = 1 AND k.active = 1 ORDER BY p.name""", uid)
    u = await user(uid)
    subtotal = sum(i["price"] * i["qty"] for i in items)
    promo = await promo_valid(uid, u["promo"]) if u and u["promo"] else None
    discount = subtotal * promo["percent"] // 100 if promo else 0
    # Bonus bilan summaning ko'pi bilan 30% i to'lanadi
    bonus = min(u["bonus"], (subtotal - discount) * 30 // 100) if u and u["use_bonus"] else 0
    delivery = 0 if not items or subtotal >= config.FREE_DELIVERY_FROM else config.DELIVERY_FEE
    return {
        "items": items, "subtotal": subtotal, "discount": discount, "bonus": bonus,
        "delivery": delivery, "total": subtotal - discount - bonus + delivery,
        "promo": promo["code"] if promo else None,
        "balance": u["bonus"] if u else 0, "use_bonus": bool(u and u["use_bonus"]),
    }


async def create_order(uid, data):
    # Orasida await bilan boshqa so'rov aralashmaydi: bazaga yozish bitta tranzaksiyada
    s = await summary(uid)
    if not s["items"]:
        return None
    c = db.conn()
    with c:
        oid = c.execute(
            """INSERT INTO orders(user_id,name,phone,address,lat,lon,comment,subtotal,delivery,
               discount,bonus_used,total,promo,created) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (uid, data["name"], data["phone"], data["address"], data.get("lat"), data.get("lon"),
             data.get("comment", ""), s["subtotal"], s["delivery"], s["discount"], s["bonus"],
             s["total"], s["promo"], datetime.now(TZ).strftime("%Y-%m-%d %H:%M")),
        ).lastrowid
        c.executemany(
            "INSERT INTO order_items VALUES(?,?,?,?,?)",
            [(oid, i["id"], i["name"], i["price"], i["qty"]) for i in s["items"]])
        c.execute("UPDATE users SET bonus=bonus-?, promo=NULL, use_bonus=0 WHERE id=?",
                  (s["bonus"], uid))
        c.execute("DELETE FROM cart WHERE user_id=?", (uid,))
    return oid


async def get(oid):
    return await db.fetchone("SELECT * FROM orders WHERE id=?", oid)


async def items(oid):
    return await db.fetch("SELECT * FROM order_items WHERE order_id=?", oid)


async def history(uid):
    return await db.fetch("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10", uid)


async def active_orders():
    return await db.fetch(
        "SELECT * FROM orders WHERE status NOT IN ('done','cancelled') ORDER BY id LIMIT 30")


async def set_status(oid, status):
    order = await get(oid)
    if not order or status not in NEXT.get(order["status"], ()):
        return False
    await db.execute("UPDATE orders SET status=? WHERE id=?", status, oid)
    if status == "done":
        earned = (order["total"] - order["delivery"]) * config.BONUS_PERCENT // 100
        await db.execute("UPDATE users SET bonus=bonus+? WHERE id=?", earned, order["user_id"])
    elif status == "cancelled":
        await db.execute("UPDATE users SET bonus=bonus+? WHERE id=?",
                         order["bonus_used"], order["user_id"])
    return True


async def stats():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    sql = "SELECT COUNT(*) n, COALESCE(SUM(total),0) s FROM orders WHERE status='done' "
    return {
        "users": (await db.fetchone("SELECT COUNT(*) n FROM users"))["n"],
        "today": await db.fetchone(sql + "AND created LIKE ?", today + "%"),
        "all": await db.fetchone(sql),
    }
