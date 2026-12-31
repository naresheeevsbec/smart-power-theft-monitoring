import os
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-development-secret")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "power_theft_db"),
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

def query(sql, params=(), fetch=False, commit=False):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        result = cur.fetchall() if fetch else cur.lastrowid
        if commit:
            conn.commit()
        return result
    finally:
        cur.close()
        conn.close()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def seed_admin():
    try:
        admins = query("SELECT id FROM admins LIMIT 1", fetch=True)
        if not admins:
            query(
                "INSERT INTO admins (username, password_hash) VALUES (%s, %s)",
                ("admin", generate_password_hash("admin123")),
                commit=True,
            )
    except Error as exc:
        print("Database initialization error:", exc)

@app.route("/")
def index():
    return redirect(url_for("dashboard") if "admin_id" in session else url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        admins = query("SELECT * FROM admins WHERE username=%s", (username,), fetch=True)
        if admins and check_password_hash(admins[0]["password_hash"], password):
            session["admin_id"] = admins[0]["id"]
            session["username"] = admins[0]["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    consumers = query("SELECT COUNT(*) AS n FROM consumers", fetch=True)[0]["n"]
    latest = query("SELECT * FROM meter_readings ORDER BY recorded_at DESC LIMIT 8", fetch=True)
    alerts = query("SELECT COUNT(*) AS n FROM alerts WHERE status='Open'", fetch=True)[0]["n"]
    total = query("SELECT COALESCE(SUM(consumer_kwh),0) AS n FROM meter_readings WHERE DATE(recorded_at)=CURDATE()", fetch=True)[0]["n"]
    recent_alerts = query("""SELECT a.*, c.name, c.meter_number FROM alerts a
        JOIN consumers c ON c.id=a.consumer_id ORDER BY a.created_at DESC LIMIT 5""", fetch=True)
    return render_template("dashboard.html", consumers=consumers, alerts=alerts,
                           total=round(float(total), 2), latest=latest, recent_alerts=recent_alerts)

@app.route("/consumers", methods=["GET", "POST"])
@login_required
def consumers():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        meter = request.form.get("meter_number", "").strip()
        area = request.form.get("area", "").strip()
        if name and meter and area:
            try:
                query("INSERT INTO consumers(name,meter_number,area) VALUES(%s,%s,%s)",
                      (name, meter, area), commit=True)
                flash("Consumer added successfully.", "success")
            except Error:
                flash("Could not add consumer. Check that the meter number is unique.", "danger")
        else:
            flash("Please fill in every field.", "danger")
        return redirect(url_for("consumers"))
    rows = query("SELECT * FROM consumers ORDER BY id DESC", fetch=True)
    return render_template("consumers.html", consumers=rows)

@app.route("/consumers/<int:consumer_id>/delete", methods=["POST"])
@login_required
def delete_consumer(consumer_id):
    query("DELETE FROM consumers WHERE id=%s", (consumer_id,), commit=True)
    flash("Consumer deleted.", "success")
    return redirect(url_for("consumers"))

@app.route("/monitoring")
@login_required
def monitoring():
    rows = query("""SELECT m.*, c.name, c.meter_number FROM meter_readings m
        JOIN consumers c ON c.id=m.consumer_id ORDER BY m.recorded_at DESC LIMIT 30""", fetch=True)
    return render_template("monitoring.html", readings=rows)

@app.route("/simulate", methods=["POST"])
@login_required
def simulate():
    consumers = query("SELECT * FROM consumers ORDER BY id", fetch=True)
    if len(consumers) < 2:
        flash("Add at least two consumers before generating demo readings.", "warning")
        return redirect(url_for("monitoring"))
    # Simulated readings are educational sample data, not measurements from real equipment.
    import random
    source_kwh = round(random.uniform(18, 28), 2)
    consumer_total = 0.0
    generated = []
    for c in consumers:
        kwh = round(random.uniform(1.2, 5.5), 2)
        generated.append((c["id"], source_kwh, kwh))
        consumer_total += kwh
    # Create a deliberate sample anomaly sometimes so the alert workflow can be demonstrated.
    if random.random() < 0.45:
        consumer_total = round(consumer_total * random.uniform(0.68, 0.82), 2)
    for cid, source, usage in generated:
        query("""INSERT INTO meter_readings(consumer_id, source_kwh, consumer_kwh, loss_percent)
                 VALUES(%s,%s,%s,%s)""",
              (cid, source, usage, round(max(0, (source-usage)/source*100), 2)), commit=True)
    difference = max(0, source_kwh - consumer_total)
    pct = (difference / source_kwh) * 100 if source_kwh else 0
    if pct >= 20:
        # Flag all consumers in the batch for review; this is an area-level anomaly, not proof of theft.
        for c in consumers:
            query("""INSERT INTO alerts(consumer_id, severity, message, status)
                     VALUES(%s,%s,%s,'Open')""",
                  (c["id"], "High", f"Abnormal area-level energy difference detected ({pct:.1f}%). Verify meter data and wiring."), commit=True)
        flash(f"Simulation complete: abnormal difference of {pct:.1f}% flagged for review.", "warning")
    else:
        flash(f"Simulation complete: readings look within the demo threshold ({pct:.1f}% difference).", "success")
    return redirect(url_for("monitoring"))

@app.route("/alerts")
@login_required
def alerts():
    rows = query("""SELECT a.*, c.name, c.meter_number FROM alerts a
        JOIN consumers c ON c.id=a.consumer_id ORDER BY a.created_at DESC""", fetch=True)
    return render_template("alerts.html", alerts=rows)

@app.route("/alerts/<int:alert_id>/resolve", methods=["POST"])
@login_required
def resolve_alert(alert_id):
    query("UPDATE alerts SET status='Reviewed' WHERE id=%s", (alert_id,), commit=True)
    flash("Alert marked as reviewed.", "success")
    return redirect(url_for("alerts"))

@app.route("/reports")
@login_required
def reports():
    rows = query("""SELECT DATE(recorded_at) AS day, COUNT(*) AS samples,
        ROUND(SUM(consumer_kwh),2) AS consumer_kwh,
        ROUND(AVG(loss_percent),2) AS avg_loss
        FROM meter_readings GROUP BY DATE(recorded_at) ORDER BY day DESC LIMIT 14""", fetch=True)
    return render_template("reports.html", reports=rows)

@app.route("/api/chart")
@login_required
def chart_data():
    rows = query("""SELECT DATE_FORMAT(recorded_at,'%d %b %H:%i') AS label,
        ROUND(SUM(consumer_kwh),2) AS usage
        FROM meter_readings GROUP BY recorded_at ORDER BY recorded_at DESC LIMIT 12""", fetch=True)
    rows.reverse()
    return jsonify({"labels": [r["label"] for r in rows], "usage": [float(r["usage"]) for r in rows]})

if __name__ == "__main__":
    try:
        seed_admin()
    except Error as exc:
        print("Could not connect to MySQL. Create the database and check .env settings:", exc)
    app.run(debug=True)
