from html import escape

from aiogram import F, Router
from aiogram.types import Message

import config
from keyboards import main_menu as mm
from services import order_service
from utils.helpers import order_text

router = Router()


@router.message(F.text == mm.ORDERS)
async def history(message: Message):
    rows = await order_service.history(message.from_user.id)
    if not rows:
        await message.answer("Buyurtmalar tarixi bo‘sh.")
    for order in reversed(rows[:5]):
        await message.answer(await order_text(order))


@router.message(F.text == mm.TRACK)
async def track(message: Message):
    rows = [o for o in await order_service.history(message.from_user.id)
            if o["status"] in order_service.NEXT]
    text = "\n".join(f"#{o['id']}: {order_service.STATUSES[o['status']]}" for o in rows)
    await message.answer(text or "Faol buyurtma yo‘q.")


@router.message(F.text == mm.BONUS)
async def bonus(message: Message):
    await order_service.ensure_user(message.from_user.id, message.from_user.full_name)
    u = await order_service.user(message.from_user.id)
    await message.answer(
        f"🎁 Bonus: <b>{u['bonus']}</b> ball (1 ball = 1 so‘m)\n"
        f"Yakunlangan buyurtmadan {config.BONUS_PERCENT}% qaytadi. "
        "Buyurtmaning 30% igacha bonus bilan to‘lanadi.")


INFO = {
    mm.OPERATOR: f"📞 Operator: {config.OPERATOR}\n{config.PHONE}",
    mm.ABOUT: f"ℹ️ {config.ABOUT}",
    mm.HOURS: f"🕒 {config.WORK_HOURS}",
    mm.BRANCHES: f"📍 {config.BRANCHES}",
}


@router.message(F.text.in_(set(INFO)))
async def info(message: Message):
    await message.answer(escape(INFO[message.text]))
