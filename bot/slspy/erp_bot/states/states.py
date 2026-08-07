from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    waiting_phone = State()


class AdminAddCategoryStates(StatesGroup):
    enter_name = State()


class AdminAddProductStates(StatesGroup):
    choose_category = State()
    enter_name = State()
    enter_price = State()
    enter_min_qty = State()
    enter_stock = State()
    choose_unit = State()
    enter_photo = State()


class AdminEditProductStates(StatesGroup):
    choose_product = State()
    choose_field = State()
    enter_value = State()


class AdminPriceStates(StatesGroup):
    enter_name = State()
    choose_product = State()
    enter_price = State()


class AdminStockIncomeStates(StatesGroup):
    choose_product = State()
    enter_quantity = State()
    enter_note = State()


class AdminStockWriteoffStates(StatesGroup):
    choose_product = State()
    enter_quantity = State()
    enter_note = State()


class AdminWinnerSettingStates(StatesGroup):
    enter_n = State()


class AdminExcelImportStates(StatesGroup):
    waiting_file = State()


class CheckoutStates(StatesGroup):
    waiting_comment = State()
    waiting_contact = State()
    waiting_location = State()
    confirm = State()


class AdminAddUnitStates(StatesGroup):
    enter_name = State()
    enter_short = State()


class AdminAddDiscountStates(StatesGroup):
    choose_product = State()
    enter_pct = State()
    enter_start = State()
    enter_end = State()


class AdminAddBonusStates(StatesGroup):
    choose_product = State()
    enter_buy_qty = State()
    choose_bonus_product = State()
    enter_bonus_qty = State()
