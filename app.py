from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DB = os.path.join(os.path.dirname(__file__), "campus.db")

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'student'
    );
    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL, category TEXT NOT NULL,
        subject TEXT NOT NULL, description TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Submitted',
        created_at TEXT NOT NULL,
        FOREIGN KEY(user_id) REFERENCES users(id)
    );
    CREATE TABLE IF NOT EXISTS notices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, body TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL, event_date TEXT NOT NULL,
        venue TEXT NOT NULL, description TEXT NOT NULL
    );
    """)
    if not con.execute("SELECT id FROM users WHERE email='admin@campus.demo'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("Campus Admin","admin@campus.demo",generate_password_hash("admin123"),"admin"))
    if not con.execute("SELECT id FROM users WHERE email='student@campus.demo'").fetchone():
        con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                    ("Demo Student","student@campus.demo",generate_password_hash("student123"),"student"))
    if not con.execute("SELECT id FROM notices").fetchone():
        con.execute("INSERT INTO notices(title,body,created_at) VALUES(?,?,?)",
                    ("Welcome to Smart Campus","This is a sample campus announcement. Admins can publish real notices here.",datetime.now().strftime("%d %b %Y")))
    con.commit()
    con.close()

@app.context_processor
def inject_user():
    return {"current_user": session.get("user")}

@app.route("/")
def home():
    con = db()
    notices = con.execute("SELECT * FROM notices ORDER BY id DESC LIMIT 3").fetchall()
    events = con.execute("SELECT * FROM events ORDER BY event_date LIMIT 3").fetchall()
    con.close()
    return render_template("index.html", notices=notices, events=events)

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name","").strip()
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        if not name or not email or len(password) < 6:
            flash("Enter all details. Password must contain at least 6 characters.", "error")
            return redirect(url_for("register"))
        con = db()
        try:
            con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,'student')",
                        (name,email,generate_password_hash(password)))
            con.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("This email is already registered.", "error")
        finally:
            con.close()
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email","").strip().lower()
        password = request.form.get("password","")
        con = db()
        user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        con.close()
        if user and check_password_hash(user["password"], password):
            session["user"] = {"id":user["id"],"name":user["name"],"email":user["email"],"role":user["role"]}
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))

@app.route("/dashboard")
def dashboard():
    if not session.get("user"):
        return redirect(url_for("login"))
    user = session["user"]
    con = db()
    if user["role"] == "admin":
        complaints = con.execute("""SELECT c.*,u.name AS student_name FROM complaints c
                                    JOIN users u ON c.user_id=u.id ORDER BY c.id DESC""").fetchall()
        notices = con.execute("SELECT * FROM notices ORDER BY id DESC").fetchall()
        events = con.execute("SELECT * FROM events ORDER BY event_date").fetchall()
        stats = {
            "total": con.execute("SELECT COUNT(*) FROM complaints").fetchone()[0],
            "pending": con.execute("SELECT COUNT(*) FROM complaints WHERE status='Submitted'").fetchone()[0],
            "resolved": con.execute("SELECT COUNT(*) FROM complaints WHERE status='Resolved'").fetchone()[0]
        }
        con.close()
        return render_template("admin_dashboard.html", complaints=complaints, notices=notices, events=events, stats=stats)
    complaints = con.execute("SELECT * FROM complaints WHERE user_id=? ORDER BY id DESC",(user["id"],)).fetchall()
    notices = con.execute("SELECT * FROM notices ORDER BY id DESC").fetchall()
    events = con.execute("SELECT * FROM events ORDER BY event_date").fetchall()
    con.close()
    return render_template("student_dashboard.html", complaints=complaints, notices=notices, events=events)

@app.route("/complaint", methods=["POST"])
def complaint():
    if not session.get("user") or session["user"]["role"] != "student":
        return redirect(url_for("login"))
    category = request.form.get("category","").strip()
    subject = request.form.get("subject","").strip()
    description = request.form.get("description","").strip()
    if not category or not subject or not description:
        flash("Please complete every complaint field.", "error")
        return redirect(url_for("dashboard"))
    con = db()
    cur = con.execute("""INSERT INTO complaints(user_id,category,subject,description,created_at)
                         VALUES(?,?,?,?,?)""",
                      (session["user"]["id"],category,subject,description,datetime.now().strftime("%d %b %Y, %I:%M %p")))
    ticket = cur.lastrowid
    con.commit()
    con.close()
    flash(f"Complaint submitted successfully. Your ticket number is #{ticket}.", "success")
    return redirect(url_for("dashboard"))

@app.route("/complaint/<int:complaint_id>/status", methods=["POST"])
def update_status(complaint_id):
    if not session.get("user") or session["user"]["role"] != "admin":
        return redirect(url_for("login"))
    status = request.form.get("status")
    if status not in ["Submitted","In Progress","Resolved"]:
        flash("Invalid status.", "error")
        return redirect(url_for("dashboard"))
    con = db()
    con.execute("UPDATE complaints SET status=? WHERE id=?",(status,complaint_id))
    con.commit()
    con.close()
    flash("Complaint status updated.", "success")
    return redirect(url_for("dashboard"))

@app.route("/notice", methods=["POST"])
def add_notice():
    if not session.get("user") or session["user"]["role"] != "admin":
        return redirect(url_for("login"))
    title = request.form.get("title","").strip()
    body = request.form.get("body","").strip()
    if title and body:
        con = db()
        con.execute("INSERT INTO notices(title,body,created_at) VALUES(?,?,?)",
                    (title,body,datetime.now().strftime("%d %b %Y")))
        con.commit()
        con.close()
        flash("Notice published.", "success")
    else:
        flash("Enter a notice title and message.", "error")
    return redirect(url_for("dashboard"))

@app.route("/event", methods=["POST"])
def add_event():
    if not session.get("user") or session["user"]["role"] != "admin":
        return redirect(url_for("login"))
    title=request.form.get("title","").strip()
    date=request.form.get("event_date","").strip()
    venue=request.form.get("venue","").strip()
    desc=request.form.get("description","").strip()
    if all([title,date,venue,desc]):
        con=db()
        con.execute("INSERT INTO events(title,event_date,venue,description) VALUES(?,?,?,?)",(title,date,venue,desc))
        con.commit(); con.close()
        flash("Event added.", "success")
    else:
        flash("Complete all event fields.", "error")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
