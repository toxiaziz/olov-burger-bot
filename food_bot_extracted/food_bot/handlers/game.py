from aiogram import F, Router
from aiogram import Bot
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

import config
from keyboards import main_menu as mm
from services import game_service


router = Router()
router.message.filter(F.text == mm.GAME)


@router.message(F.text == mm.GAME)
async def open_game(message: Message):
    await game_service.ensure_profile(message.from_user.id)
    profile = await game_service.profile(message.from_user.id)
    rows = await game_service.leaderboard()
    top = "\n".join(
        f"{i}. {r['name']} - {r['coins']} tanga"
        for i, r in enumerate(rows, 1)
    ) or "Hozircha reyting bo‘sh."

    keyboard = []
    if config.WEB_APP_URL:
        keyboard.append([InlineKeyboardButton(
            text="🎮 O‘yinni ochish",
            web_app=WebAppInfo(url=config.WEB_APP_URL.rstrip("/") + "/"),
        )])
    keyboard.append([InlineKeyboardButton(
        text="+1 tanga bosish", callback_data="game:click")])
    keyboard.append([InlineKeyboardButton(
        text="🎁 Kunlik sovg‘a", callback_data="game:daily")])
    keyboard.append([InlineKeyboardButton(
        text="💱 Tangani bonusga almashtirish", callback_data="game:convert")])
    keyboard.append([InlineKeyboardButton(
        text="👥 Do‘stni taklif qilish", callback_data="game:referral")])

    await message.answer(
        f"🎮 <b>O‘yin markazi</b>\n"
        f"Tangalar: <b>{profile['coins']}</b>\n"
        f"XP: <b>{profile['xp']}</b> | Daraja: <b>{profile['level']}</b>\n\n"
        f"🏆 <b>TOP-10</b>\n{top}",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
    )


@router.callback_query(F.data.startswith("game:"))
async def game_callbacks(call: CallbackQuery, bot: Bot):
    action = call.data.split(":", 1)[1]
    uid = call.from_user.id
    if action == "open":
        await open_game(call.message)
        await call.answer()
    elif action == "referral":
        me = await bot.get_me()
        link = f"https://t.me/{me.username}?start=ref_{uid}"
        await call.answer()
        await call.message.answer(
            f"👥 Do‘stlaringizni taklif qiling:\n<code>{link}</code>\n"
            "Har bir yangi do‘st uchun +500 tanga."
        )
    elif action == "click":
        profile = await game_service.click(uid, 1)
        await call.answer(f"+1 tanga | Jami: {profile['coins']}", show_alert=False)
    elif action == "daily":
        result = await game_service.daily(uid)
        if result["ok"]:
            await call.answer(
                f"Sovg‘a: +{result['reward']} tanga | Zanjir: {result['streak']} kun",
                show_alert=True,
            )
        else:
            await call.answer(result["reason"], show_alert=True)
    elif action == "convert":
        profile = await game_service.profile(uid)
        if profile["coins"] < 100:
            await call.answer("Almashtirish uchun kamida 100 tanga kerak.", show_alert=True)
            return
        result = await game_service.convert(uid, 100)
        if result["ok"]:
            await call.answer(f"+{result['bonus']} bonus olish mumkin!", show_alert=True)
