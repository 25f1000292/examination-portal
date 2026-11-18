
from functools import wraps

from flask import (
    session,
    redirect,
    url_for,
    flash,
    g
)

from app.extensions import db
from app.models import User


def get_current_user():

    user_id = session.get("user_id")

    if user_id is None:
        return None

    user = db.session.get(User, user_id)

    # Reject deleted or inactive accounts
    if user is None or user.status != "active":
        session.clear()
        return None

    return user


def login_required(view_function):

    @wraps(view_function)
    def wrapped_view(*args, **kwargs):

        user = get_current_user()

        if user is None:
            flash("Please log in first.")
            return redirect(url_for("auth.login"))

        g.user = user

        return view_function(*args, **kwargs)

    return wrapped_view


def role_required(*allowed_roles):

    def decorator(view_function):

        @wraps(view_function)
        def wrapped_view(*args, **kwargs):

            user = get_current_user()

            if user is None:
                flash("Please log in first.")
                return redirect(url_for("auth.login"))

            # Always check the role stored in the database
            if user.role not in allowed_roles:
                flash("You are not authorized to access this page.")
                return redirect(url_for("auth.login"))

            g.user = user

            return view_function(*args, **kwargs)

        return wrapped_view

    return decorator
