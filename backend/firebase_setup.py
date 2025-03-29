import firebase_admin
from firebase_admin import credentials, auth, firestore
from config import FIREBASE_CREDENTIALS

cred = credentials.Certificate(FIREBASE_CREDENTIALS)
firebase_admin.initialize_app(cred)

db = firestore.client()

def register_user(email, password):
    try:
        user = auth.create_user(email=email, password=password)
        return user.uid
    except Exception as e:
        return str(e)

def login_user(email, password):
    # Firebase Authentication handles login via front-end
    return f"Login authentication handled on frontend for {email}"

def save_disease_report(report_data):
    db.collection("disease_reports").add(report_data)
