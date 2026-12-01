from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from keyboards import main_menu as mm
from keyboards import products as kb
from keyboards.categories import categories
from services import order_service, product_service
from utils.helpers import edit, product_text, send_product

router = Router()


@router.message(F.text == mm.MENU)
async def menu(message: Message):
    await message.answer("📂 Kategoriyani tanlang:",
                         reply_markup=categories(await product_service.categories()))


@router.callback_query(F.data == "cats")
async def cats(call: CallbackQuery):
    await call.answer()
    await edit(call, "📂 Kategoriyani tanlang:", categories(await product_service.categories()))


@router.callback_query(F.data.startswith("cat:"))
async def category(call: CallbackQuery):
    await call.answer()
    rows = await product_service.by_category(int(call.data.split(":")[1]))
    await edit(call, "🍽 Mahsulotni tanlang:" if rows else "Bu yerda mahsulot yo‘q.",
               kb.product_list(rows))


async def _product(call: CallbackQuery, pid):
    p = await product_service.get(pid)
    if not p:
        await call.answer("Mahsulot mavjud emas.", show_alert=True)
    return p


@router.callback_query(F.data.startswith("prod:"))
async def show(call: CallbackQuery):
    p = await _product(call, int(call.data.split(":")[1]))
    if p:
        await call.answer()
        await send_product(call.message, p, kb.card(p["id"]))


@router.callback_query(F.data.startswith("qty:"))
async def quantity(call: CallbackQuery):
    _, pid, qty = call.data.split(":")
    await call.answer(f"{qty} dona")
    markup = kb.card(int(pid), int(qty))
    if call.message.reply_markup != markup:
        await call.message.edit_reply_markup(reply_markup=markup)


@router.callback_query(F.data.startswith("add:"))
async def add(call: CallbackQuery):
    _, pid, qty = call.data.split(":")
    p = await _product(call, int(pid))
    if p:
        await order_service.ensure_user(call.from_user.id, call.from_user.full_name)
        total = await order_service.change_qty(call.from_user.id, p["id"], int(qty))
        await call.answer(f"✅ Savatda: {total} dona")


@router.callback_query(F.data.startswith("fav:"))
async def favorite(call: CallbackQuery):
    added = await product_service.toggle_favorite(call.from_user.id, int(call.data.split(":")[1]))
    await call.answer("❤️ Sevimlilarga qo‘shildi" if added else "Sevimlilardan olib tashlandi")


@router.callback_query(F.data.startswith("info:"))
async def info(call: CallbackQuery):
    p = await _product(call, int(call.data.split(":")[1]))
    if p:
        await call.answer()
        await call.message.answer(product_text(p, details=True))


@router.callback_query(F.data.startswith("rate:"))
async def rate(call: CallbackQuery):
    await call.answer()
    await call.message.answer("Bahoni tanlang:",
                              reply_markup=kb.stars(int(call.data.split(":")[1])))


@router.callback_query(F.data.startswith("star:"))
async def star(call: CallbackQuery):
    _, pid, n = call.data.split(":")
    ok = await product_service.rate(call.from_user.id, int(pid), int(n))
    await call.answer("⭐ Rahmat!" if ok else "Faqat yetkazib berilgan mahsulotni baholaysiz.",
                      show_alert=not ok)


@router.callback_query(F.data == "noop")
async def noop(call: CallbackQuery):
    await call.answer()
