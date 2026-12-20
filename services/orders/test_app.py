import os
import tempfile
from unittest.mock import Mock, patch

import requests

os.environ["DATABASE_URL"] = f"sqlite:///{tempfile.mkdtemp()}/test.db"
from app import app

client = app.test_client()


def test_order_is_saved_after_stock_is_reserved():
    with patch("app.requests.post", return_value=Mock(status_code=200)):
        assert client.post("/orders", json={"product_id": 1, "qty": 2}).status_code == 201
    assert client.get("/orders").json[0]["qty"] == 2


def test_order_not_saved_when_products_is_down():
    before = client.get("/orders").json
    with patch("app.requests.post", side_effect=requests.ConnectionError):
        assert client.post("/orders", json={"product_id": 1, "qty": 1}).status_code == 503
    assert client.get("/orders").json == before


def test_order_rejects_bad_input():
    assert client.post("/orders", json={"product_id": "1", "qty": 1}).status_code == 400
