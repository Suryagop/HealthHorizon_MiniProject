import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier

# Load Panchayat Data
data = pd.read_csv("ernakulam_population.csv")
data.columns = ["sl_no", "panchayat_name", "population_density"]
data = data.iloc[1:]
data["population_density"] = data["population_density"].astype(float)

data["connectivity_score"] = pd.qcut(data["population_density"], q=5, labels=[1, 2, 3, 4, 5]).astype(int)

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

data["healthcare_facilities"] = data["population_density"].apply(estimate_healthcare)

data.drop(columns=["sl_no"], inplace=True)
data.reset_index(drop=True, inplace=True)

# Define Disease Transmission Rates (Hypothetical Scale 1-5)
disease_transmission_rates = {
    "Flu": 3,
    "Dengue": 4,
    "COVID-19": 5,
    "Cholera": 2,
    "Typhoid": 2
}

# Generate Synthetic Data for Training
np.random.seed(42)
n_samples = 500

train_data = {
    "source_pop_density": np.random.choice(data["population_density"], n_samples),
    "dest_pop_density": np.random.choice(data["population_density"], n_samples),
    "connectivity_score": np.random.choice(data["connectivity_score"], n_samples),
    "healthcare_facilities": np.random.choice(data["healthcare_facilities"], n_samples),
    "travel_duration_days": np.random.randint(1, 15, n_samples),
    "transmission_rate": np.random.choice(list(disease_transmission_rates.values()), n_samples),
}

df_train = pd.DataFrame(train_data)
df_train["spread_risk"] = (df_train["connectivity_score"] + df_train["transmission_rate"] + (df_train["travel_duration_days"] / 5)) > 5
df_train["spread_risk"] = df_train["spread_risk"].astype(int)

# Train-Test Split
X = df_train.drop(columns=["spread_risk"])
y = df_train["spread_risk"]
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train the Model
model = RandomForestClassifier(n_estimators=100, random_state=42)
model.fit(X_train, y_train)

# Save the Model
joblib.dump(model, "disease_spread_model.pkl")

print("Model training complete and saved as disease_spread_model.pkl")
# Evaluate the Model
accuracy = model.score(X_test, y_test)
print(f"Model Accuracy: {accuracy * 100:.2f}%")
