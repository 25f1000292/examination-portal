from app import create_app
from app.extensions import db
from app.models import User
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():

    # Create database tables
    db.create_all()

    # Initial admin credentials for development
    admin_email = "admin@example.com"
    admin_password = "Admin@123"

    # Check whether admin already exists
    existing_admin = User.query.filter_by(
        email=admin_email
    ).first()

    if existing_admin is None:

        admin = User(
            name="Admin",
            email=admin_email,
            password_hash=generate_password_hash(admin_password),
            role="admin",
            status="active"
        )

        db.session.add(admin)
        db.session.commit()

        print("Admin account created successfully!")

    else:
        print("Admin account already exists!")

    print("Database initialization completed!")