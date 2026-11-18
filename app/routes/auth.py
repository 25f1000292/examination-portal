from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)

from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import User
from werkzeug.security import generate_password_hash, check_password_hash


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def home():
    """Redirect to login page when visiting the root URL."""
    return redirect(url_for("auth.login"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new student or examiner account."""
    if request.method == "POST":

        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        role = (request.form.get("role") or "").strip().lower()
        department = (request.form.get("department") or "").strip()
        contact = (request.form.get("contact") or "").strip()

        # Validate required fields
        if not name or not email or not password or not role:
            flash("Please fill all required fields.")
            return redirect(url_for("auth.register"))

        # Only students and examiners can self-register
        if role not in ["student", "examiner"]:
            flash("Invalid registration role.")
            return redirect(url_for("auth.register"))

        # Check duplicate email
        existing_user = User.query.filter_by(email=email).first()

        if existing_user:
            flash("Email already registered.")
            return redirect(url_for("auth.register"))

        # Assign account status
        # Examiners start as "pending" and require Admin approval
        # Students start as "active" immediately
        status = "pending" if role == "examiner" else "active"

        new_user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role=role,
            status=status,
            department=department or None,
            contact=contact or None
        )

        try:
            db.session.add(new_user)
            db.session.commit()

        except IntegrityError:
            db.session.rollback()
            flash("Email already registered.")
            return redirect(url_for("auth.register"))

        if role == "examiner":
            flash("Registration successful. Your examiner account is pending admin approval.")
        else:
            flash("Registration successful. Please log in.")

        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate users (Admin, Examiner, Student)."""
    if request.method == "POST":

        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Please enter your email and password.")
            return redirect(url_for("auth.login"))

        # Find user by email
        user = User.query.filter_by(email=email).first()

        # Check credentials
        if user and check_password_hash(user.password_hash, password):

            # Check account status
            if user.status == "pending":
                flash("Your account is pending admin approval.")
                return redirect(url_for("auth.login"))

            if user.status != "active":
                flash("Your account is not active. Please contact the administrator.")
                return redirect(url_for("auth.login"))

            # Clear any previous session data
            session.clear()

            # Create new session
            session["user_id"] = user.id
            session["role"] = user.role

            # Redirect based on role
            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            elif user.role == "examiner":
                return redirect(url_for("examiner.dashboard"))

            elif user.role == "student":
                return redirect(url_for("student.dashboard"))

            session.clear()
            flash("Invalid account role.")
            return redirect(url_for("auth.login"))

        flash("Invalid email or password.")
        return redirect(url_for("auth.login"))

    return render_template("auth/login.html")


@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Log out the current user and clear the session."""
    session.clear()
    flash("You have been logged out successfully.")
    return redirect(url_for("auth.login"))
