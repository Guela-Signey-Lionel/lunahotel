import os
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_from_directory
from pathlib import Path
import json

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-key")
ADMIN_USER = os.environ.get("ADMIN_USER", "Signey Lionel GUELA")
ADMIN_PASS = os.environ.get("ADMIN_PASS", "123456")

BASE_DIR = Path(__file__).parent
DATA_FILE = BASE_DIR / "data" / "data.json"

def load_data():
    if not DATA_FILE.exists():
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({
                "rooms": [],
                "conferences": [],
                "catering": [],
                "clients": [],
                "reservations": []
            }, f, ensure_ascii=False, indent=2)
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def require_admin():
    return session.get("is_admin") is True

@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")

@app.after_request
def add_security_headers(resp):
    csp = (
        "default-src 'self'; "
        "img-src 'self' data: https:; "
        "style-src 'self' 'unsafe-inline' https:; "
        "script-src 'self' 'unsafe-inline' https:; "
        "font-src 'self' https:; "
        "connect-src 'self'; "
        "frame-src https://www.google.com https://www.google.com/maps;"
    )
    resp.headers.setdefault("Content-Security-Policy", csp)
    resp.headers.setdefault("Referrer-Policy", "no-referrer-when-downgrade")
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    return resp

@app.route("/admin/login", methods=["GET", "POST"]) 
def admin_login():
    if request.method == "GET":
        return render_template("admin_login.html")
    username = request.form.get("username")
    password = request.form.get("password")
    if username == ADMIN_USER and password == ADMIN_PASS:
        session["is_admin"] = True
        return redirect(url_for("admin_dashboard"))
    return render_template("admin_login.html", error="Identifiants invalides")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route("/admin")
def admin_dashboard():
    if not require_admin():
        return redirect(url_for("admin_login"))
    data = load_data()
    return render_template("admin_dashboard.html", data=data)

# API endpoints
@app.route("/api/reservations", methods=["GET", "POST"]) 
def api_reservations():
    data = load_data()
    if request.method == "GET":
        return jsonify(data.get("reservations", []))
    payload = request.get_json(force=True)
    data["reservations"].append(payload)
    save_data(data)
    return jsonify({"status": "ok"}), 201

@app.route("/api/<collection>", methods=["GET"]) 
def api_collection_get(collection):
    data = load_data()
    if collection not in ["rooms", "conferences", "catering", "clients"]:
        return jsonify({"error": "unknown collection"}), 404
    return jsonify(data.get(collection, []))

@app.route("/admin/api/<collection>", methods=["POST"]) 
def admin_api_add(collection):
    if not require_admin():
        return jsonify({"error": "unauthorized"}), 401
    data = load_data()
    if collection not in ["rooms", "conferences", "catering", "clients"]:
        return jsonify({"error": "unknown collection"}), 404
    item = request.get_json(force=True)
    data[collection].append(item)
    save_data(data)
    return jsonify({"status": "ok"}), 201

@app.route("/admin/api/<collection>/<int:index>", methods=["DELETE"]) 
def admin_api_delete(collection, index):
    if not require_admin():
        return jsonify({"error": "unauthorized"}), 401
    data = load_data()
    items = data.get(collection)
    if items is None or index < 0 or index >= len(items):
        return jsonify({"error": "not found"}), 404
    items.pop(index)
    save_data(data)
    return jsonify({"status": "ok"})

@app.route("/admin/api/<collection>/<int:index>", methods=["PUT"]) 
def admin_api_update(collection, index):
    if not require_admin():
        return jsonify({"error": "unauthorized"}), 401
    data = load_data()
    items = data.get(collection)
    if items is None or index < 0 or index >= len(items):
        return jsonify({"error": "not found"}), 404
    items[index] = request.get_json(force=True)
    save_data(data)
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    app.run(host=host, port=port, debug=True)
