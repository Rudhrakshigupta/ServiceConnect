from typing import List
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User, Provider, ServiceRequest
from backend.schemas import ServiceRequestCreate, ServiceRequestOut
from backend.auth import get_current_user, require_customer, require_provider

router = APIRouter(prefix="/requests", tags=["Service Requests"])

VALID_CATEGORIES = [
    # Preserved existing categories
    "Electrician",
    "Plumber",
    "AC Technician",
    "Carpenter",
    "Painter",
    "Computer Technician",
    "Cleaning Services",
    "Appliance Repair",
    "Home Repair",
    # Newly added categories
    "Salon Services",
    "Spa Services",
    "Cooking Services",
    "Home Tutor Services",
    "Makeup Artist Services",
    "Mehndi Artist Services",
    "Nail Artist Services",
    "Driver Services",
]


def build_request_out(req: ServiceRequest) -> ServiceRequestOut:
    return ServiceRequestOut(
        id=req.id,
        customer_id=req.customer_id,
        customer_name=req.customer.full_name,
        customer_phone=req.customer.phone,
        service_category=req.service_category,
        subcategory=req.subcategory,
        problem_description=req.problem_description,
        location=req.location,
        preferred_date=req.preferred_date,
        start_date=req.start_date or req.preferred_date,
        end_date=req.end_date or req.preferred_date,
        total_days=req.total_days or 1,
        request_details=req.request_details or {},
        budget=req.budget,
        status=req.status,
        created_at=req.created_at
    )


@router.post("", response_model=ServiceRequestOut, status_code=status.HTTP_201_CREATED)
def create_service_request(
    req_in: ServiceRequestCreate,
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    """Creates a new customer service request supporting main categories, subcategories, and multi-day durations."""
    matched_cat = next((c for c in VALID_CATEGORIES if c.lower() == req_in.service_category.lower().strip()), None)
    if not matched_cat:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid service category. Supported categories: {', '.join(VALID_CATEGORIES)}"
        )

    clean_location = req_in.location.strip()
    if len(clean_location) < 3:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide a valid locality or address in Jammu."
        )

    # Compute start_date, end_date, and total_days cleanly
    start_d: date = req_in.start_date or req_in.preferred_date
    end_d: date = req_in.end_date or start_d
    if end_d < start_d:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="End date cannot be earlier than start date."
        )

    computed_days = (end_d - start_d).days + 1
    total_days = req_in.total_days if (req_in.total_days and req_in.total_days > computed_days) else computed_days

    new_request = ServiceRequest(
        customer_id=current_user.id,
        service_category=matched_cat,
        subcategory=req_in.subcategory.strip() if req_in.subcategory else None,
        problem_description=req_in.problem_description.strip(),
        location=clean_location,
        preferred_date=start_d,
        start_date=start_d,
        end_date=end_d,
        total_days=total_days,
        request_details=req_in.request_details or {},
        budget=req_in.budget,
        status="Open"
    )
    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return build_request_out(new_request)


@router.get("/customer/me", response_model=List[ServiceRequestOut])
def get_my_customer_requests(
    current_user: User = Depends(require_customer),
    db: Session = Depends(get_db)
):
    """Retrieves all service requests created by the authenticated customer."""
    requests = (
        db.query(ServiceRequest)
        .filter(ServiceRequest.customer_id == current_user.id)
        .order_by(ServiceRequest.created_at.desc())
        .all()
    )
    return [build_request_out(r) for r in requests]


@router.get("/provider/incoming", response_model=List[ServiceRequestOut])
def get_incoming_requests_for_provider(
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Displays incoming customer service requests relevant to the provider's category."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found."
        )

    requests = (
        db.query(ServiceRequest)
        .filter(
            ServiceRequest.service_category.ilike(provider.category),
            ServiceRequest.status.in_(["Open", "Matched"])
        )
        .order_by(ServiceRequest.created_at.desc())
        .all()
    )
    return [build_request_out(r) for r in requests]


@router.get("/{request_id}", response_model=ServiceRequestOut)
def get_service_request(
    request_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves single service request details."""
    req = db.query(ServiceRequest).filter(ServiceRequest.id == request_id).first()
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request not found."
        )
    return build_request_out(req)
