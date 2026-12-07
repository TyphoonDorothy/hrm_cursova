# Human Resource Management System (Variant 6)

Coursework project for *"Software Documentation and Design Patterns"* (Lviv Polytechnic National University).

## Technology Stack
- **Backend:** Python 3.11+, Flask, SQLAlchemy
- **Database:** Microsoft SQL Server (`pyodbc`)
- **Frontend:** Pure HTML5 & CSS3 Server-Side Rendering via Jinja2 (**0% JavaScript**)
- **Architecture:** Layered Architecture, SOLID, GRASP (Controller, Information Expert), REST API + SSR

## Implemented GoF Design Patterns
1. **Singleton** (`DatabaseSingleton`, `ReportGeneratorSingleton`): Manages single SQL Server connection pool and centralized analytics director.
2. **Factory Method** (`HRDocumentFactoryProvider`): Instantiates `EmploymentContract`, `VacationOrder`, and `BonusOrder` documents.
3. **Builder** (`HRReportBuilder`): Constructs multi-section HR analytics reports step-by-step.
4. **Composite** (`DepartmentComposite`, `EmployeeLeaf`): Computes department-level and company-wide salary expenses uniformly.
5. **Facade** (`EmployeeCabinetFacade`): Aggregates employee salary, attendance, leaves, and documents into a single view.
6. **State** (`PendingState`, `ApprovedState`, `RejectedState`): Enforces valid state transitions on employee leave requests.
7. **Observer** (`HREventPublisher`, `NotificationFeedObserver`): Broadcasts system events across HR workflows.
8. **Strategy** (`FixedMonthlySalaryStrategy`, `HourlyWageStrategy`): Calculates employee compensation dynamically based on contract type.

## Setup & Deployment Instructions
1. **Create SQL Server Database:**
   Open SQL Server Management Studio (SSMS) and run:
   ```sql
   CREATE DATABASE HRM_DB;