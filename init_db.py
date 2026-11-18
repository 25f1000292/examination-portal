from app import create_app
from app.extensions import db
from app.models import User, Course, Examination
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():

    # Create all database tables
    db.create_all()

    # Create the default Admin account if one does not exist
    admin_email = "admin@emp.local"
    admin_password = "Admin@123"

    existing_admin = User.query.filter_by(
        role="admin"
    ).first()

    if existing_admin is None:
        admin = User(
            name="System Administrator",
            email=admin_email,
            password_hash=generate_password_hash(admin_password),
            role="admin",
            status="active"
        )

        db.session.add(admin)
        print("Default Admin account created.")

    else:
        print("Admin account already exists.")

    # Add mock courses if they do not already exist
    mock_courses = [
        {
            "code": "BSCS101",
            "title": "Application Development I",
            "description": "Introduction to application development."
        },
        {
            "code": "BSCS102",
            "title": "Database Management Systems",
            "description": "Fundamentals of database management."
        },
        {
            "code": "BSCS103",
            "title": "Programming Fundamentals",
            "description": "Introduction to programming concepts."
        }
    ]

    for course_data in mock_courses:
        existing_course = Course.query.filter_by(
            code=course_data["code"]
        ).first()

        if existing_course is None:
            course = Course(
                code=course_data["code"],
                title=course_data["title"],
                description=course_data["description"],
                status="active"
            )

            db.session.add(course)

    db.session.commit()

    print("Database initialization completed!")
