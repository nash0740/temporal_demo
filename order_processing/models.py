from dataclasses import dataclass
from enum import Enum
from typing import Optional


class OrderStatus(str, Enum):
    RECEIVED = "RECEIVED"
    VALIDATING = "VALIDATING"
    CHARGING = "CHARGING"
    SHIPPING = "SHIPPING"
    NOTIFYING = "NOTIFYING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    FAILED = "FAILED"


@dataclass
class OrderInput:
    order_id: str
    customer_email: str
    items: list[str]
    total_amount: float
    shipping_address: str


@dataclass
class OrderResult:
    order_id: str
    status: OrderStatus
    tracking_number: Optional[str] = None
    failure_reason: Optional[str] = None
