from datetime import datetime

from sqlalchemy import or_, update, func, case
from sqlalchemy.exc import SQLAlchemyError

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    g
)

from app.extensions import db

from app.models import (
    User,
    Course,
    Examination,
    Slot,
    Booking,
    Evaluation,
    EvaluationScore,
    Rubric
)

from app.routes.decorators import role_required
from app.lifecycle import refresh_lifecycle


student_bp = Blueprint("student", __name__)


# --------------------------------------------------
# STUDENT DASHBOARD
# --------------------------------------------------

@student_bp.route("/student/dashboard")
@role_required("student")
def dashboard():
    """Display student overview: available exams, upcoming bookings, and published results."""
    refresh_lifecycle()
    now = datetime.now()

    # Available examinations open for booking
    available_exams_query = Examination.query.join(
        Course,
        Examination.course_id == Course.id
    ).filter(
        Examination.status.in_(["Booking Open", "active"]),
        Examination.booking_start <= now,
        Examination.booking_end >= now
    )
    available_examinations = available_exams_query.count()
    available_exams = available_exams_query.limit(5).all()

    # Active and completed bookings counts
    active_bookings = Booking.query.filter_by(
        student_id=g.user.id,
        status="Booked"
    ).count()

    completed_bookings = Booking.query.filter_by(
        student_id=g.user.id,
        status="Completed"
    ).count()

    # Total available examination slots
    available_slots_count = Slot.query.join(
        Examination,
        Slot.exam_id == Examination.id
    ).filter(
        Examination.status.in_(["Booking Open", "active"]),
        Examination.booking_start <= now,
        Examination.booking_end >= now,
        Slot.available_seats > 0,
        func.lower(Slot.status) == "available"
    ).count()

    # Upcoming booked slots for this student
    student_active_bookings = Booking.query.filter_by(
        student_id=g.user.id,
        status="Booked"
    ).order_by(Booking.booking_timestamp.desc()).all()

    upcoming_bookings = []
    for booking in student_active_bookings:
        slot = db.session.get(Slot, booking.slot_id)
        if slot:
            exam = db.session.get(Examination, slot.exam_id)
            if exam:
                upcoming_bookings.append((booking, slot, exam))

    # Published results for completed examinations
    completed_bookings_list = Booking.query.filter_by(
        student_id=g.user.id,
        status="Completed"
    ).order_by(Booking.booking_timestamp.desc()).all()

    published_results = []
    for booking in completed_bookings_list:
        evaluation = Evaluation.query.filter_by(booking_id=booking.id).first()
        if evaluation:
            slot = db.session.get(Slot, booking.slot_id)
            if slot:
                exam = db.session.get(Examination, slot.exam_id)
                if exam:
                    percentage = (
                        evaluation.total_marks / exam.max_marks * 100
                        if exam.max_marks > 0 else 0
                    )
                    published_results.append((booking, slot, exam, evaluation, percentage))

    return render_template(
        "student/dashboard.html",
        available_examinations=available_examinations,
        available_slots_count=available_slots_count,
        active_bookings=active_bookings,
        completed_bookings=completed_bookings,
        upcoming_bookings=upcoming_bookings,
        published_results=published_results,
        available_exams=available_exams
    )


# --------------------------------------------------
# SEARCH AND BROWSE EXAMINATIONS
# --------------------------------------------------

@student_bp.route("/student/examinations")
@role_required("student")
def search_exams():
    """Browse and filter examinations that are currently open for booking."""
    refresh_lifecycle()
    search_query = request.args.get("search", "").strip()
    exam_type = request.args.get("exam_type", "").strip()

    now = datetime.now()

    query = Examination.query.join(
        Course,
        Examination.course_id == Course.id
    ).filter(
        Examination.status.in_(["Booking Open", "active"]),
        Examination.booking_start <= now,
        Examination.booking_end >= now
    )

    if search_query:
        pattern = f"%{search_query}%"
        query = query.filter(
            or_(
                Examination.name.ilike(pattern),
                Course.code.ilike(pattern),
                Course.title.ilike(pattern)
            )
        )

    if exam_type:
        query = query.filter(
            Examination.exam_type == exam_type
        )

    examinations = query.order_by(
        Examination.id.desc()
    ).all()

    return render_template(
        "student/search_exams.html",
        examinations=examinations,
        search_query=search_query,
        selected_exam_type=exam_type
    )


# --------------------------------------------------
# VIEW EXAMINATION SLOTS
# --------------------------------------------------

