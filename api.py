from functools import wraps
from flask import Blueprint, jsonify, request, session
from services import HRMService
from database import DatabaseSingleton

db = DatabaseSingleton()

api_bp = Blueprint("api", __name__, url_prefix="/api")


def api_login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Authentication required"}), 401
        return f(*args, **kwargs)
    return decorated


def api_admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Authentication required"}), 401
        if session.get("role") != "admin":
            return jsonify({"error": "Admin privileges required"}), 403
        return f(*args, **kwargs)
    return decorated


def _serialize_employee(emp):
    return {
        "id": emp.id,
        "username": emp.username,
        "role": emp.role,
        "full_name": emp.full_name,
        "position": emp.position,
        "contact_details": emp.contact_details,
        "contract_type": emp.contract_type,
        "base_salary": float(emp.base_salary),
        "department": emp.department.name if emp.department else None,
    }


def _serialize_leave(req):
    return {
        "id": req.id,
        "employee_id": req.employee_id,
        "employee_name": req.employee.full_name if req.employee else None,
        "leave_type": req.leave_type,
        "start_date": str(req.start_date),
        "end_date": str(req.end_date),
        "status": req.status,
    }


# --- Employees & Workspace ---

@api_bp.route("/employees", methods=["GET"])
@api_admin_required
def list_employees():
    with db.get_session() as db_sess:
        employees = HRMService(db_sess).get_all_employees()
        return jsonify([_serialize_employee(e) for e in employees]), 200


@api_bp.route("/employees", methods=["POST"])
@api_admin_required
def create_employee():
    data = request.get_json(silent=True) or {}
    required = ["username", "password", "full_name", "position", "contact_details", "contract_type", "base_salary", "department_id"]
    missing = [field for field in required if field not in data]
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        with db.get_session() as db_sess:
            HRMService(db_sess).create_employee(
                username=data["username"],
                password=data["password"],
                role=data.get("role", "employee"),
                full_name=data["full_name"],
                position=data["position"],
                contact=data["contact_details"],
                contract_type=data["contract_type"],
                base_salary=data["base_salary"],
                dept_id=data["department_id"],
            )
        return jsonify({"message": "Employee created"}), 201
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@api_bp.route("/employees/<int:employee_id>/cabinet", methods=["GET"])
@api_login_required
def get_cabinet(employee_id: int):
    if session.get("role") != "admin" and session.get("user_id") != employee_id:
        return jsonify({"error": "Access denied"}), 403

    with db.get_session() as db_sess:
        cabinet = HRMService(db_sess).get_employee_cabinet(employee_id)
        if not cabinet:
            return jsonify({"error": "Employee not found"}), 404

        return jsonify({
            "employee": _serialize_employee(cabinet["employee"]),
            "calculated_salary": float(cabinet["calculated_salary"]),
            "total_hours": cabinet["total_hours"],
            "attendance": [
                {
                    "id": r.id,
                    "work_date": str(r.work_date),
                    "check_in": r.check_in.isoformat() if r.check_in else None,
                    "check_out": r.check_out.isoformat() if r.check_out else None,
                    "hours": r.calculate_hours_worked(),
                }
                for r in cabinet["attendance_records"]
            ],
            "leave_requests": [_serialize_leave(l) for l in cabinet["leave_requests"]],
            "documents": [
                {
                    "id": d.id,
                    "doc_type": d.doc_type,
                    "issue_date": str(d.issue_date),
                    "content": d.content,
                }
                for d in cabinet["documents"]
            ],
        }), 200


# --- Departments ---

@api_bp.route("/departments", methods=["GET"])
@api_login_required
def list_departments():
    with db.get_session() as db_sess:
        data = HRMService(db_sess).get_admin_dashboard_data()
        return jsonify([{"id": d.id, "name": d.name} for d in data["departments"]]), 200


@api_bp.route("/departments", methods=["POST"])
@api_admin_required
def create_department():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Department name is required"}), 400

    with db.get_session() as db_sess:
        HRMService(db_sess).create_department(name)
    return jsonify({"message": f"Department '{name}' created"}), 201


# --- Attendance ---

@api_bp.route("/attendance", methods=["POST"])
@api_login_required
def record_attendance():
    data = request.get_json(silent=True) or {}
    action = data.get("action")
    if action not in ("checkin", "checkout"):
        return jsonify({"error": "Action must be 'checkin' or 'checkout'"}), 400

    with db.get_session() as db_sess:
        ok, msg = HRMService(db_sess).log_attendance(session["user_id"], action)
        return jsonify({"status": "ok" if ok else "error", "message": msg}), (200 if ok else 400)


