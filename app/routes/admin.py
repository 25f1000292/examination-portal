from datetime import datetime

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from app.extensions import db

from app.models import (
    User,
    Course,
    Examination,
    Rubric,
    Slot,
    EvaluationScore
)

from app.routes.decorators import role_required


admin_bp = Blueprint("admin", __name__)


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@admin_bp.route("/admin/dashboard")
@role_required("admin")
def dashboard():

    total_users = User.query.count()
    total_courses = Course.query.count()
    total_examinations = Examination.query.count()
    pending_examiners = User.query.filter_by(
        role="examiner",
        status="pending"
    ).count()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_courses=total_courses,
        total_examinations=total_examinations,
        pending_examiners=pending_examiners
    )


# --------------------------------------------------
# USER MANAGEMENT
# --------------------------------------------------

@admin_bp.route("/admin/users")
@role_required("admin")
def users():

    all_users = User.query.order_by(User.id.desc()).all()

    return render_template(
        "admin/users.html",
        users=all_users
    )


@admin_bp.route(
    "/admin/users/<int:user_id>/approve",
    methods=["POST"]
)
@role_required("admin")
def approve_examiner(user_id):

    user = db.session.get(User, user_id)

    if user is None or user.role != "examiner":
        flash("Examiner not found.")
        return redirect(url_for("admin.users"))

    if user.status != "pending":
        flash("This examiner does not have a pending approval.")
        return redirect(url_for("admin.users"))

    user.status = "active"

    db.session.commit()

    flash("Examiner approved successfully.")

    return redirect(url_for("admin.users"))


# --------------------------------------------------
# COURSE MANAGEMENT
# --------------------------------------------------

