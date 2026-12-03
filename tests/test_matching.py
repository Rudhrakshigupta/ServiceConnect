from datetime import date, timedelta


def test_intelligent_rule_based_matching(client):
    # Ensure provider exists and is available with profile
    prov_login = client.post("/api/auth/login", json={
        "email": "test.provider@example.com",
        "password": "Password123!"
    })
    prov_headers = {"Authorization": f"Bearer {prov_login.json()['access_token']}"}

    # Ensure profile exists and is available
    prof_res = client.get("/api/providers/me", headers=prov_headers)
    if prof_res.status_code == 404:
        client.post("/api/providers/profile", json={
            "category": "Electrician",
            "description": "Expert in household wiring and switchboard repair.",
            "experience_years": 8,
            "service_radius_km": 15.0,
            "starting_price": 300.0,
            "location": "Trikuta Nagar, Jammu",
            "is_available": True
        }, headers=prov_headers)
    else:
        client.put("/api/providers/availability", json={"is_available": True}, headers=prov_headers)

    # Customer logs in and creates request
    login_res = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    cust_headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    req_payload = {
        "service_category": "Electrician",
        "problem_description": "Switchboard wiring and faulty ceiling fan in drawing room.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=1)),
        "budget": 700.0
    }
    create_res = client.post("/api/requests", json=req_payload, headers=cust_headers)
    req_id = create_res.json()["id"]

    # Execute matching
    match_res = client.get(f"/api/matching/request/{req_id}")
    assert match_res.status_code == 200
    match_data = match_res.json()
    assert match_data["request_id"] == req_id
    assert match_data["service_category"] == "Electrician"
    assert match_data["total_matches"] >= 1

    first_match = match_data["matches"][0]
    assert first_match["category"] == "Electrician"
    assert first_match["is_available"] is True
    assert first_match["match_score"] > 0
    assert "breakdown" in first_match
    assert first_match["breakdown"]["service_score"] > 0
    assert first_match["breakdown"]["location_score"] > 0
    assert first_match["breakdown"]["budget_score"] > 0


def test_matching_with_no_eligible_providers(client):
    # Customer request with budget way below any provider starting price
    login_res = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    req_payload = {
        "service_category": "Electrician",
        "problem_description": "Minor wiring fix",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=1)),
        "budget": 10.0  # ₹10 budget (far below provider's starting price)
    }
    create_res = client.post("/api/requests", json=req_payload, headers=headers)
    req_id = create_res.json()["id"]

    match_res = client.get(f"/api/matching/request/{req_id}")
    assert match_res.status_code == 200
    assert match_res.json()["total_matches"] == 0
