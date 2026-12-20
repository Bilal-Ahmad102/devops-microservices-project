import os
from unittest.mock import patch

import requests

os.environ["DATABASE_URL"] = "sqlite:////tmp/test_orders.db"
if os.path.exists("/tmp/test_orders.db"):
    os.remove("/tmp/test_orders.db")

from app import app  # noqa: E402

client = app.test_client()


def test_order_is_saved_after_stock_is_reserved():
    with patch("requests.post") as post:
        post.return_value.status_code = 200
        assert client.post("/orders", json={"product_id": 1, "quantity": 2}).status_code == 201
    assert client.get("/orders").json[0]["quantity"] == 2


def test_order_not_saved_when_products_is_down():
    count = len(client.get("/orders").json)
    with patch("requests.post", side_effect=requests.ConnectionError):
        assert client.post("/orders", json={"product_id": 1, "quantity": 1}).status_code == 503
    assert len(client.get("/orders").json) == count


def test_order_rejects_bad_input():
    assert client.post("/orders", json={"product_id": 1, "quantity": 0}).status_code == 400
