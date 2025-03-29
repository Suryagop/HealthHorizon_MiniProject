from flask import Flask, request, jsonify
import pickle
import numpy as np

# Load the trained model
with open("disease_spread_model.pkl", "rb") as f:
    model = pickle.load(f)

# Initialize Flask app
app = Flask(__name__)

@app.route("/predict", methods=["POST"])
def predict():
    try:
        # Get JSON data from request
        data = request.get_json()
        infection_rate = float(data["infection_rate"])
        density_diff = float(data["density_difference"])

        # Prepare input for model
        features = np.array([[infection_rate, density_diff]])
        prediction = model.predict(features)[0]

        # Return prediction
        return jsonify({"disease_spread": bool(prediction)})
    except Exception as e:
        return jsonify({"error": str(e)})

if __name__ == "__main__":
    app.run(debug=True)
