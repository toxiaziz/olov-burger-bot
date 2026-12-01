from keyboards.categories import grid, inline


def product_list(rows, back=True):
    buttons = [(p["name"], f"prod:{p['id']}") for p in rows]
    return inline(*grid(buttons), [("⬅️ Kategoriyalar", "cats")] if back else [])


def card(pid, qty=1):
    return inline(
        [("➖", f"qty:{pid}:{max(1, qty - 1)}"), (f"{qty} dona", "noop"),
         ("➕", f"qty:{pid}:{min(99, qty + 1)}")],
        [("🟢 Savatga qo‘shish", f"add:{pid}:{qty}")],
        [("❤️ Sevimli", f"fav:{pid}"), ("ℹ️ Batafsil", f"info:{pid}")],
        [("⭐ Baholash", f"rate:{pid}"), ("🛒 Savatcha", "cart")],
    )


def stars(pid):
    return inline([(f"{n}⭐", f"star:{pid}:{n}") for n in range(1, 6)])
