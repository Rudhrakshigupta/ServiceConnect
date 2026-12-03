from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models import Review, Booking, Provider, User
from backend.schemas import ReviewCreate, ReviewOut, ProviderReviewSummary
from backend.auth import require_customer, get_current_user

router = APIRouter(prefix="/reviews", tags=["Reviews & Ratings"])


def build_review_out(rev: Review) -> ReviewOut:
    return ReviewOut(
        id=rev.id,
        booking_id=rev.booking_id,
        customer_id=rev.customer_id,
        customer_name=rev.customer.full_name,
        provider_id=rev.provider_id,
        rating=rev.rating,
        review_text=rev.review_text,
        created_at=rev.created_at
    )


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    rev_in: ReviewCreate,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    """Submits a rating (1-5 stars) and review for a completed booking."""
    booking = db.query(Booking).filter(Booking.id == rev_in.booking_id).first()
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found.")

    # Validate that current customer owns this booking
    if booking.customer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only review bookings associated with your customer account."
        )

    # Validate that booking is marked Completed
    if booking.status != "Completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reviews can only be submitted after the service booking has been marked as Completed."
        )

    # Check for existing review (prevent duplicates)
    existing_rev = db.query(Review).filter(Review.booking_id == booking.id).first()
    if existing_rev:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A review has already been submitted for this booking."
        )

    review = Review(
        booking_id=booking.id,
        customer_id=current_user.id,
        provider_id=booking.provider_id,
        rating=rev_in.rating,
        review_text=rev_in.review_text.strip()
    )
    db.add(review)
    db.commit()
    db.refresh(review)

    return build_review_out(review)


@router.get("/provider/{provider_id}", response_model=ProviderReviewSummary)
def get_provider_reviews(provider_id: int, db: Session = Depends(get_db)):
    """Retrieves all verified customer reviews and the dynamic average rating for a provider."""
    provider = db.query(Provider).filter(Provider.id == provider_id).first()
    if not provider:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found.")

    reviews = (
        db.query(Review)
        .filter(Review.provider_id == provider_id)
        .order_by(Review.created_at.desc())
        .all()
    )

    stats = db.query(
        func.coalesce(func.avg(Review.rating), 0.0),
        func.count(Review.id)
    ).filter(Review.provider_id == provider_id).first()

    avg_rating = round(float(stats[0]), 1) if stats else 0.0
    total_reviews = int(stats[1]) if stats else 0

    return ProviderReviewSummary(
        provider_id=provider.id,
        provider_name=provider.user.full_name,
        average_rating=avg_rating,
        total_reviews=total_reviews,
        reviews=[build_review_out(r) for r in reviews]
    )
