from datetime import date, timedelta


def _register_and_login(client, name, email, role, location="Gandhi Nagar, Jammu"):
    res = client.post("/api/auth/register", json={
        "full_name": name,
        "email": email,
        "phone": "+91 94190 55555",
        "role": role,
        "password": "Password123!",
        "confirm_password": "Password123!",
        "location": location
    })
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_new_categories_catalog_and_search(client, db_session):
    from backend.models import Service

    new_svcs = [
        Service(category="Salon Services", service_name="Haircut", description="Haircut", base_price=300.0),
        Service(category="Spa Services", service_name="Full Body Massage", description="Massage", base_price=1500.0),
        Service(category="Makeup Artist Services", service_name="Bridal Makeup", description="Bridal", base_price=12000.0),
        Service(category="Makeup Artist Services", service_name="Party Makeup", description="Party", base_price=2500.0),
        Service(category="Cooking Services", service_name="Wedding Cook", description="Wedding", base_price=5000.0),
        Service(category="Cooking Services", service_name="Daily Home Cook", description="Daily", base_price=3500.0),
        Service(category="Home Tutor Services", service_name="Mathematics Tutor", description="Math", base_price=3000.0),
        Service(category="Mehndi Artist Services", service_name="Bridal Mehndi", description="Bridal Mehndi", base_price=4500.0),
        Service(category="Nail Artist Services", service_name="Bridal Nail Art", description="Bridal Nails", base_price=2500.0),
        Service(category="Driver Services", service_name="Outstation Trip Driver", description="Outstation", base_price=1400.0),
        Service(category="Driver Services", service_name="Local City Driver", description="Local", base_price=600.0),
    ]
    db_session.add_all(new_svcs)
    db_session.commit()

    # Verify grouped categories API
    cat_res = client.get("/api/services/categories")
    assert cat_res.status_code == 200
    cat_names = [c["category"] for c in cat_res.json()]
    for expected in [
        "Salon Services", "Spa Services", "Makeup Artist Services",
        "Cooking Services", "Home Tutor Services", "Mehndi Artist Services",
        "Nail Artist Services", "Driver Services"
    ]:
        assert expected in cat_names

    # Verify search by subcategory keyword
    q_res = client.get("/api/services?q=Bridal+Makeup")
    assert q_res.status_code == 200
    assert any(s["service_name"] == "Bridal Makeup" for s in q_res.json())


def test_subcategory_specific_matching_makeup(client, db_session):
    from backend.models import Service

    bridal_svc = db_session.query(Service).filter_by(category="Makeup Artist Services", service_name="Bridal Makeup").first()
    party_svc = db_session.query(Service).filter_by(category="Makeup Artist Services", service_name="Party Makeup").first()

    # Provider 1 offers Bridal Makeup
    p1_headers = _register_and_login(client, "Bridal Makeup Pro", "bridal.pro@example.com", "provider")
    p1_res = client.post("/api/providers/profile", json={
        "category": "Makeup Artist Services",
        "description": "Bridal HD and Airbrush specialist.",
        "experience_years": 9,
        "service_radius_km": 20.0,
        "starting_price": 5000.0,
        "location": "Gandhi Nagar, Jammu",
        "is_available": True,
        "category_details": {"specialization": "Bridal & Airbrush", "bridal_experience": "200+ brides"},
        "service_ids": [bridal_svc.id, party_svc.id]
    }, headers=p1_headers)
    assert p1_res.status_code == 201
    assert len(p1_res.json()["offered_services"]) == 2

    # Provider 2 offers ONLY Party Makeup (NOT Bridal)
    p2_headers = _register_and_login(client, "Party Only Makeup", "party.only@example.com", "provider")
    p2_res = client.post("/api/providers/profile", json={
        "category": "Makeup Artist Services",
        "description": "Party makeup only.",
        "experience_years": 4,
        "service_radius_km": 15.0,
        "starting_price": 2000.0,
        "location": "Gandhi Nagar, Jammu",
        "is_available": True,
        "service_ids": [party_svc.id]
    }, headers=p2_headers)
    assert p2_res.status_code == 201

    # Customer requests Bridal Makeup specifically
    cust_headers = _register_and_login(client, "Bride Customer", "bride.cust@example.com", "customer")
    req_res = client.post("/api/requests", json={
        "service_category": "Makeup Artist Services",
        "subcategory": "Bridal Makeup",
        "problem_description": "Need bridal makeup for morning ceremony.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=5)),
        "request_details": {"event_type": "Wedding", "people_count": "1", "makeup_style": "HD Makeup"},
        "budget": 12000.0
    }, headers=cust_headers)
    assert req_res.status_code == 201
    req_id = req_res.json()["id"]

    # Matching must return ONLY Bridal Makeup Pro, NOT Party Only Makeup
    match_res = client.get(f"/api/matching/request/{req_id}")
    assert match_res.status_code == 200
    data = match_res.json()
    matched_names = [m["full_name"] for m in data["matches"]]
    assert "Bridal Makeup Pro" in matched_names
    assert "Party Only Makeup" not in matched_names


