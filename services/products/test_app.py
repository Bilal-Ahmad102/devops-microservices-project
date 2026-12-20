import os
import tempfile

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
from app import app

client = app.test_client()


def test_lists_seeded_products():
    assert [p["name"] for p in client.get("/products").json] == ["Keyboard", "Mouse", "Monitor"]


def test_reserve_reduces_stock():
    before = client.get("/products").json[0]["stock"]
    assert client.post("/products/1/reserve", json={"qty": 2}).status_code == 200
    assert client.get("/products").json[0]["stock"] == before - 2


def test_reserve_rejects_bad_input():
    for qty in (0, -5, "2", 101, None, True):
        assert client.post("/products/1/reserve", json={"qty": qty}).status_code == 400
    assert client.post("/products/99/reserve", json={"qty": 1}).status_code == 409
