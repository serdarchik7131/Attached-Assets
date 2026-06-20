import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "env", override=True)

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN") or os.getenv("BOT_TOKEN", "")
MIN_ORDER_TOTAL = float(os.getenv("MIN_ORDER_TOTAL", "0")) if os.getenv("MIN_ORDER_TOTAL") else 0.0


def _parse_admin_entries(raw: str | None) -> tuple[list[int], list[str]]:
    if not raw:
        return [], []

    ids: list[int] = []
    usernames: list[str] = []
    for part in raw.replace(";", ",").split(","):
        token = part.strip()
        if not token:
            continue
        token = token.lstrip("@")
        if token.isdigit():
            ids.append(int(token))
        else:
            usernames.append(token.lower())
    return ids, usernames


ADMIN_IDS, ADMIN_USERNAMES = _parse_admin_entries(os.getenv("ADMIN_IDS"))


class _Config:
    BOT_TOKEN = BOT_TOKEN
    ADMIN_IDS = ADMIN_IDS
    ADMIN_USERNAMES = ADMIN_USERNAMES
    MIN_ORDER_TOTAL = MIN_ORDER_TOTAL

    def is_admin(self, user_id: int | None, username: str | None = None) -> bool:
        if user_id is not None and user_id in self.ADMIN_IDS:
            return True
        if username:
            return username.lstrip("@").lower() in self.ADMIN_USERNAMES
        return False


config = _Config()
