
from datetime import datetime, date, time
from math import isfinite

from sqlalchemy import func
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
    Examination,
    Slot,
    Booking,
    User,
    Rubric,
    Evaluation,
    EvaluationScore
)

from app.routes.decorators import role_required
from app.lifecycle import refresh_lifecycle


examiner_bp = Blueprint("examiner", __name__)


# --------------------------------------------------
# EXAMINER DASHBOARD
# --------------------------------------------------

@examiner_bp.route("/examiner/dashboard")
@role_required("examiner")
def dashboard():
    refresh_lifecycle()

    # An examiner is associated with an examination through their slots.
    exam_ids = db.session.query(Slot.exam_id).filter_by(
        examiner_id=g.user.id
    ).distinct().all()
    exam_ids = [row[0] for row in exam_ids]

    examinations = Examination.query.filter(
        Examination.id.in_(exam_ids)
    ).all() if exam_ids else []

    slots = Slot.query.filter_by(
        examiner_id=g.user.id
    ).order_by(Slot.date, Slot.start_time).all()

    total_slots = len(slots)

    total_students_booked = (
        Booking.query
        .join(Slot, Booking.slot_id == Slot.id)
        .filter(Slot.examiner_id == g.user.id, Booking.status == "Booked")
        .count()
    )

    pending_evaluations = (
        Booking.query
        .join(Slot, Booking.slot_id == Slot.id)
        .outerjoin(Evaluation, Evaluation.booking_id == Booking.id)
        .filter(
            Slot.examiner_id == g.user.id,
            Booking.status == "Booked",
            Evaluation.id.is_(None)
        )
        .count()
    )

    slot_rows = []
    for slot in slots[:5]:
        exam = db.session.get(Examination, slot.exam_id)
        slot_rows.append((slot, exam))

    return render_template(
        "examiner/dashboard.html",
        examinations=examinations,
        slots=slots,
        slot_rows=slot_rows,
        total_slots=total_slots,
        total_students_booked=total_students_booked,
        pending_evaluations=pending_evaluations
    )

# --------------------------------------------------
# VIEW SLOTS
# --------------------------------------------------

@examiner_bp.route("/examiner/slots")
@role_required("examiner")
def slots():

    refresh_lifecycle()

    all_examinations = Examination.query.all()

    all_slots = Slot.query.filter_by(
        examiner_id=g.user.id
    ).order_by(
        Slot.date,
        Slot.start_time
    ).all()

    return render_template(
        "examiner/slots.html",
        examinations=all_examinations,
        slots=all_slots
    )


# --------------------------------------------------
# CHECK OVERLAPPING SLOTS
# --------------------------------------------------

def has_overlapping_slot(
    examiner_id,
    slot_date,
    start_time,
    end_time,
    exclude_slot_id=None
):

    query = Slot.query.filter(
        Slot.examiner_id == examiner_id,
        Slot.date == slot_date,
        func.lower(Slot.status).notin_(
            ("cancelled", "completed")
        ),
        Slot.start_time < end_time,
        Slot.end_time > start_time
    )

    if exclude_slot_id is not None:

        query = query.filter(
            Slot.id != exclude_slot_id
        )

    return query.first() is not None


# --------------------------------------------------
# CREATE SLOT
# --------------------------------------------------

@examiner_bp.route(
    "/examiner/slots/create",
    methods=["GET", "POST"]
)
@role_required("examiner")
def create_slot():

    if request.method == "POST":

        try:

            exam_id = int(request.form.get("exam_id"))

            slot_date = date.fromisoformat(
                request.form.get("date")
            )

            start_time = time.fromisoformat(
                request.form.get("start_time")
            )

            end_time = time.fromisoformat(
                request.form.get("end_time")
            )

            capacity = int(
                request.form.get("capacity")
            )

        except (ValueError, TypeError):

            flash("Please enter valid slot details.")

            return redirect(url_for("examiner.create_slot"))

        exam = db.session.get(
            Examination,
            exam_id
        )

        if exam is None or exam.status not in ["Slot Creation", "Booking Open", "active"]:

            flash("Examination is not available for slot creation.")

            return redirect(url_for("examiner.create_slot"))

        now = datetime.now()

        # Check slot creation window.
        if not (
            exam.slot_creation_start
            <= now
            <= exam.slot_creation_end
        ):

            flash("Slot creation is not currently allowed.")

            return redirect(url_for("examiner.create_slot"))

        if capacity <= 0:

            flash("Capacity must be greater than zero.")

            return redirect(url_for("examiner.create_slot"))

        if end_time <= start_time:

            flash("End time must be later than start time.")

            return redirect(url_for("examiner.create_slot"))

        # Prevent past or already-started slots.
        if datetime.combine(slot_date, start_time) <= now:

            flash("Cannot create a slot for a past or started time.")

            return redirect(url_for("examiner.create_slot"))

        if has_overlapping_slot(
            g.user.id,
            slot_date,
            start_time,
            end_time
        ):

            flash("This slot overlaps another slot assigned to you.")

            return redirect(url_for("examiner.create_slot"))

        try:

            new_slot = Slot(
                exam_id=exam_id,
                examiner_id=g.user.id,
                date=slot_date,
                start_time=start_time,
                end_time=end_time,
                capacity=capacity,
                available_seats=capacity,
                status="Available"
            )

            db.session.add(new_slot)
            db.session.commit()

            flash("Slot created successfully.")

        except SQLAlchemyError:

            db.session.rollback()

            flash("Could not create slot. Please try again.")

        return redirect(url_for("examiner.slots"))

    examinations = Examination.query.filter(
        Examination.status.in_(["Slot Creation", "Booking Open", "active"])
    ).all()

    return render_template(
        "examiner/create_slot.html",
        examinations=examinations
    )


