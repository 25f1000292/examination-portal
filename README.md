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

## Project Progress

### Task 0: Project Setup
- Created the Flask project structure.
- Set up the Python virtual environment.
- Installed project dependencies.
- Configured the Flask application using the application factory pattern.
- Initialized Git and connected the project to GitHub.

### Task 1: Database Models
Implemented the following database models:
- User
- Course
- Examination
- Rubric
- Slot
- Booking
- Evaluation
- EvaluationScore

Defined primary keys, foreign keys, and database constraints.

### Task 2: Database Initialization
- Configured SQLite database connection.
- Initialized Flask-SQLAlchemy.
- Created database tables using `db.create_all()`.
- Created the initial admin account through database seeding.
- Implemented password hashing for the admin account.

### Task 3: Authentication
- Implemented student and examiner registration.
- Added duplicate email validation.
- Implemented password hashing during registration.
- Added examiner pending-approval status.
- Implemented login and password verification.
- Implemented Flask session creation.
- Implemented logout functionality.
- Created separate dashboard routes for admin, examiner, and student.
- Created basic HTML templates using Jinja2.
- Implemented shared template inheritance using `base.html`.
- Tested student registration and login.
- Tested duplicate email validation and examiner pending-status validation.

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

## Upcoming Tasks

- Authentication and role-based access control
- Admin functionality
- Examiner slot management
- Student slot booking and cancellation
- Rubric-based evaluation
- Admin booking management and overrides
- Testing and validation
- Documentation and final packaging
