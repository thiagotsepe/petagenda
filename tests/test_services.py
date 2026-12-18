import pytest

from app.models.user import UserRole


@pytest.fixture
def service_data():
    return {
        "name": "Banho",
        "prices": [
            {"species": "dog", "size": "small", "price": "50.00", "duration_minutes": 60}
        ],
    }


@pytest.fixture
def manager_headers(make_user, make_headers):
    return make_headers(make_user("manager@example.com", UserRole.MANAGER))


@pytest.fixture
def created_service(client, manager_headers, service_data):
    response = client.post("/services", json=service_data, headers=manager_headers)
    assert response.status_code == 201
    return response.json()


def test_manager_creates_service(client, manager_headers, service_data):
    response = client.post("/services", json=service_data, headers=manager_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Banho"
    assert body["is_active"] is True
    assert len(body["prices"]) == 1


@pytest.mark.parametrize("role", [UserRole.CUSTOMER, UserRole.EMPLOYEE])
def test_non_manager_cannot_create_service(
    client, make_user, make_headers, service_data, role
):
    headers = make_headers(make_user("user@example.com", role))

    response = client.post("/services", json=service_data, headers=headers)

    assert response.status_code == 403


def test_duplicate_name_returns_409(client, manager_headers, created_service):
    duplicate = {
        "name": "banho",
        "prices": [
            {"species": "cat", "size": "small", "price": "70.00", "duration_minutes": 60}
        ],
    }

    response = client.post("/services", json=duplicate, headers=manager_headers)

    assert response.status_code == 409


def test_duplicate_price_for_same_species_and_size_returns_422(
    client, manager_headers, service_data
):
    price = service_data["prices"][0]
    service_data["prices"] = [price, {**price, "price": "60.00"}]

    response = client.post("/services", json=service_data, headers=manager_headers)

    assert response.status_code == 422


def test_delete_service_deactivates_instead_of_removing(
    client, make_user, make_headers, manager_headers, created_service
):
    service_id = created_service["id"]
    customer_headers = make_headers(make_user("ana@example.com"))

    response = client.delete(f"/services/{service_id}", headers=manager_headers)

    assert response.status_code == 204

    response = client.get(f"/services/{service_id}", headers=customer_headers)

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    active = client.get("/services", headers=customer_headers).json()
    inactive = client.get("/services/inactive", headers=manager_headers).json()

    assert service_id not in [service["id"] for service in active]
    assert service_id in [service["id"] for service in inactive]


def test_replace_prices_removes_prices_not_sent(
    client, manager_headers, created_service
):
    new_prices = {
        "prices": [
            {"species": "dog", "size": "large", "price": "90.00", "duration_minutes": 90}
        ]
    }

    response = client.put(
        f"/services/{created_service['id']}/prices",
        json=new_prices,
        headers=manager_headers,
    )

    assert response.status_code == 200
    sizes = [(price["species"], price["size"]) for price in response.json()["prices"]]
    assert sizes == [("dog", "large")]
