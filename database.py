from datetime import datetime, date
from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Date, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

CONNECTION_STRING = (
    "mssql+pyodbc://@localhost/HRM"
    "?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"
)

Base = declarative_base()


class DatabaseSingleton:
    """GoF Pattern: Singleton - Ensures a single SQL Server engine and session factory."""
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DatabaseSingleton, cls).__new__(cls)
            cls._instance.engine = create_engine(CONNECTION_STRING, echo=False)
            cls._instance.SessionLocal = sessionmaker(
                autocommit=False, autoflush=False, bind=cls._instance.engine
            )
        return cls._instance

    def init_db(self):
        Base.metadata.create_all(bind=self.engine)

    def get_session(self):
        return self.SessionLocal()


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    employees = relationship("Employee", back_populates="department", cascade="all, delete-orphan")


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), default="employee", nullable=False)  # 'admin' or 'employee'

    full_name = Column(String(150), nullable=False)
    position = Column(String(100), nullable=False)
    contact_details = Column(String(150), nullable=False)
    contract_type = Column(String(50), default="salaried")
    base_salary = Column(Float, nullable=False)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False)

    department = relationship("Department", back_populates="employees")
    leave_requests = relationship("LeaveRequest", back_populates="employee", cascade="all, delete-orphan")
    attendance_records = relationship("AttendanceRecord", back_populates="employee", cascade="all, delete-orphan")
    documents = relationship("HRDocument", back_populates="employee", cascade="all, delete-orphan")


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    leave_type = Column(String(50), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(String(30), default="Pending")

    employee = relationship("Employee", back_populates="leave_requests")

    @property
    def duration_days(self) -> int:
        return max((self.end_date - self.start_date).days + 1, 1)


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    work_date = Column(Date, default=date.today, nullable=False)
    check_in = Column(DateTime, nullable=False)
    check_out = Column(DateTime, nullable=True)

    employee = relationship("Employee", back_populates="attendance_records")

    def calculate_hours_worked(self) -> float:
        if not self.check_out:
            return 0.0
        delta = self.check_out - self.check_in
        return round(max(delta.total_seconds() / 3600.0, 0.0), 4)

    def format_duration(self) -> str:
        if not self.check_out:
            return "In progress"
        total_seconds = int((self.check_out - self.check_in).total_seconds())
        hours, remainder = divmod(max(total_seconds, 0), 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}h {minutes:02d}m"
        if minutes > 0:
            return f"{minutes}m {seconds:02d}s"
        return f"{seconds}s"


class Vacancy(Base):
    __tablename__ = "vacancies"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(150), nullable=False)
    department_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(30), default="Open")
    applicants = Column(Text, default="")


class HRDocument(Base):
    __tablename__ = "hr_documents"

    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"), nullable=False)
    doc_type = Column(String(80), nullable=False)
    issue_date = Column(Date, default=date.today, nullable=False)
    content = Column(Text, nullable=False)

    employee = relationship("Employee", back_populates="documents")