from unittest.mock import Mock, patch

import requests

from app import app

client = app.test_client()


def test_page_shows_products():
    products = Mock(json=lambda: [{"id": 1, "name": "Keyboard", "price": 25, "stock": 5}])
    orders = Mock(json=lambda: [])
    with patch("app.requests.get", side_effect=[products, orders]):
        assert b"Keyboard" in client.get("/").data


def test_page_reports_outage():
    with patch("app.requests.get", side_effect=requests.ConnectionError):
        assert client.get("/").status_code == 503


def test_bad_order_form():
    assert "Invalid+order" in client.post("/order", data={"qty": "x"}).location
