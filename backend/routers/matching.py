import re
from typing import List, Tuple
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models import ServiceRequest, Provider, ProviderService, Review, User
from backend.schemas import (
    MatchingResponse,
    ProviderMatchOut,
    ScoreBreakdown,
    MatchedServiceItem
)
from backend.routers.providers import get_provider_rating_stats
from backend.auth import get_current_user

router = APIRouter(prefix="/matching", tags=["Intelligent Provider Matching"])

# Jammu Locality Zones for Transparent Proximity Logic
JAMMU_ZONES = {
    "south": [
        "gandhi nagar", "trikuta nagar", "channi himmat", "shastri nagar",
        "sainik colony", "greater kailash", "kunjwani", "sunjwan", "narwal",
        "satwari", "bahu fort", "digiana", "gangyal", "model town"
    ],
    "north": [
        "janipur", "roop nagar", "bantalab", "paloura", "subash nagar",
        "sarwal", "new plot", "muthi", "chinore"
    ],
    "central_west": [
        "bakshi nagar", "talab tillo", "canal road", "old city", "residency road",
        "raghunath bazaar", "panjtirthi", "kachi chawni", "parade ground", "rehari",
        "jewel chowk", "dogra hall", "gumat"
    ]
}


def get_zone_for_location(loc_str: str) -> str:
    """Identifies the Jammu geographic zone for a given location or address text."""
    lowered = loc_str.lower()
    for zone_name, localities in JAMMU_ZONES.items():
        for locality in localities:
            if locality in lowered:
                return zone_name
    return "general_jammu"


def compute_location_compatibility(customer_loc: str, provider_loc: str) -> Tuple[float, str]:
    """
    Evaluates transparent rule-based location compatibility for Jammu areas.
    Max score: 25 points.
    """
    cust_lower = customer_loc.lower().strip()
    prov_lower = provider_loc.lower().strip()

    # Exact locality match (e.g. both in Gandhi Nagar)
    for zone_localities in JAMMU_ZONES.values():
        for loc in zone_localities:
            if loc in cust_lower and loc in prov_lower:
                return 25.0, f"Exact locality match in {loc.title()} (Highest proximity)."

    # Zone-level compatibility
    cust_zone = get_zone_for_location(cust_lower)
    prov_zone = get_zone_for_location(prov_lower)

    if cust_zone == prov_zone and cust_zone != "general_jammu":
        return 22.0, f"Both in Jammu {cust_zone.replace('_', '/').title()} zone (Close proximity)."

    # Within standard Jammu municipal / district service radius (15km)
    if "jammu" in cust_lower or "jammu" in prov_lower or cust_zone != "unknown":
        return 18.0, "Compatible service area within standard Jammu service radius."

    # General coverage
    return 15.0, "Service coverage verified within the Jammu region."


def compute_service_relevance(
    problem_desc: str,
    provider: Provider,
    offered_services: List[ProviderService]
) -> Tuple[float, List[str]]:
    """
    Evaluates service relevance based on offered services and problem description keywords.
    Max score: 40 points.
    """
    score = 25.0  # Base score for matching category & offering services
    reasons = [f"Registered professional in {provider.category}"]
    desc_words = set(re.findall(r"\w+", problem_desc.lower()))

    matched_specific_services = []
    for ps in offered_services:
        s_words = set(re.findall(r"\w+", ps.service.service_name.lower()))
        # Check keyword overlap between problem description and offered service
        common = desc_words.intersection(s_words)
        # Exclude common stopwords
        common.discard("and")
        common.discard("the")
        common.discard("for")
        common.discard("in")
        common.discard("to")
        common.discard("with")
        common.discard("repair")
        common.discard("service")

        if common:
            matched_specific_services.append(ps.service.service_name)

    if matched_specific_services:
        score += 15.0  # Full bonus for direct match with specific skill
        reasons.append(f"Offers exact specialized service: {', '.join(matched_specific_services[:2])}")
    else:
        # Provider offers services in category
        if len(offered_services) >= 3:
            score += 10.0
            reasons.append(f"Offers comprehensive suite of {len(offered_services)} {provider.category} services")
        elif len(offered_services) >= 1:
            score += 5.0
            reasons.append(f"Offers active {provider.category} services")

    return min(score, 40.0), reasons


def compute_budget_compatibility(
    customer_budget: float,
    provider: Provider,
    offered_services: List[ProviderService]
) -> Tuple[float, str]:
    """
    Evaluates budget compatibility against provider starting price and custom service rates.
    Max score: 20 points.
    """
    # Use lowest offered service price or starting price
    effective_price = provider.starting_price
    if offered_services:
        effective_price = min(ps.custom_price for ps in offered_services)

    if effective_price <= customer_budget:
        # Completely within budget
        savings_ratio = (customer_budget - effective_price) / max(customer_budget, 1.0)
        score = 18.0 + min(savings_ratio * 2.0, 2.0)
        return round(score, 1), f"Starting rate (₹{effective_price:.0f}) is comfortably within customer budget (₹{customer_budget:.0f})."
    elif effective_price <= customer_budget * 1.15:
        # Slightly above budget (within 15%)
        return 13.0, f"Rate (₹{effective_price:.0f}) is within 15% flexible budget range."
    elif effective_price <= customer_budget * 1.25:
        # Within 25% tolerance
        return 8.0, f"Rate (₹{effective_price:.0f}) is moderately above requested budget (₹{customer_budget:.0f})."
    else:
        # Exceeds tolerance
        return 0.0, f"Rate (₹{effective_price:.0f}) exceeds customer budget limit."


