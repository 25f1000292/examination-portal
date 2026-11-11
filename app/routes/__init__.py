import os

from flask import Flask

from config import Config
from app.extensions import db


def create_app():

    app = Flask(__name__, instance_relative_config=True)

    app.config.from_object(Config)

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)

    from app import models

    from app.routes.auth import auth_bp
    from app.routes.admin import admin_bp
    from app.routes.examiner import examiner_bp
    from app.routes.student import student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(examiner_bp)
    app.register_blueprint(student_bp)

    return app