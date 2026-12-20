import os

import requests
from flask import Flask, redirect, render_template_string, request, url_for
from prometheus_flask_exporter import PrometheusMetrics

app = Flask(__name__)
PrometheusMetrics(app)
PRODUCTS_URL = os.environ.get("PRODUCTS_URL", "http://products:5000")
ORDERS_URL = os.environ.get("ORDERS_URL", "http://orders:5000")

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Mini Shop</title></head><body>
<h1>Mini Shop</h1>
{% if message %}<p id="message" role="status">{{ message }}</p>{% endif %}
<form method="post" action="/order">
  <label>Product <select name="product_id">
  {% for p in products %}<option value="{{ p.id }}">{{ p.name }} (${{ p.price }}, {{ p.stock }} left)</option>{% endfor %}
  </select></label>
  <label>Quantity <input name="qty" type="number" min="1" max="100" value="1" required></label>
  <button id="buy">Order</button>
</form>
<h2>Recent orders</h2>
<ul id="orders">{% for o in orders %}<li>Order {{ o.id }}: product {{ o.product_id }} x {{ o.qty }}</li>{% endfor %}</ul>
</body></html>"""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    message = request.args.get("message")
    try:
        products = requests.get(f"{PRODUCTS_URL}/products", timeout=3).json()
        orders = requests.get(f"{ORDERS_URL}/orders", timeout=3).json()
    except requests.RequestException:
        return render_template_string(PAGE, products=[], orders=[], message="Shop unavailable"), 503
    return render_template_string(PAGE, products=products, orders=orders, message=message)


@app.post("/order")
def order():
    try:
        body = {"product_id": int(request.form["product_id"]), "qty": int(request.form["qty"])}
        reply = requests.post(f"{ORDERS_URL}/orders", json=body, timeout=5)
        message = "Order placed" if reply.status_code == 201 else reply.json().get("error", "Order failed")
    except (ValueError, KeyError):
        message = "Invalid order"
    except requests.RequestException:
        message = "Orders service unavailable"
    return redirect(url_for("index", message=message))
