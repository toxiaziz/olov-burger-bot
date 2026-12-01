from aiogram.fsm.state import State, StatesGroup


class Order(StatesGroup):
    name = State()
    phone = State()
    address = State()
    comment = State()
    confirm = State()


class Search(StatesGroup):
    query = State()


class Promo(StatesGroup):
    code = State()


class Admin(StatesGroup):
    p_name = State()
    p_desc = State()
    p_price = State()
    p_photo = State()
    edit = State()
    cat_new = State()
    cat_rename = State()
    promo = State()
