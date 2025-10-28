from pydantic import BaseModel
from typing import Optional, Dict, Any, List


class CustomerInfo(BaseModel):
    customer_id: str
    name: Optional[str] = None
    verified: Optional[bool] = False


class TicketInfo(BaseModel):
    reservation_id: Optional[str] = None
    restaurant_id: Optional[str] = None


class PaymentInfo(BaseModel):
    payment_id: Optional[str] = None
    amount: float
    currency: str = "USD"


class OrderItem(BaseModel):
    name: str
    price: float
    quantity: Optional[int] = 1


class OrderRequest(BaseModel):
    order_id: str
    customer: CustomerInfo
    restaurant_id: str
    items: List[OrderItem]
    amount: float
    # use this field to simulate failures during testing: 'consumer', 'restaurant', 'accounting'
    simulate_failure: Optional[str] = None


class StepResult(BaseModel):
    success: bool
    detail: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


class CompensationRequest(BaseModel):
    saga_id: str
    reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
