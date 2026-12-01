from contextlib import suppress
from html import escape

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery, FSInputFile, Message

import config
from services import order_service, product_service


def money(value):
    return f"{value:,}".replace(",", " ") + " so‘m"


async def edit(call: CallbackQuery, text, markup=None):
    """Matnli xabarni tahrirlaydi; rasmli xabar bo'lsa, yangisini yuboradi."""
    if call.message.photo:
        await call.message.answer(text, reply_markup=markup)
        return
    try:
        await call.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest as e:
        if "not modified" not in str(e):
            raise


def product_text(p, details=False):
    price = money(p["final_price"])
    if p["discount"]:
        price = f"<s>{money(p['price'])}</s> {price} (-{p['discount']}%)"
    text = (f"🟡 <b>{escape(p['name'])}</b>\n{escape(p['description'])}\n\n"
            f"💰 {price}\n⭐ {p['rating'] or 'hali baholanmagan'}")
    if details:
        text += f"\n📂 Kategoriya: {escape(p['category'])}\n🆔 Kod: {p['id']}"
    return text


async def send_product(message: Message, p, markup):
    photo = p["file_id"]
    if not photo and p["image"] and (config.BASE_DIR / p["image"]).exists():
        photo = FSInputFile(config.BASE_DIR / p["image"])
    if not photo:
        await message.answer(product_text(p), reply_markup=markup)
        return
    sent = await message.answer_photo(photo, caption=product_text(p), reply_markup=markup)
    if not p["file_id"]:
        with suppress(Exception):
            await product_service.update(p["id"], "file_id", sent.photo[-1].file_id)


async def order_text(order):
    rows = await order_service.items(order["id"])
    lines = "\n".join(
        f"• {escape(i['name'])} × {i['qty']} = {money(i['price'] * i['qty'])}" for i in rows)
    return (
        f"📦 <b>Buyurtma #{order['id']}</b> ({order['created']})\n"
        f"Holat: {order_service.STATUSES[order['status']]}\n\n{lines}\n\n"
        f"👤 {escape(order['name'])}\n📞 {escape(order['phone'])}\n"
        f"📍 {escape(order['address'])}\n💬 {escape(order['comment'] or '-')}\n\n"
        f"Mahsulotlar: {money(order['subtotal'])}\nYetkazish: {money(order['delivery'])}\n"
        f"Chegirma: {money(order['discount'])}\nBonus: {money(order['bonus_used'])}\n"
        f"<b>Jami: {money(order['total'])}</b>"
    )
