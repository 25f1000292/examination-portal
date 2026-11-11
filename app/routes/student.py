from flask import Blueprint, render_template
from app.routes.decorators import role_required

student_bp = Blueprint("student", __name__)


@student_bp.route("/student/dashboard")
@role_required("student")
def dashboard():

    return render_template("student/dashboard.html")