import logging
from html import escape

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import config
from handlers.cart import cart_text
from keyboards import admin as admin_kb
from keyboards import cart as cart_kb
from keyboards import main_menu as mm
from services import order_service
from states.order_states import Order
from utils.helpers import order_text

router = Router()


@router.callback_query(F.data == "checkout")
async def checkout(call: CallbackQuery, state: FSMContext):
    if not (await order_service.summary(call.from_user.id))["items"]:
        await call.answer("Savatcha bo‘sh.", show_alert=True)
        return
    await call.answer()
    await state.set_state(Order.name)
    await call.message.answer("👤 Ismingizni yozing:", reply_markup=mm.cancel())


@router.message(Order.name, F.text)
async def name(message: Message, state: FSMContext):
    await state.update_data(name=message.text.strip()[:60])
    await state.set_state(Order.phone)
    await message.answer("📞 Telefon raqamingizni yuboring (+998901234567):",
                         reply_markup=mm.phone())


@router.message(Order.phone, F.contact | F.text)
async def phone(message: Message, state: FSMContext):
    raw = message.contact.phone_number if message.contact else message.text
    digits = "".join(c for c in raw if c.isdigit())
    if len(digits) == 9:
        digits = "998" + digits
    if not 10 <= len(digits) <= 15:
        await message.answer("Raqam noto‘g‘ri. Masalan: +998901234567")
        return
    await state.update_data(phone="+" + digits)
    await state.set_state(Order.address)
    await message.answer("📍 Manzilni yozing yoki geolokatsiya yuboring:",
                         reply_markup=mm.address())


@router.message(Order.address, F.location | F.text)
async def address(message: Message, state: FSMContext):
    if message.location:
        await state.update_data(address="Geolokatsiya yuborilgan",
                                lat=message.location.latitude, lon=message.location.longitude)
    else:
        await state.update_data(address=message.text.strip()[:300], lat=None, lon=None)
    await state.set_state(Order.comment)
    await message.answer("💬 Buyurtmaga izoh yozing:", reply_markup=mm.comment())


@router.message(Order.comment, F.text)
async def comment(message: Message, state: FSMContext):
    text = "" if message.text == mm.SKIP else message.text.strip()[:500]
    await state.update_data(comment=text)
    await state.set_state(Order.confirm)
    data = await state.get_data()
    s = await order_service.summary(message.from_user.id)
    await message.answer("Ma'lumotlarni tekshiring.", reply_markup=mm.cancel())
    await message.answer(
        f"{cart_text(s)}\n\n👤 {escape(data['name'])}\n📞 {data['phone']}\n"
        f"📍 {escape(data['address'])}\n💬 {escape(text or '-')}",
        reply_markup=cart_kb.confirm())


@router.callback_query(Order.confirm, F.data == "order_ok")
async def confirm(call: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    await state.clear()  # ikki marta bosilsa, ikkinchi buyurtma yaratilmaydi
    oid = await order_service.create_order(call.from_user.id, data)
    await call.answer()
    await call.message.edit_reply_markup(reply_markup=None)
    if not oid:
        await call.message.answer("Savatcha bo‘sh.", reply_markup=mm.main_menu())
        return
    await call.message.answer(f"✅ Buyurtma #{oid} qabul qilindi!", reply_markup=mm.main_menu())
    order = await order_service.get(oid)
    for admin in config.ADMIN_IDS:
        try:
            await bot.send_message(admin, await order_text(order),
                                   reply_markup=admin_kb.order_actions(oid, "new"))
            if order["lat"] is not None:
                await bot.send_location(admin, order["lat"], order["lon"])
        except Exception:
            logging.exception("Adminga xabar yuborilmadi (admin botga /start bosganmi?)")


@router.callback_query(F.data == "order_no")
async def decline(call: CallbackQuery, state: FSMContext):
    await state.clear()
    await call.answer("Bekor qilindi")
    await call.message.edit_reply_markup(reply_markup=None)
    await call.message.answer("Buyurtma bekor qilindi, savatcha saqlandi.",
                              reply_markup=mm.main_menu())


@router.callback_query(F.data == "order_ok")
async def expired(call: CallbackQuery):
    await call.answer("Bu tasdiqlash eskirgan. Savatchadan qayta boshlang.", show_alert=True)
