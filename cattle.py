"""Farmer accounts, cattle profiles and assessment history, stored in SQLite."""
import os
import secrets
import sqlite3
from contextlib import closing

from flask import Blueprint, g, jsonify, request
from itsdangerous import BadSignature, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "krishirakshak.db")
bp = Blueprint("cattle", __name__)

# A random key, created once, signs the login tokens. Never commit this file.
KEY_PATH = os.path.join(os.path.dirname(DB_PATH), ".secret_key")
if not os.path.exists(KEY_PATH):
    with open(KEY_PATH, "w") as handle:
        handle.write(secrets.token_hex(32))
with open(KEY_PATH) as handle:
    signer = URLSafeTimedSerializer(handle.read().strip(), salt="farmer-login")
TOKEN_SECONDS = 12 * 60 * 60
PUBLIC = {"cattle.register", "cattle.login"}

FIELDS = ("name", "type", "age", "breed", "gender", "photo")
RESULT_FIELDS = ("disease", "stage", "confidence", "recommendation")


def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


with closing(connect()) as db, db:
    db.executescript("""
        CREATE TABLE IF NOT EXISTS farmers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, phone TEXT NOT NULL UNIQUE,
            village TEXT, password_hash TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS cattle (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, type TEXT NOT NULL, age REAL,
            breed TEXT, gender TEXT NOT NULL, photo TEXT);
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cattle_id INTEGER NOT NULL REFERENCES cattle(id) ON DELETE CASCADE,
            disease TEXT NOT NULL, stage TEXT, confidence TEXT, recommendation TEXT,
            created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')));
    """)
    # Upgrade a database made before farmer accounts existed.
    if "farmer_id" not in [c["name"] for c in db.execute("PRAGMA table_info(cattle)")]:
        db.execute("ALTER TABLE cattle ADD COLUMN farmer_id INTEGER REFERENCES farmers(id)")
    if "photo" not in [c["name"] for c in db.execute("PRAGMA table_info(assessments)")]:
        db.execute("ALTER TABLE assessments ADD COLUMN photo TEXT")


@bp.before_request
def require_login():
    if request.method == "OPTIONS" or request.endpoint in PUBLIC:
        return None
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    try:
        g.farmer_id = signer.loads(token, max_age=TOKEN_SECONDS)
    except BadSignature:
        return jsonify({"error": "Please log in again"}), 401
    cattle_id = (request.view_args or {}).get("cattle_id")
    if cattle_id is not None:
        with closing(connect()) as db:
            owned = db.execute("SELECT 1 FROM cattle WHERE id=? AND farmer_id=?",
                               (cattle_id, g.farmer_id)).fetchone()
        if not owned:
            return jsonify({"error": "Not found"}), 404
    return None


def text_fields(*keys):
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValueError("A JSON request body is required")
    return [str(body.get(key) or "") for key in keys]


@bp.post("/auth/register")
def register():
    name, phone, village, password = text_fields("name", "phone", "village", "password")
    name, phone, village = name.strip(), phone.strip(), village.strip()
    if not name or len(name) > 60 or len(village) > 80:
        raise ValueError("Enter your name (and a village of 80 characters or fewer)")
    if not (len(phone) == 10 and phone.isdigit()):
        raise ValueError("Enter a 10-digit phone number")
    if not 8 <= len(password) <= 128:
        raise ValueError("The password must be 8 to 128 characters")
    try:
        with closing(connect()) as db, db:
            farmer_id = db.execute(
                "INSERT INTO farmers (name,phone,village,password_hash) VALUES (?,?,?,?)",
                (name, phone, village, generate_password_hash(password))).lastrowid
    except sqlite3.IntegrityError:
        return jsonify({"error": "That phone number is already registered"}), 409
    return jsonify({"token": signer.dumps(farmer_id)}), 201


@bp.post("/auth/login")
def login():
    phone, password = text_fields("phone", "password")
    with closing(connect()) as db:
        farmer = db.execute("SELECT * FROM farmers WHERE phone=?", (phone.strip(),)).fetchone()
    if not farmer or not check_password_hash(farmer["password_hash"], password):
        return jsonify({"error": "Wrong phone number or password"}), 401
    return jsonify({"token": signer.dumps(farmer["id"])})


