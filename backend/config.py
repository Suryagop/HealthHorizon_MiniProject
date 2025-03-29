'''import os

FIREBASE_CREDENTIALS = "firebase_adminsdk.json"
FIREBASE_DB_URL = "https://firestore.googleapis.com/v1/projects/miniproject-6f492/databases/(default)/documents"

EMAIL_SETTINGS = {
    "MAIL_SERVER": "smtp.gmail.com",
    "MAIL_PORT": 587,
    "MAIL_USE_TLS": True,
    "MAIL_USERNAME": "your-email@gmail.com",
    "MAIL_PASSWORD": "your-email-password"
}'''

import os

# ✅ Use absolute path for Firebase credentials
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FIREBASE_CREDENTIALS = os.path.join(BASE_DIR, "firebase_adminsdk.json")

# ✅ Firebase Firestore Database URL
FIREBASE_DB_URL = "https://firestore.googleapis.com/v1/projects/miniproject-6f492/databases/(default)/documents"

# ✅ Secure email settings using environment variables
EMAIL_SETTINGS = {
    "MAIL_SERVER": "smtp.gmail.com",
    "MAIL_PORT": 587,
    "MAIL_USE_TLS": True,
    "MAIL_USERNAME": os.getenv("EMAIL_USERNAME"),  # Read from environment variables
    "MAIL_PASSWORD": os.getenv("EMAIL_PASSWORD")   # Read from environment variables
}

