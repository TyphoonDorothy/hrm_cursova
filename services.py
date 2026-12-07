from datetime import datetime, date
from werkzeug.security import generate_password_hash, check_password_hash
from database import (
    Department, Employee, LeaveRequest, AttendanceRecord, Vacancy, HRDocument
)
from patterns.behavioral import (
    LeaveStateContext, hr_event_publisher, notification_feed
)
from patterns.creational import (
    HRDocumentFactoryProvider, ReportGeneratorSingleton
)
from patterns.structural import DepartmentComposite, EmployeeCabinetFacade


class HRMService:
    """Encapsulates domain operations and coordinates GoF design patterns."""

    def __init__(self, session):
        self.session = session

    def seed_initial_data(self):
        if self.session.query(Department).count() > 0:
            return

        it_dept = Department(name="Software Engineering")
        hr_dept = Department(name="Human Resources")
        self.session.add_all([it_dept, hr_dept])
        self.session.flush()

        emp1 = Employee(
            username="olena",
            password_hash=generate_password_hash("1234"),
            role="employee",
            full_name="Olena Kovalenko",
            position="Senior Python Developer",
            contact_details="olena.k@company.ua | +380671112233",
            contract_type="salaried",
            base_salary=4200.00,
            department_id=it_dept.id,
        )
        emp2 = Employee(
            username="taras",
            password_hash=generate_password_hash("1234"),
            role="employee",
            full_name="Taras Melnyk",
            position="QA Automation Contractor",
            contact_details="taras.m@company.ua | +380674445566",
            contract_type="hourly",
            base_salary=25.00,
            department_id=it_dept.id,
        )
        emp3 = Employee(
            username="admin",
            password_hash=generate_password_hash("admin"),
            role="admin",
            full_name="Iryna Boiko (HR Admin)",
            position="HR Lead",
            contact_details="iryna.b@company.ua | +380677778899",
            contract_type="salaried",
            base_salary=3100.00,
            department_id=hr_dept.id,
        )
        self.session.add_all([emp1, emp2, emp3])
        self.session.flush()

        vacancy = Vacancy(
            title="Middle Backend Engineer (Python/SQL Server)",
            department_name="Software Engineering",
            description="Design and maintain enterprise HRM microservices and SQL Server databases.",
            status="Open",
        )
        self.session.add(vacancy)
        self.session.commit()

    def authenticate(self, username: str, password: str):
        user = self.session.query(Employee).filter_by(username=username.strip()).first()
        if user and check_password_hash(user.password_hash, password):
            return user
        return None

    def get_all_employees(self):
        return self.session.query(Employee).all()

    def get_employee_cabinet(self, employee_id: int):
        target = self.session.query(Employee).filter_by(id=employee_id).first()
        if not target:
            return None
        facade = EmployeeCabinetFacade(self.session)
        return facade.get_cabinet_data(target)

    def log_attendance(self, employee_id: int, action: str):
        now = datetime.now()
        open_rec = (
            self.session.query(AttendanceRecord)
            .filter_by(employee_id=employee_id, check_out=None)
            .order_by(AttendanceRecord.id.desc())
            .first()
        )

        if action == "checkin":
            if open_rec:
                return False, "You are already clocked in."
            rec = AttendanceRecord(employee_id=employee_id, work_date=date.today(), check_in=now)
            self.session.add(rec)
            self.session.commit()
            hr_event_publisher.notify("Attendance", f"Employee #{employee_id} checked in at {now:%H:%M}.")
            return True, "Clocked in successfully."

        elif action == "checkout":
            if not open_rec:
                return False, "You are not currently clocked in."
            open_rec.check_out = now
            self.session.commit()
            hr_event_publisher.notify("Attendance", f"Employee #{employee_id} checked out at {now:%H:%M}.")
            return True, "Clocked out successfully."

        return False, "Invalid action."

    def submit_leave_request(self, employee_id: int, leave_type: str, start_str: str, end_str: str):
        start_d = datetime.strptime(start_str, "%Y-%m-%d").date()
        end_d = datetime.strptime(end_str, "%Y-%m-%d").date()
        req = LeaveRequest(
            employee_id=employee_id,
            leave_type=leave_type,
            start_date=start_d,
            end_date=end_d,
            status="Pending",
        )
        self.session.add(req)
        self.session.commit()
        hr_event_publisher.notify(
            "Leave Request",
            f"New {leave_type} request (#{req.id}) submitted by Employee #{employee_id}.",
        )

    def process_leave_decision(self, request_id: int, decision: str):
        req = self.session.query(LeaveRequest).filter_by(id=request_id).first()
        if not req:
            return
        state = LeaveStateContext.get_state(req.status)
        if decision == "approve":
            msg = state.approve(req)
        else:
            msg = state.reject(req)
        self.session.commit()
        hr_event_publisher.notify("Leave Decision", msg)

    def create_department(self, name: str):
        if name.strip():
            self.session.add(Department(name=name.strip()))
            self.session.commit()

    def create_employee(self, username, password, role, full_name, position, contact, contract_type, base_salary, dept_id):
        emp = Employee(
            username=username.strip(),
            password_hash=generate_password_hash(password),
            role=role,
            full_name=full_name,
            position=position,
            contact_details=contact,
            contract_type=contract_type,
            base_salary=float(base_salary),
            department_id=int(dept_id),
        )
        self.session.add(emp)
        self.session.commit()
        hr_event_publisher.notify("Onboarding", f"New {role} account created: {full_name} ({username}).")

    def issue_hr_document(self, employee_id: int, doc_type_key: str):
        emp = self.session.query(Employee).filter_by(id=employee_id).first()
        if not emp:
            return
        creator = HRDocumentFactoryProvider.get_creator(doc_type_key)
        doc = creator.create_document(emp)
        self.session.add(doc)
        self.session.commit()
        hr_event_publisher.notify("HR Document", f"Issued '{doc.doc_type}' to {emp.full_name}.")

    def create_vacancy(self, title: str, department_name: str, description: str):
        vac = Vacancy(title=title, department_name=department_name, description=description, status="Open")
        self.session.add(vac)
        self.session.commit()
        hr_event_publisher.notify("Recruiting", f"New vacancy published: {title}.")

    def apply_to_vacancy(self, vacancy_id: int, candidate_info: str):
        vac = self.session.query(Vacancy).filter_by(id=vacancy_id).first()
        if vac and candidate_info.strip():
            existing = vac.applicants.split(", ") if vac.applicants else []
            existing.append(candidate_info.strip())
            vac.applicants = ", ".join(existing)
            self.session.commit()
            hr_event_publisher.notify("Recruiting", f"Candidate '{candidate_info}' applied for '{vac.title}'.")

    def get_admin_dashboard_data(self):
        departments = self.session.query(Department).all()
        employees = self.session.query(Employee).all()
        leaves = self.session.query(LeaveRequest).order_by(LeaveRequest.id.desc()).all()
        documents = self.session.query(HRDocument).order_by(HRDocument.id.desc()).all()
        vacancies = self.session.query(Vacancy).order_by(Vacancy.id.desc()).all()

        org_composites = [DepartmentComposite(d) for d in departments]
        report = ReportGeneratorSingleton().generate_full_report(
            departments, org_composites, leaves
        )

        return {
            "departments": departments,
            "employees": employees,
            "leaves": leaves,
            "documents": documents,
            "vacancies": vacancies,
            "report": report,
            "notifications": notification_feed.notifications,
        }
