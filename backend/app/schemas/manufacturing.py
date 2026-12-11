from datetime import date, datetime
from decimal import Decimal
import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class InventoryLotOut(ORMModel):
    id: uuid.UUID
    manufacturer_id: uuid.UUID
    source_order_id: uuid.UUID
    material_category_id: uuid.UUID
    lot_code: str
    initial_quantity: Decimal
    available_quantity: Decimal
    unit: str
    received_at: datetime
    category_name_en: str | None = None
    category_name_ta: str | None = None


class BatchConsumptionItemIn(BaseModel):
    inventory_lot_id: uuid.UUID
    consumed_quantity: Decimal = Field(..., gt=0)


class ProductionBatchCreateIn(BaseModel):
    production_date: date
    output_description: str = Field(..., min_length=3, max_length=1000)
    output_quantity: Decimal = Field(..., gt=0)
    waste_quantity: Decimal = Field(default=Decimal("0.00"), ge=0)
    image_key: str | None = None
    consumptions: list[BatchConsumptionItemIn] = Field(..., min_length=1)


class BatchConsumptionOut(ORMModel):
    id: uuid.UUID
    inventory_lot_id: uuid.UUID
    consumed_quantity: Decimal


class ProductionBatchOut(ORMModel):
    id: uuid.UUID
    manufacturer_id: uuid.UUID
    batch_number: str
    production_date: date
    output_description: str
    output_quantity: Decimal
    waste_quantity: Decimal
    image_key: str | None = None
    status: str
    created_at: datetime
    consumptions: list[BatchConsumptionOut] = Field(default_factory=list)


class FinishedProductCreateIn(BaseModel):
    batch_id: uuid.UUID
    seller_id: uuid.UUID | None = None
    name: str = Field(..., min_length=3, max_length=180)
    name_ta: str = Field(default="", max_length=180)
    description: str = Field(default="", max_length=2000)
    category: str = Field(..., min_length=2, max_length=80)
    price: Decimal = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    eco_impact_score: int = Field(default=85, ge=0, le=100)
    image_keys: list[str] = Field(default_factory=list)


class FinishedProductUpdateIn(BaseModel):
    name: str | None = None
    name_ta: str | None = None
    description: str | None = None
    category: str | None = None
    price: Decimal | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    status: Literal["draft", "active", "out_of_stock", "archived"] | None = None


class ProductImageOut(ORMModel):
    id: uuid.UUID
    storage_key: str
    thumbnail_key: str | None = None


class FinishedProductOut(ORMModel):
    id: uuid.UUID
    manufacturer_id: uuid.UUID
    seller_id: uuid.UUID
    batch_id: uuid.UUID
    name: str
    name_ta: str
    description: str
    category: str
    price: Decimal
    stock: int
    rating: Decimal
    eco_impact_score: int
    status: str
    created_at: datetime
    batch_number: str | None = None
    manufacturer_name: str | None = None
    seller_name: str | None = None
    verified_origin: bool = True
    images: list[ProductImageOut] = Field(default_factory=list)


class CartItemAddIn(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(default=1, gt=0, le=500)


class CartItemUpdateIn(BaseModel):
    quantity: int = Field(..., ge=0, le=500)


class CartItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    product_name_ta: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal
    stock_available: int
    image_url: str | None = None


class CartOut(BaseModel):
    items: list[CartItemOut]
    subtotal: Decimal
    shipping_estimate: Decimal
    total: Decimal


class CheckoutIn(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=8, max_length=20)
    address_line: str = Field(..., min_length=5, max_length=300)
    city: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    pincode: str = Field(..., min_length=6, max_length=10)


class CheckoutOrderOut(BaseModel):
    order_id: uuid.UUID
    order_number: str
    subtotal: Decimal
    shipping_amount: Decimal
    total_amount: Decimal
    payment_status: str
    order_status: str
    razorpay_order_id: str
    razorpay_key_id: str
    amount_paise: int
    currency: str
    is_demo_mode: bool
    payment_message: str


class PaymentVerifyIn(BaseModel):
    order_id: uuid.UUID
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class PaymentVerifyOut(BaseModel):
    order_id: uuid.UUID
    order_number: str
    payment_status: str
    order_status: str
    signature_verified: bool
    is_demo_mode: bool
    message: str


class CustomerOrderItemOut(BaseModel):
    id: uuid.UUID
    product_id: uuid.UUID
    product_name: str
    quantity: int
    unit_price: Decimal
    batch_id: uuid.UUID


class CustomerOrderOut(ORMModel):
    id: uuid.UUID
    order_number: str
    subtotal: Decimal
    shipping_amount: Decimal
    total_amount: Decimal
    payment_status: str
    order_status: str
    delivery_address_json: dict
    created_at: datetime
    items: list[CustomerOrderItemOut] = Field(default_factory=list)


class TraceabilityStepOut(BaseModel):
    step: str
    title_en: str
    title_ta: str
    date: datetime
    location: str
    organization: str
    batch_number: str | None = None
    quantity_info: str | None = None
    verified: bool = True
    metadata: dict = Field(default_factory=dict)


class TraceabilityJourneyOut(BaseModel):
    batch_id: uuid.UUID
    batch_number: str
    product_id: uuid.UUID | None = None
    product_name: str | None = None
    product_name_ta: str | None = None
    eco_impact_score: int | None = None
    qr_payload: str
    steps: list[TraceabilityStepOut]
