from unittest.mock import patch

import requests

from app import app

client = app.test_client()


def test_page_shows_products():
    with patch("requests.get") as get:
        get.return_value.json.side_effect = [[{"id": 1, "name": "Keyboard", "price": 25, "stock": 5}], []]
        assert b"Keyboard" in client.get("/").data


def test_page_reports_outage():
    with patch("requests.get", side_effect=requests.ConnectionError):
        assert b"Service unavailable" in client.get("/").data


def test_bad_order_form():
    assert client.post("/order", data={"product_id": "x"}).headers["Location"] == "/?result=bad"
