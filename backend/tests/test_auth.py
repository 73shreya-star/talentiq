from tests.conftest import auth_header, register


def test_health_endpoint(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_candidate_registration_returns_token_and_profile(client):
    response = register(client)
    body = response.get_json()

    assert response.status_code == 201
    assert body["token_type"] == "Bearer"
    assert body["access_token"]
    assert body["user"]["role"] == "candidate"
    assert body["user"]["email"] == "jane@example.com"
    assert "password" not in body["user"] and "password_hash" not in body["user"]


def test_hr_registration_requires_company_name(client):
    response = register(client, role="hr", email="hr@example.com")

    assert response.status_code == 422
    assert "company_name" in response.get_json()["errors"]


def test_hr_registration_stores_company(client):
    response = register(client, role="hr", email="hr@example.com", company_name="Acme Ltd")

    assert response.status_code == 201
    assert response.get_json()["user"]["company_name"] == "Acme Ltd"


def test_duplicate_email_is_rejected_case_insensitively(client):
    register(client)
    response = register(client, email="JANE@example.com")

    assert response.status_code == 409
    assert response.get_json()["code"] == "email_taken"


def test_weak_password_is_rejected(client):
    response = register(client, password="short")

    assert response.status_code == 422
    assert "password" in response.get_json()["errors"]


def test_invalid_role_is_rejected(client):
    response = register(client, role="admin")

    assert response.status_code == 422
    assert "role" in response.get_json()["errors"]


def test_login_success(client):
    register(client)
    response = client.post("/api/auth/login", json={"email": "jane@example.com", "password": "Secret123"})

    assert response.status_code == 200
    assert response.get_json()["access_token"]


def test_login_wrong_password_uses_generic_message(client):
    register(client)
    response = client.post("/api/auth/login", json={"email": "jane@example.com", "password": "Wrong999"})

    assert response.status_code == 401
    assert response.get_json()["message"] == "Invalid email or password."


def test_login_unknown_email_uses_same_message(client):
    response = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "Secret123"})

    assert response.status_code == 401
    assert response.get_json()["message"] == "Invalid email or password."


def test_me_requires_token(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.get_json()["code"] == "authorization_required"


def test_me_returns_current_user(client):
    token = register(client).get_json()["access_token"]
    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    assert response.get_json()["user"]["email"] == "jane@example.com"


def test_logout_revokes_token(client):
    token = register(client).get_json()["access_token"]
    headers = auth_header(token)

    assert client.post("/api/auth/logout", headers=headers).status_code == 200

    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.get_json()["code"] == "token_revoked"


def test_role_required_blocks_wrong_role(client):
    token = register(client).get_json()["access_token"]  # candidate
    response = client.get("/api/test/hr-only", headers=auth_header(token))

    assert response.status_code == 403


def test_role_required_allows_correct_role(client):
    token = register(client, role="hr", email="hr@example.com", company_name="Acme Ltd").get_json()["access_token"]
    response = client.get("/api/test/hr-only", headers=auth_header(token))

    assert response.status_code == 200


def test_candidate_can_update_own_profile(client):
    token = register(client).get_json()["access_token"]
    response = client.patch(
        "/api/auth/me",
        json={"headline": "Data analyst", "location": "Chennai"},
        headers=auth_header(token),
    )

    assert response.status_code == 200
    user = response.get_json()["user"]
    assert user["headline"] == "Data analyst"
    assert user["location"] == "Chennai"


def test_profile_update_rejects_fields_outside_role(client):
    token = register(client).get_json()["access_token"]  # candidate
    response = client.patch("/api/auth/me", json={"company_name": "Sneaky"}, headers=auth_header(token))

    assert response.status_code == 422
    assert "company_name" in response.get_json()["errors"]


def test_non_json_body_is_rejected(client):
    response = client.post("/api/auth/register", data="not json", content_type="text/plain")

    assert response.status_code == 422
