from abc import ABC, abstractmethod


# ==========================================
# 1. GoF Pattern: STATE (Leave Request Lifecycle)
# ==========================================
class LeaveState(ABC):
    @abstractmethod
    def approve(self, leave_request) -> str:
        pass

    @abstractmethod
    def reject(self, leave_request) -> str:
        pass


class PendingState(LeaveState):
    def approve(self, leave_request) -> str:
        leave_request.status = "Approved"
        return f"Leave Request #{leave_request.id} has been APPROVED."

    def reject(self, leave_request) -> str:
        leave_request.status = "Rejected"
        return f"Leave Request #{leave_request.id} has been REJECTED."


class ApprovedState(LeaveState):
    def approve(self, leave_request) -> str:
        return f"Leave Request #{leave_request.id} is already approved."

    def reject(self, leave_request) -> str:
        raise ValueError("Cannot reject a leave request that is already Approved.")


class RejectedState(LeaveState):
    def approve(self, leave_request) -> str:
        raise ValueError("Cannot approve a leave request that was already Rejected.")

    def reject(self, leave_request) -> str:
        return f"Leave Request #{leave_request.id} is already rejected."


class LeaveStateContext:
    """Maps database status string to the appropriate GoF State object."""
    _states = {
        "Pending": PendingState(),
        "Approved": ApprovedState(),
        "Rejected": RejectedState(),
    }

    @classmethod
    def get_state(cls, status: str) -> LeaveState:
        return cls._states.get(status, PendingState())


# ==========================================
# 2. GoF Pattern: OBSERVER (HR Notifications)
# ==========================================
class HRObserver(ABC):
    @abstractmethod
    def update(self, event_type: str, message: str):
        pass


class NotificationFeedObserver(HRObserver):
    """Stores in-app notifications displayed in the Employee & Admin SSR UI."""
    def __init__(self):
        self.notifications = []

    def update(self, event_type: str, message: str):
        self.notifications.insert(0, {"type": event_type, "message": message})
        if len(self.notifications) > 15:
            self.notifications.pop()


class HREventPublisher:
    """Subject in the Observer pattern."""
    def __init__(self):
        self._observers = []

    def attach(self, observer: HRObserver):
        self._observers.append(observer)

    def notify(self, event_type: str, message: str):
        for observer in self._observers:
            observer.update(event_type, message)


# Global publisher & feed instance for SSR notifications
notification_feed = NotificationFeedObserver()
hr_event_publisher = HREventPublisher()
hr_event_publisher.attach(notification_feed)


# ==========================================
# 3. GoF Pattern: STRATEGY (Salary Calculation)
# ==========================================
class SalaryCalculationStrategy(ABC):
    @abstractmethod
    def calculate(self, employee) -> float:
        pass


class FixedMonthlySalaryStrategy(SalaryCalculationStrategy):
    def calculate(self, employee) -> float:
        return round(employee.base_salary, 2)


class HourlyWageStrategy(SalaryCalculationStrategy):
    def calculate(self, employee) -> float:
        total_hours = sum(rec.calculate_hours_worked() for rec in employee.attendance_records)
        # Fallback to 160 standard hours if no attendance records logged yet
        effective_hours = total_hours if total_hours > 0 else 160.0
        return round(employee.base_salary * effective_hours, 2)


class SalaryCalculatorContext:
    @staticmethod
    def get_strategy(contract_type: str) -> SalaryCalculationStrategy:
        if contract_type == "hourly":
            return HourlyWageStrategy()
        return FixedMonthlySalaryStrategy()