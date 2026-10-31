from flask import Blueprint, render_template, request, redirect, url_for, flash, session

from app.extensions import db
from app.models import User
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint("auth", __name__)
@auth_bp.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name")
        email = request.form.get("email")
        password = request.form.get("password")
        role = request.form.get("role")
        department = request.form.get("department")
        contact = request.form.get("contact")

        # Validate required fields
        if not name or not email or not password or not role:
            flash("Please fill all required fields")
            return redirect(url_for("auth.register"))

        # Only students and examiners can register
        if role not in ["student", "examiner"]:
            flash("Invalid registration role")
            return redirect(url_for("auth.register"))

        # Check duplicate email
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered")
            return redirect(url_for("auth.register"))

        # Assign account status
        if role == "examiner":
            status = "pending"
        else:
            status = "active"

        # Create user object
        new_user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role=role,
            status=status,
            department=department,
            contact=contact
        )

        # Save user
        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful. Please log in.")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email")
        password = request.form.get("password")

        # Find user by email
        user = User.query.filter_by(email=email).first()

        # Check credentials
        if user and check_password_hash(user.password_hash, password):

            # Check account status
            if user.status != "active":
                flash("Your account is not active yet.")
                return redirect(url_for("auth.login"))

            # Create session
            session["user_id"] = user.id
            session["role"] = user.role

            # Redirect based on role
            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            elif user.role == "examiner":
                return redirect(url_for("examiner.dashboard"))

            else:
                return redirect(url_for("student.dashboard"))

        flash("Invalid email or password.")
        return redirect(url_for("auth.login"))

    return render_template("auth/login.html")
@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()

    flash("You have been logged out successfully.")

    return redirect(url_for("auth.login"))
@auth_bp.route("/")
def home():
    return "Examination Management Portal is running!"