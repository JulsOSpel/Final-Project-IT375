"""
IT375 Final Project - Track B: INTENTIONALLY INSECURE BASELINE
SecureNotes: a tiny notes app with users and an admin.

WARNING: This application contains deliberate security flaws for teaching.
Run it only on your own computer (localhost). Never deploy it or put real data in it.
Your job in Track B: find the problems, fix them, and document what you did.
"""
# My fix
import os
import re
import sqlite3
from cryptography.fernet import Fernet
from flask import Flask, request, session, redirect, render_template, g, abort
from jinja2 import DictLoader
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "secret123"
DB = "securenotes.db"
#My Fix
KEY_FILE = "data.key"
#My Fix
USERNAME_RE = re.compile(r"[A-Za-z0-9_.-]{3,32}")
PASSWORD_MIN = 12
PASSWORD_MAX = 128
TITLE_MAX = 100
BODY_MAX = 5000
SEARCH_MAX = 100
def load_data_key():
    key = os.environ.get("SECURENOTES_DATA_KEY")
    if key:
        return key.encode()
    if not os.path.exists(KEY_FILE):
        with open(KEY_FILE, "wb") as f:
            f.write(Fernet.generate_key())
        os.chmod(KEY_FILE, 0o600)
    with open(KEY_FILE, "rb") as f:
        return f.read().strip()

fernet = Fernet(load_data_key())

def encrypt_ssn(ssn):
    return fernet.encrypt(ssn.encode()).decode()

def mask_ssn(token):
    if not token:
        return ""
    return "***-**-" + fernet.decrypt(token.encode()).decode()[-4:]

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB)
    #My Fix
    db.executescript(
        """
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS notes;
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                            password TEXT NOT NULL, role TEXT, ssn TEXT);
        CREATE TABLE notes (id INTEGER PRIMARY KEY, owner_id INTEGER, title TEXT, body TEXT);
        """
    )
    db.execute("INSERT INTO users (username, password, role, ssn) VALUES (?,?,?,?)",
               ("admin", generate_password_hash("admin123"), "admin", encrypt_ssn("000-00-0001")))
    db.execute("INSERT INTO users (username, password, role, ssn) VALUES (?,?,?,?)",
               ("alice", generate_password_hash("password1"), "user", encrypt_ssn("000-00-0002")))
    db.execute("INSERT INTO notes (owner_id, title, body) VALUES (2, 'Welcome', 'My first note')")
    db.execute("INSERT INTO notes (owner_id, title, body) VALUES (1, 'Admin only', 'Backup code: 7731')")
    db.commit()
    db.close()

#My Fix
TEMPLATES = {
    "layout.html": """
<!doctype html><title>SecureNotes</title>
<h1>SecureNotes</h1>
<p>{% if session.get('user') %}Logged in as {{ session['user'] }} |
<a href="/notes">My notes</a> | <a href="/search">Search</a> |
<a href="/admin">Admin</a> | <a href="/logout">Logout</a>
{% else %}<a href="/login">Login</a> | <a href="/register">Register</a>{% endif %}</p><hr>
{% block content %}{% endblock %}
""",
    "index.html": """
{% extends "layout.html" %}
{% block content %}<p>Welcome to SecureNotes.</p>{% endblock %}
""",
    "register.html": """
{% extends "layout.html" %}
{% block content %}
{% if error %}<p>{{ error }}</p>{% endif %}
<form method="post">User <input name="username" value="{{ username }}"> Password
<input type="password" name="password"> <input type="hidden" name="role" value="user">
<button>Register</button></form>
{% endblock %}
""",
    "login.html": """
{% extends "layout.html" %}
{% block content %}
{% if error %}<p>{{ error }}</p>{% endif %}
<form method="post">User <input name="username"> Password
<input type="password" name="password"> <button>Login</button></form>
{% endblock %}
""",
    "notes.html": """
{% extends "layout.html" %}
{% block content %}
<h2>My notes</h2>
{% if error %}<p>{{ error }}</p>{% endif %}
<ul>{% for r in rows %}<li><a href="/note/{{ r['id'] }}">{{ r['title'] }}</a></li>{% endfor %}</ul>
<form method="post">Title <input name="title"> Body <input name="body">
<button>Add note</button></form>
{% endblock %}
""",
    "note.html": """
{% extends "layout.html" %}
{% block content %}
<h2>{{ title }}</h2>
<p>{{ body }}</p>
{% endblock %}
""",
    "search.html": """
{% extends "layout.html" %}
{% block content %}
{% if error %}<p>{{ error }}</p>{% endif %}
<form>Search <input name="q"><button>Go</button></form>
{% if q %}
<p>Results for {{ q }}:</p>
<ul>{% for r in rows %}<li>{{ r['title'] }}</li>{% endfor %}</ul>
{% endif %}
{% endblock %}
""",
    "error.html": """
{% extends "layout.html" %}
{% block content %}
<h2>Error {{ code }}</h2>
<p>{{ message }}</p>
<p><a href="/">Return home</a></p>
{% endblock %}
""",
    "admin.html": """
{% extends "layout.html" %}
{% block content %}
<h2>Admin: all users</h2>
<table border=1>
{% for u in users %}<tr><td>{{ u['id'] }}</td><td>{{ u['username'] }}</td><td>{{ u['password'] }}</td>
<td>{{ u['role'] }}</td><td>{{ u['ssn'] }}</td></tr>{% endfor %}
</table>
{% endblock %}
""",
}