@bp.get("/farmer/dashboard")
def dashboard():
    with closing(connect()) as db:
        farmer = db.execute("SELECT name,phone,village FROM farmers WHERE id=?", (g.farmer_id,)).fetchone()
        if not farmer:
            return jsonify({"error": "Please log in again"}), 401
        count = db.execute("SELECT COUNT(*) FROM cattle WHERE farmer_id=?", (g.farmer_id,)).fetchone()[0]
        recent = db.execute(
            "SELECT a.*, c.name AS cattle_name FROM assessments a JOIN cattle c ON c.id=a.cattle_id "
            "WHERE c.farmer_id=? ORDER BY a.id DESC LIMIT 5", (g.farmer_id,)).fetchall()
    return jsonify({**dict(farmer), "cattle_count": count, "recent": [dict(r) for r in recent]})


def read_profile():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ValueError("A JSON request body is required")
    data = {key: str(body.get(key) or "").strip() for key in FIELDS}
    if not data["name"] or len(data["name"]) > 60:
        raise ValueError("Name is required (60 characters or fewer)")
    if data["type"] not in ("Cow", "Buffalo"):
        raise ValueError("Type must be Cow or Buffalo")
    if data["gender"] not in ("Female", "Male"):
        raise ValueError("Gender must be Female or Male")
    if data["age"]:
        data["age"] = float(data["age"])
        if not 0 <= data["age"] <= 40:
            raise ValueError("Age must be between 0 and 40 years")
    else:
        data["age"] = None
    if data["photo"] and (not data["photo"].startswith("data:image/") or len(data["photo"]) > 700_000):
        raise ValueError("The photo is invalid or too large")
    return [data[key] for key in FIELDS]


@bp.errorhandler(ValueError)
def bad_request(exc):
    return jsonify({"error": str(exc)}), 400


@bp.get("/cattle")
def list_cattle():
    with closing(connect()) as db:
        rows = db.execute("SELECT * FROM cattle WHERE farmer_id=? ORDER BY name", (g.farmer_id,))
        return jsonify([dict(r) for r in rows])


@bp.post("/cattle")
def add_cattle():
    values = read_profile()
    with closing(connect()) as db, db:
        cur = db.execute(f"INSERT INTO cattle ({','.join(FIELDS)},farmer_id) VALUES (?,?,?,?,?,?,?)",
                         values + [g.farmer_id])
    return jsonify({"id": cur.lastrowid}), 201


@bp.put("/cattle/<int:cattle_id>")
def edit_cattle(cattle_id):
    values = read_profile()
    with closing(connect()) as db, db:
        cur = db.execute(
            f"UPDATE cattle SET {','.join(f + '=?' for f in FIELDS)} WHERE id=?", values + [cattle_id])
    return (jsonify({"id": cattle_id}), 200) if cur.rowcount else (jsonify({"error": "Not found"}), 404)


@bp.delete("/cattle/<int:cattle_id>")
def delete_cattle(cattle_id):
    with closing(connect()) as db, db:
        cur = db.execute("DELETE FROM cattle WHERE id=?", (cattle_id,))
    return ("", 204) if cur.rowcount else (jsonify({"error": "Not found"}), 404)


@bp.get("/cattle/<int:cattle_id>/assessments")
def history(cattle_id):
    with closing(connect()) as db:
        rows = db.execute("SELECT * FROM assessments WHERE cattle_id=? ORDER BY id DESC", (cattle_id,))
        return jsonify([dict(r) for r in rows])


@bp.post("/cattle/<int:cattle_id>/assessments")
def save_assessment(cattle_id):
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not body.get("disease"):
        raise ValueError("An assessment result is required")
    values = [str(body.get(key) or "")[:500] for key in RESULT_FIELDS]
    photo = str(body.get("photo") or "")
    if photo and (not photo.startswith("data:image/") or len(photo) > 700_000):
        raise ValueError("The photo is invalid or too large")
    try:
        with closing(connect()) as db, db:
            db.execute(
                "INSERT INTO assessments (cattle_id,disease,stage,confidence,recommendation,photo) VALUES (?,?,?,?,?,?)",
                [cattle_id] + values + [photo])
    except sqlite3.IntegrityError:
        return jsonify({"error": "Not found"}), 404
    return jsonify({"saved": True}), 201
