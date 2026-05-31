"""
Diet & Fitness Recommendation System
Flask Backend — Production Grade
"""

from flask import Flask, render_template, request, jsonify
from recommendation_engine import RecommendationEngine
import traceback

app = Flask(__name__)
engine = RecommendationEngine()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/recommend", methods=["POST"])
def recommend():
    try:
        data = request.get_json()

        # Validate required fields
        required = ["age", "height_cm", "weight_kg", "gender", "goal", "activity_level"]
        for field in required:
            if field not in data or data[field] is None or data[field] == "":
                return jsonify({"error": f"Missing required field: {field}"}), 400

        age = int(data["age"])
        height_cm = float(data["height_cm"])
        weight_kg = float(data["weight_kg"])
        gender = data["gender"].lower()
        goal = data["goal"].lower()
        activity_level = data["activity_level"].lower()
        health_conditions = data.get("health_conditions", [])
        sleep_hours = float(data.get("sleep_hours", 7))
        stress_level = int(data.get("stress_level", 3))

        # Validate ranges
        if not (10 <= age <= 100):
            return jsonify({"error": "Age must be between 10 and 100"}), 400
        if not (100 <= height_cm <= 250):
            return jsonify({"error": "Height must be between 100 and 250 cm"}), 400
        if not (30 <= weight_kg <= 300):
            return jsonify({"error": "Weight must be between 30 and 300 kg"}), 400

        result = engine.generate_recommendations(
            age=age,
            height_cm=height_cm,
            weight_kg=weight_kg,
            gender=gender,
            goal=goal,
            activity_level=activity_level,
            health_conditions=health_conditions,
            sleep_hours=sleep_hours,
            stress_level=stress_level,
        )

        return jsonify(result)

    except ValueError as e:
        return jsonify({"error": f"Invalid input: {str(e)}"}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": "Internal server error. Please try again."}), 500


@app.route("/api/bmi", methods=["POST"])
def calculate_bmi():
    try:
        data = request.get_json()
        height_cm = float(data["height_cm"])
        weight_kg = float(data["weight_kg"])
        bmi = weight_kg / ((height_cm / 100) ** 2)
        category = engine.get_bmi_category(bmi)
        return jsonify({"bmi": round(bmi, 1), "category": category})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


if __name__ == "__main__":
    print("🚀 Diet & Fitness Recommendation System running on http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
