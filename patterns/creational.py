from abc import ABC, abstractmethod
from datetime import date
from database import HRDocument


# ==========================================
# 1. GoF Pattern: FACTORY METHOD (HR Documents)
# ==========================================
class DocumentCreator(ABC):
    @abstractmethod
    def create_document(self, employee) -> HRDocument:
        pass


class EmploymentContractCreator(DocumentCreator):
    def create_document(self, employee) -> HRDocument:
        content = (
            f"EMPLOYMENT CONTRACT: Employee {employee.full_name} is hired for the "
            f"position of {employee.position} ({employee.contract_type} contract) "
            f"with base rate ${employee.base_salary:.2f}."
        )
        return HRDocument(
            employee_id=employee.id,
            doc_type="Employment Contract",
            issue_date=date.today(),
            content=content,
        )


class VacationOrderCreator(DocumentCreator):
    def create_document(self, employee) -> HRDocument:
        content = (
            f"ADMINISTRATIVE ORDER: Grant official leave/vacation privileges to "
            f"{employee.full_name} ({employee.position}) in accordance with company policy."
        )
        return HRDocument(
            employee_id=employee.id,
            doc_type="Vacation Order",
            issue_date=date.today(),
            content=content,
        )


class BonusOrderCreator(DocumentCreator):
    def create_document(self, employee) -> HRDocument:
        content = (
            f"BONUS ORDER: Award performance bonus to {employee.full_name} "
            f"for outstanding contributions in {employee.department.name}."
        )
        return HRDocument(
            employee_id=employee.id,
            doc_type="Bonus Order",
            issue_date=date.today(),
            content=content,
        )


class HRDocumentFactoryProvider:
    @staticmethod
    def get_creator(doc_type: str) -> DocumentCreator:
        creators = {
            "contract": EmploymentContractCreator(),
            "vacation_order": VacationOrderCreator(),
            "bonus_order": BonusOrderCreator(),
        }
        return creators.get(doc_type, EmploymentContractCreator())


# ==========================================
# 2. GoF Pattern: BUILDER & SINGLETON (Reports)
# ==========================================
class HRAnalyticsReport:
    """Product constructed step-by-step by the Builder."""
    def __init__(self):
        self.department_counts = []
        self.total_salary_expense = 0.0
        self.department_expenses = []
        self.leave_stats = {}


class HRReportBuilder:
    """GoF Pattern: Builder - Constructs multi-part HR analytical reports."""
    def __init__(self):
        self.report = HRAnalyticsReport()

    def build_department_headcount(self, departments):
        self.report.department_counts = [
            {"department": d.name, "count": len(d.employees)} for d in departments
        ]
        return self

    def build_salary_expenses(self, org_composites):
        self.report.department_expenses = [
            {"department": comp.get_name(), "expense": comp.get_salary_expense()}
            for comp in org_composites
        ]
        self.report.total_salary_expense = round(
            sum(item["expense"] for item in self.report.department_expenses), 2
        )
        return self

    def build_leave_analytics(self, leave_requests):
        stats = {"Vacation": 0, "Sick Leave": 0, "Business Trip": 0, "Approved Days": 0}
        for req in leave_requests:
            stats[req.leave_type] = stats.get(req.leave_type, 0) + 1
            if req.status == "Approved":
                stats["Approved Days"] += req.duration_days
        self.report.leave_stats = stats
        return self

    def get_result(self) -> HRAnalyticsReport:
        return self.report


class ReportGeneratorSingleton:
    """GoF Pattern: Singleton - Centralized report generation director."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ReportGeneratorSingleton, cls).__new__(cls)
        return cls._instance

    def generate_full_report(self, departments, org_composites, leave_requests) -> HRAnalyticsReport:
        builder = HRReportBuilder()
        return (
            builder.build_department_headcount(departments)
            .build_salary_expenses(org_composites)
            .build_leave_analytics(leave_requests)
            .get_result()
        )