app.jinja_loader = DictLoader(TEMPLATES)

@app.route("/")
def index():
    #My Fix    
    return render_template("index.html")

#My Fix 
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u = request.form.get("username", "").strip()
        p = request.form.get("password", "")
        role = request.form.get("role", "user")
        error = validate_registration(u, p)
        if error:
            return render_template("register.html", error=error, username=u), 400
        h = generate_password_hash(p)
        db = get_db()
        try:
            db.execute("INSERT INTO users (username, password, role, ssn) VALUES (?, ?, ?, '')", (u, h, role))
            db.commit()
        except sqlite3.IntegrityError:
            return render_template("register.html", error="That username is already taken.", username=u), 400
        return redirect("/login")
    return render_template("register.html", username="")

def validate_registration(username, password):
    if not USERNAME_RE.fullmatch(username):
        return "Username must be 3 to 32 characters: letters, numbers, dot, dash or underscore."
    if not PASSWORD_MIN <= len(password) <= PASSWORD_MAX:
        return f"Password must be {PASSWORD_MIN} to {PASSWORD_MAX} characters."
    return None


@app.route("/login", methods=["GET", "POST"])
# My fix
def login():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        db = get_db()
        query = "SELECT * FROM users WHERE username = ?"
        print("LOGIN ATTEMPT:", u, p)
        user = db.execute(query, (u,)).fetchone()
        if user and check_password_hash(user["password"], p):
            session["user"] = user["username"]
            session["uid"] = user["id"]
            session["role"] = user["role"]
            return redirect("/notes")
        return render_template("login.html", error="Invalid username or password."), 401
    return render_template("login.html")
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

#My fix
@app.route("/notes", methods=["GET", "POST"])
def notes():
    if "uid" not in session:
        return redirect("/login")
    db = get_db()
    error = None
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        body = request.form.get("body", "").strip()
        if not 1 <= len(title) <= TITLE_MAX:
            error = f"Title must be 1 to {TITLE_MAX} characters."
        elif not 1 <= len(body) <= BODY_MAX:
            error = f"Body must be 1 to {BODY_MAX} characters."
        else:
            db.execute("INSERT INTO notes (owner_id, title, body) VALUES (?,?,?)",
                       (session["uid"], title, body))
            db.commit()
    rows = db.execute("SELECT * FROM notes WHERE owner_id = ?", (session["uid"],)).fetchall()
    return render_template("notes.html", rows=rows, error=error), 400 if error else 200

@app.route("/note/<int:note_id>")
def note(note_id):
    if "uid" not in session:
        return redirect("/login")
    #My Fix
    r = get_db().execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    if r is None:
        abort(404)
    return render_template("note.html", title=r["title"], body=r["body"])
#My Fix
@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    rows = []
    if len(q) > SEARCH_MAX:
        return render_template("search.html", q="", rows=[],
                               error=f"Search text must be at most {SEARCH_MAX} characters."), 400
    if q:
        rows = get_db().execute(
            "SELECT title FROM notes WHERE title LIKE ?", (f"%{q}%",)).fetchall()
    return render_template("search.html", q=q, rows=rows)

#My Fix
@app.route("/admin")
def admin():
    rows = get_db().execute("SELECT * FROM users").fetchall()
    users = [dict(u, ssn=mask_ssn(u["ssn"])) for u in rows]
    return render_template("admin.html", users=users)
#My Fix
ERROR_MESSAGES = {
    400: "The request could not be processed.",
    404: "That page was not found.",
    405: "That action is not allowed.",
    500: "Something went wrong. Please try again.",
}

@app.errorhandler(400)
@app.errorhandler(404)
@app.errorhandler(405)
def client_error(e):
    return render_template("error.html", code=e.code, message=ERROR_MESSAGES[e.code]), e.code

@app.errorhandler(500)
def server_error(e):
    return render_template("error.html", code=500, message=ERROR_MESSAGES[500]), 500

# My fix
if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000)