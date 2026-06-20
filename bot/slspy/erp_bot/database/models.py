from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class UserRole(str, Enum):
    CLIENT = "client"
    ADMIN = "admin"


@dataclass
class User:
    telegram_id: int
    full_name: str
    username: str | None = None
    phone: str | None = None
    is_registered: bool = False
    role: UserRole = UserRole.CLIENT
    is_winner: bool = False

    @property
    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    @property
    def id(self) -> int:
        return self.telegram_id


class OrderStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    CANCELLED = "cancelled"
    DELIVERED = "delivered"


@dataclass
class Unit:
    id: int
    name: str
    short_name: str


@dataclass
class Category:
    id: int
    name: str
    is_active: bool = True


@dataclass
class Product:
    id: int
    category_id: int
    name: str
    price: float
    min_order_qty: int = 1
    stock: float = 0.0
    photo_file_id: str | None = None
    is_active: bool = True
    description: str | None = None
    unit_id: int | None = None


@dataclass
class CartItem:
    user_id: int
    product_id: int
    quantity: int


@dataclass
class OrderItem:
    product_name: str
    quantity: int
    unit_price: float


@dataclass
class Order:
    id: int
    order_number: int
    user_id: int
    total_amount: float
    status: OrderStatus = OrderStatus.PENDING
    comment: str | None = None
    contact_phone: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    items: list[OrderItem] = field(default_factory=list)
    user: User | None = None


@dataclass
class StockOperation:
    id: int
    product_id: int
    operation_type: str
    quantity: float
    note: str | None
    performed_by: int | None
    created_at: datetime = field(default_factory=datetime.utcnow)


class PromoType(str, Enum):
    DISCOUNT = "discount"
    BONUS = "bonus"


@dataclass
class Promotion:
    id: int
    promo_type: PromoType
    product_id: int
    discount_pct: float | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    buy_qty: int | None = None
    bonus_product_id: int | None = None
    bonus_qty: int | None = None
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Setting:
    key: str
    value: Any