# --------------------------------------------------
# EDIT SLOT
# --------------------------------------------------

@examiner_bp.route(
    "/examiner/slots/<int:slot_id>/edit",
    methods=["GET", "POST"]
)
@role_required("examiner")
def edit_slot(slot_id):

    slot = db.session.get(Slot, slot_id)

    if slot is None or slot.examiner_id != g.user.id:

        flash("Slot not found or access denied.")

        return redirect(url_for("examiner.slots"))

    exam = db.session.get(
        Examination,
        slot.exam_id
    )

    if exam is None:

        flash("Associated examination not found.")

        return redirect(url_for("examiner.slots"))

    if datetime.now() >= exam.booking_start:

        flash("Slots cannot be edited after booking opens.")

        return redirect(url_for("examiner.slots"))

    existing_booking = Booking.query.filter_by(
        slot_id=slot.id
    ).first()

    if existing_booking:

        flash("Slots with bookings cannot be edited.")

        return redirect(url_for("examiner.slots"))

    if request.method == "POST":

        try:

            slot_date = date.fromisoformat(
                request.form.get("date")
            )

            start_time = time.fromisoformat(
                request.form.get("start_time")
            )

            end_time = time.fromisoformat(
                request.form.get("end_time")
            )

            capacity = int(
                request.form.get("capacity")
            )

        except (ValueError, TypeError):

            flash("Please enter valid slot details.")

            return redirect(
                url_for("examiner.edit_slot", slot_id=slot_id)
            )

        if capacity <= 0 or end_time <= start_time:

            flash("Invalid slot details.")

            return redirect(
                url_for("examiner.edit_slot", slot_id=slot_id)
            )

        if datetime.combine(slot_date, start_time) <= datetime.now():

            flash("Cannot set a slot for a past or started time.")

            return redirect(
                url_for("examiner.edit_slot", slot_id=slot_id)
            )

        if has_overlapping_slot(
            g.user.id,
            slot_date,
            start_time,
            end_time,
            exclude_slot_id=slot.id
        ):

            flash("This slot overlaps another slot assigned to you.")

            return redirect(
                url_for("examiner.edit_slot", slot_id=slot_id)
            )

        try:

            slot.date = slot_date
            slot.start_time = start_time
            slot.end_time = end_time
            slot.capacity = capacity
            slot.available_seats = capacity
            slot.status = "Available"

            db.session.commit()

            flash("Slot updated successfully.")

        except SQLAlchemyError:

            db.session.rollback()

            flash("Could not update slot. Please try again.")

        return redirect(url_for("examiner.slots"))

    return render_template(
        "examiner/edit_slot.html",
        slot=slot
    )


# --------------------------------------------------
# DELETE SLOT
# --------------------------------------------------

@examiner_bp.route(
    "/examiner/slots/<int:slot_id>/delete",
    methods=["POST"]
)
@role_required("examiner")
def delete_slot(slot_id):

    slot = db.session.get(Slot, slot_id)

    if slot is None or slot.examiner_id != g.user.id:

        flash("Slot not found or access denied.")

        return redirect(url_for("examiner.slots"))

    exam = db.session.get(
        Examination,
        slot.exam_id
    )

    if exam is None:

        flash("Associated examination not found.")

        return redirect(url_for("examiner.slots"))

    if datetime.now() >= exam.booking_start:

        flash("Slots cannot be deleted after booking opens.")

        return redirect(url_for("examiner.slots"))

    existing_booking = Booking.query.filter_by(
        slot_id=slot.id
    ).first()

    if existing_booking:

        flash("Slots with bookings cannot be deleted.")

        return redirect(url_for("examiner.slots"))

    try:

        db.session.delete(slot)
        db.session.commit()

        flash("Slot deleted successfully.")

    except SQLAlchemyError:

        db.session.rollback()

        flash("Could not delete slot. Please try again.")

    return redirect(url_for("examiner.slots"))


# --------------------------------------------------
# VIEW STUDENT ROSTER
# --------------------------------------------------

