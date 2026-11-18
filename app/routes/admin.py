from datetime import datetime
from math import isfinite

from sqlalchemy import or_, func, update, select, exists
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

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
    Booking,
    Evaluation,
    EvaluationScore
)

from app.routes.decorators import role_required
from app.lifecycle import refresh_lifecycle


admin_bp = Blueprint("admin", __name__)


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@admin_bp.route("/admin/dashboard")
@role_required("admin")
def dashboard():

    refresh_lifecycle()

    total_users = User.query.count()
    total_students = User.query.filter_by(role="student").count()
    total_examiners = User.query.filter_by(role="examiner").count()
    total_courses = Course.query.count()
    total_examinations = Examination.query.count()
    total_slots = Slot.query.count()
    total_bookings = Booking.query.count()
    pending_examiners = User.query.filter_by(
        role="examiner",
        status="pending"
    ).count()

    return render_template(
        "admin/dashboard.html",
        total_users=total_users,
        total_students=total_students,
        total_examiners=total_examiners,
        total_courses=total_courses,
        total_examinations=total_examinations,
        total_slots=total_slots,
        total_bookings=total_bookings,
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


@admin_bp.route("/admin/users/add-examiner", methods=["GET", "POST"])
@role_required("admin")
def add_examiner():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        department = request.form.get("department", "").strip()
        contact = request.form.get("contact", "").strip()

        if not name or not email or not password:
            flash("Name, email and password are required.")
            return redirect(url_for("admin.add_examiner"))

        if User.query.filter_by(email=email).first():
            flash("An account with this email already exists.")
            return redirect(url_for("admin.add_examiner"))

        examiner = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="examiner",
            status="active",
            department=department,
            contact=contact,
        )
        db.session.add(examiner)
        db.session.commit()
        flash("Examiner account created successfully.")
        return redirect(url_for("admin.users"))

    return render_template("admin/add_examiner.html")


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


@admin_bp.route("/admin/users/<int:user_id>/deactivate", methods=["POST"])
@role_required("admin")
def deactivate_examiner(user_id):
    user = db.session.get(User, user_id)

    if user is None or user.role != "examiner":
        flash("Examiner not found.")
        return redirect(url_for("admin.users"))

    user.status = "inactive"
    db.session.commit()
    flash("Examiner deactivated successfully.")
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
        flash("This course cannot be deleted because it has associated examinations. Historical examination records are preserved.", "warning")
        return redirect(url_for("admin.courses"))

    db.session.delete(course)
    db.session.commit()

    flash("Course deleted successfully.", "success")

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

        status = request.form.get("status", "Draft").strip()
        if status not in ["Draft", "Slot Creation", "Booking Open", "Closed", "Completed"]:
            status = "Draft"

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
            status=status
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

        status = request.form.get("status", exam.status).strip()
        if status in ["Draft", "Slot Creation", "Booking Open", "Closed", "Completed"]:
            exam.status = status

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

        if not criterion_name or max_marks <= 0 or not isfinite(weightage) or weightage <= 0:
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


@admin_bp.route("/admin/rubrics/<int:rubric_id>/edit", methods=["GET", "POST"])
@role_required("admin")
def edit_rubric(rubric_id):
    rubric = db.session.get(Rubric, rubric_id)

    if rubric is None:
        flash("Rubric not found.")
        return redirect(url_for("admin.examinations"))

    if EvaluationScore.query.filter_by(rubric_id=rubric_id).first():
        flash("A rubric used in an evaluation cannot be edited.")
        return redirect(url_for("admin.manage_rubrics", exam_id=rubric.exam_id))

    if request.method == "POST":
        criterion_name = request.form.get("criterion_name", "").strip()
        description = request.form.get("description", "").strip()

        try:
            max_marks = int(request.form.get("max_marks", ""))
            weightage = float(request.form.get("weightage", ""))
        except (ValueError, TypeError):
            flash("Enter valid marks and weightage.")
            return redirect(url_for("admin.edit_rubric", rubric_id=rubric_id))

        if not criterion_name or max_marks <= 0 or not isfinite(weightage) or weightage <= 0:
            flash("Enter valid rubric details.")
            return redirect(url_for("admin.edit_rubric", rubric_id=rubric_id))

        rubric.criterion_name = criterion_name
        rubric.max_marks = max_marks
        rubric.weightage = weightage
        rubric.description = description
        db.session.commit()
        flash("Rubric updated successfully.")
        return redirect(url_for("admin.manage_rubrics", exam_id=rubric.exam_id))

    return render_template("admin/edit_rubric.html", rubric=rubric)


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