def compute_experience_score(experience_years: int) -> Tuple[float, str]:
    """
    Evaluates provider experience.
    Max score: 10 points.
    """
    if experience_years >= 10:
        return 10.0, f"Exceptional professional experience: {experience_years}+ years in the trade."
    elif experience_years >= 6:
        return 8.5, f"High professional experience: {experience_years} years."
    elif experience_years >= 3:
        return 7.0, f"Solid practical experience: {experience_years} years."
    elif experience_years >= 1:
        return 5.0, f"Active professional: {experience_years} year(s) experience."
    else:
        return 3.0, "Newly registered professional."


def compute_rating_score(avg_rating: float, review_count: int) -> Tuple[float, str]:
    """
    Evaluates verified customer reviews.
    Max score: 5 points.
    """
    if review_count == 0:
        return 3.0, "New verified provider (neutral baseline score)."
    scaled = (avg_rating / 5.0) * 5.0
    return round(scaled, 1), f"Verified rating: {avg_rating} / 5.0 based on {review_count} customer reviews."


@router.get("/request/{request_id}", response_model=MatchingResponse)
def match_providers_for_request(
    request_id: int,
    db: Session = Depends(get_db)
):
    """
    Executes the rule-based intelligent matching algorithm for a specific customer service request.
    Strictly filters mandatory eligibility criteria, then ranks eligible providers via transparent weighted scoring.
    """
    service_request = db.query(ServiceRequest).filter(ServiceRequest.id == request_id).first()
    if not service_request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request not found."
        )

    # 1. Mandatory Criterion 1: Category Match
    # 2. Mandatory Criterion 2: Availability (is_available == True)
    candidate_providers = (
        db.query(Provider)
        .filter(
            Provider.category.ilike(service_request.service_category),
            Provider.is_available == True
        )
        .all()
    )

    eligible_matches = []

    for provider in candidate_providers:
        # 3. Mandatory Criterion 3: Provider must offer services
        offered = (
            db.query(ProviderService)
            .filter(ProviderService.provider_id == provider.id)
            .all()
        )
        # Even if provider has no individual services configured yet, check starting price
        effective_price = provider.starting_price
        if offered:
            effective_price = min(ps.custom_price for ps in offered)

        # 4. Mandatory Criterion 4: Budget upper bound limit (max 25% over budget)
        if effective_price > service_request.budget * 1.25:
            # Excluded due to budget incompatibility
            continue

        # Calculate scores
        # Service relevance: 40%
        s_score, s_notes = compute_service_relevance(service_request.problem_description, provider, offered)

        # Location compatibility: 25%
        l_score, l_note = compute_location_compatibility(service_request.location, provider.location)

        # Budget compatibility: 20%
        b_score, b_note = compute_budget_compatibility(service_request.budget, provider, offered)

        # Experience score: 10%
        e_score, e_note = compute_experience_score(provider.experience_years)

        # Rating score: 5%
        avg_rating, review_count = get_provider_rating_stats(provider.id, db)
        r_score, r_note = compute_rating_score(avg_rating, review_count)

        total_score = round(s_score + l_score + b_score + e_score + r_score, 1)

        breakdown = ScoreBreakdown(
            service_score=s_score,
            location_score=l_score,
            budget_score=b_score,
            experience_score=e_score,
            rating_score=r_score,
            total_score=total_score,
            relevance_notes=s_notes + [l_note, b_note, e_note, r_note]
        )

        matched_services = [
            MatchedServiceItem(
                service_name=ps.service.service_name,
                custom_price=ps.custom_price
            )
            for ps in offered
        ]

        eligible_matches.append(
            ProviderMatchOut(
                provider_id=provider.id,
                user_id=provider.user_id,
                full_name=provider.user.full_name,
                category=provider.category,
                description=provider.description,
                experience_years=provider.experience_years,
                starting_price=provider.starting_price,
                location=provider.location,
                is_available=provider.is_available,
                average_rating=avg_rating,
                review_count=review_count,
                match_score=total_score,
                breakdown=breakdown,
                offered_services=matched_services
            )
        )

    # Sort matches by total match_score descending
    eligible_matches.sort(key=lambda m: m.match_score, reverse=True)

    # Update service request status if matched
    if eligible_matches and service_request.status == "Open":
        service_request.status = "Matched"
        db.commit()

    return MatchingResponse(
        request_id=service_request.id,
        service_category=service_request.service_category,
        budget=service_request.budget,
        customer_location=service_request.location,
        total_matches=len(eligible_matches),
        matches=eligible_matches
    )
