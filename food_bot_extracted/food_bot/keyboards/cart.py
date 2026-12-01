from keyboards.categories import inline


def cart(s):
    rows = []
    for i in s["items"][:18]:  # Telegram tugmalar soni cheklangan
        rows.append([(i["name"], f"prod:{i['id']}")])
        rows.append([("➖", f"cart_dec:{i['id']}"), (f"{i['qty']} dona", "noop"),
                     ("➕", f"cart_inc:{i['id']}"), ("🗑", f"cart_del:{i['id']}")])
    bonus = "✅ Bonus ishlatilyapti" if s["use_bonus"] else "🎁 Bonusni ishlatish"
    return inline(*rows, [(bonus, "cart_bonus"), ("🎟 Promo-kod", "promo")],
                  [("🧹 Tozalash", "cart_clear")], [("🟢 Buyurtma berish", "checkout")])


def confirm():
    return inline([("✅ Tasdiqlash", "order_ok"), ("❌ Bekor qilish", "order_no")])
