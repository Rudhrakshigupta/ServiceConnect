def test_customer_registration(client):
    payload = {
        "full_name": "Test Customer",
        "email": "test.customer@example.com",
        "phone": "+91 99999 11111",
        "role": "customer",
        "password": "Password123!",
        "confirm_password": "Password123!",
        "location": "Gandhi Nagar, Jammu"
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "customer"
    assert data["user"]["email"] == "test.customer@example.com"


def test_provider_registration(client):
    payload = {
        "full_name": "Test Electrician",
        "email": "test.provider@example.com",
        "phone": "+91 99999 22222",
        "role": "provider",
        "password": "Password123!",
        "confirm_password": "Password123!",
        "location": "Trikuta Nagar, Jammu"
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert data["role"] == "provider"


def test_duplicate_email_registration_fails(client):
    payload = {
        "full_name": "Test Duplicate",
        "email": "test.customer@example.com",
        "phone": "+91 99999 33333",
        "role": "customer",
        "password": "Password123!",
        "confirm_password": "Password123!",
        "location": "Gandhi Nagar, Jammu"
    }
    response = client.post("/api/auth/register", json=payload)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"]


def test_login_successful(client):
    payload = {
        "email": "test.customer@example.com",
        "password": "Password123!"
    }
    response = client.post("/api/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["user"]["email"] == "test.customer@example.com"


def test_login_with_incorrect_password(client):
    payload = {
        "email": "test.customer@example.com",
        "password": "WrongPassword!"
    }
    response = client.post("/api/auth/login", json=payload)
    assert response.status_code == 401
    assert "Invalid email or password" in response.json()["detail"]


def test_get_current_user_profile(client):
    # Login first
    login_res = client.post("/api/auth/login", json={
        "email": "test.customer@example.com",
        "password": "Password123!"
    })
    token = login_res.json()["access_token"]

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "test.customer@example.com"
