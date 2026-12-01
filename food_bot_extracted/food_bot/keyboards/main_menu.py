from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

MENU = "🍽 Menyu"
CART = "🛒 Savatcha"
SEARCH = "🔍 Qidirish"
FAV = "❤️ Sevimlilar"
TOP = "🔥 Ko‘p sotilgan"
SALE = "💰 Chegirmalar"
ORDERS = "📜 Buyurtmalarim"
TRACK = "🚚 Buyurtma holati"
BONUS = "🎁 Bonuslarim"
PROMO = "🎟 Promo-kod"
OPERATOR = "📞 Operator"
ABOUT = "ℹ️ Biz haqimizda"
HOURS = "🕒 Ish vaqti"
BRANCHES = "📍 Filiallar"
CANCEL = "❌ Bekor qilish"
SKIP = "➡️ O‘tkazib yuborish"
GAME = "🎮 O‘yin"

ROWS = [[GAME, MENU, CART], [SEARCH, FAV], [TOP, SALE], [ORDERS, TRACK],
        [BONUS, PROMO], [OPERATOR, ABOUT], [HOURS, BRANCHES]]
ALL_BUTTONS = {text for row in ROWS for text in row} | {CANCEL}


def reply(rows):
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t) if isinstance(t, str) else t for t in row] for row in rows],
        resize_keyboard=True)


def main_menu():
    return reply(ROWS)


def cancel(*rows):
    return reply([*rows, [CANCEL]])


def phone():
    return cancel([KeyboardButton(text="📱 Raqamimni yuborish", request_contact=True)])


def address():
    return cancel([KeyboardButton(text="📍 Geolokatsiya yuborish", request_location=True)])


def comment():
    return cancel([SKIP])
