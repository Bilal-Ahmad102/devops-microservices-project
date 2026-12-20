"""Products service: owns the catalogue and stock."""
import os
import time

from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError, OperationalError

engine = create_engine(os.getenv("DATABASE_URL", "sqlite:///products.db"), pool_pre_ping=True)


def init_db(retries=30):
    for _ in range(retries):
        try:
            with engine.begin() as db:
                db.execute(text("CREATE TABLE IF NOT EXISTS products "
                                "(id INTEGER PRIMARY KEY, name TEXT, price NUMERIC, stock INTEGER)"))
                if not db.execute(text("SELECT COUNT(*) FROM products")).scalar():
                    db.execute(text("INSERT INTO products VALUES "
                                    "(1,'Keyboard',25,100000),(2,'Mouse',10,100000),(3,'Monitor',150,100000)"))
            return
        except (OperationalError, IntegrityError):  # database not ready, or another replica seeded first
            time.sleep(1)
    raise RuntimeError("database unavailable")


app = Flask(__name__)
PrometheusMetrics(app)
init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def products():
    with engine.connect() as db:
        rows = db.execute(text("SELECT id, name, price, stock FROM products ORDER BY id"))
        return jsonify([{"id": r.id, "name": r.name, "price": float(r.price), "stock": r.stock} for r in rows])


@app.post("/products/<int:product_id>/reserve")
def reserve(product_id):
    quantity = (request.get_json(silent=True) or {}).get("quantity")
    if type(quantity) is not int or quantity < 1:
        return {"error": "quantity must be a positive integer"}, 400
    with engine.begin() as db:
        done = db.execute(text("UPDATE products SET stock = stock - :q WHERE id = :id AND stock >= :q"),
                          {"q": quantity, "id": product_id}).rowcount
    return ({"reserved": quantity}, 200) if done else ({"error": "not enough stock"}, 409)
