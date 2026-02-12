import os

class Config:
    SECRET_KEY = "SUPER_SECRET_KEY_2026"
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DB_PATH = os.path.join(BASE_DIR, "database.db")
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static/uploads")
    REPORT_FOLDER = os.path.join(BASE_DIR, "reports")
