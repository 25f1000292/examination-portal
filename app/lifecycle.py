"""Keep examination and slot statuses aligned with their scheduled lifecycle."""

from datetime import datetime

from app.extensions import db
from app.models import Examination, Slot, Booking


def refresh_lifecycle(now=None):
    """Mark elapsed slots and fully finished examinations as Completed.

    A slot becomes Completed after its scheduled end time. An examination
    becomes Completed only after its booking window has closed, every
    non-cancelled slot has ended, and no booking is awaiting evaluation.
    Existing booking/evaluation history is never deleted or rewritten.
    """
    now = now or datetime.now()
    changed = False

    slots = Slot.query.filter(
        Slot.status.notin_(("Cancelled", "Completed"))
    ).all()

    for slot in slots:
        slot_end = datetime.combine(slot.date, slot.end_time)
        if slot_end <= now:
            slot.status = "Completed"
            changed = True

    examinations = Examination.query.filter(
        Examination.status.in_(("Slot Creation", "Booking Open", "Closed", "active"))
    ).all()

    for exam in examinations:
        if exam.booking_end > now:
            continue

        exam_slots = Slot.query.filter_by(exam_id=exam.id).all()
        exam_slots = [slot for slot in exam_slots if slot.status.lower() != "cancelled"]
        if not exam_slots:
            continue

        all_slots_ended = all(
            datetime.combine(slot.date, slot.end_time) <= now
            for slot in exam_slots
        )
        if not all_slots_ended:
            continue

        pending_booking = (
            Booking.query.join(Slot, Booking.slot_id == Slot.id)
            .filter(
                Slot.exam_id == exam.id,
                Booking.status == "Booked"
            )
            .first()
        )

        if pending_booking is None:
            exam.status = "Completed"
            changed = True

    if changed:
        db.session.commit()

    return changed
