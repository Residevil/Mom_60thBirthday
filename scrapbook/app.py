import os
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, abort
from werkzeug.utils import secure_filename
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"
AUDIO_UPLOAD_DIR = STATIC_DIR / "audio" / "uploads"
INSTANCE_DIR = BASE_DIR / "instance"
DB_PATH = INSTANCE_DIR / "messages.db"

ALLOWED_AUDIO_EXTENSIONS = {"mp3", "m4a", "wav", "aac", "ogg"}
MAX_CONTENT_LENGTH_MB = 25


def create_app() -> Flask:
    load_dotenv(BASE_DIR / ".env", override=False)

    app = Flask(__name__, instance_path=str(INSTANCE_DIR))

    # Secret key and basic config
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", os.urandom(24))
    app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH_MB * 1024 * 1024

    # Admin password
    app.config["ADMIN_PASSWORD"] = os.getenv("ADMIN_PASSWORD", "change-this-password")

    # Ensure required directories exist
    INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    # Routes
    register_routes(app)

    # CLI
    register_cli(app)

    return app


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_db_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT,
                message TEXT NOT NULL,
                audio_path TEXT,
                created_at TEXT NOT NULL,
                approved INTEGER NOT NULL DEFAULT 0
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def allowed_audio_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_AUDIO_EXTENSIONS


def save_audio_file(file_storage) -> Optional[str]:
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_audio_file(file_storage.filename):
        raise ValueError("Unsupported audio format. Allowed: " + ", ".join(sorted(ALLOWED_AUDIO_EXTENSIONS)))

    original_name = secure_filename(file_storage.filename)
    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    dest_path = AUDIO_UPLOAD_DIR / unique_name
    file_storage.save(dest_path)

    # Return web path relative to static
    rel_path = dest_path.relative_to(STATIC_DIR).as_posix()
    return f"/static/{rel_path}"


def fetch_messages(approved_only: bool = True) -> List[sqlite3.Row]:
    conn = get_db_connection()
    try:
        if approved_only:
            rows = conn.execute(
                "SELECT * FROM messages WHERE approved = 1 ORDER BY datetime(created_at) DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM messages ORDER BY datetime(created_at) DESC"
            ).fetchall()
        return rows
    finally:
        conn.close()


def insert_message(name: str, email: Optional[str], message_text: str, audio_path: Optional[str]) -> int:
    conn = get_db_connection()
    try:
        cur = conn.execute(
            "INSERT INTO messages (name, email, message, audio_path, created_at, approved) VALUES (?, ?, ?, ?, ?, 0)",
            (name, email, message_text, audio_path, datetime.utcnow().isoformat()),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def set_message_approval(message_id: int, approved: bool) -> None:
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE messages SET approved = ? WHERE id = ?",
            (1 if approved else 0, message_id),
        )
        conn.commit()
    finally:
        conn.close()


def delete_message(message_id: int) -> None:
    conn = get_db_connection()
    try:
        conn.execute("DELETE FROM messages WHERE id = ?", (message_id,))
        conn.commit()
    finally:
        conn.close()


def load_json(path: Path):
    import json

    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def is_admin() -> bool:
    return bool(session.get("admin_logged_in"))


def require_admin():
    if not is_admin():
        abort(403)


def register_routes(app: Flask) -> None:
    @app.route("/")
    def home():
        hero_images = []
        gallery_path = DATA_DIR / "gallery.json"
        if gallery_path.exists():
            try:
                gallery = load_json(gallery_path)
                hero_images = [item.get("image") for item in gallery[:5] if item.get("image")]
            except Exception:
                hero_images = []
        return render_template("index.html", hero_images=hero_images)

    @app.route("/timeline")
    def timeline():
        timeline_events = []
        timeline_path = DATA_DIR / "timeline.json"
        if timeline_path.exists():
            timeline_events = load_json(timeline_path)
        return render_template("timeline.html", timeline_events=timeline_events)

    @app.route("/gallery")
    def gallery():
        gallery_items = []
        gallery_path = DATA_DIR / "gallery.json"
        if gallery_path.exists():
            gallery_items = load_json(gallery_path)
        return render_template("gallery.html", gallery_items=gallery_items)

    @app.route("/messages", methods=["GET", "POST"])
    def messages():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip() or None
            message_text = request.form.get("message", "").strip()
            audio_file = request.files.get("audio")

            if not name or not message_text:
                flash("Name and message are required.", "error")
                return redirect(url_for("messages"))

            audio_path = None
            try:
                if audio_file and audio_file.filename:
                    audio_path = save_audio_file(audio_file)
            except ValueError as ve:
                flash(str(ve), "error")
                return redirect(url_for("messages"))

            insert_message(name, email, message_text, audio_path)
            flash("Thank you! Your message was submitted and will appear once approved.", "success")
            return redirect(url_for("messages"))

        approved_messages = fetch_messages(approved_only=True)
        return render_template("message_wall.html", messages=approved_messages)

    @app.route("/admin/login", methods=["GET", "POST"])
    def admin_login():
        if request.method == "POST":
            password = request.form.get("password", "")
            if password == app.config["ADMIN_PASSWORD"]:
                session["admin_logged_in"] = True
                flash("Logged in.", "success")
                return redirect(url_for("admin"))
            flash("Invalid password.", "error")
        return render_template("admin_login.html")

    @app.route("/admin/logout")
    def admin_logout():
        session.pop("admin_logged_in", None)
        flash("Logged out.", "info")
        return redirect(url_for("home"))

    @app.route("/admin")
    def admin():
        if not is_admin():
            return redirect(url_for("admin_login"))
        all_messages = fetch_messages(approved_only=False)
        return render_template("admin.html", messages=all_messages)

    @app.post("/admin/approve/<int:message_id>")
    def admin_approve(message_id: int):
        require_admin()
        set_message_approval(message_id, True)
        flash("Message approved.", "success")
        return redirect(url_for("admin"))

    @app.post("/admin/unapprove/<int:message_id>")
    def admin_unapprove(message_id: int):
        require_admin()
        set_message_approval(message_id, False)
        flash("Message unapproved.", "info")
        return redirect(url_for("admin"))

    @app.post("/admin/delete/<int:message_id>")
    def admin_delete(message_id: int):
        require_admin()
        delete_message(message_id)
        flash("Message deleted.", "info")
        return redirect(url_for("admin"))

    # Optional: serve uploaded audio directly (Flask static will handle it; this is explicit if needed)
    @app.route("/static/audio/uploads/<path:filename>")
    def uploaded_audio(filename):
        return send_from_directory(AUDIO_UPLOAD_DIR, filename)


def register_cli(app: Flask) -> None:
    @app.cli.command("init-db")
    def init_db_command():
        """Initialize the SQLite database."""
        init_db()
        print("Initialized the database at", DB_PATH)


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        init_db()
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=True)