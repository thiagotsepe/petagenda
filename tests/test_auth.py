def test_register_creates_customer(client, user_data):
    response = client.post("/auth/register", json=user_data)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "ana@example.com"
    assert body["role"] == "customer"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_ignores_role_from_request(client, user_data):
    payload = {**user_data, "role": "manager"}

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 201
    assert response.json()["role"] == "customer"


def test_register_duplicate_email_returns_409(client, registered_user):
    payload = {**registered_user, "email": registered_user["email"].upper()}

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 409


def test_register_invalid_email_returns_422(client, user_data):
    payload = {**user_data, "email": "anaexample.com"}

    response = client.post("/auth/register", json=payload)

    assert response.status_code == 422


def test_login_returns_token(client, registered_user):
    form = {
        "username": registered_user["email"],
        "password": registered_user["password"],
    }

    response = client.post("/auth/login", data=form)

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"


def test_login_wrong_password_returns_401(client, registered_user):
    form = {
        "username": registered_user["email"],
        "password": "wrong_password",
    }

    response = client.post("/auth/login", data=form)

    assert response.status_code == 401


def test_login_unknown_email_gives_same_error_as_wrong_password(
    client, registered_user
):
    wrong_password = {"username": registered_user["email"], "password": "wrong_password"}
    unknown_email = {
        "username": "nobody@example.com",
        "password": registered_user["password"],
    }

    wrong_password_response = client.post("/auth/login", data=wrong_password)
    unknown_email_response = client.post("/auth/login", data=unknown_email)

    assert unknown_email_response.status_code == 401
    assert unknown_email_response.json() == wrong_password_response.json()


def test_me_with_token_returns_user(client, registered_user, auth_headers):
    response = client.get("/users/me", headers=auth_headers)

    assert response.status_code == 200
    assert response.json()["email"] == registered_user["email"]


def test_me_without_token_returns_401(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_me_with_invalid_token_returns_401(client):
    headers = {"Authorization": "Bearer not-a-real-token"}

    response = client.get("/users/me", headers=headers)

    assert response.status_code == 401
