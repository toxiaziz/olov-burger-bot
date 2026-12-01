from html import escape

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import database as db
from keyboards import cart as kb
from keyboards import main_menu as mm
from services import order_service
from states.order_states import Promo
from utils.helpers import edit, money

router = Router()


def cart_text(s):
    if not s["items"]:
        return "🛒 Savatchangiz bo‘sh."
    lines = "\n".join(
        f"• {escape(i['name'])} × {i['qty']} = {money(i['price'] * i['qty'])}" for i in s["items"])
    promo = f" ({escape(s['promo'])})" if s["promo"] else ""
    return (f"🛒 <b>Savatcha</b>\n\n{lines}\n\nMahsulotlar: {money(s['subtotal'])}\n"
            f"🚚 Yetkazish: {money(s['delivery'])}\n🎟 Chegirma{promo}: {money(s['discount'])}\n"
            f"🎁 Bonus: {money(s['bonus'])}\n\n<b>Yakuniy summa: {money(s['total'])}</b>")


@router.message(F.text == mm.CART)
async def show(message: Message):
    await order_service.ensure_user(message.from_user.id, message.from_user.full_name)
    s = await order_service.summary(message.from_user.id)
    await message.answer(cart_text(s), reply_markup=kb.cart(s) if s["items"] else None)


async def refresh(call: CallbackQuery):
    s = await order_service.summary(call.from_user.id)
    await edit(call, cart_text(s), kb.cart(s) if s["items"] else None)


@router.callback_query(F.data == "cart")
async def open_cart(call: CallbackQuery):
    await call.answer()
    await order_service.ensure_user(call.from_user.id, call.from_user.full_name)
    await refresh(call)


@router.callback_query(F.data.startswith("cart_"))
async def action(call: CallbackQuery):
    uid = call.from_user.id
    name, _, pid = call.data.partition(":")
    if name == "cart_inc":
        await order_service.change_qty(uid, int(pid), 1)
    elif name == "cart_dec":
        await order_service.change_qty(uid, int(pid), -1)
    elif name == "cart_del":
        await order_service.change_qty(uid, int(pid), -999)
    elif name == "cart_clear":
        await order_service.clear_cart(uid)
    elif name == "cart_bonus":
        await db.execute("UPDATE users SET use_bonus = 1 - use_bonus WHERE id=?", uid)
    await call.answer()
    await refresh(call)


async def ask_promo(message: Message, state: FSMContext):
    await state.set_state(Promo.code)
    await message.answer("🎟 Promo-kodni yozing:", reply_markup=mm.cancel())


@router.message(F.text == mm.PROMO)
async def promo_button(message: Message, state: FSMContext):
    await ask_promo(message, state)


@router.callback_query(F.data == "promo")
async def promo_inline(call: CallbackQuery, state: FSMContext):
    await call.answer()
    await ask_promo(call.message, state)


@router.message(Promo.code, F.text)
async def apply_promo(message: Message, state: FSMContext):
    uid, code = message.from_user.id, message.text.strip().upper()
    await order_service.ensure_user(uid, message.from_user.full_name)
    promo = await order_service.promo_valid(uid, code)
    await state.clear()
    if promo:
        await db.execute("UPDATE users SET promo=? WHERE id=?", code, uid)
        text = f"✅ {promo['percent']}% chegirma savatchaga qo‘llandi."
    else:
        text = "❌ Kod noto‘g‘ri, o‘chirilgan yoki avval ishlatilgan."
    await message.answer(text, reply_markup=mm.main_menu())
