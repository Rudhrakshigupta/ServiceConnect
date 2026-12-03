import pytest


def test_provider_profile_lifecycle(client):
    # Register fresh provider for lifecycle testing
    reg_res = client.post("/api/auth/register", json={
        "full_name": "Lifecycle Provider",
        "email": "lifecycle.provider@example.com",
        "phone": "+91 99999 55555",
        "role": "provider",
        "password": "Password123!",
        "confirm_password": "Password123!",
        "location": "Trikuta Nagar, Jammu"
    })
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Check profile initially 404
    get_res = client.get("/api/providers/me", headers=headers)
    assert get_res.status_code == 404

    # 2. Create provider profile
    create_payload = {
        "category": "Electrician",
        "description": "Expert in household wiring and switchboard repair.",
        "experience_years": 8,
        "service_radius_km": 15.0,
        "starting_price": 300.0,
        "location": "Trikuta Nagar, Jammu",
        "is_available": True
    }
    create_res = client.post("/api/providers/profile", json=create_payload, headers=headers)
    assert create_res.status_code == 201
    provider_data = create_res.json()
    assert provider_data["category"] == "Electrician"
    assert provider_data["experience_years"] == 8

    # 3. Attempting to create duplicate profile fails
    dup_res = client.post("/api/providers/profile", json=create_payload, headers=headers)
    assert dup_res.status_code == 400

    # 4. Update existing profile
    update_payload = {
        "experience_years": 9,
        "starting_price": 350.0
    }
    update_res = client.put("/api/providers/profile", json=update_payload, headers=headers)
    assert update_res.status_code == 200
    assert update_res.json()["experience_years"] == 9
    assert update_res.json()["starting_price"] == 350.0

    # 5. Toggle availability
    avail_res = client.put("/api/providers/availability", json={"is_available": False}, headers=headers)
    assert avail_res.status_code == 200
    assert avail_res.json()["is_available"] is False

    # Reset availability to True
    client.put("/api/providers/availability", json={"is_available": True}, headers=headers)


def test_provider_services_management(client, db_session):
    from backend.models import Service

    # Seed master services for Electrician
    s1 = Service(category="Electrician", service_name="Switchboard Wiring Test", description="Wiring", base_price=200.0)
    db_session.add(s1)
    db_session.commit()

    login_res = client.post("/api/auth/login", json={
        "email": "lifecycle.provider@example.com",
        "password": "Password123!"
    })
    headers = {"Authorization": f"Bearer {login_res.json()['access_token']}"}

    # Add service
    add_res = client.post("/api/services/provider/me", json={"service_id": s1.id, "custom_price": 220.0}, headers=headers)
    assert add_res.status_code == 201
    ps_id = add_res.json()["id"]
    assert add_res.json()["custom_price"] == 220.0

    # Update service price
    up_res = client.put(f"/api/services/provider/me/{ps_id}", json={"custom_price": 280.0}, headers=headers)
    assert up_res.status_code == 200
    assert up_res.json()["custom_price"] == 280.0

    # Remove service
    del_res = client.delete(f"/api/services/provider/me/{ps_id}", headers=headers)
    assert del_res.status_code == 200
