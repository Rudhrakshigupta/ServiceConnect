import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models import User, Provider, Review, Service, ProviderService
from backend.schemas import (
    ProviderCreate,
    ProviderUpdate,
    ProviderAvailabilityUpdate,
    ProviderOut,
    ProviderServiceSummary
)
from backend.auth import get_current_user, require_provider

router = APIRouter(prefix="/providers", tags=["Service Providers"])

UPLOADS_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "uploads"
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def get_provider_rating_stats(provider_id: int, db: Session) -> tuple[float, int]:
    """Calculates the actual average rating and total review count from the database."""
    stats = db.query(
        func.coalesce(func.avg(Review.rating), 0.0),
        func.count(Review.id)
    ).filter(Review.provider_id == provider_id).first()

    avg_rating = round(float(stats[0]), 1) if stats else 0.0
    review_count = int(stats[1]) if stats else 0
    return avg_rating, review_count


def _sync_provider_subcategories(provider: Provider, service_ids: Optional[List[int]], db: Session):
    """Synchronizes selected subcategories for a provider without creating duplicate rows."""
    if service_ids is None:
        return

    # Fetch valid services matching the provider's main category
    valid_services = (
        db.query(Service)
        .filter(
            Service.id.in_(service_ids),
            Service.category.ilike(provider.category)
        )
        .all()
    )
    valid_map = {s.id: s for s in valid_services}

    existing_rows = (
        db.query(ProviderService)
        .filter(ProviderService.provider_id == provider.id)
        .all()
    )
    existing_by_sid = {row.service_id: row for row in existing_rows}

    # Remove unchecked ones
    for sid, row in existing_by_sid.items():
        if sid not in valid_map:
            db.delete(row)

    # Add newly checked ones (using base_price or starting_price as initial custom price)
    for sid, service_obj in valid_map.items():
        if sid not in existing_by_sid:
            db.add(
                ProviderService(
                    provider_id=provider.id,
                    service_id=sid,
                    custom_price=service_obj.base_price or provider.starting_price
                )
            )


def build_provider_out(provider: Provider, db: Session) -> ProviderOut:
    """Constructs a complete ProviderOut schema including dynamic rating statistics & subcategories."""
    avg_rating, count = get_provider_rating_stats(provider.id, db)
    offered = [
        ProviderServiceSummary(
            id=ps.id,
            service_id=ps.service_id,
            service_name=ps.service.service_name,
            custom_price=ps.custom_price
        )
        for ps in (provider.provider_services or [])
        if ps.service is not None
    ]
    return ProviderOut(
        id=provider.id,
        user_id=provider.user_id,
        full_name=provider.user.full_name,
        email=provider.user.email,
        phone=provider.user.phone,
        category=provider.category,
        description=provider.description,
        experience_years=provider.experience_years,
        service_radius_km=provider.service_radius_km,
        starting_price=provider.starting_price,
        location=provider.location,
        profile_image=provider.profile_image,
        is_available=provider.is_available,
        category_details=provider.category_details or {},
        portfolio_images=provider.portfolio_images or [],
        offers_multi_day=bool(provider.offers_multi_day),
        offers_outstation=bool(provider.offers_outstation),
        offered_services=offered,
        average_rating=avg_rating,
        review_count=count,
        created_at=provider.created_at
    )


@router.post("/upload-image")
async def upload_provider_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_provider)
):
    """Uploads a profile or portfolio image safely to local storage and returns its static URL."""
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Please upload JPG, PNG, WEBP, or GIF."
        )

    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must be 5 MB or less."
        )

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    unique_name = f"provider_{current_user.id}_{uuid.uuid4().hex[:10]}{ext}"
    dest = UPLOADS_DIR / unique_name
    dest.write_bytes(content)

    return {"url": f"/uploads/{unique_name}"}


@router.get("/me", response_model=ProviderOut)
def get_my_provider_profile(
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Retrieves the authenticated provider's profile."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found. Please create your profile."
        )
    return build_provider_out(provider, db)


