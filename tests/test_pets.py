import pytest


@pytest.fixture
def pet_data():
    return {"name": "Thor", "species": "dog", "breed": "Shih-tzu", "size": "small"}


def test_create_pet_returns_201(client, make_user, make_headers, pet_data):
    ana = make_user("ana@example.com")

    response = client.post("/pets", json=pet_data, headers=make_headers(ana))

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "Thor"
    assert body["owner_id"] == ana.id


def test_list_pets_returns_only_own_pets(client, make_user, make_headers, pet_data):
    ana_headers = make_headers(make_user("ana@example.com"))
    bruno_headers = make_headers(make_user("bruno@example.com"))
    client.post("/pets", json=pet_data, headers=ana_headers)
    client.post("/pets", json={**pet_data, "name": "Rex"}, headers=bruno_headers)

    response = client.get("/pets", headers=ana_headers)

    assert response.status_code == 200
    assert [pet["name"] for pet in response.json()] == ["Thor"]


def test_get_other_customer_pet_returns_404(client, make_user, make_headers, pet_data):
    ana_headers = make_headers(make_user("ana@example.com"))
    bruno_headers = make_headers(make_user("bruno@example.com"))
    bruno_pet = client.post("/pets", json=pet_data, headers=bruno_headers).json()

    response = client.get(f"/pets/{bruno_pet['id']}", headers=ana_headers)

    assert response.status_code == 404


def test_update_pet_changes_only_sent_fields(client, make_user, make_headers, pet_data):
    ana_headers = make_headers(make_user("ana@example.com"))
    ana_pet = client.post("/pets", json=pet_data, headers=ana_headers).json()

    response = client.patch(
        f"/pets/{ana_pet['id']}", headers=ana_headers, json={"name": "Rex"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Rex"
    assert body["breed"] == "Shih-tzu"


def test_update_pet_rejects_null_required_field(
    client, make_user, make_headers, pet_data
):
    ana_headers = make_headers(make_user("ana@example.com"))
    ana_pet = client.post("/pets", json=pet_data, headers=ana_headers).json()

    response = client.patch(
        f"/pets/{ana_pet['id']}", headers=ana_headers, json={"name": None}
    )

    assert response.status_code == 422


def test_delete_pet_returns_204(client, make_user, make_headers, pet_data):
    ana_headers = make_headers(make_user("ana@example.com"))
    ana_pet = client.post("/pets", json=pet_data, headers=ana_headers).json()

    response = client.delete(f"/pets/{ana_pet['id']}", headers=ana_headers)

    assert response.status_code == 204

    response = client.get(f"/pets/{ana_pet['id']}", headers=ana_headers)

    assert response.status_code == 404
