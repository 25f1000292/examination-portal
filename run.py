from pathlib import Path
import sqlite3
import subprocess
import sys

from app import create_app

app = create_app()

# Locate the SQLite database
project_folder = Path(__file__).resolve().parent
database_file = project_folder / "instance" / "examination.db"

# Check whether the database has been initialized
database_initialized = False

if database_file.exists():
    connection = sqlite3.connect(database_file)

    cursor = connection.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type='table' AND name='user'
    """)

    result = cursor.fetchone()

    connection.close()

    if result is not None:
        database_initialized = True

# Initialize the database if necessary
if not database_initialized:
    print("Database not initialized. Creating database...")

    subprocess.run(
        [sys.executable, str(project_folder / "init_db.py")],
        cwd=project_folder,
        check=True
    )

# Start the Flask application
if __name__ == "__main__":
    app.run(debug=True)
