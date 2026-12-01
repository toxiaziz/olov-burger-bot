import logging
import sqlite3
from html import escape

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import config
import database as db
from keyboards import admin as kb
from keyboards import main_menu as mm
from keyboards.categories import grid, inline
from services import order_service, product_service
from states.order_states import Admin
from utils.helpers import edit, money, order_text, product_text

router = Router()
router.message.filter(F.from_user.id.in_(set(config.ADMIN_IDS)))
router.callback_query.filter(F.from_user.id.in_(set(config.ADMIN_IDS)))


@router.message(Command("admin"))
async def admin(message: Message):
    await message.answer("⚫ <b>Admin panel</b>", reply_markup=kb.panel())


def number(text, low, high):
    value = (text or "").replace(" ", "")
    return int(value) if value.isdecimal() and low <= int(value) <= high else None


@router.callback_query(F.data.startswith("a:"))
async def callbacks(call: CallbackQuery, state: FSMContext, bot: Bot):
    parts = call.data.split(":")
    action, args = parts[1], parts[2:]
    msg = call.message

    if action == "status":
        oid, status = int(args[0]), args[1]
        if not await order_service.set_status(oid, status):
            await call.answer("Holat allaqachon o‘zgargan.", show_alert=True)
            return
        await call.answer("Saqlandi")
        order = await order_service.get(oid)
        await edit(call, await order_text(order), kb.order_actions(oid, status))
        try:
            await bot.send_message(
                order["user_id"], f"Buyurtma #{oid}: {order_service.STATUSES[status]}")
        except Exception:
            logging.warning("Mijozga xabar yetmadi: %s", order["user_id"])
        return

    await call.answer()
    if action == "home":
        await state.clear()
        await edit(call, "⚫ <b>Admin panel</b>", kb.panel())
    elif action == "orders":
        rows = await order_service.active_orders()
        if not rows:
            await msg.answer("Faol buyurtma yo‘q.")
        for o in rows:
            await msg.answer(await order_text(o),
                             reply_markup=kb.order_actions(o["id"], o["status"]))
    elif action == "stats":
        s = await order_service.stats()
        await edit(call, f"📊 Foydalanuvchilar: {s['users']}\n\n"
                   f"Bugun: {s['today']['n']} ta, {money(s['today']['s'])}\n"
                   f"Jami: {s['all']['n']} ta, {money(s['all']['s'])}\n\n"
                   "(faqat yakunlangan buyurtmalar)", inline(kb.back()))
    elif action in ("add", "products"):
        prefix = "a:newin" if action == "add" else "a:list"
        rows = await product_service.categories(only_active=False)
        await edit(call, "Kategoriyani tanlang:", inline(
            *grid([(c["name"], f"{prefix}:{c['id']}") for c in rows]), kb.back()))
    elif action == "list":
        rows = await db.fetch(
            "SELECT * FROM products WHERE category_id=? AND active=1", int(args[0]))
        await edit(call, "Mahsulotni tanlang:", inline(
            *grid([(p["name"], f"a:prod:{p['id']}") for p in rows]), kb.back()))
    elif action == "prod":
        p = await product_service.get(int(args[0]))
        if p:
            await edit(call, product_text(p, details=True), kb.product_edit(p["id"]))
        else:
            await msg.answer("Mahsulot topilmadi yoki kategoriyasi yashirilgan.")
    elif action == "newin":
        await state.set_state(Admin.p_name)
        await state.set_data({"cid": int(args[0])})
        await msg.answer("Yangi mahsulot nomi:", reply_markup=mm.cancel())
    elif action == "edit":
        await state.set_state(Admin.edit)
        await state.set_data({"pid": int(args[0]), "field": args[1]})
        await msg.answer("Yangi rasmni yuboring:" if args[1] == "file_id" else "Yangi qiymatni yozing:",
                         reply_markup=mm.cancel())
    elif action == "del":
        await edit(call, "Rostdan o‘chirilsinmi?", inline(
            [("Ha, o‘chirish", f"a:delok:{args[0]}")], kb.back()))
    elif action == "delok":
        await product_service.update(int(args[0]), "active", 0)
        await edit(call, "🗑 O‘chirildi.", kb.panel())
    elif action == "move":
        rows = await product_service.categories(only_active=False)
        await edit(call, "Yangi kategoriya:", inline(
            *grid([(c["name"], f"a:moveto:{args[0]}:{c['id']}") for c in rows]), kb.back()))
    elif action == "moveto":
        await product_service.update(int(args[0]), "category_id", int(args[1]))
        await edit(call, "✅ Ko‘chirildi.", kb.panel())
    elif action in ("cats", "toggle"):
        if action == "toggle":
            await db.execute("UPDATE categories SET active = 1 - active WHERE id=?", int(args[0]))
        rows = await product_service.categories(only_active=False)
        await edit(call, "📂 Nomini bossangiz o‘zgaradi, 👁/🚫 ko‘rsatadi yoki yashiradi.", inline(
            *[[(c["name"], f"a:rename:{c['id']}"),
               ("👁" if c["active"] else "🚫", f"a:toggle:{c['id']}")] for c in rows],
            [("➕ Yangi kategoriya", "a:newcat")], kb.back()))
    elif action == "newcat":
        await state.set_state(Admin.cat_new)
        await msg.answer("Kategoriya nomi:", reply_markup=mm.cancel())
    elif action == "rename":
        await state.set_state(Admin.cat_rename)
        await state.set_data({"cid": int(args[0])})
        await msg.answer("Yangi nom:", reply_markup=mm.cancel())
    elif action in ("promos", "promotoggle"):
        if action == "promotoggle":
            await db.execute("UPDATE promos SET active = 1 - active WHERE code=?", args[0])
        rows = await db.fetch("SELECT * FROM promos ORDER BY rowid DESC LIMIT 30")
        await edit(call, "🎟 Kodni bosib yoqing yoki o‘chiring.", inline(
            *[[(f"{'🟢' if p['active'] else '⚫'} {p['code']} -{p['percent']}%",
                f"a:promotoggle:{p['code']}")] for p in rows],
            [("➕ Yangi kod", "a:newpromo")], kb.back()))
    elif action == "newpromo":
        await state.set_state(Admin.promo)
        await msg.answer("Kod va foizni yozing. Masalan: YANGI10 10", reply_markup=mm.cancel())


