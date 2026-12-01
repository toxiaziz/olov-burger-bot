from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def inline(*rows):
    """inline([("Matn", "data")], ...) ko'rinishidagi yordamchi."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t, callback_data=d) for t, d in row] for row in rows if row])


def grid(buttons, width=2):
    return [buttons[i:i + width] for i in range(0, len(buttons), width)]


def categories(rows):
    return inline(*grid([(c["name"], f"cat:{c['id']}") for c in rows]))
