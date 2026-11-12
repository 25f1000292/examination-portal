# Examination Management Portal (EMP)

## Project Overview

The Examination Management Portal is a centralized web application designed to manage examination activities for three types of users:

- **Admin:** Manages users, courses, examinations, rubrics, and examination records.
- **Examiner:** Creates examination slots, manages student rosters, and evaluates students.
- **Student:** Searches examinations, books available slots, cancels bookings, and views evaluation results.

## Technology Stack

- **Backend:** Python, Flask
- **Database:** SQLite
- **ORM:** Flask-SQLAlchemy
- **Frontend:** HTML5, CSS3, Bootstrap 5
- **Templating:** Jinja2
- **Version Control:** Git and GitHub

JavaScript is not used for core application functionality. Operations are handled through server-side Flask routes and HTTP GET/POST requests.

## Implemented Features

### 1. Project Setup
- Flask application factory structure.
- Virtual environment and dependency management.
- Git and GitHub integration.

### 2. Database Design
Implemented eight database models:

- User
- Course
- Examination
- Rubric
- Slot
- Booking
- Evaluation
- EvaluationScore

### 3. Authentication and User Management
- Student and examiner registration.
- Secure password hashing.
- Login and logout functionality.
- Session management.
- Admin account seeding.
- Examiner approval workflow.

### 4. Role-Based Access Control
- Separate access permissions for Admin, Examiner, and Student.
- Protected routes using authentication and authorization decorators.

### 5. Admin Management
- User management and examiner approval.
- Course creation, editing, and deletion.
- Examination creation, editing, and deletion.
- Rubric creation and management.

### 6. Examiner Slot Management
- Create examination slots.
- Edit and delete eligible slots.
- Validate slot creation windows.
- Check overlapping slots.
- Manage slot capacity.

### 7. Student Examination Booking
- Search available examinations.
- View available examination slots.
- Book examination slots.
- Prevent duplicate active bookings for the same examination.
- Enforce slot capacity.
- Cancel bookings before the cancellation deadline.
- Restore available seats after cancellation.

### 8. Examiner Evaluation
- View student rosters for assigned slots.
- Evaluate only students booked in the examiner's own slots.
- Enter marks according to examination rubrics.
- Store evaluation scores and remarks.
- View student scorecards.

## Project Structure

```text
examination_portal/
│
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   ├── models.py
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── admin.py
│   │   ├── examiner.py
│   │   ├── student.py
│   │   └── decorators.py
│   │
│   ├── templates/
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── examiner/
│   │   └── student/
│   │
│   └── static/
│       └── css/
│           └── style.css
│
├── instance/
│   └── examination.db
│
├── config.py
├── init_db.py
├── run.py
├── requirements.txt
├── test_app.py
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```powershell
git clone <repository-url>
cd examination_portal
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```powershell
pip install -r requirements.txt
```

### 5. Initialize the database

```powershell
python init_db.py
```

### 6. Run the application

```powershell
python run.py
```

Open the application at:

```text
http://127.0.0.1:5000
```

## Development Admin Account

The development admin account is seeded through `init_db.py`.

- Email: `admin@example.com`
- Password: `Admin@123`

These are development credentials and should be changed before production deployment.

## Testing

The implemented features have been tested, including:

- Database connectivity and table creation.
- Authentication and session handling.
- Role-based route protection.
- Course, examination, and rubric management.
- Examination slot management.
- Student booking and cancellation.
- Slot capacity validation.
- Examiner evaluation and scorecard generation.

## Remaining Work

- **Task 9:** Admin overrides, booking rescheduling, examiner reassignment, and record management.
- **Task 10:** Final security, validation, and no-JavaScript audit.
- **Task 11:** Project report, ER diagram, route documentation, AI usage declaration, demonstration video, and final submission packaging.

## Project Status

Tasks 0–8: Implemented and tested.

Tasks 9–11: Pending implementation and finalization.