@router.post("/profile", response_model=ProviderOut, status_code=status.HTTP_201_CREATED)
def create_provider_profile(
    profile_data: ProviderCreate,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Creates a new professional profile for the registered provider (prevents duplicates)."""
    existing = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provider profile already exists. Use PUT /api/providers/profile to update."
        )

    provider = Provider(
        user_id=current_user.id,
        category=profile_data.category.strip(),
        description=profile_data.description.strip() if profile_data.description else None,
        experience_years=profile_data.experience_years,
        service_radius_km=profile_data.service_radius_km,
        starting_price=profile_data.starting_price,
        location=profile_data.location.strip(),
        profile_image=profile_data.profile_image,
        is_available=profile_data.is_available,
        category_details=profile_data.category_details or {},
        portfolio_images=profile_data.portfolio_images or [],
        offers_multi_day=profile_data.offers_multi_day,
        offers_outstation=profile_data.offers_outstation,
    )
    db.add(provider)
    db.flush()

    if profile_data.service_ids is not None:
        _sync_provider_subcategories(provider, profile_data.service_ids, db)

    db.commit()
    db.refresh(provider)
    return build_provider_out(provider, db)


@router.put("/profile", response_model=ProviderOut)
def update_provider_profile(
    profile_data: ProviderUpdate,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Updates an existing provider profile without creating duplicates."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile does not exist. Please create it first."
        )

    if profile_data.category is not None:
        provider.category = profile_data.category.strip()
    if profile_data.description is not None:
        provider.description = profile_data.description.strip()
    if profile_data.experience_years is not None:
        provider.experience_years = profile_data.experience_years
    if profile_data.service_radius_km is not None:
        provider.service_radius_km = profile_data.service_radius_km
    if profile_data.starting_price is not None:
        provider.starting_price = profile_data.starting_price
    if profile_data.location is not None:
        provider.location = profile_data.location.strip()
    if profile_data.profile_image is not None:
        provider.profile_image = profile_data.profile_image
    if profile_data.is_available is not None:
        provider.is_available = profile_data.is_available
    if profile_data.category_details is not None:
        provider.category_details = profile_data.category_details
    if profile_data.portfolio_images is not None:
        provider.portfolio_images = profile_data.portfolio_images
    if profile_data.offers_multi_day is not None:
        provider.offers_multi_day = profile_data.offers_multi_day
    if profile_data.offers_outstation is not None:
        provider.offers_outstation = profile_data.offers_outstation

    if profile_data.service_ids is not None:
        _sync_provider_subcategories(provider, profile_data.service_ids, db)

    db.commit()
    db.refresh(provider)
    return build_provider_out(provider, db)


@router.put("/availability", response_model=ProviderOut)
def update_availability(
    avail_data: ProviderAvailabilityUpdate,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Allows a provider to quickly switch their availability status (Available / Unavailable)."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found."
        )

    provider.is_available = avail_data.is_available
    db.commit()
    db.refresh(provider)
    return build_provider_out(provider, db)


@router.get("/{provider_id}", response_model=ProviderOut)
def get_provider_by_id(provider_id: int, db: Session = Depends(get_db)):
    """Public endpoint to view a specific provider's profile by ID."""
    provider = db.query(Provider).filter(Provider.id == provider_id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider not found."
        )
    return build_provider_out(provider, db)


@router.get("", response_model=List[ProviderOut])
def list_providers(
    category: Optional[str] = Query(None),
    subcategory: Optional[str] = Query(None),
    location: Optional[str] = Query(None),
    available_only: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Lists registered service providers with optional category, subcategory, and location filtering."""
    query = db.query(Provider)
    if available_only:
        query = query.filter(Provider.is_available == True)
    if category:
        query = query.filter(Provider.category.ilike(f"%{category.strip()}%"))
    if location:
        query = query.filter(Provider.location.ilike(f"%{location.strip()}%"))
    if subcategory:
        sub_lower = subcategory.strip().lower()
        query = query.join(Provider.provider_services).join(ProviderService.service).filter(
            func.lower(Service.service_name).contains(sub_lower)
        ).distinct()

    providers = query.all()
    return [build_provider_out(p, db) for p in providers]
