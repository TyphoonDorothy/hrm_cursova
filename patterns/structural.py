from abc import ABC, abstractmethod
from patterns.behavioral import SalaryCalculatorContext


# ==========================================
# 1. GoF Pattern: COMPOSITE (Org Hierarchy)
# ==========================================
class OrganizationComponent(ABC):
    @abstractmethod
    def get_name(self) -> str:
        pass

    @abstractmethod
    def get_salary_expense(self) -> float:
        pass


class EmployeeLeaf(OrganizationComponent):
    """Leaf node in the organizational tree."""
    def __init__(self, employee):
        self.employee = employee

    def get_name(self) -> str:
        return self.employee.full_name

    def get_salary_expense(self) -> float:
        strategy = SalaryCalculatorContext.get_strategy(self.employee.contract_type)
        return strategy.calculate(self.employee)


class DepartmentComposite(OrganizationComponent):
    """Composite node aggregating employees and calculating total department expenses."""
    def __init__(self, department):
        self.department = department
        self.children = [EmployeeLeaf(emp) for emp in department.employees]

    def get_name(self) -> str:
        return self.department.name

    def get_salary_expense(self) -> float:
        return round(sum(child.get_salary_expense() for child in self.children), 2)


# ==========================================
# 2. GoF Pattern: FACADE (Employee Cabinet)
# ==========================================
class EmployeeCabinetFacade:
    """
    GoF Pattern: Facade - Simplifies access to multiple HR subsystems
    (Salary Strategy, Leave Requests, Attendance, and HR Documents) for the UI.
    """
    def __init__(self, session):
        self.session = session

    def get_cabinet_data(self, employee):
        if not employee:
            return None

        strategy = SalaryCalculatorContext.get_strategy(employee.contract_type)
        calculated_salary = strategy.calculate(employee)
        total_hours = round(
            sum(r.calculate_hours_worked() for r in employee.attendance_records), 2
        )

        return {
            "employee": employee,
            "calculated_salary": calculated_salary,
            "total_hours": total_hours,
            "leave_requests": employee.leave_requests,
            "attendance_records": employee.attendance_records,
            "documents": employee.documents,
        }