import os
import pandas as pd
import joblib
from flask import Flask, request, jsonify
from firebase_utils import register_user, get_user_details, get_users_by_panchayat, save_disease_report
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from flask_cors import CORS
from datetime import datetime, timedelta
import firebase_admin
from firebase_admin import credentials, firestore
import threading
from flask import render_template

# Initialize Firebase first, before creating Flask app
try:
    if not firebase_admin._apps:  # Check if Firebase is already initialized
        cred = credentials.Certificate("firebase_adminsdk.json")  # Updated filename
        firebase_admin.initialize_app(cred)
        db = firestore.client()
        print("✅ Firebase initialized successfully")
    else:
        db = firestore.client()
        print("✅ Using existing Firebase instance")
except Exception as e:
    print("❌ Firebase initialization error:", str(e))
    db = None

app = Flask(__name__)
CORS(app)

# Load Environment Variables
load_dotenv()

EMAIL_SENDER = os.getenv("EMAIL_SENDER")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")

# Load Panchayat Population Data
data_df = pd.read_csv("ernakulam_population.csv")
data_df.columns = ["sl_no", "panchayat_name", "population_density"]
data_df = data_df.iloc[1:]
data_df["population_density"] = data_df["population_density"].astype(float)

data_df["connectivity_score"] = pd.qcut(data_df["population_density"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)

def estimate_healthcare(density):
    if density > 2000:
        return 5
    elif density > 1500:
        return 4
    elif density > 1000:
        return 3
    elif density > 500:
        return 2
    else:
        return 1

data_df["healthcare_facilities"] = data_df["population_density"].apply(estimate_healthcare)
data_df.drop(columns=["sl_no"], inplace=True)
data_df.reset_index(drop=True, inplace=True)

coordinates_df = pd.read_csv("panchayat_coordinates.csv")
panchayat_coordinates = dict(zip(coordinates_df['panchayat_name'], 
                               zip(coordinates_df['latitude'], coordinates_df['longitude'])))

disease_transmission_rates = {
    "Flu": 3,
    "Dengue": 4,
    "COVID-19": 5,
    "Cholera": 2,
    "Typhoid": 2
}

model = joblib.load("disease_spread_model.pkl")

# Add disease-specific precautions
DISEASE_PRECAUTIONS = {
    "Flu": [
        "Wear face masks in public",
        "Frequent hand washing",
        "Maintain good ventilation",
        "Stay hydrated and rest",
        "Monitor temperature regularly"
    ],
    "Dengue": [
        "Use mosquito repellents",
        "Wear long-sleeved clothes",
        "Remove stagnant water sources",
        "Use mosquito nets while sleeping",
        "Keep surroundings clean"
    ],
    "COVID-19": [
        "Maintain social distancing",
        "Wear N95/medical masks",
        "Sanitize hands frequently",
        "Avoid crowded places",
        "Get tested if symptoms appear"
    ],
    "Cholera": [
        "Drink boiled/treated water",
        "Avoid street food",
        "Wash vegetables thoroughly",
        "Practice good hygiene",
        "Cook food thoroughly"
    ],
    "Typhoid": [
        "Drink safe water",
        "Avoid raw vegetables",
        "Maintain personal hygiene",
        "Cook food properly",
        "Get vaccinated if available"
    ]
}

# Add disease symptoms dictionary after DISEASE_PRECAUTIONS
DISEASE_SYMPTOMS = {
    "Flu": [
        "High fever",
        "Body aches",
        "Fatigue",
        "Cough",
        "Sore throat"
    ],
    "Dengue": [
        "High fever",
        "Severe headache",
        "Joint and muscle pain",
        "Skin rash",
        "Nausea or vomiting"
    ],
    "COVID-19": [
        "Fever or chills",
        "Dry cough",
        "Shortness of breath",
        "Loss of taste or smell",
        "Fatigue"
    ],
    "Cholera": [
        "Severe watery diarrhea",
        "Dehydration",
        "Nausea and vomiting",
        "Muscle cramps",
        "Shock in severe cases"
    ],
    "Typhoid": [
        "High fever",
        "Headache",
        "Abdominal pain",
        "Loss of appetite",
        "Weakness"
    ]
}

def get_disease_precautions(disease):
    default_precautions = [
        "Maintain good hygiene",
        "Seek medical attention if symptoms worsen",
        "Stay home if feeling unwell",
        "Follow local health guidelines",
        "Keep emergency contacts handy"
    ]
    return DISEASE_PRECAUTIONS.get(disease, default_precautions)

def get_disease_symptoms(disease):
    return DISEASE_SYMPTOMS.get(disease, [
        "Fever",
        "General discomfort",
        "Weakness",
        "Body aches",
        "Loss of appetite"
    ])

def send_email_alert(emails, disease, area_name, is_source=False):
    precautions = get_disease_precautions(disease)
    symptoms = get_disease_symptoms(disease)
    
    if is_source:
        subject = f"Health Alert: {disease} Outbreak in Your Area"
        status_text = "has been reported from your panchayat. Since you are in the affected area"
    else:
        subject = f"Health Alert: {disease} Risk in Your Area!"
        status_text = "has been reported in your area due to recent travel from an affected panchayat"
    
    body = f"""
⚠️ {disease} {status_text}, please remain cautious and follow all preventive measures.

✅ Check for Symptoms
If you or anyone around you experiences the following, seek medical attention immediately:
{chr(10).join('✅ ' + s for s in symptoms)}

🛡️ Precautionary Measures:
{chr(10).join('📍 ' + p for p in precautions)}

If you experience any symptoms, seek medical attention immediately.

Stay Safe!
Health Horizon Team
"""
    
    try:
        with smtplib.SMTP("smtp.gmail.com", 587) as server:
            server.starttls()
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            for email in emails:
                message = MIMEMultipart()
                message["From"] = EMAIL_SENDER
                message["To"] = email
                message["Subject"] = subject
                message.attach(MIMEText(body, "plain"))
                server.sendmail(EMAIL_SENDER, email, message.as_string())
        print(f"✅ Alert emails sent successfully for {area_name}!")
    except Exception as e:
        print(f"❌ Error sending email for {area_name}:", str(e))

@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Health Horizon API is running."})

@app.route("/register", methods=["POST"])
def register():
    try:
        data = request.json
        response = register_user(data["email"], data["password"], data["username"], data["panchayat_name"])
        return jsonify(response), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/login", methods=["POST"])
def login():
    try:
        data = request.json
        email = data.get('email')
        password = data.get('password')
        
        # Check if user exists
        user_data = get_user_details(email)
        if not user_data or "error" in user_data:
            return jsonify({"error": "User not found"}), 401
            
        # For demo, just return success. In production, verify password properly
        return jsonify({
            "success": True,
            "user": {
                "username": user_data.get("username"),
                "email": user_data.get("email"),
                "panchayat": user_data.get("panchayat_name")
            }
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/report_disease", methods=["POST", "OPTIONS"])
def report_disease():
    if request.method == "OPTIONS":
        return jsonify({"status": "ok"})
        
    try:
        if not db:
            raise Exception("Firebase database not initialized")
            
        data = request.json
        
        # Create minimal report document
        report_data = {
            "username": data["username"],
            "disease_name": data["disease_name"],
            "source_panchayat": data["source_panchayat"],
            "destination_panchayat": data["destination_panchayat"],
            "travel_duration_days": data["travel_duration_days"],
            "reported_at": datetime.now().isoformat()
        }
        
        # Save to Firebase immediately
        doc_ref = db.collection('disease_reports').add(report_data)
        
        # Handle email alerts and additional processing in background
        def process_alerts():
            try:
                # Get users to notify
                source_users = get_users_by_panchayat(data["source_panchayat"])
                dest_users = get_users_by_panchayat(data["destination_panchayat"])
                
                # Send alerts in background
                if source_users:
                    send_email_alert(source_users, data["disease_name"], 
                                   data["source_panchayat"], is_source=True)
                if dest_users:
                    send_email_alert(dest_users, data["disease_name"], 
                                   data["destination_panchayat"], is_source=False)
                    
                # Save detailed report in background
                save_disease_report(
                    data["username"],
                    data["disease_name"],
                    data["source_panchayat"],
                    data["destination_panchayat"],
                    data["travel_duration_days"]
                )
            except Exception as e:
                print(f"Background processing error: {str(e)}")
        
        # Start background processing
        thread = threading.Thread(target=process_alerts)
        thread.daemon = True
        thread.start()
        
        return jsonify({
            "success": True, 
            "message": "Disease report submitted successfully!"
        }), 200
        
    except Exception as e:
        print("Error in report_disease:", str(e))
        return jsonify({
            "success": False, 
            "error": str(e)
        }), 500

@app.route("/predict_disease", methods=["POST"])  # Updated endpoint
def predict_disease():
    try:
        data = request.json
        source_data = data_df[data_df["panchayat_name"] == data["source_panchayat"]]
        dest_data = data_df[data_df["panchayat_name"] == data["destination_panchayat"]]
        if source_data.empty or dest_data.empty:
            return jsonify({"error": "Invalid Panchayat Name"}), 400
        features = [[
            source_data.iloc[0]["population_density"],
            dest_data.iloc[0]["population_density"],
            dest_data.iloc[0]["connectivity_score"],
            dest_data.iloc[0]["healthcare_facilities"],
            data.get("travel_duration_days", 0),
            disease_transmission_rates.get(data["disease"], 1)
        ]]
        prediction = model.predict(features)
        return jsonify({"spread_risk": int(prediction[0])})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

from flask import render_template

@app.route('/map')
def show_map():
    return render_template('map.html')

@app.route("/get_disease_data", methods=["GET"])
def get_disease_data():
    try:
        if not db:
            raise Exception("Firebase database not initialized")
            
        reports_ref = db.collection('disease_reports')
        reports = reports_ref.order_by('reported_at', direction='DESCENDING').limit(10).get()
        
        all_reports = []
        for report in reports:
            data = report.to_dict()
            report_data = {
                "disease": data.get('disease_name', 'N/A'),
                "source": data.get('source_panchayat', 'N/A'),
                "destination": data.get('destination_panchayat', 'N/A'),
                "duration": data.get('travel_duration_days', 0),
                "reported_at": data.get('reported_at', ''),
                "status": "High Risk" if data.get('travel_duration_days', 0) > 7 else 
                         "Medium Risk" if data.get('travel_duration_days', 0) > 3 else "Low Risk"
            }
            all_reports.append(report_data)

        return jsonify({
            "success": True,
            "reports": all_reports
        })

    except Exception as e:
        print("Error in get_disease_data:", str(e))
        return jsonify({"error": str(e)}), 500
    
    
if __name__ == '__main__':
    app.run(debug=True)  # Remove debug=True in production