@admin_bp.route("/admin/courses", methods=["GET", "POST"])
@role_required("admin")
def courses():

    if request.method == "POST":

        code = request.form.get("code", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not code or not title:
            flash("Course code and title are required.")
            return redirect(url_for("admin.courses"))

        existing_course = Course.query.filter_by(
            code=code
        ).first()

        if existing_course:
            flash("Course code already exists.")
            return redirect(url_for("admin.courses"))

        course = Course(
            code=code,
            title=title,
            description=description,
            status="active"
        )

        db.session.add(course)
        db.session.commit()

        flash("Course created successfully.")

        return redirect(url_for("admin.courses"))

    all_courses = Course.query.order_by(
        Course.id.desc()
    ).all()

    return render_template(
        "admin/courses.html",
        courses=all_courses
    )


@admin_bp.route(
    "/admin/courses/<int:course_id>/edit",
    methods=["GET", "POST"]
)
@role_required("admin")
def edit_course(course_id):

    course = db.session.get(Course, course_id)

    if course is None:
        flash("Course not found.")
        return redirect(url_for("admin.courses"))

    if request.method == "POST":

        code = request.form.get("code", "").strip()
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not code or not title:
            flash("Course code and title are required.")
            return redirect(
                url_for("admin.edit_course", course_id=course_id)
            )

        duplicate = Course.query.filter(
            Course.code == code,
            Course.id != course_id
        ).first()

        if duplicate:
            flash("Another course already uses this code.")
            return redirect(
                url_for("admin.edit_course", course_id=course_id)
            )

        course.code = code
        course.title = title
        course.description = description

        db.session.commit()

        flash("Course updated successfully.")

        return redirect(url_for("admin.courses"))

    return render_template(
        "admin/edit_course.html",
        course=course
    )


@admin_bp.route(
    "/admin/courses/<int:course_id>/delete",
    methods=["POST"]
)
@role_required("admin")
def delete_course(course_id):

    course = db.session.get(Course, course_id)

    if course is None:
        flash("Course not found.")
        return redirect(url_for("admin.courses"))

    existing_exam = Examination.query.filter_by(
        course_id=course_id
    ).first()

    if existing_exam:
        flash("Cannot delete a course that has examinations.")
        return redirect(url_for("admin.courses"))

    db.session.delete(course)
    db.session.commit()

    flash("Course deleted successfully.")

    return redirect(url_for("admin.courses"))


# --------------------------------------------------
# EXAMINATION MANAGEMENT
# --------------------------------------------------

def get_examination_form_data():

    course_id = int(request.form.get("course_id"))

    duration_mins = int(request.form.get("duration_mins"))

    max_marks = int(request.form.get("max_marks"))

    slot_creation_start = datetime.fromisoformat(
        request.form.get("slot_creation_start")
    )

    slot_creation_end = datetime.fromisoformat(
        request.form.get("slot_creation_end")
    )

    booking_start = datetime.fromisoformat(
        request.form.get("booking_start")
    )

    booking_end = datetime.fromisoformat(
        request.form.get("booking_end")
    )

    return {
        "course_id": course_id,
        "duration_mins": duration_mins,
        "max_marks": max_marks,
        "slot_creation_start": slot_creation_start,
        "slot_creation_end": slot_creation_end,
        "booking_start": booking_start,
        "booking_end": booking_end
    }


def validate_examination_data(data):

    course = db.session.get(Course, data["course_id"])

    if course is None or course.status != "active":
        return False, "Select a valid active course."

    if data["duration_mins"] <= 0:
        return False, "Duration must be positive."

    if data["max_marks"] <= 0:
        return False, "Maximum marks must be positive."

    if data["slot_creation_end"] <= data["slot_creation_start"]:
        return False, "Invalid slot creation window."

    if data["booking_end"] <= data["booking_start"]:
        return False, "Invalid booking window."

    if data["slot_creation_end"] > data["booking_start"]:
        return False, "Slot creation must end before booking opens."

    return True, ""


@admin_bp.route(
    "/admin/examinations",
    methods=["GET", "POST"]
)
@role_required("admin")
def examinations():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        exam_type = request.form.get("exam_type", "").strip()

        if not name or not exam_type:
            flash("Examination name and type are required.")
            return redirect(url_for("admin.examinations"))

        try:
            data = get_examination_form_data()

        except (ValueError, TypeError):
            flash("Please enter valid examination details.")
            return redirect(url_for("admin.examinations"))

        valid, message = validate_examination_data(data)

        if not valid:
            flash(message)
            return redirect(url_for("admin.examinations"))

        exam = Examination(
            course_id=data["course_id"],
            name=name,
            exam_type=exam_type,
            duration_mins=data["duration_mins"],
            max_marks=data["max_marks"],
            slot_creation_start=data["slot_creation_start"],
            slot_creation_end=data["slot_creation_end"],
            booking_start=data["booking_start"],
            booking_end=data["booking_end"],
            status="active"
        )

        db.session.add(exam)
        db.session.commit()

        flash("Examination created successfully.")

        return redirect(url_for("admin.examinations"))

    all_examinations = Examination.query.order_by(
        Examination.id.desc()
    ).all()

    all_courses = Course.query.filter_by(
        status="active"
    ).all()

    return render_template(
        "admin/examinations.html",
        examinations=all_examinations,
        courses=all_courses
    )


@admin_bp.route(
    "/admin/examinations/<int:exam_id>/edit",
    methods=["GET", "POST"]
)
@role_required("admin")
def edit_examination(exam_id):

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        flash("Examination not found.")
        return redirect(url_for("admin.examinations"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        exam_type = request.form.get("exam_type", "").strip()

        if not name or not exam_type:
            flash("Examination name and type are required.")
            return redirect(
                url_for("admin.edit_examination", exam_id=exam_id)
            )

        try:
            data = get_examination_form_data()

        except (ValueError, TypeError):
            flash("Please enter valid examination details.")
            return redirect(
                url_for("admin.edit_examination", exam_id=exam_id)
            )

        valid, message = validate_examination_data(data)

        if not valid:
            flash(message)
            return redirect(
                url_for("admin.edit_examination", exam_id=exam_id)
            )

        exam.course_id = data["course_id"]
        exam.name = name
        exam.exam_type = exam_type
        exam.duration_mins = data["duration_mins"]
        exam.max_marks = data["max_marks"]
        exam.slot_creation_start = data["slot_creation_start"]
        exam.slot_creation_end = data["slot_creation_end"]
        exam.booking_start = data["booking_start"]
        exam.booking_end = data["booking_end"]

        db.session.commit()

        flash("Examination updated successfully.")

        return redirect(url_for("admin.examinations"))

    all_courses = Course.query.filter_by(
        status="active"
    ).all()

    return render_template(
        "admin/edit_examination.html",
        exam=exam,
        courses=all_courses
    )


@admin_bp.route(
    "/admin/examinations/<int:exam_id>/delete",
    methods=["POST"]
)
@role_required("admin")
def delete_examination(exam_id):

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        flash("Examination not found.")
        return redirect(url_for("admin.examinations"))

    existing_slot = Slot.query.filter_by(
        exam_id=exam_id
    ).first()

    existing_rubric = Rubric.query.filter_by(
        exam_id=exam_id
    ).first()

    if existing_slot or existing_rubric:
        flash("Cannot delete an examination that has slots or rubrics.")
        return redirect(url_for("admin.examinations"))

    db.session.delete(exam)
    db.session.commit()

    flash("Examination deleted successfully.")

    return redirect(url_for("admin.examinations"))


# --------------------------------------------------
# RUBRIC MANAGEMENT
# --------------------------------------------------

@admin_bp.route(
    "/admin/examinations/<int:exam_id>/rubrics",
    methods=["GET", "POST"]
)
@role_required("admin")
def manage_rubrics(exam_id):

    exam = db.session.get(Examination, exam_id)

    if exam is None:
        flash("Examination not found.")
        return redirect(url_for("admin.examinations"))

    if request.method == "POST":

        criterion_name = request.form.get(
            "criterion_name", ""
        ).strip()

        description = request.form.get(
            "description", ""
        ).strip()

        try:
            max_marks = int(request.form.get("max_marks"))
            weightage = float(request.form.get("weightage"))

        except (ValueError, TypeError):
            flash("Enter valid marks and weightage.")
            return redirect(
                url_for("admin.manage_rubrics", exam_id=exam_id)
            )

        if not criterion_name or max_marks <= 0 or weightage <= 0:
            flash("Enter valid rubric details.")
            return redirect(
                url_for("admin.manage_rubrics", exam_id=exam_id)
            )

        rubric = Rubric(
            exam_id=exam_id,
            criterion_name=criterion_name,
            max_marks=max_marks,
            weightage=weightage,
            description=description
        )

        db.session.add(rubric)
        db.session.commit()

        flash("Rubric criterion added.")

        return redirect(
            url_for("admin.manage_rubrics", exam_id=exam_id)
        )

    rubrics = Rubric.query.filter_by(
        exam_id=exam_id
    ).all()

    return render_template(
        "admin/rubrics.html",
        exam=exam,
        rubrics=rubrics
    )


@admin_bp.route(
    "/admin/rubrics/<int:rubric_id>/delete",
    methods=["POST"]
)
@role_required("admin")
def delete_rubric(rubric_id):

    rubric = db.session.get(Rubric, rubric_id)

    if rubric is None:
        flash("Rubric not found.")
        return redirect(url_for("admin.examinations"))

    existing_score = EvaluationScore.query.filter_by(
        rubric_id=rubric_id
    ).first()

    if existing_score:
        flash("Cannot delete a rubric that is used in an evaluation.")
        return redirect(
            url_for("admin.manage_rubrics", exam_id=rubric.exam_id)
        )

    exam_id = rubric.exam_id

    db.session.delete(rubric)
    db.session.commit()

    flash("Rubric deleted successfully.")

    return redirect(
        url_for("admin.manage_rubrics", exam_id=exam_id)
    )