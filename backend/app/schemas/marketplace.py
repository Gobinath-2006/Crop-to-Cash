from datetime import date, datetime
from decimal import Decimal
import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class MaterialCategoryOut(ORMModel):
    id: uuid.UUID
    category_key: str
    name_en: str
    name_ta: str
    description_en: str
    description_ta: str
    possible_uses_json: list[str]
    quality_tips_en: str
    quality_tips_ta: str
    image_url: str
    indicative_min_price: Decimal
    indicative_max_price: Decimal
    is_active: bool


class MatchedBuyerOut(BaseModel):
    buyer_id: uuid.UUID
    business_name: str
    district: str
    category: str | None = None
    is_verified: bool


class ScanResponseOut(BaseModel):
    scan_id: uuid.UUID
    category_id: uuid.UUID
    material_key: str
    name_en: str
    name_ta: str
    confidence: float
    low_confidence_warning: bool
    image_url: str
    possible_uses: list[str]
    estimated_min_price_per_kg: Decimal
    estimated_max_price_per_kg: Decimal
    quality_suggestion: str
    matched_buyers: list[MatchedBuyerOut]
    recommendation_disclaimer: str
    recommendation_disclaimer_ta: str
    is_demo_fallback: bool
    fallback_reason: str | None = None


class ListingCreateIn(BaseModel):
    category_id: uuid.UUID
    ai_scan_id: uuid.UUID | None = None
    title: str = Field(..., min_length=3, max_length=180)
    description: str = Field(default="", max_length=2000)
    quantity: Decimal = Field(..., gt=0)
    unit: str = Field(default="kg", max_length=24)
    expected_price: Decimal = Field(..., ge=0)
    quality: str = Field(default="Grade A", max_length=48)
    village: str = Field(..., min_length=2, max_length=120)
    district: str = Field(..., min_length=2, max_length=120)
    availability_date: date
    status: Literal["draft", "active"] = "active"
    image_keys: list[str] = Field(default_factory=list)


class ListingUpdateIn(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=180)
    description: str | None = None
    quantity: Decimal | None = Field(default=None, gt=0)
    expected_price: Decimal | None = Field(default=None, ge=0)
    quality: str | None = None
    village: str | None = None
    district: str | None = None
    availability_date: date | None = None
    status: Literal["draft", "active", "archived"] | None = None


class ListingImageOut(ORMModel):
    id: uuid.UUID
    storage_key: str
    thumbnail_key: str | None = None


class ListingOut(ORMModel):
    id: uuid.UUID
    farmer_id: uuid.UUID
    category_id: uuid.UUID
    ai_scan_id: uuid.UUID | None = None
    title: str
    description: str
    quantity: Decimal
    available_quantity: Decimal
    unit: str
    expected_price: Decimal
    quality: str
    village: str
    district: str
    availability_date: date
    status: str
    created_at: datetime
    category_key: str | None = None
    category_name_en: str | None = None
    category_name_ta: str | None = None
    farmer_name: str | None = None
    farmer_verified: bool = False
    images: list[ListingImageOut] = Field(default_factory=list)


class EnquiryCreateIn(BaseModel):
    listing_id: uuid.UUID
    message: str = Field(..., min_length=3, max_length=1000)


class EnquiryOut(ORMModel):
    id: uuid.UUID
    listing_id: uuid.UUID
    buyer_id: uuid.UUID
    message: str
    reply_message: str | None = None
    status: str
    created_at: datetime


class QuotationCreateIn(BaseModel):
    listing_id: uuid.UUID
    quantity: Decimal = Field(..., gt=0)
    proposed_price: Decimal = Field(..., gt=0)
    notes: str | None = Field(default=None, max_length=1000)


class QuotationOut(ORMModel):
    id: uuid.UUID
    listing_id: uuid.UUID
    buyer_id: uuid.UUID
    farmer_id: uuid.UUID
    quantity: Decimal
    proposed_price: Decimal
    notes: str | None = None
    status: str
    expires_at: datetime | None = None
    created_at: datetime
    listing_title: str | None = None
    buyer_name: str | None = None
    farmer_name: str | None = None


class RawOrderStatusUpdateIn(BaseModel):
    order_status: Literal[
        "processing",
        "ready_for_pickup",
        "shipped",
        "delivered",
        "cancelled",
    ]


class RawMaterialOrderOut(ORMModel):
    id: uuid.UUID
    quotation_id: uuid.UUID
    listing_id: uuid.UUID
    buyer_id: uuid.UUID
    farmer_id: uuid.UUID
    quantity: Decimal
    unit_price: Decimal
    total_amount: Decimal
    order_status: str
    created_at: datetime
    updated_at: datetime
    listing_title: str | None = None
    buyer_name: str | None = None
    farmer_name: str | None = None
