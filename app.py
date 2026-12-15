"""
IT375 Final Project - Track B: INTENTIONALLY INSECURE BASELINE
SecureNotes: a tiny notes app with users and an admin.

WARNING: This application contains deliberate security flaws for teaching.
Run it only on your own computer (localhost). Never deploy it or put real data in it.
Your job in Track B: find the problems, fix them, and document what you did.
"""
# My fix
import os
import sqlite3
from cryptography.fernet import Fernet
from flask import Flask, request, session, redirect, render_template, g
from jinja2 import DictLoader
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = "secret123"
DB = "securenotes.db"
#My Fix
KEY_FILE = "data.key"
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
    db.executescript(
        """
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS notes;
        CREATE TABLE users (id INTEGER PRIMARY KEY, username TEXT, password TEXT,
                            role TEXT, ssn TEXT);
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
<form method="post">User <input name="username"> Password
<input name="password"> <input type="hidden" name="role" value="user">
<button>Register</button></form>
{% endblock %}
""",
    "login.html": """
{% extends "layout.html" %}
{% block content %}
{% if failed %}
Login failed for {{ username }}. Query was: {{ query }}
{% else %}
<form method="post">User <input name="username"> Password
<input name="password"> <button>Login</button></form>
{% endif %}
{% endblock %}
""",
    "notes.html": """
{% extends "layout.html" %}
{% block content %}
<h2>My notes</h2>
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
<form>Search <input name="q"><button>Go</button></form>
{% if q %}
<p>Results for {{ q }}:</p>
<ul>{% for r in rows %}<li>{{ r['title'] }}</li>{% endfor %}</ul>
{% endif %}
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


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        u = request.form["username"]
        p = request.form["password"]
        role = request.form.get("role", "user")
        #My Fix
        h = generate_password_hash(p)
        db = get_db()
        # My fix
        db.execute("INSERT INTO users (username, password, role, ssn) VALUES (?, ?, ?, '')", (u, h, role))
        db.commit()
        return redirect("/login")
        #My Fix
    return render_template("register.html")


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
            #My Fix
        return render_template("login.html", failed=True, username=u, query=query)
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/notes", methods=["GET", "POST"])
def notes():
    if "uid" not in session:
        return redirect("/login")
    db = get_db()
    if request.method == "POST":
        db.execute("INSERT INTO notes (owner_id, title, body) VALUES (?,?,?)",
                   (session["uid"], request.form["title"], request.form["body"]))
        db.commit()
    #My Fix
    rows = db.execute("SELECT * FROM notes WHERE owner_id = ?", (session["uid"],)).fetchall()
    return render_template("notes.html", rows=rows)

@app.route("/note/<int:note_id>")
def note(note_id):
    if "uid" not in session:
        return redirect("/login")
    #My Fix
    r = get_db().execute("SELECT * FROM notes WHERE id = ?", (note_id,)).fetchone()
    return render_template("note.html", title=r["title"], body=r["body"])

@app.route("/search")
def search():
    q = request.args.get("q", "")
    rows = []
    if q:
        rows = get_db().execute(
            #My Fix
            "SELECT title FROM notes WHERE title LIKE ?", (f"%{q}%",)).fetchall()
    return render_template("search.html", q=q, rows=rows)

#My Fix
@app.route("/admin")
def admin():
    rows = get_db().execute("SELECT * FROM users").fetchall()
    users = [dict(u, ssn=mask_ssn(u["ssn"])) for u in rows]
    return render_template("admin.html", users=users)

# My fix
if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000)