import firebase_admin
from firebase_admin import credentials, auth, firestore
from config import FIREBASE_CREDENTIALS
from datetime import datetime

# Initialize Firebase
cred = credentials.Certificate(FIREBASE_CREDENTIALS)
firebase_admin.initialize_app(cred)

db = firestore.client()

# Register User (Prevents Duplicate Registration, No Email Verification)
def register_user(email, password, username, panchayat_name):
    try:
        # Check if user already exists
        existing_users = list(db.collection("users").where("email", "==", email).stream())
        if existing_users:
            return {"error": "User already exists!"}

        user = auth.create_user(email=email, password=password)
        if not user or not hasattr(user, "uid"):
            return {"error": "User creation failed!"}

        user_data = {
            "email": email,
            "username": username,
            "panchayat_name": panchayat_name
        }
        db.collection("users").document(user.uid).set(user_data)
        return {"message": "User registered successfully!", "uid": user.uid}
    except Exception as e:
        return {"error": str(e)}



def login_user(email, password):
    try:
        user = auth.get_user_by_email(email)
        return {"message": f"Login successful for {email}", "uid": user.uid}
    except Exception as e:
        return {"error": str(e)}



# Get User Details (Includes Panchayat Name for Alerts)
def get_user_details(email):
    try:
        users = db.collection("users").where("email", "==", email).stream()
        for user in users:
            user_data = user.to_dict()
            return {
                "uid": user.id,
                "username": user_data.get("username"),
                "panchayat_name": user_data.get("panchayat_name"),
                "email": user_data.get("email")
            }
        return {"error": "User not found"}
    except Exception as e:
        return {"error": str(e)}

# Get Users by Panchayat (Optimized for Alerts)
def get_users_by_panchayat(panchayat_name):
    try:
        query = db.collection("users").where("panchayat_name", "==", panchayat_name).stream()
        emails = [user.to_dict().get("email") for user in query if user.to_dict().get("email")]
        return emails
    except Exception as e:
        return {"error": str(e)}

# Save Disease Report (Prevents Duplicate Reports on Same Day)
def save_disease_report(username, disease_name, source_panchayat, destination_panchayat, travel_duration_days):
    try:
        # Check if user already reported the same disease today
        today = datetime.utcnow().date()
        existing_reports = db.collection("disease_reports")\
            .where("username", "==", username)\
            .where("disease_name", "==", disease_name)\
            .where("reported_at", ">=", today)\
            .stream()

        if any(existing_reports):
            return {"error": "You have already reported this disease today!"}

        report_data = {
            "username": username,
            "disease_name": disease_name,
            "source_panchayat": source_panchayat,
            "destination_panchayat": destination_panchayat,
            "travel_duration_days": travel_duration_days,
            "reported_at": datetime.utcnow()
        }
        db.collection("disease_reports").add(report_data)
        return {"message": "Disease report saved successfully"}
    except Exception as e:
        return {"error": str(e)}
