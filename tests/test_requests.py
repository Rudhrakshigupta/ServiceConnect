from datetime import date, timedelta


def test_customer_service_request_lifecycle(client):
    login_res = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Invalid category rejected
    bad_payload = {
        "service_category": "InvalidNonExistentCategory",
        "problem_description": "Fixing some random thing in my house.",
        "location": "Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=1)),
        "budget": 500.0
    }
    bad_res = client.post("/api/requests", json=bad_payload, headers=headers)
    assert bad_res.status_code == 400

    # 2. Valid request created
    valid_payload = {
        "service_category": "Electrician",
        "problem_description": "Main circuit breaker tripping constantly in living room.",
        "location": "Sector 3, Gandhi Nagar, Jammu",
        "preferred_date": str(date.today() + timedelta(days=2)),
        "budget": 600.0
    }
    create_res = client.post("/api/requests", json=valid_payload, headers=headers)
    assert create_res.status_code == 201
    req_data = create_res.json()
    assert req_data["service_category"] == "Electrician"
    assert req_data["budget"] == 600.0
    req_id = req_data["id"]

    # 3. Retrieve customer request list
    list_res = client.get("/api/requests/customer/me", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 4. Retrieve single request
    get_res = client.get(f"/api/requests/{req_id}", headers=headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == req_id
