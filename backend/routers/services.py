from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from backend.database import get_db
from backend.models import User, Provider, Service, ProviderService
from backend.schemas import (
    ServiceOut,
    ProviderServiceCreate,
    ProviderServiceUpdate,
    ProviderServiceOut
)
from backend.auth import require_provider

router = APIRouter(prefix="/services", tags=["Services Catalog & Provider Offerings"])


@router.get("/categories")
def get_categories_with_subcategories(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    """Returns all main categories grouped with their subcategories for search and dropdowns."""
    all_services = db.query(Service).order_by(Service.category, Service.id).all()
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for svc in all_services:
        grouped.setdefault(svc.category, []).append({
            "id": svc.id,
            "service_name": svc.service_name,
            "description": svc.description,
            "base_price": svc.base_price
        })
    return [
        {"category": cat, "subcategories": subs}
        for cat, subs in grouped.items()
    ]


@router.get("", response_model=List[ServiceOut])
def get_master_services(
    category: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """Fetches catalog services, optionally filtered by professional category or search keyword."""
    query = db.query(Service)
    if category:
        query = query.filter(Service.category.ilike(category.strip()))
    if q:
        pattern = f"%{q.strip()}%"
        query = query.filter(
            or_(
                Service.category.ilike(pattern),
                Service.service_name.ilike(pattern),
                Service.description.ilike(pattern),
            )
        )
    return query.all()


@router.get("/provider/me", response_model=List[ProviderServiceOut])
def get_my_services(
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Lists services currently offered by the authenticated service provider with custom pricing."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found. Please create your profile first."
        )

    ps_records = (
        db.query(ProviderService)
        .filter(ProviderService.provider_id == provider.id)
        .all()
    )

    results = []
    for ps in ps_records:
        results.append(
            ProviderServiceOut(
                id=ps.id,
                provider_id=ps.provider_id,
                service_id=ps.service_id,
                service_name=ps.service.service_name,
                category=ps.service.category,
                description=ps.service.description,
                custom_price=ps.custom_price,
                base_price=ps.service.base_price
            )
        )
    return results


@router.post("/provider/me", response_model=ProviderServiceOut, status_code=status.HTTP_201_CREATED)
def add_service_to_provider(
    item: ProviderServiceCreate,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Allows a provider to add a specific service from their category and set their custom price."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found. Please create your profile first."
        )

    # Validate that service exists
    service = db.query(Service).filter(Service.id == item.service_id).first()
    if not service:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service not found in master catalog."
        )

    # Validate category compatibility: only services from provider's category
    if service.category.lower() != provider.category.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot add service from '{service.category}' category. Your registered category is '{provider.category}'."
        )

    # Check if already added
    existing = (
        db.query(ProviderService)
        .filter(
            ProviderService.provider_id == provider.id,
            ProviderService.service_id == item.service_id
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This service is already in your offerings. Update its price instead."
        )

    ps = ProviderService(
        provider_id=provider.id,
        service_id=service.id,
        custom_price=item.custom_price
    )
    db.add(ps)
    db.commit()
    db.refresh(ps)

    return ProviderServiceOut(
        id=ps.id,
        provider_id=ps.provider_id,
        service_id=ps.service_id,
        service_name=service.service_name,
        category=service.category,
        description=service.description,
        custom_price=ps.custom_price,
        base_price=service.base_price
    )


@router.put("/provider/me/{provider_service_id}", response_model=ProviderServiceOut)
def update_provider_service_price(
    provider_service_id: int,
    item: ProviderServiceUpdate,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Updates the custom price for an offered service."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found."
        )

    ps = (
        db.query(ProviderService)
        .filter(
            ProviderService.id == provider_service_id,
            ProviderService.provider_id == provider.id
        )
        .first()
    )
    if not ps:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service offering not found or does not belong to you."
        )

    ps.custom_price = item.custom_price
    db.commit()
    db.refresh(ps)

    return ProviderServiceOut(
        id=ps.id,
        provider_id=ps.provider_id,
        service_id=ps.service_id,
        service_name=ps.service.service_name,
        category=ps.service.category,
        description=ps.service.description,
        custom_price=ps.custom_price,
        base_price=ps.service.base_price
    )


@router.delete("/provider/me/{provider_service_id}", status_code=status.HTTP_200_OK)
def remove_provider_service(
    provider_service_id: int,
    current_user: User = Depends(require_provider),
    db: Session = Depends(get_db)
):
    """Removes a service from the provider's active offerings."""
    provider = db.query(Provider).filter(Provider.user_id == current_user.id).first()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Provider profile not found."
        )

    ps = (
        db.query(ProviderService)
        .filter(
            ProviderService.id == provider_service_id,
            ProviderService.provider_id == provider.id
        )
        .first()
    )
    if not ps:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service offering not found or does not belong to you."
        )

    db.delete(ps)
    db.commit()
    return {"message": "Service removed from your profile successfully."}