# --------------------------------------------------
# TASK 9 - ADMIN MASTER SEARCH AND OVERRIDES
# --------------------------------------------------


def _booking_query():
    """Return bookings together with the student, slot and exam."""
    return (
        db.session.query(Booking, User, Slot, Examination)
        .join(User, Booking.student_id == User.id)
        .join(Slot, Booking.slot_id == Slot.id)
        .join(Examination, Slot.exam_id == Examination.id)
    )


def _booking_rows(query):
    """Make query results easy to read in Jinja templates."""
    return [
        {
            "booking": booking,
            "student": student,
            "slot": slot,
            "exam": exam,
        }
        for booking, student, slot, exam in query.all()
    ]


@admin_bp.route("/admin/search")
@role_required("admin")
def master_search():
    """Search users, exams, bookings and slots from one page."""
    term = request.args.get("q", "").strip()
    users_found = []
    exams_found = []
    bookings_found = []
    slots_found = []

    if term:
        pattern = f"%{term}%"
        numeric_id = int(term) if term.isdigit() else None

        user_conditions = [
            User.name.ilike(pattern),
            User.email.ilike(pattern),
            User.role.ilike(pattern),
        ]
        if numeric_id is not None:
            user_conditions.append(User.id == numeric_id)

        users_found = (
            User.query.filter(or_(*user_conditions))
            .order_by(User.id.desc())
            .limit(50)
            .all()
        )

        exam_conditions = [
            Examination.name.ilike(pattern),
            Examination.exam_type.ilike(pattern),
            Course.code.ilike(pattern),
            Course.title.ilike(pattern),
        ]
        if numeric_id is not None:
            exam_conditions.append(Examination.id == numeric_id)

        exams_found = (
            db.session.query(Examination, Course)
            .join(Course, Examination.course_id == Course.id)
            .filter(or_(*exam_conditions))
            .order_by(Examination.id.desc())
            .limit(50)
            .all()
        )

        booking_conditions = [
            User.name.ilike(pattern),
            User.email.ilike(pattern),
            Examination.name.ilike(pattern),
            Course.code.ilike(pattern),
            Booking.status.ilike(pattern),
        ]
        if numeric_id is not None:
            booking_conditions.append(Booking.id == numeric_id)

        bookings_query = (
            _booking_query()
            .join(Course, Examination.course_id == Course.id)
            .filter(or_(*booking_conditions))
            .order_by(Booking.id.desc())
            .limit(50)
        )
        bookings_found = _booking_rows(bookings_query)

        slot_conditions = [
            Examination.name.ilike(pattern),
            User.name.ilike(pattern),
            User.email.ilike(pattern),
            Slot.status.ilike(pattern),
        ]
        if numeric_id is not None:
            slot_conditions.append(Slot.id == numeric_id)

        slots_found = (
            db.session.query(Slot, Examination, User)
            .join(Examination, Slot.exam_id == Examination.id)
            .join(User, Slot.examiner_id == User.id)
            .filter(or_(*slot_conditions))
            .order_by(Slot.id.desc())
            .limit(50)
            .all()
        )

    return render_template(
        "admin/master_search.html",
        term=term,
        users_found=users_found,
        exams_found=exams_found,
        bookings_found=bookings_found,
        slots_found=slots_found,
    )


@admin_bp.route("/admin/bookings")
@role_required("admin")
def all_bookings():
    """List and filter student bookings."""
    refresh_lifecycle()
    term = request.args.get("q", "").strip()
    status = request.args.get("status", "").strip()
    query = _booking_query().join(Course, Examination.course_id == Course.id)

    if term:
        pattern = f"%{term}%"
        query = query.filter(
            or_(
                User.name.ilike(pattern),
                User.email.ilike(pattern),
                Examination.name.ilike(pattern),
                Course.code.ilike(pattern),
            )
        )

    if status in ("Booked", "Cancelled", "Completed"):
        query = query.filter(Booking.status == status)

    rows = _booking_rows(query.order_by(Booking.id.desc()))
    return render_template(
        "admin/bookings.html", rows=rows, term=term, status=status
    )


