from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

import config
from keyboards import main_menu as mm
from services import order_service
from services import game_service

router = Router()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    await order_service.ensure_user(message.from_user.id, message.from_user.full_name)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_"):
        try:
            await game_service.add_referral(int(parts[1][4:]), message.from_user.id)
        except ValueError:
            pass
    await game_service.ensure_profile(message.from_user.id)
    if config.WEB_APP_URL:
        await message.answer(
            f"🍔 <b>{config.APP_NAME}ga xush kelibsiz!</b>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(
                    text=f"🚀 {config.APP_NAME}ni ochish",
                    web_app=WebAppInfo(url=config.WEB_APP_URL.rstrip("/") + "/"),
                )
            ]]),
        )
    else:
        await message.answer(
            "🟡 <b>Xush kelibsiz!</b>\nMenyudan foydalaning.",
            reply_markup=mm.main_menu(),
        )


@router.message(Command("cancel"))
@router.message(F.text == mm.CANCEL)
async def cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=mm.main_menu())


@router.message(Command("id"))
async def my_id(message: Message):
    await message.answer(f"Sizning ID: <code>{message.from_user.id}</code>")
