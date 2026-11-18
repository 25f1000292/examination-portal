# Examination Management Portal (EMP)

## Project Overview

The Examination Management Portal (EMP) is a web application developed using Flask and SQLite to manage examination activities for three user roles: Admin, Examiner and Student.

## Technology Stack

- **Backend:** Python, Flask
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy, SQLAlchemy
- **Frontend:** HTML5, CSS3, Bootstrap 5
- **Templating:** Jinja2
- **Authentication:** Werkzeug Security

## Core Milestones

### Milestone 1: Database Design
- Designed database models for Users, Courses, Examinations, Rubrics, Slots, Bookings and Evaluations.
- Established relationships and constraints between models.
- Configured SQLite database initialization.

### Milestone 2: Authentication and Role-Based Access
- Implemented student and examiner registration.
- Implemented login and logout.
- Added password hashing and role-based access control.
- Added Admin approval for examiner accounts.
- Configured a pre-existing Admin account.

### Milestone 3: Admin Module
- Course and examination management.
- Examination timeline configuration.
- Rubric creation and management.
- Examiner approval and deactivation.
- Slot and booking overview.
- Booking rescheduling and examiner reassignment.
- Search and dashboard statistics.

### Milestone 4: Examiner Module
- Examiner dashboard.
- Examination slot creation and management.
- Slot availability and overlap validation.
- Student roster.
- Rubric-based student evaluation with marks and remarks.

### Milestone 5: Student Module
- Student dashboard.
- Examination search and filtering.
- Slot booking and cancellation.
- Booking history.
- Result and scorecard viewing.
- Profile management.

### Milestone 6: Booking and Evaluation Management
- Slot capacity enforcement.
- Duplicate booking prevention.
- Booking cancellation with seat restoration.
- Evaluation tracking and duplicate evaluation prevention.
- Preservation of booking and evaluation history.
- Examination and slot lifecycle management.

## Setup and Installation

1. Clone the repository and navigate to the project directory.

2. Create a virtual environment:

```powershell
python -m venv .venv
```

3. Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
pip install -r requirements.txt
```

5. Initialize the database:

```powershell
python init_db.py
```

6. Start the application:

```powershell
python run.py
```

7. Open the application at:

```text
http://127.0.0.1:5000
```

## Default Admin Account

- **Email:** admin@emp.local
- **Password:** Admin@123

Examiners must be approved by the Admin before accessing their dashboard. Students can register and access their accounts directly.