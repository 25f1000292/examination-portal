# Examination Management Portal (EMP)

## Project Overview

The Examination Management Portal is a web application designed to manage examinations, examiner slots, student bookings, and evaluation processes.

The application supports three types of users:
- Admin
- Examiner
- Student

## Technology Stack

- Python
- Flask
- Flask-SQLAlchemy
- SQLite
- HTML5
- Jinja2
- Bootstrap 5
- Werkzeug


## Development Progress

### Task 0: Environment Setup
- Created project directory structure.
- Configured Python virtual environment.
- Installed Flask and required dependencies.
- Configured Git and GitHub repository.
- Implemented Flask application factory.

### Task 1: Database Models
- Created SQLAlchemy database extension.
- Implemented the following models:
  - User
  - Course
  - Examination
  - Rubric
  - Slot
  - Booking
  - Evaluation
  - EvaluationScore
- Defined primary keys, foreign keys and relationships.

### Task 2: Database Initialization
- Configured SQLite database.
- Implemented database initialization using SQLAlchemy.
- Created initial admin account.
- Implemented admin password hashing.

### Task 3: Authentication and Templates
- Implemented student and examiner registration.
- Added duplicate email validation.
- Implemented password hashing and verification.
- Added examiner pending approval status.
- Implemented login and logout using Flask sessions.
- Created role-specific dashboards.
- Implemented Jinja2 template inheritance and flash messages.

### Task 4: Role-Based Access Control
- Implemented login-required and role-based decorators.
- Restricted admin, examiner and student routes.
- Added database-based user and account status verification.
- Prevented unauthorized dashboard access.

### Task 5: Admin Management
- Implemented admin dashboard with summary counts.
- Added user listing and examiner approval.
- Implemented course creation, viewing, editing and deletion.
- Implemented examination creation, viewing, editing and deletion.
- Implemented rubric criterion creation, viewing and deletion.
- Added input validation and dependency checks before deletion.

### Task 6: Examiner Slot Management
- Implemented examiner dashboard.
- Added examination and slot listing.
- Implemented slot creation, editing and deletion.
- Added slot creation window validation.
- Added booking-window restrictions for editing and deletion.
- Added capacity and date/time validation.
- Added checks to prevent overlapping slots for the same examiner.
- Automatically assigned slots to the logged-in examiner.




## Project Structure

```text
examination_portal/
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── admin.py
│   │   ├── examiner.py
│   │   └── student.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── examiner/
│   │   └── student/
│   └── static/
│       └── css/
├── instance/
├── config.py
├── init_db.py
├── requirements.txt
├── run.py
└── README.md

## Running the Application

1. Clone the repository.
2. Navigate to the project directory.
3. Create a virtual environment:

```powershell
python -m venv .venv
```

4. Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

5. Install dependencies:

```powershell
python -m pip install -r requirements.txt
```

6. Initialize the database:

```powershell
python init_db.py
```

7. Start the Flask application:

```powershell
python run.py
```

8. Open the application at:

```text
http://127.0.0.1:5000/
```

### Upcoming Tasks
- Student slot search and booking.
- Booking cancellation and capacity management.
- Rubric-based evaluation.
- Admin booking overrides and examiner reassignment.
- Final testing, documentation and project packaging.