# --- Leave Requests ---

@api_bp.route("/leaves", methods=["GET"])
@api_login_required
def list_leaves():
    with db.get_session() as db_sess:
        svc = HRMService(db_sess)
        if session.get("role") == "admin":
            leaves = svc.get_admin_dashboard_data()["leaves"]
        else:
            cabinet = svc.get_employee_cabinet(session["user_id"])
            leaves = cabinet["leave_requests"] if cabinet else []
        return jsonify([_serialize_leave(l) for l in leaves]), 200


@api_bp.route("/leaves", methods=["POST"])
@api_login_required
def create_leave():
    data = request.get_json(silent=True) or {}
    leave_type = data.get("leave_type")
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    if not all([leave_type, start_date, end_date]):
        return jsonify({"error": "leave_type, start_date, and end_date are required"}), 400

    try:
        with db.get_session() as db_sess:
            HRMService(db_sess).submit_leave_request(session["user_id"], leave_type, start_date, end_date)
        return jsonify({"message": "Leave request submitted"}), 201
    except ValueError:
        return jsonify({"error": "Invalid date format. Use YYYY-MM-DD"}), 400


@api_bp.route("/leaves/<int:request_id>", methods=["PATCH"])
@api_admin_required
def decide_leave(request_id: int):
    data = request.get_json(silent=True) or {}
    decision = data.get("decision")
    if decision not in ("approve", "reject"):
        return jsonify({"error": "Decision must be 'approve' or 'reject'"}), 400

    with db.get_session() as db_sess:
        HRMService(db_sess).process_leave_decision(request_id, decision)
    return jsonify({"message": f"Leave request #{request_id} processed ({decision})"}), 200


# --- Vacancies & Recruiting ---

@api_bp.route("/vacancies", methods=["GET"])
def list_vacancies():
    with db.get_session() as db_sess:
        vacancies = HRMService(db_sess).get_admin_dashboard_data()["vacancies"]
        return jsonify([
            {
                "id": v.id,
                "title": v.title,
                "department_name": v.department_name,
                "description": v.description,
                "status": v.status,
                "applicants": v.applicants if session.get("role") == "admin" else None,
            }
            for v in vacancies
        ]), 200


@api_bp.route("/vacancies", methods=["POST"])
@api_admin_required
def create_vacancy():
    data = request.get_json(silent=True) or {}
    if not all([data.get("title"), data.get("department_name"), data.get("description")]):
        return jsonify({"error": "title, department_name, and description are required"}), 400

    with db.get_session() as db_sess:
        HRMService(db_sess).create_vacancy(data["title"], data["department_name"], data["description"])
    return jsonify({"message": "Vacancy published"}), 201


@api_bp.route("/vacancies/<int:vacancy_id>/apply", methods=["POST"])
def apply_vacancy(vacancy_id: int):
    data = request.get_json(silent=True) or {}
    candidate_info = (data.get("candidate_info") or "").strip()
    if not candidate_info:
        return jsonify({"error": "candidate_info is required"}), 400

    with db.get_session() as db_sess:
        HRMService(db_sess).apply_to_vacancy(vacancy_id, candidate_info)
    return jsonify({"message": "Application submitted"}), 201


# --- HR Documents & Analytics Reports ---

@api_bp.route("/documents", methods=["POST"])
@api_admin_required
def issue_document():
    data = request.get_json(silent=True) or {}
    employee_id = data.get("employee_id")
    doc_type = data.get("doc_type")
    if not employee_id or not doc_type:
        return jsonify({"error": "employee_id and doc_type are required"}), 400

    try:
        with db.get_session() as db_sess:
            HRMService(db_sess).issue_hr_document(int(employee_id), doc_type)
        return jsonify({"message": "HR document issued"}), 201
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


def _to_json_safe(obj):
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, (list, tuple)):
        return [_to_json_safe(item) for item in obj]
    if isinstance(obj, dict):
        return {str(k): _to_json_safe(v) for k, v in obj.items()}
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if hasattr(obj, "__dict__"):
        return {
            k: _to_json_safe(v)
            for k, v in vars(obj).items()
            if not k.startswith("_")
        }
    return str(obj)


@api_bp.route("/reports/summary", methods=["GET"])
@api_admin_required
def get_reports_summary():
    with db.get_session() as db_sess:
        data = HRMService(db_sess).get_admin_dashboard_data()
        return jsonify({
            "report": _to_json_safe(data["report"]),
            "notifications": _to_json_safe(data["notifications"]),
        }), 200