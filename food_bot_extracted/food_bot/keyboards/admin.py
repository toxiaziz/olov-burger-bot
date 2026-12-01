from keyboards.categories import grid, inline
from services.order_service import NEXT, STATUSES


def panel():
    return inline(
        [("➕ Mahsulot", "a:add"), ("✏️ Mahsulotlar", "a:products")],
        [("📂 Kategoriyalar", "a:cats"), ("📦 Buyurtmalar", "a:orders")],
        [("📊 Statistika", "a:stats"), ("🎟 Promo-kodlar", "a:promos")])


def order_actions(oid, status):
    return inline(*grid([(STATUSES[s], f"a:status:{oid}:{s}") for s in NEXT.get(status, ())]))


def back():
    return [("⬅️ Admin panel", "a:home")]


def product_edit(pid):
    return inline(
        [("Nomi", f"a:edit:{pid}:name"), ("Tavsifi", f"a:edit:{pid}:description")],
        [("💰 Narxi", f"a:edit:{pid}:price"), ("Chegirma %", f"a:edit:{pid}:discount")],
        [("🖼 Rasmi", f"a:edit:{pid}:file_id"), ("📂 Kategoriyasi", f"a:move:{pid}")],
        [("🗑 O‘chirish", f"a:del:{pid}")], back())
