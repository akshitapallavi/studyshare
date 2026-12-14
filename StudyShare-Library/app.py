
from pathlib import Path
import os
import sqlite3
import uuid
from functools import wraps
from contextlib import contextmanager

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, abort, send_from_directory, make_response
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename


# Project folders
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = Path(
    os.environ.get("STUDYSHARE_DATA_DIR", str(BASE_DIR))
).expanduser()

DATA_DIR.mkdir(parents=True, exist_ok=True)

UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "studyshare.db"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# Flask app
app = Flask(
    __name__,
    template_folder="templates",
    static_folder="static"
)

app.config.update(
    SECRET_KEY=os.environ.get(
        "STUDYSHARE_SECRET",
        "change-this-secret-before-deployment"
    ),
    MAX_CONTENT_LENGTH=25 * 1024 * 1024,
    UPLOAD_FOLDER=str(UPLOAD_DIR),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get(
        "COOKIE_SECURE", "false"
    ).lower() == "true"
)


# Allowed file formats
ALLOWED_EXTENSIONS = {
    "pdf", "doc", "docx", "txt", "rtf",
    "ppt", "pptx", "xls", "xlsx", "csv",
    "jpg", "jpeg", "png", "gif", "webp", "bmp",
    "py", "java", "c", "cpp", "js",
    "html", "css", "json", "xml", "sql",
    "zip", "rar", "7z", "mp3", "wav", "mp4",
    "md", "ipynb", "tex", "odt", "ods", "odp"
}

IMAGE_EXTENSIONS = {
    "jpg", "jpeg", "png", "gif", "webp", "bmp"
}

TEXT_EXTENSIONS = {
    "txt", "csv", "py", "java", "c", "cpp",
    "js", "html", "css", "json", "xml",
    "sql", "md", "tex", "rtf"
}

PREVIEW_LIMIT = 1_000_000


# Database connection
@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Create database tables
def init_db():
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                subject TEXT NOT NULL,
                subtopic TEXT NOT NULL,
                description TEXT NOT NULL,
                tags TEXT NOT NULL DEFAULT '',
                original_filename TEXT NOT NULL,
                stored_filename TEXT NOT NULL UNIQUE,
                extension TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id)
                    REFERENCES users(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_notes_subject
            ON notes(subject);

            CREATE INDEX IF NOT EXISTS idx_notes_created
            ON notes(created_at DESC);
        """)


# Login protection
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


# Check file extension
def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# Get note
def get_note_or_404(note_id):
    with get_db() as db:
        note = db.execute("""
            SELECT notes.*, users.name AS uploader
            FROM notes
            JOIN users ON users.id = notes.user_id
            WHERE notes.id = ?
        """, (note_id,)).fetchone()

    if note is None:
        abort(404)

    return note


# Current user
@app.context_processor
def inject_user():
    return {"current_user": session.get("user_name")}


# Home page
@app.route("/")
def index():
    if "user_id" not in session:
        return redirect(url_for("login"))

    query = request.args.get("q", "").strip()
    subject_filter = request.args.get("subject", "").strip()

    sql = """
        SELECT notes.*, users.name AS uploader
        FROM notes
        JOIN users ON users.id = notes.user_id
        WHERE 1=1
    """

    params = []

    if query:
        like = f"%{query}%"
        sql += """
            AND (
                notes.title LIKE ?
                OR notes.subject LIKE ?
                OR notes.subtopic LIKE ?
                OR notes.description LIKE ?
                OR notes.tags LIKE ?
                OR users.name LIKE ?
            )
        """
        params.extend([like] * 6)

    if subject_filter:
        sql += " AND notes.subject = ?"
        params.append(subject_filter)

    sql += " ORDER BY notes.created_at DESC, notes.id DESC"

    with get_db() as db:
        notes = db.execute(sql, params).fetchall()

        subjects = [
            r["subject"]
            for r in db.execute("""
                SELECT DISTINCT subject
                FROM notes
                ORDER BY subject COLLATE NOCASE
            """).fetchall()
        ]

        total_notes = db.execute(
            "SELECT COUNT(*) FROM notes"
        ).fetchone()[0]

    return render_template(
        "index.html",
        notes=notes,
        subjects=subjects,
        query=query,
        subject_filter=subject_filter,
        total_notes=total_notes
    )


# Registration
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please complete every field.", "error")

        elif len(name) > 80 or len(email) > 160 or len(password) < 8:
            flash(
                "Use a name/email within the limits and a password of at least 8 characters.",
                "error"
            )

        else:
            try:
                with get_db() as db:
                    db.execute("""
                        INSERT INTO users
                        (name, email, password_hash)
                        VALUES (?, ?, ?)
                    """, (
                        name,
                        email,
                        generate_password_hash(password)
                    ))

                flash(
                    "Your library account is ready. Please sign in.",
                    "success"
                )

                return redirect(url_for("login"))

            except sqlite3.IntegrityError:
                flash(
                    "That email is already registered. Try signing in.",
                    "error"
                )

    return render_template("register.html")


# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        if user and check_password_hash(
            user["password_hash"], password
        ):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            flash(
                f"Welcome back, {user['name']}.",
                "success"
            )

            return redirect(url_for("index"))

        flash(
            "Email or password was not recognised.",
            "error"
        )

    return render_template("login.html")


# Logout
@app.route("/logout")
@login_required
def logout():
    session.clear()

    flash(
        "You have signed out safely.",
        "info"
    )

    return redirect(url_for("login"))


# Upload notes
@app.route("/upload", methods=["GET", "POST"])
@login_required
def upload():

    if request.method == "POST":

        title = request.form.get("title", "").strip()
        subject = request.form.get("subject", "").strip()
        subtopic = request.form.get("subtopic", "").strip()
        description = request.form.get("description", "").strip()
        tags = request.form.get("tags", "").strip()

        file = request.files.get("file")

        if not all([title, subject, subtopic, description]) or not file or not file.filename:
            flash(
                "Complete the note details and choose a file.",
                "error"
            )

        elif not allowed_file(file.filename):
            flash(
                "That file type is not supported.",
                "error"
            )

        elif (
            len(title) > 140
            or len(subject) > 80
            or len(subtopic) > 120
            or len(tags) > 300
        ):
            flash(
                "One or more fields exceed the allowed length.",
                "error"
            )

        else:
            original = secure_filename(file.filename) or "study-material"
            ext = original.rsplit(".", 1)[1].lower()

            stored = f"{uuid.uuid4().hex}.{ext}"
            destination = UPLOAD_DIR / stored

            file.save(destination)

            try:
                with get_db() as db:
                    db.execute("""
                        INSERT INTO notes (
                            user_id, title, subject, subtopic,
                            description, tags, original_filename,
                            stored_filename, extension, file_size
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        session["user_id"],
                        title,
                        subject,
                        subtopic,
                        description,
                        tags,
                        original,
                        stored,
                        ext,
                        destination.stat().st_size
                    ))

                flash(
                    "Your resource has been added to the library.",
                    "success"
                )

                return redirect(url_for("index"))

            except Exception:
                destination.unlink(missing_ok=True)

                app.logger.exception(
                    "Could not save uploaded note"
                )

                flash(
                    "The upload could not be saved. Please try again.",
                    "error"
                )

    return render_template("upload.html")


