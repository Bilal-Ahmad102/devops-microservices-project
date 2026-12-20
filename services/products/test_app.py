import os

os.environ["DATABASE_URL"] = "sqlite:////tmp/test_products.db"
if os.path.exists("/tmp/test_products.db"):
    os.remove("/tmp/test_products.db")

from app import app  # noqa: E402

client = app.test_client()


def test_lists_seeded_products():
    assert [p["name"] for p in client.get("/products").json] == ["Keyboard", "Mouse", "Monitor"]


def test_reserve_reduces_stock():
    before = client.get("/products").json[0]["stock"]
    assert client.post("/products/1/reserve", json={"quantity": 2}).status_code == 200
    assert client.get("/products").json[0]["stock"] == before - 2


def test_reserve_rejects_bad_input():
    assert client.post("/products/1/reserve", json={"quantity": -1}).status_code == 400
    assert client.post("/products/99/reserve", json={"quantity": 1}).status_code == 409
