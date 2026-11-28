import numpy as np
import joblib
from pathlib import Path
from sklearn.tree import DecisionTreeClassifier

PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_DIR = PROJECT_ROOT / "models"
MODEL_DIR.mkdir(exist_ok=True)

# Generate synthetic training data
data = []

for defect_probability in np.arange(0, 1.01, 0.01):
    for vulnerability_probability in np.arange(0, 1.01, 0.01):

        decision = (
            "BLOCK"
            if defect_probability >= 0.25
            or vulnerability_probability >= 0.50
            else "ALLOW"
        )

        data.append([
            defect_probability,
            vulnerability_probability,
            decision
        ])

X = np.array([row[:2] for row in data])
y = np.array([row[2] for row in data])

# Train Decision Tree
model = DecisionTreeClassifier(
    max_depth=3,
    random_state=42
)

model.fit(X, y)

# Save model
model_path = MODEL_DIR / "decision_tree.joblib"
joblib.dump(model, model_path)

print("Decision Tree trained successfully!")
print("Training samples:", len(X))
print("Features:", ["defect_probability", "vulnerability_probability"])
print("Classes:", model.classes_)
print("Model saved to:", model_path)

# Test predictions
test_cases = [
    [0.10, 0.20],
    [0.40, 0.20],
    [0.10, 0.70],
    [0.80, 0.90]
]

for case in test_cases:
    prediction = model.predict([case])[0]
    print(case, "=>", prediction)
