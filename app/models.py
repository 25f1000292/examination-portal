from app.extensions import db


class User(db.Model):
    """Represents an Admin, Examiner, or Student account."""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)        # admin, examiner, student
    status = db.Column(db.String(20), nullable=False, default="active")  # active, pending, inactive
    department = db.Column(db.String(100))
    contact = db.Column(db.String(20))

    # Relationships (for convenient access)
    slots = db.relationship("Slot", backref="examiner", lazy=True,
                            foreign_keys="Slot.examiner_id")
    bookings = db.relationship("Booking", backref="student", lazy=True,
                               foreign_keys="Booking.student_id")


class Course(db.Model):
    """A course offered by the institution."""

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="active")

    # Relationships
    examinations = db.relationship("Examination", backref="course", lazy=True)


class Examination(db.Model):
    """An examination linked to a course with timeline configuration."""

    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    exam_type = db.Column(db.String(30), nullable=False)
    duration_mins = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)

    # Timeline configuration set by Admin
    slot_creation_start = db.Column(db.DateTime, nullable=False)
    slot_creation_end = db.Column(db.DateTime, nullable=False)
    booking_start = db.Column(db.DateTime, nullable=False)
    booking_end = db.Column(db.DateTime, nullable=False)

    # Lifecycle status: Draft, Slot Creation, Booking Open, Closed, Completed
    status = db.Column(db.String(20), nullable=False, default="Draft")

    # Relationships
    rubrics = db.relationship("Rubric", backref="examination", lazy=True)
    slots = db.relationship("Slot", backref="examination", lazy=True)


class Rubric(db.Model):
    """A single evaluation criterion for an examination."""

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    criterion_name = db.Column(db.String(150), nullable=False)
    max_marks = db.Column(db.Integer, nullable=False)
    weightage = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)


class Slot(db.Model):
    """An examination slot created by an examiner."""

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("examination.id"), nullable=False)
    examiner_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Available")

    # Relationships
    bookings = db.relationship("Booking", backref="slot", lazy=True)


class Booking(db.Model):
    """A student's booking for an examination slot."""

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("slot.id"), nullable=False)
    booking_timestamp = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="Booked")  # Booked, Cancelled, Completed

    # Relationships
    evaluation = db.relationship("Evaluation", backref="booking", uselist=False, lazy=True)


class Evaluation(db.Model):
    """The overall evaluation result for a booking."""

    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey("booking.id"), unique=True, nullable=False)
    total_marks = db.Column(db.Float, nullable=False)
    remarks = db.Column(db.Text)

    # Relationships
    scores = db.relationship("EvaluationScore", backref="evaluation", lazy=True)


class EvaluationScore(db.Model):
    """Marks for one rubric criterion in an evaluation."""

    id = db.Column(db.Integer, primary_key=True)
    evaluation_id = db.Column(db.Integer, db.ForeignKey("evaluation.id"), nullable=False)
    rubric_id = db.Column(db.Integer, db.ForeignKey("rubric.id"), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False)
