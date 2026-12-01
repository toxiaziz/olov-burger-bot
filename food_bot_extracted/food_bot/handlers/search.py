from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from keyboards import main_menu as mm
from keyboards.products import product_list
from services import product_service
from states.order_states import Search

router = Router()


async def show(message: Message, rows, title, empty):
    await message.answer(title if rows else empty,
                         reply_markup=product_list(rows, back=False) if rows else None)


@router.message(F.text == mm.SEARCH)
async def ask(message: Message, state: FSMContext):
    await state.set_state(Search.query)
    await message.answer("🔍 Mahsulot nomini yozing:", reply_markup=mm.cancel())


@router.message(Search.query, F.text)
async def find(message: Message, state: FSMContext):
    rows = await product_service.search(message.text)
    if rows:
        await state.clear()
        await message.answer("Qidiruv yakunlandi.", reply_markup=mm.main_menu())
    await show(message, rows, "Topilganlar:", "Hech narsa topilmadi. Boshqa nom yozing.")


@router.message(F.text == mm.FAV)
async def favorites(message: Message):
    await show(message, await product_service.favorites(message.from_user.id),
               "❤️ Sevimlilaringiz:", "Sevimlilar hozircha bo‘sh.")


@router.message(F.text == mm.TOP)
async def top(message: Message):
    await show(message, await product_service.top(),
               "🔥 Eng ko‘p sotilganlar:", "Hali yakunlangan savdo yo‘q.")


@router.message(F.text == mm.SALE)
async def sale(message: Message):
    await show(message, await product_service.discounted(),
               "💰 Chegirmadagi mahsulotlar:", "Hozircha chegirma yo‘q.")