@student_bp.route("/student/examinations/<int:exam_id>/slots")
@role_required("student")
def exam_slots(exam_id):
    """View available slots for a specific examination."""
    refresh_lifecycle()
    exam = db.session.get(Examination, exam_id)

    if exam is None or exam.status not in ["Booking Open", "active"]:
        flash("Examination not found or booking is not open.")
        return redirect(url_for("student.search_exams"))

    now = datetime.now()

    if not (exam.booking_start <= now <= exam.booking_end):
        flash("The booking window is not currently open.")
        return redirect(url_for("student.search_exams"))

    slots = Slot.query.filter(
        Slot.exam_id == exam_id,
        func.lower(Slot.status) == "available",
        Slot.available_seats > 0
    ).order_by(
        Slot.date,
        Slot.start_time
    ).all()

    # Exclude slots that have already started or passed
    slots = [
        slot for slot in slots
        if datetime.combine(slot.date, slot.start_time) > now
    ]

    # Check if student already has an active booking for this exam
    existing_booking = Booking.query.join(
        Slot,
        Booking.slot_id == Slot.id
    ).filter(
        Booking.student_id == g.user.id,
        Slot.exam_id == exam_id,
        Booking.status == "Booked"
    ).first()

    return render_template(
        "student/exam_slots.html",
        exam=exam,
        slots=slots,
        existing_booking=existing_booking
    )


# --------------------------------------------------
# BOOK A SLOT
# --------------------------------------------------

@student_bp.route(
    "/student/book/<int:slot_id>",
    methods=["POST"]
)
@role_required("student")
def book_slot(slot_id):
    """Book an examination slot with capacity and duplicate check."""
    slot = db.session.get(Slot, slot_id)

    if slot is None:
        flash("Slot not found.")
        return redirect(url_for("student.search_exams"))

    exam = db.session.get(Examination, slot.exam_id)

    if exam is None or exam.status not in ["Booking Open", "active"]:
        flash("Examination is unavailable for booking.")
        return redirect(url_for("student.search_exams"))

    now = datetime.now()

    # Validate booking window
    if not (exam.booking_start <= now <= exam.booking_end):
        flash("Booking is not currently allowed.")
        return redirect(url_for("student.exam_slots", exam_id=exam.id))

    # Prevent booking past or already-started slots
    if datetime.combine(slot.date, slot.start_time) <= now:
        flash("This slot has already started or passed.")
        return redirect(url_for("student.exam_slots", exam_id=exam.id))

    # Check if the student already has an active booking for this examination
    existing_booking = Booking.query.join(
        Slot,
        Booking.slot_id == Slot.id
    ).filter(
        Booking.student_id == g.user.id,
        Slot.exam_id == exam.id,
        Booking.status == "Booked"
    ).first()

    if existing_booking:
        flash("You already have an active booking for this examination.")
        return redirect(url_for("student.exam_slots", exam_id=exam.id))

    try:
        # Atomically reserve one seat.
        # The update succeeds only if the slot still has available seats.
        result = db.session.execute(
            update(Slot)
            .where(
                Slot.id == slot_id,
                Slot.exam_id == exam.id,
                Slot.available_seats > 0,
                func.lower(Slot.status) == "available"
            )
            .values(
                available_seats=Slot.available_seats - 1,
                status=case(
                    (Slot.available_seats == 1, "Full"),
                    else_=Slot.status
                )
            )
        )

        if result.rowcount != 1:
            db.session.rollback()
            flash("This slot is no longer available or is full.")
            return redirect(url_for("student.exam_slots", exam_id=exam.id))

        booking = Booking(
            student_id=g.user.id,
            slot_id=slot.id,
            booking_timestamp=datetime.now(),
            status="Booked"
        )

        db.session.add(booking)
        db.session.commit()

        flash("Slot booked successfully!")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Booking could not be completed. Please try again.")

    return redirect(url_for("student.bookings"))


# --------------------------------------------------
# VIEW BOOKINGS (HISTORY)
# --------------------------------------------------

@student_bp.route("/student/bookings")
@role_required("student")
def bookings():
    """Display all student bookings (Booked, Cancelled, Completed)."""
    refresh_lifecycle()
    all_bookings = Booking.query.filter_by(
        student_id=g.user.id
    ).order_by(
        Booking.booking_timestamp.desc()
    ).all()

    booking_rows = []

    for booking in all_bookings:
        slot = db.session.get(Slot, booking.slot_id)
        if slot is None:
            continue

        exam = db.session.get(Examination, slot.exam_id)
        if exam is None:
            continue

        booking_rows.append(
            (booking, slot, exam)
        )

    return render_template(
        "student/bookings.html",
        booking_rows=booking_rows
    )


