from datetime import datetime
import uuid
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


PublicRole = Literal["farmer", "raw_material_buyer", "manufacturer", "seller", "customer"]
AllRole = Literal["farmer", "raw_material_buyer", "manufacturer", "seller", "customer", "admin"]


class RequestOTPIn(BaseModel):
    phone: str = Field(..., min_length=8, max_length=20, examples=["+919840000101"])


class RequestOTPOut(BaseModel):
    phone: str
    provider: str
    expires_in_seconds: int
    is_demo_fallback: bool
    dev_otp_preview: str | None = None
    message: str


class VerifyOTPIn(BaseModel):
    phone: str = Field(..., min_length=8, max_length=20)
    code: str = Field(..., min_length=4, max_length=10)
    role: PublicRole | None = None


class DemoLoginIn(BaseModel):
    phone: str = Field(..., min_length=8, max_length=20)


class RefreshTokenIn(BaseModel):
    refresh_token: str = Field(..., min_length=16)


class AdminBootstrapIn(BaseModel):
    phone: str = Field(..., min_length=8, max_length=20)
    bootstrap_secret: str = Field(..., min_length=8)
    full_name: str = Field(default="Platform Admin", min_length=2, max_length=120)


class UserProfileOut(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    business_name: str | None = None
    gst_number: str | None = None
    business_category: str | None = None
    contact_person: str | None = None
    village: str | None = None
    district: str | None = None
    state: str
    farm_details: str | None = None
    farm_size: str | None = None
    main_crops: str | None = None
    bank_details_json: dict | None = None
    profile_image: str | None = None
    address: str | None = None
    verification_status: str
    rejection_reason: str | None = None
    preferred_language: str


class UserWithProfileOut(ORMModel):
    id: uuid.UUID
    phone: str
    role: str
    is_active: bool
    is_verified: bool
    is_demo: bool
    created_at: datetime
    profile: UserProfileOut | None = None


class TokenPairOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserWithProfileOut
    is_new_user: bool = False


class ProfileUpdateIn(BaseModel):
    full_name: str | None = Field(default=None, max_length=120)
    business_name: str | None = Field(default=None, max_length=160)
    gst_number: str | None = Field(default=None, max_length=32)
    business_category: str | None = Field(default=None, max_length=80)
    contact_person: str | None = Field(default=None, max_length=120)
    village: str | None = Field(default=None, max_length=120)
    district: str | None = Field(default=None, max_length=120)
    state: str | None = Field(default=None, max_length=80)
    farm_details: str | None = None
    farm_size: str | None = Field(default=None, max_length=64)
    main_crops: str | None = Field(default=None, max_length=255)
    bank_details_json: dict | None = None
    address: str | None = None
    preferred_language: Literal["ta", "en"] | None = None
    submit_for_verification: bool = False


class RoleSelectIn(BaseModel):
    role: PublicRole


class VerificationDocOut(ORMModel):
    id: uuid.UUID
    user_id: uuid.UUID
    document_type: str
    storage_key: str
    status: str
    review_notes: str | None = None
    reviewed_by: uuid.UUID | None = None
    reviewed_at: datetime | None = None
    created_at: datetime


class VerificationReviewIn(BaseModel):
    decision: Literal["verified", "rejected"]
    review_notes: str | None = None