# Note details
@app.route("/note/<int:note_id>")
@login_required
def note_detail(note_id):
    note = get_note_or_404(note_id)

    return render_template(
        "note_detail.html",
        note=note
    )


# Preview
@app.route("/note/<int:note_id>/preview")
@login_required
def preview(note_id):

    note = get_note_or_404(note_id)
    path = UPLOAD_DIR / note["stored_filename"]

    if not path.is_file():
        abort(404)

    ext = note["extension"].lower()

    if ext == "pdf" or ext in IMAGE_EXTENSIONS:

        response = make_response(
            send_from_directory(
                UPLOAD_DIR,
                note["stored_filename"],
                as_attachment=False
            )
        )

        response.headers["X-Content-Type-Options"] = "nosniff"

        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; img-src 'self' data:; "
            "style-src 'unsafe-inline'; sandbox"
        )

        return response

    if ext in TEXT_EXTENSIONS:

        if path.stat().st_size > PREVIEW_LIMIT:
            flash(
                "This text file is too large for an in-browser preview. Please download it.",
                "info"
            )

            return redirect(
                url_for("note_detail", note_id=note_id)
            )

        try:
            content = path.read_text(
                encoding="utf-8",
                errors="replace"
            )

        except OSError:
            abort(404)

        return render_template(
            "text_preview.html",
            note=note,
            content=content
        )

    flash(
        "A browser preview is not available for this format. You can download the file instead.",
        "info"
    )

    return redirect(
        url_for("note_detail", note_id=note_id)
    )


# Download
@app.route("/note/<int:note_id>/download")
@login_required
def download(note_id):

    note = get_note_or_404(note_id)

    if not (UPLOAD_DIR / note["stored_filename"]).is_file():
        abort(404)

    return send_from_directory(
        UPLOAD_DIR,
        note["stored_filename"],
        as_attachment=True,
        download_name=note["original_filename"]
    )


# File too large
@app.errorhandler(413)
def too_large(_error):

    flash(
        "That file is larger than the 25 MB upload limit.",
        "error"
    )

    return redirect(url_for("upload"))


# Page not found
@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


# Initialize database
init_db()


# Local development
if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
