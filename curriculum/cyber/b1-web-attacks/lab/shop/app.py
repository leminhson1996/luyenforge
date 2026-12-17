"""Deliberately vulnerable shop API. Lab use only: it builds SQL by string concatenation."""
import os
import sqlite3

from flask import Flask, jsonify, request

DB = "/tmp/shop.db"
app = Flask(__name__)


def init_db():
    if os.path.exists(DB):
        os.remove(DB)
    db = sqlite3.connect(DB)
    db.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT);
        CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, price REAL, hidden INTEGER DEFAULT 0);
        CREATE TABLE secrets (id INTEGER PRIMARY KEY, name TEXT, value TEXT);
        INSERT INTO users (username, password, role) VALUES
            ('admin', 'Wq7!vN2#kLm9$zRt', 'admin'), ('alice', 'sunshine1', 'customer');
        INSERT INTO products (name, price, hidden) VALUES
            ('Mechanical keyboard', 129.0, 0), ('USB-C dock', 89.5, 0), ('Laptop stand', 45.0, 0),
            ('Staff-only test item', 0.01, 1);
    """)
    db.execute("INSERT INTO secrets (name, value) VALUES ('flag', ?)", (os.environ.get("FORGE_FLAG", "FORGE{unset}"),))
    db.commit()
    db.close()


def query(sql):
    db = sqlite3.connect(DB)
    try:
        return db.execute(sql).fetchall()
    finally:
        db.close()


@app.get("/")
def index():
    return jsonify(service="shop-api", endpoints=["POST /login (form: username, password)", "GET /search?q="])


@app.post("/login")
def login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")
    sql = f"SELECT username, role FROM users WHERE username = '{username}' AND password = '{password}'"
    try:
        rows = query(sql)
    except sqlite3.Error as e:
        return jsonify(error=str(e), query=sql), 500
    if not rows:
        return jsonify(error="invalid credentials"), 401
    return jsonify(message=f"Welcome, {rows[0][0]}", role=rows[0][1])


@app.get("/search")
def search():
    q = request.args.get("q", "")
    sql = f"SELECT name, price FROM products WHERE hidden = 0 AND name LIKE '%{q}%'"
    try:
        rows = query(sql)
    except sqlite3.Error as e:
        return jsonify(error=str(e), query=sql), 500
    return jsonify(results=[{"name": r[0], "price": r[1]} for r in rows])


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=8000)