def test_multiday_cooking_matching_and_booking(client, db_session):
    from backend.models import Service

    wedding_cook_svc = db_session.query(Service).filter_by(category="Cooking Services", service_name="Wedding Cook").first()

    # Cook 1: Supports Multi-Day Events
    c1_headers = _register_and_login(client, "MultiDay Wedding Cook", "multiday.cook@example.com", "provider")
    c1_res = client.post("/api/providers/profile", json={
        "category": "Cooking Services",
        "description": "Traditional Dogri Dham multi-day wedding cook.",
        "experience_years": 12,
        "service_radius_km": 25.0,
        "starting_price": 4000.0,
        "location": "Trikuta Nagar, Jammu",
        "is_available": True,
        "offers_multi_day": True,
        "category_details": {"cuisine_specialization": "Dogri Dham", "dietary_types": "Veg & Non-Veg"},
        "service_ids": [wedding_cook_svc.id]
    }, headers=c1_headers)
    assert c1_res.status_code == 201
    c1_id = c1_res.json()["id"]

    # Cook 2: Does NOT support multi-day
    c2_headers = _register_and_login(client, "SingleDay Cook", "singleday.cook@example.com", "provider")
    client.post("/api/providers/profile", json={
        "category": "Cooking Services",
        "description": "Single day cook.",
        "experience_years": 3,
        "service_radius_km": 10.0,
        "starting_price": 3000.0,
        "location": "Trikuta Nagar, Jammu",
        "is_available": True,
        "offers_multi_day": False,
        "service_ids": [wedding_cook_svc.id]
    }, headers=c2_headers)

    # Customer requests a 3-day Wedding Cook
    cust_headers = _register_and_login(client, "Wedding Host", "host.cust@example.com", "customer")
    start_d = date.today() + timedelta(days=10)
    end_d = start_d + timedelta(days=2)  # 3 consecutive days
    req_res = client.post("/api/requests", json={
        "service_category": "Cooking Services",
        "subcategory": "Wedding Cook",
        "problem_description": "Need an experienced wedding cook for 3 consecutive function days.",
        "location": "Trikuta Nagar, Jammu",
        "preferred_date": str(start_d),
        "start_date": str(start_d),
        "end_date": str(end_d),
        "request_details": {"event_type": "Wedding", "guests": "120", "cuisine": "Dogri Dham", "meals_per_day": "3 Meals (Full Day)"},
        "budget": 5500.0
    }, headers=cust_headers)
    assert req_res.status_code == 201
    req_data = req_res.json()
    assert req_data["total_days"] == 3

    match_res = client.get(f"/api/matching/request/{req_data['id']}")
    assert match_res.status_code == 200
    names = [m["full_name"] for m in match_res.json()["matches"]]
    assert "MultiDay Wedding Cook" in names
    assert "SingleDay Cook" not in names

    # Create 3-day booking
    book_res = client.post("/api/bookings", json={
        "service_request_id": req_data["id"],
        "provider_id": c1_id,
        "subcategory": "Wedding Cook",
        "booking_date": str(start_d),
        "start_date": str(start_d),
        "end_date": str(end_d),
        "total_days": 3,
        "agreed_price": 5000.0,
        "booking_details": {"event_type": "Wedding", "guests": "120"}
    }, headers=cust_headers)
    assert book_res.status_code == 201
    b_data = book_res.json()
    assert b_data["total_days"] == 3
    assert b_data["subcategory"] == "Wedding Cook"
    assert b_data["booking_details"]["guests"] == "120"


def test_outstation_multiday_driver_matching(client, db_session):
    from backend.models import Service

    out_svc = db_session.query(Service).filter_by(category="Driver Services", service_name="Outstation Trip Driver").first()
    loc_svc = db_session.query(Service).filter_by(category="Driver Services", service_name="Local City Driver").first()

    # Driver 1: Multi-day + Outstation
    d1_headers = _register_and_login(client, "Highway Outstation Driver", "highway.driver@example.com", "provider")
    client.post("/api/providers/profile", json={
        "category": "Driver Services",
        "description": "Outstation hill & highway driver.",
        "experience_years": 11,
        "service_radius_km": 40.0,
        "starting_price": 1200.0,
        "location": "Gandhi Nagar, Jammu",
        "is_available": True,
        "offers_multi_day": True,
        "offers_outstation": True,
        "service_ids": [out_svc.id, loc_svc.id]
    }, headers=d1_headers)

    # Driver 2: Local only
    d2_headers = _register_and_login(client, "Local City Chauffeur", "local.driver@example.com", "provider")
    client.post("/api/providers/profile", json={
        "category": "Driver Services",
        "description": "Local city errands only.",
        "experience_years": 5,
        "service_radius_km": 15.0,
        "starting_price": 600.0,
        "location": "Gandhi Nagar, Jammu",
        "is_available": True,
        "offers_multi_day": False,
        "offers_outstation": False,
        "service_ids": [loc_svc.id]
    }, headers=d2_headers)

    cust_headers = _register_and_login(client, "Travel Customer", "travel.cust@example.com", "customer")
    start_d = date.today() + timedelta(days=4)
    end_d = start_d + timedelta(days=2)  # 3 days
    req_res = client.post("/api/requests", json={
        "service_category": "Driver Services",
        "subcategory": "Outstation Trip Driver",
        "problem_description": "Need an SUV outstation driver for 3-day Patnitop family trip.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(start_d),
        "start_date": str(start_d),
        "end_date": str(end_d),
        "request_details": {"pickup_location": "Gandhi Nagar", "destination": "Patnitop", "trip_type": "Outstation", "vehicle_type": "SUV / MUV"},
        "budget": 1500.0
    }, headers=cust_headers)
    assert req_res.status_code == 201

    match_res = client.get(f"/api/matching/request/{req_res.json()['id']}")
    assert match_res.status_code == 200
    names = [m["full_name"] for m in match_res.json()["matches"]]
    assert "Highway Outstation Driver" in names
    assert "Local City Chauffeur" not in names
