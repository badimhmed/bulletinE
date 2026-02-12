from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import init_db, get_db
from config import Config
from functools import wraps
import os
import pandas as pd
from datetime import datetime

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs(Config.REPORT_FOLDER, exist_ok=True)
init_db()

# ========================
# Helpers
# ========================

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user" not in session:
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                return redirect(url_for("login"))
            return f(*args, **kwargs)
        return wrapper
    return decorator

# ========================
# Login
# ========================

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        matricule = request.form["matricule"]
        password = request.form["password"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE matricule=?",(matricule,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user"] = user["matricule"]
            session["role"] = user["role"]
            return redirect(url_for("dashboard"))
        flash("بيانات غير صحيحة")

    return render_template("login.html")

# ========================
# Logout
# ========================

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ========================
# Dashboard Redirect
# ========================

@app.route("/dashboard")
@login_required()
def dashboard():
    if session["role"] == "admin":
        return redirect("/admin")
    return redirect("/employee")

# ========================
# ADMIN DASHBOARD
# ========================

@app.route("/admin")
@login_required("admin")
def admin_dashboard():
    conn = get_db()
    users_count = conn.execute("SELECT COUNT(*) as c FROM users WHERE role='employee'").fetchone()["c"]
    bulletins_count = conn.execute("SELECT COUNT(*) as c FROM bulletins").fetchone()["c"]
    conn.close()
    return render_template("admin_dashboard.html",
                           users_count=users_count,
                           bulletins_count=bulletins_count)

# ========================
# ADD EMPLOYEE MANUAL
# ========================

@app.route("/add_employee", methods=["GET","POST"])
@login_required("admin")
def add_employee():
    if request.method == "POST":
        matricule = request.form["matricule"]
        name = request.form["name"]
        password = request.form["password"]

        hashed = generate_password_hash(password)

        conn = get_db()
        try:
            conn.execute("INSERT INTO users (matricule,name,password,role) VALUES (?,?,?,?)",
                         (matricule,name,hashed,"employee"))
            conn.commit()
            flash("تم إضافة الموظف")
        except:
            flash("الموظف موجود مسبقاً")
        conn.close()

    return render_template("add_employee.html")

# ========================
# IMPORT EMPLOYEES
# ========================

@app.route("/import_employees", methods=["GET","POST"])
@login_required("admin")
def import_employees():
    if request.method == "POST":
        file = request.files["file"]
        df = pd.read_excel(file)

        conn = get_db()
        for _, row in df.iterrows():
            hashed = generate_password_hash(str(row["password"]))
            try:
                conn.execute("INSERT INTO users (matricule,name,password,role) VALUES (?,?,?,?)",
                             (str(row["matricule"]),row["name"],hashed,"employee"))
            except:
                pass
        conn.commit()
        conn.close()
        flash("تم الاستيراد")

    return render_template("import_employees.html")

# ========================
# UPLOAD BULLETINS
# ========================

@app.route("/upload_bulletins", methods=["GET","POST"])
@login_required("admin")
def upload_bulletins():

    if request.method == "POST":
        month = request.form["month"]
        files = request.files.getlist("files")

        conn = get_db()

        for file in files:
            filename = secure_filename(file.filename)

            # نفترض اسم الملف = matricule.pdf
            matricule = filename.split(".")[0]

            path = os.path.join(Config.UPLOAD_FOLDER, filename)
            file.save(path)

            try:
                conn.execute("INSERT INTO bulletins (matricule,filename,month) VALUES (?,?,?)",
                             (matricule,filename,month))
            except:
                flash(f"كشف {matricule} موجود مسبقاً لنفس الشهر")

        conn.commit()
        conn.close()
        flash("تم رفع الكشوف")

    return render_template("upload_bulletins.html")

# ========================
# EMPLOYEE DASHBOARD
# ========================

@app.route("/employee")
@login_required("employee")
def employee_dashboard():
    conn = get_db()
    bulletins = conn.execute("SELECT * FROM bulletins WHERE matricule=?",
                             (session["user"],)).fetchall()
    conn.close()
    return render_template("employee_dashboard.html", bulletins=bulletins)

# ========================
# SECURE DOWNLOAD
# ========================

@app.route("/download/<filename>")
@login_required("employee")
def download_file(filename):

    conn = get_db()
    bulletin = conn.execute("SELECT * FROM bulletins WHERE filename=? AND matricule=?",
                            (filename, session["user"])).fetchone()
    conn.close()

    if not bulletin:
        return "غير مسموح", 403

    return send_from_directory(Config.UPLOAD_FOLDER, filename)

# ========================
# CHANGE PASSWORD
# ========================

@app.route("/change_password", methods=["GET","POST"])
@login_required()
def change_password():
    if request.method == "POST":
        old = request.form["old"]
        new = request.form["new"]

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE matricule=?",
                            (session["user"],)).fetchone()

        if check_password_hash(user["password"], old):
            conn.execute("UPDATE users SET password=? WHERE matricule=?",
                         (generate_password_hash(new), session["user"]))
            conn.commit()
            flash("تم تغيير كلمة السر")
        else:
            flash("كلمة السر القديمة خاطئة")

        conn.close()

    return render_template("change_password.html")
    

# ========================
if __name__ == "__main__":
    app.run(debug=True)