# --------------------------------------------------
# CANCEL BOOKING
# --------------------------------------------------

@student_bp.route(
    "/student/cancel-booking/<int:booking_id>",
    methods=["POST"]
)
@role_required("student")
def cancel_booking(booking_id):
    """Cancel an active booking and restore slot seat availability."""
    booking = db.session.get(Booking, booking_id)

    if booking is None or booking.student_id != g.user.id:
        flash("Booking not found.")
        return redirect(url_for("student.bookings"))

    if booking.status != "Booked":
        flash("This booking cannot be cancelled.")
        return redirect(url_for("student.bookings"))

    slot = db.session.get(Slot, booking.slot_id)
    if slot is None:
        flash("Associated slot not found.")
        return redirect(url_for("student.bookings"))

    exam = db.session.get(Examination, slot.exam_id)
    if exam is None:
        flash("Associated examination not found.")
        return redirect(url_for("student.bookings"))

    now = datetime.now()

    if now >= exam.booking_end:
        flash("Cancellation deadline has passed.")
        return redirect(url_for("student.bookings"))

    try:
        # Mark booking as Cancelled (preserve in database history)
        booking_update = db.session.execute(
            update(Booking)
            .where(
                Booking.id == booking_id,
                Booking.student_id == g.user.id,
                Booking.status == "Booked"
            )
            .values(status="Cancelled")
        )

        if booking_update.rowcount != 1:
            db.session.rollback()
            flash("This booking has already been cancelled or completed.")
            return redirect(url_for("student.bookings"))

        # Restore exactly one seat
        seat_update = db.session.execute(
            update(Slot)
            .where(
                Slot.id == slot.id,
                Slot.available_seats < Slot.capacity,
                func.lower(Slot.status) != "cancelled"
            )
            .values(
                available_seats=Slot.available_seats + 1,
                status="Available"
            )
        )

        if seat_update.rowcount != 1:
            db.session.rollback()
            flash("Seat restoration failed. Please contact the administrator.")
            return redirect(url_for("student.bookings"))

        db.session.commit()
        flash("Booking cancelled successfully. Your seat has been restored.")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Cancellation could not be completed. Please try again.")

    return redirect(url_for("student.bookings"))


# --------------------------------------------------
# VIEW STUDENT SCORECARD
# --------------------------------------------------

@student_bp.route("/student/scorecard/<int:booking_id>")
@role_required("student")
def scorecard(booking_id):
    """View evaluation results, rubric marks, and examiner feedback."""
    booking = db.session.get(Booking, booking_id)

    # Students can only access their own scorecards
    if booking is None or booking.student_id != g.user.id:
        flash("Booking not found.")
        return redirect(url_for("student.bookings"))

    evaluation = Evaluation.query.filter_by(
        booking_id=booking.id
    ).first()

    if evaluation is None:
        flash("The evaluation has not been published yet.")
        return redirect(url_for("student.bookings"))

    slot = db.session.get(Slot, booking.slot_id)
    if slot is None:
        flash("Associated slot not found.")
        return redirect(url_for("student.bookings"))

    exam = db.session.get(Examination, slot.exam_id)
    if exam is None:
        flash("Associated examination not found.")
        return redirect(url_for("student.bookings"))

    scores = EvaluationScore.query.filter_by(
        evaluation_id=evaluation.id
    ).all()

    score_rows = []
    for score in scores:
        rubric = db.session.get(Rubric, score.rubric_id)
        if rubric is not None:
            score_rows.append((score, rubric))

    percentage = (
        evaluation.total_marks / exam.max_marks * 100
        if exam.max_marks > 0 else 0
    )

    return render_template(
        "student/scorecard.html",
        booking=booking,
        exam=exam,
        evaluation=evaluation,
        score_rows=score_rows,
        percentage=percentage
    )


# --------------------------------------------------
# STUDENT PROFILE MANAGEMENT (Requirement 8.6)
# --------------------------------------------------

@student_bp.route("/student/profile", methods=["GET", "POST"])
@role_required("student")
def profile():
    """View and update student profile information."""
    user = g.user

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        department = request.form.get("department", "").strip()
        contact = request.form.get("contact", "").strip()

        if not name:
            flash("Name is required.")
            return redirect(url_for("student.profile"))

        user.name = name
        user.department = department or None
        user.contact = contact or None

        try:
            db.session.commit()
            flash("Profile updated successfully.")
        except SQLAlchemyError:
            db.session.rollback()
            flash("Could not update profile. Please try again.")

        return redirect(url_for("student.profile"))

    return render_template("student/profile.html", user=user)