@examiner_bp.route("/examiner/roster")
@role_required("examiner")
def roster():

    refresh_lifecycle()
    current_datetime = datetime.now()

    slots = Slot.query.filter_by(
        examiner_id=g.user.id
    ).order_by(
        Slot.date,
        Slot.start_time
    ).all()

    roster_rows = []

    for slot in slots:

        exam = db.session.get(
            Examination,
            slot.exam_id
        )

        if exam is None:
            continue

        bookings = Booking.query.filter_by(
            slot_id=slot.id,
            status="Booked"
        ).all()

        for booking in bookings:

            student = db.session.get(
                User,
                booking.student_id
            )

            if student is not None:

                roster_rows.append(
                    (slot, exam, booking, student)
                )

    return render_template(
        "examiner/roster.html",
        roster_rows=roster_rows,
        current_datetime=current_datetime
    )


# --------------------------------------------------
# EVALUATE STUDENT
# --------------------------------------------------

@examiner_bp.route(
    "/examiner/evaluate/<int:booking_id>",
    methods=["GET", "POST"]
)
@role_required("examiner")
def evaluate_student(booking_id):

    refresh_lifecycle()

    booking = db.session.get(
        Booking,
        booking_id
    )

    if booking is None:

        flash("Booking not found.")

        return redirect(url_for("examiner.roster"))

    slot = db.session.get(
        Slot,
        booking.slot_id
    )

    # Ensure examiner owns this slot.
    if slot is None or slot.examiner_id != g.user.id:

        flash("You are not authorized to evaluate this student.")

        return redirect(url_for("examiner.roster"))

    if booking.status != "Booked":

        flash("This booking is not eligible for evaluation.")

        return redirect(url_for("examiner.roster"))

    # Prevent duplicate evaluations.
    existing_evaluation = Evaluation.query.filter_by(
        booking_id=booking.id
    ).first()

    if existing_evaluation:

        flash("This student has already been evaluated.")

        return redirect(url_for("examiner.roster"))

    exam = db.session.get(
        Examination,
        slot.exam_id
    )

    student = db.session.get(
        User,
        booking.student_id
    )

    if exam is None or student is None:

        flash("Associated examination or student not found.")

        return redirect(url_for("examiner.roster"))

    # Evaluation is enabled only after the booked slot has ended. This check
    # applies to both GET and POST so a direct request cannot bypass it.
    slot_end = datetime.combine(slot.date, slot.end_time)
    if datetime.now() < slot_end:
        flash("Evaluation will be available after the scheduled examination slot ends.", "warning")
        return redirect(url_for("examiner.roster"))

    rubrics = Rubric.query.filter_by(
        exam_id=exam.id
    ).all()

    if not rubrics:

        flash("No evaluation rubrics have been configured.")

        return redirect(url_for("examiner.roster"))

    if request.method == "POST":

        remarks = request.form.get(
            "remarks",
            ""
        ).strip()

        scores = []
        total_weightage = sum(rubric.weightage for rubric in rubrics)
        weighted_total = 0.0

        if (
            not isfinite(total_weightage)
            or total_weightage <= 0
            or any(not isfinite(rubric.weightage) or rubric.weightage <= 0 for rubric in rubrics)
        ):
            flash("The examination rubric has invalid weightage values. Ask Admin to correct the rubric.", "warning")
            return redirect(url_for("examiner.roster"))

        # Validate every raw criterion score, then calculate its weighted
        # contribution to the examination's overall maximum marks.
        for rubric in rubrics:

            field_name = f"rubric_{rubric.id}"

            try:

                marks = float(
                    request.form.get(field_name)
                )

            except (ValueError, TypeError):

                flash("Enter valid marks for every criterion.")

                return redirect(
                    url_for(
                        "examiner.evaluate_student",
                        booking_id=booking_id
                    )
                )

            if not 0 <= marks <= rubric.max_marks:

                flash(
                    f"Marks for {rubric.criterion_name} "
                    f"must be between 0 and {rubric.max_marks}."
                )

                return redirect(
                    url_for(
                        "examiner.evaluate_student",
                        booking_id=booking_id
                    )
                )

            scores.append((rubric, marks))
            weighted_total += (
                (marks / rubric.max_marks)
                * (rubric.weightage / total_weightage)
                * exam.max_marks
            )

        # Since each raw score is bounded by its criterion maximum and the
        # weights are normalized, the weighted total cannot exceed exam.max_marks.
        total_marks = round(weighted_total, 2)

        try:

            evaluation = Evaluation(
                booking_id=booking.id,
                total_marks=total_marks,
                remarks=remarks
            )

            db.session.add(evaluation)

            # Generate evaluation ID before adding criterion scores.
            db.session.flush()

            for rubric, marks in scores:

                score = EvaluationScore(
                    evaluation_id=evaluation.id,
                    rubric_id=rubric.id,
                    marks_obtained=marks
                )

                db.session.add(score)

            booking.status = "Completed"

            db.session.commit()
            refresh_lifecycle()

            flash("Evaluation submitted successfully.")

        except SQLAlchemyError:

            db.session.rollback()

            flash("Could not submit evaluation. Please try again.")

        return redirect(url_for("examiner.roster"))

    return render_template(
        "examiner/evaluate.html",
        booking=booking,
        student=student,
        exam=exam,
        rubrics=rubrics
    )
