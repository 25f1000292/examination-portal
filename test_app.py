from app import create_app
from app.extensions import db

app = create_app()

with app.app_context():

    print("\nChecking database connection...")

    try:
        db.session.execute(db.text("SELECT 1"))
        print("Database connection successful.")

    except Exception as error:
        print("Database connection failed:", error)

    print("\nChecking database tables...")

    for table in db.metadata.sorted_tables:
        print("-", table.name)

    print("\nChecking Flask routes...")

    for rule in app.url_map.iter_rules():
        print(rule.methods, rule)