from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime, date
import email_validator

# Disable DNS deliverability check to prevent network hang in offline / sandbox environments
email_validator.CHECK_DELIVERABILITY = False


# ================= User Schemas =================
class UserBase(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=20)
    role: str = Field(..., pattern="^(customer|provider)$")
    location: Optional[str] = Field(None, max_length=150)


class UserRegister(UserBase):
    password: str = Field(..., min_length=6)
    confirm_password: str

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v, info):
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("Passwords do not match")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=100)
    phone: Optional[str] = Field(None, min_length=7, max_length=20)
    location: Optional[str] = Field(None, max_length=150)


class ChangePassword(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=6)
    confirm_new_password: str

    @field_validator("confirm_new_password")
    @classmethod
    def passwords_match(cls, v, info):
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("New passwords do not match")
        return v


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: str
    role: str
    location: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user: UserOut


class TokenData(BaseModel):
    user_id: Optional[int] = None
    role: Optional[str] = None


# ================= Provider Schemas =================
class ProviderCreate(BaseModel):
    category: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    experience_years: int = Field(0, ge=0, le=60)
    service_radius_km: float = Field(15.0, gt=0, le=100)
    starting_price: float = Field(300.0, gt=0)
    location: str = Field(..., min_length=2, max_length=150)
    profile_image: Optional[str] = None
    is_available: bool = True
    category_details: Optional[Dict[str, Any]] = None
    portfolio_images: Optional[List[str]] = None
    offers_multi_day: bool = False
    offers_outstation: bool = False
    service_ids: Optional[List[int]] = None


class ProviderUpdate(BaseModel):
    category: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = None
    experience_years: Optional[int] = Field(None, ge=0, le=60)
    service_radius_km: Optional[float] = Field(None, gt=0, le=100)
    starting_price: Optional[float] = Field(None, gt=0)
    location: Optional[str] = Field(None, min_length=2, max_length=150)
    profile_image: Optional[str] = None
    is_available: Optional[bool] = None
    category_details: Optional[Dict[str, Any]] = None
    portfolio_images: Optional[List[str]] = None
    offers_multi_day: Optional[bool] = None
    offers_outstation: Optional[bool] = None
    service_ids: Optional[List[int]] = None


class ProviderAvailabilityUpdate(BaseModel):
    is_available: bool


class ProviderServiceSummary(BaseModel):
    id: int
    service_id: int
    service_name: str
    custom_price: float


class ProviderOut(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: EmailStr
    phone: str
    category: str
    description: Optional[str] = None
    experience_years: int
    service_radius_km: float
    starting_price: float
    location: str
    profile_image: Optional[str] = None
    is_available: bool
    category_details: Dict[str, Any] = Field(default_factory=dict)
    portfolio_images: List[str] = Field(default_factory=list)
    offers_multi_day: bool = False
    offers_outstation: bool = False
    offered_services: List[ProviderServiceSummary] = Field(default_factory=list)
    average_rating: float = 0.0
    review_count: int = 0
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================= Service Schemas =================
class ServiceOut(BaseModel):
    id: int
    category: str
    service_name: str
    description: Optional[str] = None
    base_price: float

    model_config = ConfigDict(from_attributes=True)


class ProviderServiceCreate(BaseModel):
    service_id: int
    custom_price: float = Field(..., gt=0)


class ProviderServiceUpdate(BaseModel):
    custom_price: float = Field(..., gt=0)


class ProviderServiceOut(BaseModel):
    id: int
    provider_id: int
    service_id: int
    service_name: str
    category: str
    description: Optional[str] = None
    custom_price: float
    base_price: float

    model_config = ConfigDict(from_attributes=True)


# ================= Service Request Schemas =================
class ServiceRequestCreate(BaseModel):
    service_category: str = Field(..., min_length=2, max_length=100)
    subcategory: Optional[str] = Field(None, max_length=150)
    problem_description: str = Field(..., min_length=10)
    location: str = Field(..., min_length=3, max_length=255)
    preferred_date: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_days: Optional[int] = Field(1, ge=1, le=90)
    request_details: Optional[Dict[str, Any]] = None
    budget: float = Field(..., gt=0)


class ServiceRequestOut(BaseModel):
    id: int
    customer_id: int
    customer_name: str
    customer_phone: str
    service_category: str
    subcategory: Optional[str] = None
    problem_description: str
    location: str
    preferred_date: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_days: int = 1
    request_details: Dict[str, Any] = Field(default_factory=dict)
    budget: float
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================= Intelligent Matching Schemas =================
class ScoreBreakdown(BaseModel):
    service_score: float  # out of 40
    location_score: float  # out of 25
    budget_score: float  # out of 20
    experience_score: float  # out of 10
    rating_score: float  # out of 5
    total_score: float  # out of 100
    relevance_notes: List[str]


class MatchedServiceItem(BaseModel):
    service_name: str
    custom_price: float


class ProviderMatchOut(BaseModel):
    provider_id: int
    user_id: int
    full_name: str
    category: str
    description: Optional[str] = None
    experience_years: int
    starting_price: float
    location: str
    profile_image: Optional[str] = None
    is_available: bool
    offers_multi_day: bool = False
    offers_outstation: bool = False
    category_details: Dict[str, Any] = Field(default_factory=dict)
    portfolio_images: List[str] = Field(default_factory=list)
    average_rating: float
    review_count: int
    match_score: float
    breakdown: ScoreBreakdown
    offered_services: List[MatchedServiceItem]


class MatchingResponse(BaseModel):
    request_id: int
    service_category: str
    subcategory: Optional[str] = None
    total_days: int = 1
    budget: float
    customer_location: str
    total_matches: int
    matches: List[ProviderMatchOut]


# ================= Booking Schemas =================
class BookingCreate(BaseModel):
    service_request_id: int
    provider_id: int
    subcategory: Optional[str] = Field(None, max_length=150)
    booking_date: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_days: Optional[int] = Field(1, ge=1, le=90)
    agreed_price: float = Field(..., gt=0)
    notes: Optional[str] = None
    booking_details: Optional[Dict[str, Any]] = None


class BookingStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(Accepted|Rejected|Cancelled|Completed)$")


class BookingOut(BaseModel):
    id: int
    service_request_id: int
    customer_id: int
    customer_name: str
    customer_phone: str
    customer_email: str
    provider_id: int
    provider_name: str
    provider_phone: str
    provider_email: str
    category: str
    subcategory: Optional[str] = None
    booking_date: date
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    total_days: int = 1
    agreed_price: float
    status: str
    notes: Optional[str] = None
    booking_details: Dict[str, Any] = Field(default_factory=dict)
    problem_description: str
    location: str
    created_at: datetime
    updated_at: datetime
    has_review: bool = False

    model_config = ConfigDict(from_attributes=True)


# ================= Review Schemas =================
class ReviewCreate(BaseModel):
    booking_id: int
    rating: int = Field(..., ge=1, le=5)
    review_text: str = Field(..., min_length=5, max_length=1000)


class ReviewOut(BaseModel):
    id: int
    booking_id: int
    customer_id: int
    customer_name: str
    provider_id: int
    rating: int
    review_text: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ProviderReviewSummary(BaseModel):
    provider_id: int
    provider_name: str
    average_rating: float
    total_reviews: int
    reviews: List[ReviewOut]