async def done(message: Message, state: FSMContext, text="✅ Saqlandi."):
    await state.clear()
    await message.answer(text, reply_markup=mm.main_menu())
    await message.answer("⚫ <b>Admin panel</b>", reply_markup=kb.panel())


@router.message(Admin.p_name, F.text)
async def p_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip()[:60])
    await state.set_state(Admin.p_desc)
    await message.answer("Qisqa tavsifi:")


@router.message(Admin.p_desc, F.text)
async def p_desc(message: Message, state: FSMContext):
    await state.update_data(desc=message.text.strip()[:500])
    await state.set_state(Admin.p_price)
    await message.answer("Narxi (so‘mda, faqat raqam):")


@router.message(Admin.p_price, F.text)
async def p_price(message: Message, state: FSMContext):
    price = number(message.text, 100, 100_000_000)
    if price is None:
        await message.answer("Faqat raqam yozing. Masalan: 25000")
        return
    await state.update_data(price=price)
    await state.set_state(Admin.p_photo)
    await message.answer("Rasmini yuboring:", reply_markup=mm.comment())


@router.message(Admin.p_photo, F.photo | (F.text == mm.SKIP))
async def p_photo(message: Message, state: FSMContext):
    d = await state.get_data()
    file_id = message.photo[-1].file_id if message.photo else None
    await product_service.create(d["cid"], d["name"], d["desc"], d["price"], file_id)
    await done(message, state, "✅ Mahsulot qo‘shildi.")


@router.message(Admin.edit, F.photo | F.text)
async def edit_value(message: Message, state: FSMContext):
    d = await state.get_data()
    field, value = d["field"], None
    if field == "file_id":
        value = message.photo[-1].file_id if message.photo else None
    elif field == "price":
        value = number(message.text, 100, 100_000_000)
    elif field == "discount":
        value = number(message.text, 0, 90)
    elif message.text:
        value = message.text.strip()[:60 if field == "name" else 500]
    if value is None:
        await message.answer("Noto‘g‘ri qiymat. Qaytadan yuboring (chegirma: 0-90).")
        return
    await product_service.update(d["pid"], field, value)
    await done(message, state)


@router.message(Admin.cat_new, F.text)
@router.message(Admin.cat_rename, F.text)
async def category_name(message: Message, state: FSMContext):
    d = await state.get_data()
    name = message.text.strip()[:40]
    try:
        if await state.get_state() == Admin.cat_new.state:
            await db.execute("INSERT INTO categories(name) VALUES(?)", name)
        else:
            await db.execute("UPDATE categories SET name=? WHERE id=?", name, d["cid"])
    except sqlite3.IntegrityError:
        await message.answer("Bunday kategoriya bor. Boshqa nom yozing.")
        return
    await done(message, state)


@router.message(Admin.promo, F.text)
async def new_promo(message: Message, state: FSMContext):
    parts = message.text.split()
    percent = number(parts[1], 1, 90) if len(parts) == 2 else None
    code = parts[0].upper() if parts else ""
    if percent is None or not (code.isascii() and code.isalnum() and len(code) <= 20):
        await message.answer("Format: YANGI10 10 (kod: lotin harf va raqam, foiz: 1-90)")
        return
    await db.execute("INSERT OR REPLACE INTO promos VALUES(?,?,1)", code, percent)
    await done(message, state, f"✅ {escape(code)} yaratildi.")
