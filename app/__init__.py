import os

from flask import Flask
from config import Config
from app.extensions import db


def create_app():

    app = Flask(__name__, instance_relative_config=True)

    # Load application configuration
    app.config.from_object(Config)

    # Ensure the instance folder exists
    os.makedirs(app.instance_path, exist_ok=True)

    # Connect SQLAlchemy to Flask
    db.init_app(app)

    # Import models so SQLAlchemy registers their tables
    from app import models

    return app