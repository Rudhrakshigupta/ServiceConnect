from datetime import date, timedelta


def test_review_submission_and_rating_calculation(client):
    # Customer login
    cust_login = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    cust_headers = {"Authorization": f"Bearer {cust_login.json()['access_token']}"}

    # Provider login
    prov_login = client.post("/api/auth/login", json={
        "email": "test.provider@example.com",
        "password": "Password123!"
    })
    prov_headers = {"Authorization": f"Bearer {prov_login.json()['access_token']}"}
    prov_profile = client.get("/api/providers/me", headers=prov_headers).json()
    provider_id = prov_profile["id"]

    # Request and booking
    req_res = client.post("/api/requests", json={
        "service_category": "Electrician",
        "problem_description": "Ceiling fan installation in kitchen.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today()),
        "budget": 300.0
    }, headers=cust_headers)

    book_res = client.post("/api/bookings", json={
        "service_request_id": req_res.json()["id"],
        "provider_id": provider_id,
        "booking_date": str(date.today()),
        "agreed_price": 300.0
    }, headers=cust_headers)
    booking_id = book_res.json()["id"]

    # Attempt review BEFORE completion -> fails
    bad_rev = client.post("/api/reviews", json={
        "booking_id": booking_id,
        "rating": 5,
        "review_text": "Good work!"
    }, headers=cust_headers)
    assert bad_rev.status_code == 400

    # Provider accepts & completes booking
    client.put(f"/api/bookings/{booking_id}/status", json={"status": "Accepted"}, headers=prov_headers)
    client.put(f"/api/bookings/{booking_id}/status", json={"status": "Completed"}, headers=prov_headers)

    # Submit valid review
    rev_payload = {
        "booking_id": booking_id,
        "rating": 5,
        "review_text": "Punctual, professional, and very clean work done!"
    }
    rev_res = client.post("/api/reviews", json=rev_payload, headers=cust_headers)
    assert rev_res.status_code == 201
    assert rev_res.json()["rating"] == 5

    # Duplicate review on same booking -> fails
    dup_rev = client.post("/api/reviews", json=rev_payload, headers=cust_headers)
    assert dup_rev.status_code == 400

    # Provider reviews summary endpoint
    summary_res = client.get(f"/api/reviews/provider/{provider_id}")
    assert summary_res.status_code == 200
    summary = summary_res.json()
    assert summary["average_rating"] == 5.0
    assert summary["total_reviews"] >= 1
