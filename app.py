from pathlib import Path
import os
import sqlite3
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "freshcart.db"

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def initialize_database():
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL CHECK(price >= 0),
                stock INTEGER NOT NULL CHECK(stock >= 0)
            )
        """)
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
                [
                    ("Fresh Apples", "Fruits", 280.00, 35),
                    ("Potatoes", "Vegetables", 60.00, 80),
                    ("Full Cream Milk", "Dairy", 95.00, 24),
                    ("Brown Bread", "Bakery", 75.00, 18),
                ],
            )

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/products")
def get_products():
    with get_db_connection() as conn:
        rows = conn.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    products = [dict(row) for row in rows]
    return jsonify({"count": len(products), "products": products}), 200

@app.post("/api/products")
def create_product():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip()
    try:
        price = float(data.get("price"))
        stock = int(data.get("stock"))
    except (TypeError, ValueError):
        return jsonify({"error": "Price and stock must be valid numbers."}), 400

    if not name or not category:
        return jsonify({"error": "Product name and category are required."}), 400
    if price < 0 or stock < 0:
        return jsonify({"error": "Price and stock cannot be negative."}), 400

    with get_db_connection() as conn:
        cur = conn.execute(
            "INSERT INTO products (name, category, price, stock) VALUES (?, ?, ?, ?)",
            (name, category, price, stock),
        )
        row = conn.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify(dict(row)), 201

@app.put("/api/products/<int:product_id>")
def update_product(product_id):
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    category = str(data.get("category", "")).strip()
    try:
        price = float(data.get("price"))
        stock = int(data.get("stock"))
    except (TypeError, ValueError):
        return jsonify({"error": "Price and stock must be valid numbers."}), 400

    if not name or not category or price < 0 or stock < 0:
        return jsonify({"error": "Enter valid product details."}), 400

    with get_db_connection() as conn:
        cur = conn.execute(
            """UPDATE products
               SET name = ?, category = ?, price = ?, stock = ?
               WHERE id = ?""",
            (name, category, price, stock, product_id),
        )
        if cur.rowcount == 0:
            return jsonify({"error": "Product not found."}), 404
        row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    return jsonify(dict(row)), 200

@app.delete("/api/products/<int:product_id>")
def delete_product(product_id):
    with get_db_connection() as conn:
        cur = conn.execute("DELETE FROM products WHERE id = ?", (product_id,))
        if cur.rowcount == 0:
            return jsonify({"error": "Product not found."}), 404
    return jsonify({"message": "Product deleted.", "deleted_id": product_id}), 200

# Create the SQLite schema and demo records when the app module loads.
# This also runs when Gunicorn imports app:app on the hosting platform.
initialize_database()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
