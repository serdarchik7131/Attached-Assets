import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from common import router as common_router
from catalog import router as catalog_router
from checkout import router as checkout_router
from admin import router as admin_router
from excel_hub import router as excel_router
from promotions import router as promotions_router
from search import router as search_router


def register_all_handlers(dp):
    dp.include_router(common_router)
    dp.include_router(catalog_router)
    dp.include_router(checkout_router)
    dp.include_router(admin_router)
    dp.include_router(excel_router)
    dp.include_router(promotions_router)
    # search oxirgi ro'yxatdan o'tishi kerak — boshqa handlerlar ushlamagan matni tutadi
    dp.include_router(search_router)