@admin_bp.route(
    "/admin/bookings/<int:booking_id>/reschedule", methods=["GET", "POST"]
)
@role_required("admin")
def reschedule_booking(booking_id):
    """Move an active booking to another future slot of the same exam.

    This is an admin override, so it does not require the student
    booking window to be open. Capacity limits still apply.
    """
    refresh_lifecycle()
    booking = db.session.get(Booking, booking_id)
    if booking is None:
        flash("Booking not found.")
        return redirect(url_for("admin.all_bookings"))

    old_slot = db.session.get(Slot, booking.slot_id)
    if old_slot is None:
        flash("The original slot was not found.")
        return redirect(url_for("admin.all_bookings"))

    exam = db.session.get(Examination, old_slot.exam_id)
    student = db.session.get(User, booking.student_id)
    if exam is None or student is None:
        flash("Booking data is incomplete.")
        return redirect(url_for("admin.all_bookings"))

    has_evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()
    if booking.status != "Booked" or has_evaluation:
        flash("Only unevaluated, active bookings can be rescheduled.")
        return redirect(url_for("admin.all_bookings"))

    # Admin may reschedule an existing booking while the examination is
    # operational or closed to new bookings. Draft, slot-creation-only and
    # completed examinations are not eligible.
    if exam.status not in ("Booking Open", "Closed", "active"):
        flash("This examination is not in a state that allows rescheduling.")
        return redirect(url_for("admin.all_bookings"))

    now = datetime.now()
    candidate_slots = (
        Slot.query.filter(
            Slot.exam_id == old_slot.exam_id,
            Slot.id != old_slot.id,
            Slot.available_seats > 0,
            Slot.available_seats <= Slot.capacity,
            func.lower(Slot.status).in_(("available", "full")),
        )
        .order_by(Slot.date, Slot.start_time)
        .all()
    )
    candidate_slots = [
        slot for slot in candidate_slots
        if datetime.combine(slot.date, slot.start_time) > now
    ]

    if request.method == "POST":
        try:
            new_slot_id = int(request.form.get("new_slot_id", ""))
        except ValueError:
            flash("Choose a valid target slot.")
            return redirect(url_for("admin.reschedule_booking", booking_id=booking_id))

        new_slot = db.session.get(Slot, new_slot_id)
        if new_slot is None or new_slot.id not in {s.id for s in candidate_slots}:
            flash("The selected slot is no longer eligible.")
            return redirect(url_for("admin.reschedule_booking", booking_id=booking_id))

        # An inconsistent duplicate booking must not be hidden by rescheduling.
        duplicate = (
            db.session.query(Booking.id)
            .join(Slot, Booking.slot_id == Slot.id)
            .filter(
                Booking.student_id == booking.student_id,
                Booking.id != booking.id,
                Booking.status.in_(("Booked", "Completed")),
                Slot.exam_id == exam.id,
            )
            .first()
        )
        if duplicate:
            flash("This student already has another booking for this exam.")
            return redirect(url_for("admin.all_bookings"))

        try:
            # All three updates are in ONE transaction. If any update
            # fails, rollback prevents partial seat-count changes.
            changed_booking = db.session.execute(
                update(Booking)
                .where(
                    Booking.id == booking.id,
                    Booking.slot_id == old_slot.id,
                    Booking.status == "Booked",
                    ~exists(
                        select(Evaluation.id).where(
                            Evaluation.booking_id == booking.id
                        )
                    ),
                )
                .values(slot_id=new_slot.id)
            )
            if changed_booking.rowcount != 1:
                db.session.rollback()
                flash("Booking changed. Please retry.")
                return redirect(url_for("admin.all_bookings"))

            decreased = db.session.execute(
                update(Slot)
                .where(
                    Slot.id == new_slot.id,
                    Slot.available_seats > 0,
                    Slot.available_seats <= Slot.capacity,
                    func.lower(Slot.status).in_(("available", "full")),
                )
                .values(available_seats=Slot.available_seats - 1)
            )
            if decreased.rowcount != 1:
                db.session.rollback()
                flash("The new slot is no longer available.")
                return redirect(url_for("admin.all_bookings"))

            increased = db.session.execute(
                update(Slot)
                .where(
                    Slot.id == old_slot.id,
                    Slot.available_seats >= 0,
                    Slot.available_seats < Slot.capacity,
                )
                .values(available_seats=Slot.available_seats + 1)
            )
            if increased.rowcount != 1:
                db.session.rollback()
                flash("Original slot capacity is inconsistent; no changes saved.")
                return redirect(url_for("admin.all_bookings"))

            db.session.refresh(new_slot)
            db.session.refresh(old_slot)
            new_slot.status = (
                "Full" if new_slot.available_seats == 0 else "Available"
            )
            if old_slot.status.lower() in ("available", "full"):
                old_slot.status = "Available"

            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash("Database error. The reschedule was not saved.")
            return redirect(url_for("admin.all_bookings"))

        flash("Booking rescheduled successfully.")
        return redirect(url_for("admin.all_bookings"))

    return render_template(
        "admin/reschedule_booking.html",
        booking=booking,
        student=student,
        exam=exam,
        old_slot=old_slot,
        candidate_slots=candidate_slots,
    )


