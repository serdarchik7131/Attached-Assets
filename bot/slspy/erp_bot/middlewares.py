from __future__ import annotations

from aiogram import BaseMiddleware

from .config import config
from .database.models import User as LocalUser, UserRole
from .database.repository import UserRepo
from .database.engine import async_session


class DbSessionMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        session = async_session()
        data["session"] = session
        try:
            return await handler(event, data)
        finally:
            await session.close()


class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        session = data.get("session")
        from_user = data.get("event_from_user") or getattr(event, "from_user", None)
        if from_user is None:
            data["db_user"] = LocalUser(telegram_id=0, full_name="Unknown")
            return await handler(event, data)

        repo = UserRepo(session)
        user = await repo.get_or_create(
            telegram_id=from_user.id,
            full_name=getattr(from_user, "full_name", "Unknown"),
            username=getattr(from_user, "username", None),
        )
        if config.is_admin(from_user.id, getattr(from_user, "username", None)):
            await repo.set_role(user.telegram_id, UserRole.ADMIN)
            user.role = UserRole.ADMIN
            user.is_registered = True
        data["db_user"] = user
        return await handler(event, data)
