from typing import List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Booking, ServiceRequest, Provider, User, Review
from backend.schemas import BookingCreate, BookingStatusUpdate, BookingOut
from backend.auth import get_current_user

router = APIRouter(prefix="/bookings", tags=["Booking Management"])


def build_booking_out(booking: Booking, db: Session) -> BookingOut:
    has_rev = db.query(Review).filter(Review.booking_id == booking.id).first() is not None
    req = booking.service_request
    return BookingOut(
        id=booking.id,
        service_request_id=booking.service_request_id,
        customer_id=booking.customer_id,
        customer_name=booking.customer.full_name,
        customer_phone=booking.customer.phone,
        customer_email=booking.customer.email,
        provider_id=booking.provider_id,
        provider_name=booking.provider.user.full_name,
        provider_phone=booking.provider.user.phone,
        provider_email=booking.provider.user.email,
        category=booking.provider.category,
        subcategory=booking.subcategory or (req.subcategory if req else None),
        booking_date=booking.booking_date,
        start_date=booking.start_date or booking.booking_date,
        end_date=booking.end_date or booking.booking_date,
        total_days=booking.total_days or (req.total_days if req else 1) or 1,
        agreed_price=booking.agreed_price,
        status=booking.status,
        notes=booking.notes,
        booking_details=booking.booking_details or (req.request_details if req else {}) or {},
        problem_description=req.problem_description if req else "",
        location=req.location if req else "",
        created_at=booking.created_at,
        updated_at=booking.updated_at,
        has_review=has_rev
    )


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(
    b_in: BookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Creates a new service booking (single-day or multi-day) linking customer, service request, and selected provider."""
    if current_user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only registered customers can create a booking."
        )

    # Validate service request
    req = db.query(ServiceRequest).filter(ServiceRequest.id == b_in.service_request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service request not found.")

    if req.customer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only book for your own service requests.")

    # Validate provider
    provider = db.query(Provider).filter(Provider.id == b_in.provider_id).first()
    if not provider:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected provider not found.")

    if not provider.is_available:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provider is currently unavailable.")

    # Check for duplicate pending/accepted booking on same request
    existing_active = (
        db.query(Booking)
        .filter(
            Booking.service_request_id == b_in.service_request_id,
            Booking.provider_id == b_in.provider_id,
            Booking.status.in_(["Pending", "Accepted"])
        )
        .first()
    )
    if existing_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An active booking already exists with this provider for this request."
        )

    start_d: date = b_in.start_date or req.start_date or b_in.booking_date
    end_d: date = b_in.end_date or req.end_date or start_d
    if end_d < start_d:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End date cannot be earlier than start date."
        )
    computed_days = (end_d - start_d).days + 1
    total_days = b_in.total_days if (b_in.total_days and b_in.total_days > computed_days) else computed_days
    if req.total_days and req.total_days > total_days and not b_in.end_date:
        total_days = req.total_days

    merged_details = {**(req.request_details or {}), **(b_in.booking_details or {})}

    booking = Booking(
        service_request_id=b_in.service_request_id,
        customer_id=current_user.id,
        provider_id=provider.id,
        subcategory=b_in.subcategory or req.subcategory,
        booking_date=b_in.booking_date,
        start_date=start_d,
        end_date=end_d,
        total_days=total_days,
        agreed_price=b_in.agreed_price,
        status="Pending",
        notes=b_in.notes,
        booking_details=merged_details
    )
    db.add(booking)
    req.status = "Booked"
    db.commit()
    db.refresh(booking)

    return build_booking_out(booking, db)


@router.get("/my", response_model=List[BookingOut])
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves all bookings for the authenticated customer or service provider."""
    if current_user.role == "customer":
        bookings = (
            db.query(Booking)
            .filter(Booking.customer_id == current_user.id)
            .order_by(Booking.created_at.desc())
            .all()
        )
    elif current_user.role == "provider":
        provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
        if not provider:
            return []
        bookings = (
            db.query(Booking)
            .filter(Booking.provider_id == provider.id)
            .order_by(Booking.created_at.desc())
            .all()
        )
    else:
        bookings = []

    return [build_booking_out(b, db) for b in bookings]


@router.get("/{booking_id}", response_model=BookingOut)
def get_booking_details(
    booking_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves single booking details with strict user ownership validation."""
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    # Verify authorization
    is_customer = booking.customer_id == current_user.id
    is_provider = booking.provider.user_id == current_user.id
    if not (is_customer or is_provider):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized to view this booking.")

    return build_booking_out(booking, db)


@router.put("/{booking_id}/status", response_model=BookingOut)
def update_booking_status(
    booking_id: int,
    status_update: BookingStatusUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Manages booking status transitions:
    - Customer can cancel if Pending or Accepted.
    - Provider can Accept or Reject if Pending.
    - Provider can Mark Completed if Accepted.
    """
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    new_status = status_update.status
    is_customer = booking.customer_id == current_user.id
    is_provider = booking.provider.user_id == current_user.id

    if not (is_customer or is_provider):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Unauthorized to modify this booking.")

    # Status transition rules
    if new_status == "Cancelled":
        if not is_customer:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the customer can cancel this booking.")
        if booking.status in ["Completed", "Cancelled", "Rejected"]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot cancel a booking that is already {booking.status}.")
        booking.status = "Cancelled"

    elif new_status == "Accepted":
        if not is_provider:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the assigned service provider can accept this booking.")
        if booking.status != "Pending":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot accept a booking that is currently {booking.status}.")
        booking.status = "Accepted"

    elif new_status == "Rejected":
        if not is_provider:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the assigned service provider can reject this booking.")
        if booking.status != "Pending":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot reject a booking that is currently {booking.status}.")
        booking.status = "Rejected"

    elif new_status == "Completed":
        if not is_provider:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only the assigned service provider can mark this booking as completed.")
        if booking.status != "Accepted":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only Accepted bookings can be marked as Completed.")
        booking.status = "Completed"
        if booking.service_request:
            booking.service_request.status = "Completed"

    booking.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(booking)

    return build_booking_out(booking, db)
