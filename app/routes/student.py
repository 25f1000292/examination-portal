
from datetime import datetime

from sqlalchemy import or_, update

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
    Course,
    Examination,
    Slot,
    Booking,
    Evaluation,
    EvaluationScore,
    Rubric
)

from app.routes.decorators import role_required


student_bp = Blueprint("student", __name__)


# --------------------------------------------------
# STUDENT DASHBOARD
# --------------------------------------------------

@student_bp.route("/student/dashboard")
@role_required("student")
def dashboard():

    now = datetime.now()

    available_examinations = Examination.query.filter(
        Examination.status == "active",
        Examination.booking_start <= now,
        Examination.booking_end >= now
    ).count()

    active_bookings = Booking.query.filter_by(
        student_id=g.user.id,
        status="Booked"
    ).count()

    completed_bookings = Booking.query.filter_by(
        student_id=g.user.id,
        status="Completed"
    ).count()

    return render_template(
        "student/dashboard.html",
        available_examinations=available_examinations,
        active_bookings=active_bookings,
        completed_bookings=completed_bookings
    )


# --------------------------------------------------
# SEARCH EXAMINATIONS
# --------------------------------------------------

@student_bp.route("/student/examinations")
@role_required("student")
def search_exams():

    search_query = request.args.get("search", "").strip()
    exam_type = request.args.get("exam_type", "").strip()

    now = datetime.now()

    query = Examination.query.join(
        Course,
        Examination.course_id == Course.id
    ).filter(
        Examination.status == "active",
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

    exam = db.session.get(Examination, exam_id)

    if exam is None or exam.status != "active":

        flash("Examination not found.")

        return redirect(url_for("student.search_exams"))

    now = datetime.now()

    if not (exam.booking_start <= now <= exam.booking_end):

        flash("The booking window is not currently open.")

        return redirect(url_for("student.search_exams"))

    slots = Slot.query.filter(
        Slot.exam_id == exam_id,
        Slot.status == "Available",
        Slot.available_seats > 0
    ).order_by(
        Slot.date,
        Slot.start_time
    ).all()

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

    slot = db.session.get(Slot, slot_id)

    if slot is None:

        flash("Slot not found.")

        return redirect(url_for("student.search_exams"))

    exam = db.session.get(Examination, slot.exam_id)

    if exam is None or exam.status != "active":

        flash("Examination is unavailable.")

        return redirect(url_for("student.search_exams"))

    now = datetime.now()

    # Check booking window.
    if not (exam.booking_start <= now <= exam.booking_end):

        flash("Booking is not currently allowed.")

        return redirect(
            url_for("student.exam_slots", exam_id=exam.id)
        )

    # Prevent multiple active bookings for the same examination.
    existing_booking = Booking.query.join(
        Slot,
        Booking.slot_id == Slot.id
    ).filter(
        Booking.student_id == g.user.id,
        Slot.exam_id == exam.id,
        Booking.status == "Booked"
    ).first()

    if existing_booking:

        flash("You already have a booking for this examination.")

        return redirect(
            url_for("student.exam_slots", exam_id=exam.id)
        )

    if slot.status != "Available" or slot.available_seats <= 0:

        flash("This slot is full or unavailable.")

        return redirect(
            url_for("student.exam_slots", exam_id=exam.id)
        )

    try:

        # Decrease available seats only if a seat is still available.
        result = db.session.execute(
            update(Slot)
            .where(
                Slot.id == slot_id,
                Slot.available_seats > 0,
                Slot.status == "Available"
            )
            .values(
                available_seats=Slot.available_seats - 1
            )
        )

        if result.rowcount != 1:

            db.session.rollback()

            flash("This slot is no longer available.")

            return redirect(
                url_for("student.exam_slots", exam_id=exam.id)
            )

        # Refresh the slot to obtain its updated seat count.
        db.session.refresh(slot)

        # Mark slot as full when no seats remain.
        if slot.available_seats == 0:
            slot.status = "Full"

        booking = Booking(
            student_id=g.user.id,
            slot_id=slot.id,
            booking_timestamp=datetime.now(),
            status="Booked"
        )

        db.session.add(booking)

        db.session.commit()

        flash("Slot booked successfully.")

    except Exception:

        db.session.rollback()

        flash("Booking could not be completed. Please try again.")

    return redirect(url_for("student.bookings"))


# --------------------------------------------------
# VIEW BOOKINGS
# --------------------------------------------------

@student_bp.route("/student/bookings")
@role_required("student")
def bookings():

    all_bookings = Booking.query.filter_by(
        student_id=g.user.id
    ).order_by(
        Booking.booking_timestamp.desc()
    ).all()

    booking_rows = []

    for booking in all_bookings:

        slot = db.session.get(Slot, booking.slot_id)

        exam = db.session.get(
            Examination,
            slot.exam_id
        )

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

    exam = db.session.get(
        Examination,
        slot.exam_id
    )

    now = datetime.now()

    if now >= exam.booking_end:

        flash("Cancellation deadline has passed.")

        return redirect(url_for("student.bookings"))

    booking.status = "Cancelled"

    slot.available_seats += 1

    if slot.available_seats > 0:
        slot.status = "Available"

    db.session.commit()

    flash("Booking cancelled successfully. Your seat has been restored.")

    return redirect(url_for("student.bookings"))


# --------------------------------------------------
# VIEW STUDENT SCORECARD
# --------------------------------------------------

@student_bp.route(
    "/student/scorecard/<int:booking_id>"
)
@role_required("student")
def scorecard(booking_id):

    booking = db.session.get(Booking, booking_id)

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

    exam = db.session.get(
        Examination,
        slot.exam_id
    )

    scores = EvaluationScore.query.filter_by(
        evaluation_id=evaluation.id
    ).all()

    score_rows = []

    for score in scores:

        rubric = db.session.get(
            Rubric,
            score.rubric_id
        )

        score_rows.append(
            (score, rubric)
        )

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
