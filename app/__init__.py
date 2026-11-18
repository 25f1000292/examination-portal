
import os

from flask import Flask
from config import Config
from app.extensions import db

from app.routes.admin import admin_bp
from app.routes.examiner import examiner_bp
from app.routes.student import student_bp


def create_app(test_config=None):

    app = Flask(__name__, instance_relative_config=True)

    # Load the normal application configuration
    app.config.from_object(Config)

    # Apply test configuration BEFORE initializing SQLAlchemy
    if test_config is not None:
        app.config.update(test_config)

    # Create the instance folder if it does not exist
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize the database
    db.init_app(app)

    # Import models
    from app import models

    # Import and register authentication routes
    from app.routes.auth import auth_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(examiner_bp)
    app.register_blueprint(student_bp)

    return app
