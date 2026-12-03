from datetime import datetime, date
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean,
    DateTime, Date, ForeignKey, UniqueConstraint, CheckConstraint, JSON
)
from sqlalchemy.orm import relationship
from backend.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # 'customer' or 'provider'
    location = Column(String(150), nullable=True)  # Default locality/address
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    provider_profile = relationship("Provider", back_populates="user", uselist=False, cascade="all, delete-orphan")
    service_requests = relationship("ServiceRequest", back_populates="customer", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="customer", foreign_keys="Booking.customer_id", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="customer", foreign_keys="Review.customer_id", cascade="all, delete-orphan")


class Provider(Base):
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    category = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=True)
    experience_years = Column(Integer, default=0, nullable=False)
    service_radius_km = Column(Float, default=15.0, nullable=False)
    starting_price = Column(Float, default=300.0, nullable=False)
    location = Column(String(150), nullable=False)  # e.g., 'Gandhi Nagar, Jammu'
    profile_image = Column(String(255), nullable=True)
    is_available = Column(Boolean, default=True, nullable=False)
    # Additive fields for extended categories, portfolio, and multi-day/outstation capabilities
    category_details = Column(JSON, default=dict, nullable=True)
    portfolio_images = Column(JSON, default=list, nullable=True)
    offers_multi_day = Column(Boolean, default=False, nullable=False)
    offers_outstation = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="provider_profile")
    provider_services = relationship("ProviderService", back_populates="provider", cascade="all, delete-orphan")
    bookings = relationship("Booking", back_populates="provider", foreign_keys="Booking.provider_id", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="provider", foreign_keys="Review.provider_id", cascade="all, delete-orphan")


class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    category = Column(String(100), nullable=False, index=True)
    service_name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    base_price = Column(Float, default=250.0, nullable=False)

    # Relationships
    provider_services = relationship("ProviderService", back_populates="service", cascade="all, delete-orphan")


class ProviderService(Base):
    __tablename__ = "provider_services"

    id = Column(Integer, primary_key=True, index=True)
    provider_id = Column(Integer, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="CASCADE"), nullable=False)
    custom_price = Column(Float, nullable=False)

    __table_args__ = (
        UniqueConstraint("provider_id", "service_id", name="uq_provider_service"),
    )

    # Relationships
    provider = relationship("Provider", back_populates="provider_services")
    service = relationship("Service", back_populates="provider_services")


class ServiceRequest(Base):
    __tablename__ = "service_requests"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    service_category = Column(String(100), nullable=False, index=True)
    subcategory = Column(String(150), nullable=True, index=True)
    problem_description = Column(Text, nullable=False)
    location = Column(String(255), nullable=False)  # Customer address/locality (No lat/long)
    preferred_date = Column(Date, nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    total_days = Column(Integer, default=1, nullable=False)
    request_details = Column(JSON, default=dict, nullable=True)
    budget = Column(Float, nullable=False)
    status = Column(String(50), default="Open", nullable=False)  # Open, Matched, Booked, Completed, Cancelled
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    customer = relationship("User", back_populates="service_requests")
    bookings = relationship("Booking", back_populates="service_request", cascade="all, delete-orphan")


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(Integer, primary_key=True, index=True)
    service_request_id = Column(Integer, ForeignKey("service_requests.id", ondelete="CASCADE"), nullable=False)
    customer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    provider_id = Column(Integer, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    subcategory = Column(String(150), nullable=True)
    booking_date = Column(Date, nullable=False)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    total_days = Column(Integer, default=1, nullable=False)
    agreed_price = Column(Float, nullable=False)
    status = Column(String(50), default="Pending", nullable=False)  # Pending, Accepted, Rejected, Cancelled, Completed
    notes = Column(Text, nullable=True)
    booking_details = Column(JSON, default=dict, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    service_request = relationship("ServiceRequest", back_populates="bookings")
    customer = relationship("User", back_populates="bookings", foreign_keys=[customer_id])
    provider = relationship("Provider", back_populates="bookings", foreign_keys=[provider_id])
    review = relationship("Review", back_populates="booking", uselist=False, cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    booking_id = Column(Integer, ForeignKey("bookings.id", ondelete="CASCADE"), unique=True, nullable=False)
    customer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    provider_id = Column(Integer, ForeignKey("providers.id", ondelete="CASCADE"), nullable=False)
    rating = Column(Integer, nullable=False)
    review_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("rating >= 1 AND rating <= 5", name="check_rating_range"),
    )

    # Relationships
    booking = relationship("Booking", back_populates="review")
    customer = relationship("User", back_populates="reviews", foreign_keys=[customer_id])
    provider = relationship("Provider", back_populates="reviews", foreign_keys=[provider_id])