@admin_bp.route("/admin/slots")
@role_required("admin")
def all_slots():
    """List slots with examination and examiner information."""
    refresh_lifecycle()
    term = request.args.get("q", "").strip()
    query = (
        db.session.query(Slot, Examination, User)
        .join(Examination, Slot.exam_id == Examination.id)
        .join(User, Slot.examiner_id == User.id)
    )

    if term:
        pattern = f"%{term}%"
        query = query.filter(
            or_(
                Examination.name.ilike(pattern),
                User.name.ilike(pattern),
                User.email.ilike(pattern),
                Slot.status.ilike(pattern),
            )
        )

    rows = query.order_by(Slot.date.desc(), Slot.start_time.desc()).all()
    return render_template("admin/slots.html", rows=rows, term=term)


@admin_bp.route(
    "/admin/slots/<int:slot_id>/reassign", methods=["GET", "POST"]
)
@role_required("admin")
def reassign_examiner(slot_id):
    """Reassign a future slot to an approved, non-overlapping examiner."""
    refresh_lifecycle()
    slot = db.session.get(Slot, slot_id)
    if slot is None:
        flash("Slot not found.")
        return redirect(url_for("admin.all_slots"))

    exam = db.session.get(Examination, slot.exam_id)
    current_examiner = db.session.get(User, slot.examiner_id)
    if exam is None or current_examiner is None:
        flash("Slot data is incomplete.")
        return redirect(url_for("admin.all_slots"))

    if slot.status.lower() in ("cancelled", "completed"):
        flash("Cancelled or completed slots cannot be reassigned.")
        return redirect(url_for("admin.all_slots"))

    # Reassignment is an Admin override for operational examinations and
    # examinations closed to new bookings, but not completed examinations.
    if exam.status not in ("Booking Open", "Closed", "active"):
        flash("This examination is not in a state that allows examiner reassignment.")
        return redirect(url_for("admin.all_slots"))

    if datetime.combine(slot.date, slot.start_time) <= datetime.now():
        flash("Past or started slots cannot be reassigned.")
        return redirect(url_for("admin.all_slots"))

    # Do not change ownership after a student has been evaluated.
    evaluated_booking = (
        db.session.query(Evaluation.id)
        .join(Booking, Evaluation.booking_id == Booking.id)
        .filter(Booking.slot_id == slot.id)
        .first()
    )
    if evaluated_booking:
        flash("A slot with recorded evaluations cannot be reassigned.")
        return redirect(url_for("admin.all_slots"))

    examiners = (
        User.query.filter_by(role="examiner", status="active")
        .order_by(User.name)
        .all()
    )

    if request.method == "POST":
        try:
            new_examiner_id = int(request.form.get("examiner_id", ""))
        except ValueError:
            flash("Choose a valid examiner.")
            return redirect(url_for("admin.reassign_examiner", slot_id=slot_id))

        new_examiner = db.session.get(User, new_examiner_id)
        if (
            new_examiner is None
            or new_examiner.role != "examiner"
            or new_examiner.status != "active"
        ):
            flash("The selected examiner is not approved and active.")
            return redirect(url_for("admin.reassign_examiner", slot_id=slot_id))

        if new_examiner.id == slot.examiner_id:
            flash("This examiner is already assigned to the slot.")
            return redirect(url_for("admin.all_slots"))

        overlapping_slot = Slot.query.filter(
            Slot.examiner_id == new_examiner.id,
            Slot.id != slot.id,
            Slot.date == slot.date,
            Slot.start_time < slot.end_time,
            Slot.end_time > slot.start_time,
            func.lower(Slot.status).not_in(("cancelled","completed")),
        ).first()
        if overlapping_slot:
            flash("Examiner already has an overlapping slot on that date.")
            return redirect(url_for("admin.reassign_examiner", slot_id=slot_id))

        try:
            slot.examiner_id = new_examiner.id
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash("Database error. Examiner reassignment was not saved.")
            return redirect(url_for("admin.all_slots"))

        flash("Examiner reassigned successfully.")
        return redirect(url_for("admin.all_slots"))

    return render_template(
        "admin/reassign_examiner.html",
        slot=slot,
        exam=exam,
        current_examiner=current_examiner,
        examiners=examiners,
    )
