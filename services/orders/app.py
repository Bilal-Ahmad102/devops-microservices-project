"""Orders service: reserves stock in the products service, then saves the order."""
import os
import time

import requests
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, OperationalError

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///orders.db"), pool_pre_ping=True)
PRODUCTS_URL = os.getenv("PRODUCTS_URL", "http://products:5000")


def init_db(retries=30):
    key = "SERIAL PRIMARY KEY" if engine.name == "postgresql" else "INTEGER PRIMARY KEY"
    for _ in range(retries):
        try:
            with engine.begin() as db:
                db.execute(text(f"CREATE TABLE IF NOT EXISTS orders (id {key}, product_id INTEGER, quantity INTEGER)"))
            return
        except (OperationalError, IntegrityError):
            time.sleep(1)
    raise RuntimeError("database unavailable")


app = Flask(__name__)
PrometheusMetrics(app)
init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/orders")
def list_orders():
    with engine.connect() as db:
        rows = db.execute(text("SELECT id, product_id, quantity FROM orders ORDER BY id DESC LIMIT 10"))
        return jsonify([dict(r._mapping) for r in rows])


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    product_id, quantity = data.get("product_id"), data.get("quantity")
    if type(product_id) is not int or type(quantity) is not int or quantity < 1:
        return {"error": "product_id and a positive quantity are required"}, 400
    try:
        reply = requests.post(f"{PRODUCTS_URL}/products/{product_id}/reserve",
                              json={"quantity": quantity}, timeout=5)
    except requests.RequestException:
        return {"error": "products service unavailable"}, 503
    if reply.status_code != 200:
        return {"error": "could not reserve stock"}, 409
    with engine.begin() as db:
        db.execute(text("INSERT INTO orders (product_id, quantity) VALUES (:p, :q)"),
                   {"p": product_id, "q": quantity})
    return {"status": "created"}, 201
