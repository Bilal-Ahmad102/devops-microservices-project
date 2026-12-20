import os
import time

from flask import Flask, jsonify, request
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

app = Flask(__name__)
PrometheusMetrics(app)
db = create_engine(os.environ.get("DATABASE_URL", "sqlite:///products.db"), pool_pre_ping=True)


def init_db(attempts=30):
    # Retries while the database starts, or while another replica is creating the table.
    for attempt in range(attempts):
        try:
            with db.begin() as c:
                c.execute(text("CREATE TABLE IF NOT EXISTS products "
                               "(id INTEGER PRIMARY KEY, name TEXT, price NUMERIC, stock INTEGER)"))
                c.execute(text("INSERT INTO products VALUES (1,'Keyboard',25,1000000),"
                               "(2,'Mouse',10,1000000),(3,'Monitor',150,1000000) "
                               "ON CONFLICT (id) DO NOTHING"))
            return
        except SQLAlchemyError:
            if attempt == attempts - 1:
                raise
            time.sleep(2)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/products")
def products():
    with db.connect() as c:
        rows = c.execute(text("SELECT id, name, price, stock FROM products ORDER BY id"))
        return jsonify([{**r._mapping, "price": float(r.price)} for r in rows])


@app.post("/products/<int:product_id>/reserve")
def reserve(product_id):
    qty = (request.get_json(silent=True) or {}).get("qty")
    if type(qty) is not int or not 1 <= qty <= 100:
        return {"error": "qty must be a whole number from 1 to 100"}, 400
    with db.begin() as c:
        # One statement, so two buyers cannot take the same stock.
        done = c.execute(text("UPDATE products SET stock = stock - :q WHERE id = :i AND stock >= :q"),
                         {"q": qty, "i": product_id}).rowcount
    if not done:
        return {"error": "unknown product or not enough stock"}, 409
    return {"reserved": qty}


init_db()
