from flask import Blueprint, render_template

examiner_bp = Blueprint("examiner", __name__)


@examiner_bp.route("/examiner/dashboard")
def dashboard():
    return render_template("examiner/dashboard.html")