import os
import sys
import time
from app1 import app

def check_files():
    required_files = [
        "firebase_adminsdk.json",
        "ernakulam_population.csv",
        "panchayat_coordinates.csv",
        "disease_spread_model.pkl"
    ]
    
    missing = []
    for file in required_files:
        if not os.path.exists(file):
            missing.append(file)
    
    if missing:
        print("❌ Missing required files:", ", ".join(missing))
        return False
    return True

def main():
    print("🔍 Checking required files...")
    if not check_files():
        sys.exit(1)

    print("🚀 Starting server...")
    try:
        app.run(
            host='127.0.0.1',
            port=5000,
            debug=True,
            use_reloader=False  # Disable auto-reload
        )
    except Exception as e:
        print(f"❌ Server failed to start: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
