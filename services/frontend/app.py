"""Web page that talks to the products and orders services."""
import os

import requests
from flask import Flask, redirect, render_template_string, request
from prometheus_flask_exporter import PrometheusMetrics

PRODUCTS_URL = os.getenv("PRODUCTS_URL", "http://products:5000")
ORDERS_URL = os.getenv("ORDERS_URL", "http://orders:5000")
VERSION = os.getenv("APP_VERSION", "1")

app = Flask(__name__)
PrometheusMetrics(app)

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Mini Shop</title></head><body>
<h1>Mini Shop</h1><p>Version {{ version }}</p>
{% if message %}<p id="message" role="status">{{ message }}</p>{% endif %}
<form method="post" action="/order">
<label>Product <select name="product_id">{% for p in products %}
<option value="{{ p.id }}">{{ p.name }} (${{ p.price }}, {{ p.stock }} left)</option>{% endfor %}</select></label>
<label>Quantity <input name="quantity" type="number" value="1" min="1" required></label>
<button id="order" type="submit">Order</button></form>
<h2>Recent orders</h2><ul id="orders">{% for o in orders %}
<li>Order {{ o.id }}: product {{ o.product_id }} x {{ o.quantity }}</li>{% endfor %}</ul></body></html>"""

MESSAGES = {"ok": "Order placed", "failed": "Order failed", "bad": "Invalid order"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    message = MESSAGES.get(request.args.get("result"))
    try:
        products = requests.get(f"{PRODUCTS_URL}/products", timeout=5).json()
        orders = requests.get(f"{ORDERS_URL}/orders", timeout=5).json()
    except requests.RequestException:
        products, orders, message = [], [], "Service unavailable"
    return render_template_string(PAGE, products=products, orders=orders, message=message, version=VERSION)


@app.post("/order")
def order():
    try:
        body = {k: int(request.form[k]) for k in ("product_id", "quantity")}
    except (KeyError, ValueError):
        return redirect("/?result=bad")
    try:
        ok = requests.post(f"{ORDERS_URL}/orders", json=body, timeout=10).status_code == 201
    except requests.RequestException:
        ok = False
    return redirect(f"/?result={'ok' if ok else 'failed'}")
