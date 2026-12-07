from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, jsonify, session, flash
from database import DatabaseSingleton, Vacancy
from services import HRMService
import random
from quotes import get_random_quotes
from api import api_bp


app = Flask(__name__)
app.secret_key = "hrm-variant-6-super-secret-key"
app.register_blueprint(api_bp)

db = DatabaseSingleton()
db.init_db()
with db.get_session() as init_session:
    HRMService(init_session).seed_initial_data()


@app.context_processor
def inject_quote():
    return get_random_quotes(session.get("role"))


# ==========================================
# AUTHENTICATION & ROLE DECORATORS
# ==========================================
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login_page"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login_page"))
        if session.get("role") != "admin":
            flash("Access denied: HR Administrator privileges required.")
            return redirect(url_for("employee_cabinet"))
        return f(*args, **kwargs)
    return decorated


# ==========================================
# AUTH ROUTES (LOGIN / LOGOUT)
# ==========================================
@app.route("/login", methods=["GET", "POST"])
def login_page():
    if "user_id" in session:
        return redirect(url_for("admin_panel" if session.get("role") == "admin" else "employee_cabinet"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        with db.get_session() as db_sess:
            user = HRMService(db_sess).authenticate(username, password)
            if user:
                session["user_id"] = user.id
                session["full_name"] = user.full_name
                session["role"] = user.role
                if user.role == "admin":
                    return redirect(url_for("admin_panel"))
                return redirect(url_for("employee_cabinet"))
            error = "Invalid username or password."

    return render_template("login.html", error=error)


@app.route("/logout", methods=["GET"])
def logout():
    session.clear()
    return redirect(url_for("vacancies_page"))


# ==========================================
# PUBLIC & EMPLOYEE ROUTES
# ==========================================
@app.route("/", methods=["GET"])
def employee_cabinet():
    # Unauthenticated visitors see vacancies
    if "user_id" not in session:
        return redirect(url_for("vacancies_page"))

    with db.get_session() as db_sess:
        cabinet = HRMService(db_sess).get_employee_cabinet(session["user_id"])
        return render_template("index.html", cabinet=cabinet)


@app.route("/employee/attendance", methods=["POST"])
@login_required
def employee_attendance():
    action = request.form.get("action")
    with db.get_session() as db_sess:
        ok, msg = HRMService(db_sess).log_attendance(session["user_id"], action)
    flash(msg)
    return redirect(url_for("employee_cabinet"))

@app.route("/employee/leave", methods=["POST"])
@login_required
def submit_leave():
    leave_type = request.form.get("leave_type")
    start_date = request.form.get("start_date")
    end_date = request.form.get("end_date")
    with db.get_session() as db_sess:
        HRMService(db_sess).submit_leave_request(session["user_id"], leave_type, start_date, end_date)
    return redirect(url_for("employee_cabinet"))


@app.route("/vacancies", methods=["GET"])
def vacancies_page():
    with db.get_session() as db_sess:
        vacancies = db_sess.query(Vacancy).filter_by(status="Open").all()
        return render_template("vacancies.html", vacancies=vacancies)


@app.route("/vacancies/apply", methods=["POST"])
def apply_vacancy():
    vac_id = request.form.get("vacancy_id", type=int)
    candidate = request.form.get("candidate_info", "")
    with db.get_session() as db_sess:
        HRMService(db_sess).apply_to_vacancy(vac_id, candidate)
    flash("Application submitted successfully!")
    return redirect(url_for("vacancies_page"))


# ==========================================
# ADMIN-ONLY ROUTES
# ==========================================
@app.route("/admin", methods=["GET"])
@admin_required
def admin_panel():
    error_msg = request.args.get("error")
    with db.get_session() as db_sess:
        data = HRMService(db_sess).get_admin_dashboard_data()
        return render_template("admin.html", error_msg=error_msg, **data)


@app.route("/admin/department", methods=["POST"])
@admin_required
def add_department():
    with db.get_session() as db_sess:
        HRMService(db_sess).create_department(request.form.get("name", ""))
    return redirect(url_for("admin_panel"))


@app.route("/admin/employee", methods=["POST"])
@admin_required
def add_employee():
    with db.get_session() as db_sess:
        HRMService(db_sess).create_employee(
            username=request.form.get("username"),
            password=request.form.get("password"),
            role=request.form.get("role", "employee"),
            full_name=request.form.get("full_name"),
            position=request.form.get("position"),
            contact=request.form.get("contact_details"),
            contract_type=request.form.get("contract_type"),
            base_salary=request.form.get("base_salary"),
            dept_id=request.form.get("department_id"),
        )
    return redirect(url_for("admin_panel"))


@app.route("/admin/leave/<int:req_id>/<string:decision>", methods=["POST"])
@admin_required
def decide_leave(req_id: int, decision: str):
    try:
        with db.get_session() as db_sess:
            HRMService(db_sess).process_leave_decision(req_id, decision)
        return redirect(url_for("admin_panel"))
    except ValueError as err:
        return redirect(url_for("admin_panel", error=str(err)))


@app.route("/admin/document", methods=["POST"])
@admin_required
def generate_document():
    emp_id = request.form.get("employee_id", type=int)
    doc_type = request.form.get("doc_type")
    with db.get_session() as db_sess:
        HRMService(db_sess).issue_hr_document(emp_id, doc_type)
    flash("HR document issued successfully.")
    return redirect(url_for("admin_panel"))


@app.route("/admin/vacancy", methods=["POST"])
@admin_required
def add_vacancy():
    with db.get_session() as db_sess:
        HRMService(db_sess).create_vacancy(
            title=request.form.get("title"),
            department_name=request.form.get("department_name"),
            description=request.form.get("description"),
        )
    return redirect(url_for("admin_panel"))


# ==========================================
# RESTFUL JSON API ENDPOINTS (ADMIN ONLY)
# ==========================================
@app.route("/api/employees", methods=["GET"])
@admin_required
def api_get_employees():
    with db.get_session() as db_sess:
        employees = HRMService(db_sess).get_all_employees()
        return jsonify([
            {
                "id": e.id,
                "username": e.username,
                "role": e.role,
                "full_name": e.full_name,
                "position": e.position,
                "department": e.department.name,
                "contract_type": e.contract_type,
                "base_salary": e.base_salary,
            }
            for e in employees
        ])


@app.route("/api/reports", methods=["GET"])
@admin_required
def api_get_reports():
    with db.get_session() as db_sess:
        data = HRMService(db_sess).get_admin_dashboard_data()
        rep = data["report"]
        return jsonify({
            "department_headcount": rep.department_counts,
            "department_expenses": rep.department_expenses,
            "total_salary_expense": rep.total_salary_expense,
            "leave_analytics": rep.leave_stats,
        })


if __name__ == "__main__":
    app.run(debug=True, port=5000)