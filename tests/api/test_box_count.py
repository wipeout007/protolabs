import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

URL = "/api/v1/shipments/box-count"


@pytest.fixture
def client():
    return TestClient(create_app(Settings(max_packages=5, max_body_bytes=2000)))


def item(**overrides):
    return {"id": 1, "width": 10, "height": 10, "length": 10, "weight": 5} | overrides


def assert_error(response, status, code):
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["request_id"] == response.headers["X-Request-ID"]
    return error["details"]


def test_example_payload(client):
    payload = [
        item(id=123),
        item(id=125, width=5, height=5, weight=10),
    ]
    response = client.post(URL, json=payload)
    assert response.status_code == 200
    assert response.json() == {
        "box_count": 1,
        "boxes": [{"box_type": "B", "package_ids": [123, 125], "total_weight": 15}],
    }


def test_empty_list(client):
    assert client.post(URL, json=[]).json() == {"box_count": 0, "boxes": []}


def test_decimals_are_exact_at_the_limit(client):
    payload = [item(id=1, weight=999.999), item(id=2, weight=0.001)]
    assert client.post(URL, json=payload).json()["boxes"][0]["total_weight"] == 1000


@pytest.mark.parametrize(
    "bad",
    [
        {"width": 0},
        {"height": -1},
        {"length": "10"},
        {"weight": True},
        {"weight": None},
        {"width": 1.0001},
        {"width": 10**400},
        {"id": 1.5},
        {"id": 0},
        {"color": "red"},
    ],
)
def test_invalid_fields(client, bad):
    assert_error(client.post(URL, json=[item(**bad)]), 422, "VALIDATION_ERROR")


def test_missing_field(client):
    payload = item()
    del payload["width"]
    details = assert_error(client.post(URL, json=[payload]), 422, "VALIDATION_ERROR")
    assert details[0]["field"] == "0.width"


@pytest.mark.parametrize("literal", ["NaN", "Infinity"])
def test_non_finite_numbers(client, literal):
    body = f'[{{"id":1,"width":{literal},"height":1,"length":1,"weight":1}}]'
    response = client.post(URL, content=body, headers={"Content-Type": "application/json"})
    assert_error(response, 422, "VALIDATION_ERROR")


@pytest.mark.parametrize("body", ["{}", '"text"', "null", ""])
def test_body_that_is_not_an_array(client, body):
    response = client.post(URL, content=body, headers={"Content-Type": "application/json"})
    assert_error(response, 400, "INVALID_REQUEST_BODY")


def test_malformed_json(client):
    response = client.post(URL, content="[{", headers={"Content-Type": "application/json"})
    assert_error(response, 400, "MALFORMED_JSON")


def test_duplicate_ids(client):
    assert_error(client.post(URL, json=[item(), item()]), 422, "DUPLICATE_PACKAGE_ID")


def test_all_unpackable_packages_are_reported(client):
    payload = [item(id=1), item(id=2, weight=3001), item(id=3, width=401)]
    details = assert_error(client.post(URL, json=payload), 422, "UNPACKABLE_PACKAGES")
    assert [d["package_id"] for d in details] == [2, 3]


def test_too_many_packages(client):
    payload = [item(id=i) for i in range(1, 7)]
    assert_error(client.post(URL, json=payload), 422, "TOO_MANY_PACKAGES")


def test_body_too_large(client):
    assert_error(client.post(URL, content="x" * 2001), 413, "PAYLOAD_TOO_LARGE")


def test_body_too_large_without_content_length(client):
    chunks = (b"x" * 500 for _ in range(10))
    assert_error(client.post(URL, content=chunks), 413, "PAYLOAD_TOO_LARGE")


def test_unknown_route_and_method(client):
    assert_error(client.get("/nope"), 404, "NOT_FOUND")
    assert_error(client.get(URL), 405, "METHOD_NOT_ALLOWED")


def test_unexpected_error_does_not_leak_details(client, monkeypatch):
    def fail(_):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(client.app.state.packing_service, "pack", fail)
    response = client.post(URL, json=[item()])
    assert_error(response, 500, "INTERNAL_ERROR")
    assert "secret" not in response.text


def test_unsafe_request_id_is_replaced(client):
    response = client.get("/health", headers={"X-Request-ID": "bad id!"})
    assert response.headers["X-Request-ID"] != "bad id!"
