"""
Umumiy handlerlar: /start, ro'yxatdan o'tish.
"""
from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from erp_bot.config import config
from erp_bot.database.models import User, UserRole
from erp_bot.database.repository import UserRepo
from erp_bot.keyboards.keyboards import (
    kb_main_menu,
    kb_request_contact,
)
from erp_bot.states.states import RegistrationStates

router = Router()


def _normalize_phone(text: str) -> str | None:
    phone = "+" + "".join(ch for ch in text if ch.isdigit())
    if 8 <= len(phone) - 1 <= 15:
        return phone
    return None



@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db_user: User, session):
    await state.clear()

    if db_user.is_registered:
        is_admin = db_user.is_admin
        await message.answer(
            f"👋 Xush kelibsiz, <b>{db_user.full_name}</b>!\n"
            f"Quyidagi menyudan foydalaning:",
            reply_markup=kb_main_menu(is_admin=is_admin),
        )
        return

    await message.answer(
        f"👋 Salom, <b>{message.from_user.full_name}</b>!\n\n"
        "Botdan foydalanish uchun ro'yxatdan o'ting.\n"
        "📱 Telefon raqamingizni yuboring:",
        reply_markup=kb_request_contact(),
    )
    await state.set_state(RegistrationStates.waiting_phone)


@router.message(RegistrationStates.waiting_phone, F.contact)
async def reg_contact(message: Message, state: FSMContext, db_user: User, session):
    phone = message.contact.phone_number
    repo = UserRepo(session)
    await repo.update_registration(message.from_user.id, phone)

    # Admin bo'lsa rolini belgilaymiz
    if config.is_admin(message.from_user.id, message.from_user.username):
        await repo.set_role(message.from_user.id, UserRole.ADMIN)

    is_admin = db_user.is_admin
    await state.clear()
    await message.answer(
        "✅ <b>Muvaffaqiyatli ro'yxatdan o'tdingiz!</b>\n\n"
        "Endi botdan to'liq foydalanishingiz mumkin.",
        reply_markup=kb_main_menu(is_admin=is_admin),
    )


@router.message(RegistrationStates.waiting_phone, F.text)
async def reg_contact_text(message: Message, state: FSMContext, db_user: User, session):
    phone = _normalize_phone(message.text)
    if not phone:
        return await reg_wrong_contact(message)

    repo = UserRepo(session)
    await repo.update_registration(message.from_user.id, phone)
    if config.is_admin(message.from_user.id, message.from_user.username):
        await repo.set_role(message.from_user.id, UserRole.ADMIN)

    is_admin = db_user.is_admin
    await state.clear()
    await message.answer(
        "✅ <b>Muvaffaqiyatli ro'yxatdan o'tdingiz!</b>\n\n"
        "Endi botdan to'liq foydalanishingiz mumkin.",
        reply_markup=kb_main_menu(is_admin=is_admin),
    )


@router.message(RegistrationStates.waiting_phone)
async def reg_wrong_contact(message: Message):
    await message.answer(
        "⚠️ Iltimos, pastdagi tugma orqali telefon raqamingizni yuboring.",
        reply_markup=kb_request_contact(),
    )


@router.message(F.text == "❌ Bekor qilish")
async def cancel_any(message: Message, state: FSMContext, db_user: User):
    await state.clear()
    is_admin = db_user.is_admin
    await message.answer(
        "❌ Bekor qilindi.",
        reply_markup=kb_main_menu(is_admin=is_admin),
    )


@router.message(F.text == "👤 Profil")
async def show_profile(message: Message, db_user: User):
    role_text = "👑 Admin" if db_user.is_admin else "👤 Klient"
    winner_text = "\n🏆 <b>Siz g'olibsiz!</b>" if db_user.is_winner else ""
    await message.answer(
        f"<b>Sizning profilingiz</b>\n\n"
        f"👤 Ism: {db_user.full_name}\n"
        f"📱 Telefon: {db_user.phone or 'Kiritilmagan'}\n"
        f"🎭 Rol: {role_text}"
        f"{winner_text}"
    )


@router.message(F.text == "7131")
async def secret_admin_code(message: Message, db_user: User, session):
    """Yashirin kod: ro'yxatdan o'tgan foydalanuvchini adminga aylantiradi."""
    # Ro'yxatdan o'tmagan bo'lsa — e'tibor bermaymiz
    if not db_user.is_registered:
        return

    # Allaqachon admin bo'lsa — jim o'tamiz
    if db_user.is_admin:
        return

    repo = UserRepo(session)
    await repo.set_role(message.from_user.id, UserRole.ADMIN)
    db_user.role = UserRole.ADMIN

    await message.answer(
        "✅ Tabriklaymiz! Siz admin paneliga kirish huquqiga egasiz.",
        reply_markup=kb_main_menu(is_admin=True),
    )
