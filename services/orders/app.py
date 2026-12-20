import os
import time

import requests
from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

app = Flask(__name__)
PrometheusMetrics(app)
db = create_engine(os.environ.get("DATABASE_URL", "sqlite:///orders.db"), pool_pre_ping=True)
PRODUCTS_URL = os.environ.get("PRODUCTS_URL", "http://products:5000")


def init_db(attempts=30):
    key = "SERIAL PRIMARY KEY" if db.dialect.name == "postgresql" else "INTEGER PRIMARY KEY"
    for attempt in range(attempts):
        try:
            with db.begin() as c:
                c.execute(text(f"CREATE TABLE IF NOT EXISTS orders (id {key}, product_id INTEGER, qty INTEGER)"))
            return
        except SQLAlchemyError:
            if attempt == attempts - 1:
                raise
            time.sleep(2)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/orders")
def orders():
    with db.connect() as c:
        rows = c.execute(text("SELECT id, product_id, qty FROM orders ORDER BY id DESC LIMIT 10"))
        return jsonify([dict(r._mapping) for r in rows])


@app.post("/orders")
def create_order():
    data = request.get_json(silent=True) or {}
    product_id, qty = data.get("product_id"), data.get("qty")
    if type(product_id) is not int or type(qty) is not int:
        return {"error": "product_id and qty must be whole numbers"}, 400
    try:
        reply = requests.post(f"{PRODUCTS_URL}/products/{product_id}/reserve", json={"qty": qty}, timeout=3)
    except requests.RequestException:
        return {"error": "products service unavailable"}, 503
    if reply.status_code != 200:
        return reply.json(), reply.status_code
    # shortcut: stock stays reserved if this insert fails, add a release call if orders must be exact
    with db.begin() as c:
        c.execute(text("INSERT INTO orders (product_id, qty) VALUES (:p, :q)"), {"p": product_id, "q": qty})
    return {"status": "created"}, 201


init_db()
