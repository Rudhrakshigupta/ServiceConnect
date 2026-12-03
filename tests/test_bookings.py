from datetime import date, timedelta


def ensure_provider_profile(client, prov_headers):
    prof_res = client.get("/api/providers/me", headers=prov_headers)
    if prof_res.status_code == 404:
        create_res = client.post("/api/providers/profile", json={
            "category": "Electrician",
            "description": "Expert in household wiring and switchboard repair.",
            "experience_years": 8,
            "service_radius_km": 15.0,
            "starting_price": 300.0,
            "location": "Trikuta Nagar, Jammu",
            "is_available": True
        }, headers=prov_headers)
        return create_res.json()["id"]
    return prof_res.json()["id"]


def test_booking_workflow_and_lifecycle(client):
    # 1. Customer login
    cust_login = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    cust_token = cust_login.json()["access_token"]
    cust_headers = {"Authorization": f"Bearer {cust_token}"}

    # 2. Provider login
    prov_login = client.post("/api/auth/login", json={
        "email": "test.provider@example.com",
        "password": "Password123!"
    })
    prov_token = prov_login.json()["access_token"]
    prov_headers = {"Authorization": f"Bearer {prov_token}"}

    # Ensure provider profile exists
    provider_id = ensure_provider_profile(client, prov_headers)
    client.put("/api/providers/availability", json={"is_available": True}, headers=prov_headers)

    # Customer creates service request
    req_res = client.post("/api/requests", json={
        "service_category": "Electrician",
        "problem_description": "Short circuit repair in bedroom.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=2)),
        "budget": 500.0
    }, headers=cust_headers)
    req_id = req_res.json()["id"]

    # Customer books provider
    book_payload = {
        "service_request_id": req_id,
        "provider_id": provider_id,
        "booking_date": str(date.today() + timedelta(days=2)),
        "agreed_price": 450.0,
        "notes": "Please call before arriving."
    }
    book_res = client.post("/api/bookings", json=book_payload, headers=cust_headers)
    assert book_res.status_code == 201
    booking = book_res.json()
    booking_id = booking["id"]
    assert booking["status"] == "Pending"

    # Provider accepts booking
    accept_res = client.put(f"/api/bookings/{booking_id}/status", json={"status": "Accepted"}, headers=prov_headers)
    assert accept_res.status_code == 200
    assert accept_res.json()["status"] == "Accepted"

    # Provider completes booking
    complete_res = client.put(f"/api/bookings/{booking_id}/status", json={"status": "Completed"}, headers=prov_headers)
    assert complete_res.status_code == 200
    assert complete_res.json()["status"] == "Completed"


def test_booking_cancellation_by_customer(client):
    cust_login = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}

    prov_login = client.post("/api/auth/login", json={
        "email": "test.provider@example.com",
        "password": "Password123!"
    })
    prov_headers = {"Authorization": f"Bearer {prov_login.json()['access_token']}"}
    provider_id = ensure_provider_profile(client, prov_headers)
    client.put("/api/providers/availability", json={"is_available": True}, headers=prov_headers)

    req_res = client.post("/api/requests", json={
        "service_category": "Electrician",
        "problem_description": "Emergency switchboard sparking in kitchen.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=1)),
        "budget": 400.0
    }, headers=cust_headers)

    book_res = client.post("/api/bookings", json={
        "service_request_id": req_res.json()["id"],
        "provider_id": provider_id,
        "booking_date": str(date.today() + timedelta(days=1)),
        "agreed_price": 400.0
    }, headers=cust_headers)
    booking_id = book_res.json()["id"]

    # Customer cancels booking
    cancel_res = client.put(f"/api/bookings/{booking_id}/status", json={"status": "Cancelled"}, headers=cust_headers)
    assert cancel_res.status_code == 200
    assert cancel_res.json()["status"] == "Cancelled"
