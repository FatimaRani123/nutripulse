"""
Recommendation Engine
Uses: fitness_activity.csv, lifestyle.csv, nutrition.csv, usda_food.csv, met_values.json
"""

import json
import math
import os
import random
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


class RecommendationEngine:
    def __init__(self):
        self._load_datasets()

    # ─────────────────────────────────────────────
    # DATA LOADING
    # ─────────────────────────────────────────────
    def _load_datasets(self):
        """Load and preprocess all datasets."""
        # MET values
        with open(os.path.join(DATA_DIR, "met_values.json"), "r") as f:
            met_data = json.load(f)
        self.met_df = pd.DataFrame(met_data["data"])

        # Fitness activity (FitBit-style data)
        self.fitness_df = pd.read_csv(os.path.join(DATA_DIR, "fitness_activity.csv"))
        self.fitness_df.columns = self.fitness_df.columns.str.strip()

        # Lifestyle / wellbeing survey
        self.lifestyle_df = pd.read_csv(os.path.join(DATA_DIR, "lifestyle.csv"))
        self.lifestyle_df.columns = self.lifestyle_df.columns.str.strip()

        # Nutrition reference table
        self.nutrition_df = pd.read_csv(os.path.join(DATA_DIR, "nutrition.csv"))
        self.nutrition_df.columns = self.nutrition_df.columns.str.strip()

        # USDA food database
        self.usda_df = pd.read_csv(os.path.join(DATA_DIR, "usda_food.csv"))
        self.usda_df.columns = self.usda_df.columns.str.strip()

        self._preprocess()

    def _preprocess(self):
        """Clean and derive useful columns."""
        # Nutrition: coerce numeric columns
        for col in ["Calories", "Protein", "Fat", "Fiber", "Carbs"]:
            if col in self.nutrition_df.columns:
                self.nutrition_df[col] = pd.to_numeric(
                    self.nutrition_df[col], errors="coerce"
                )
        self.nutrition_df.dropna(subset=["Calories"], inplace=True)

        # Fitness: ensure numeric
        for col in ["Steps", "Calories_Burned", "Very_Active_Minutes",
                    "Fairly_Active_Minutes", "Sedentary_Minutes"]:
            if col in self.fitness_df.columns:
                self.fitness_df[col] = pd.to_numeric(
                    self.fitness_df[col], errors="coerce"
                )

        # Lifestyle: coerce numeric
        for col in ["SLEEP_HOURS", "DAILY_STRESS", "BMI_RANGE", "DAILY_STEPS",
                    "FRUITS_VEGGIES", "WORK_LIFE_BALANCE_SCORE"]:
            if col in self.lifestyle_df.columns:
                self.lifestyle_df[col] = pd.to_numeric(
                    self.lifestyle_df[col], errors="coerce"
                )

    # ─────────────────────────────────────────────
    # BODY METRICS
    # ─────────────────────────────────────────────
    def calculate_bmi(self, weight_kg: float, height_cm: float) -> float:
        return round(weight_kg / ((height_cm / 100) ** 2), 1)

    def get_bmi_category(self, bmi: float) -> str:
        if bmi < 18.5:
            return "Underweight"
        elif bmi < 25:
            return "Normal weight"
        elif bmi < 30:
            return "Overweight"
        else:
            return "Obese"

    def calculate_bmr(self, weight_kg, height_cm, age, gender) -> float:
        """Mifflin–St Jeor equation."""
        if gender == "male":
            return 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
        else:
            return 10 * weight_kg + 6.25 * height_cm - 5 * age - 161

    def calculate_tdee(self, bmr: float, activity_level: str) -> float:
        multipliers = {
            "sedentary": 1.2,
            "lightly active": 1.375,
            "moderately active": 1.55,
            "very active": 1.725,
            "extremely active": 1.9,
        }
        return round(bmr * multipliers.get(activity_level, 1.375), 0)

    def ideal_weight_range(self, height_cm: float):
        h = height_cm / 100
        low = round(18.5 * h * h, 1)
        high = round(24.9 * h * h, 1)
        return low, high

    # ─────────────────────────────────────────────
    # CALORIE TARGETS
    # ─────────────────────────────────────────────
    def calorie_target(self, tdee: float, goal: str) -> dict:
        if goal == "weight loss":
            target = tdee - 500
            rate = "~0.5 kg/week"
        elif goal == "weight gain":
            target = tdee + 400
            rate = "~0.4 kg/week"
        else:
            target = tdee
            rate = "Maintenance"
        return {
            "target_calories": max(1200, round(target)),
            "tdee": round(tdee),
            "rate": rate,
        }

    # ─────────────────────────────────────────────
    # MACROS
    # ─────────────────────────────────────────────
    def calculate_macros(self, calories: int, goal: str, weight_kg: float) -> dict:
        if goal == "weight loss":
            protein_g = round(weight_kg * 2.2)
            fat_pct = 0.30
            protein_cal = protein_g * 4
            fat_cal = calories * fat_pct
            carb_cal = calories - protein_cal - fat_cal
        elif goal == "weight gain":
            protein_g = round(weight_kg * 1.8)
            fat_pct = 0.28
            protein_cal = protein_g * 4
            fat_cal = calories * fat_pct
            carb_cal = calories - protein_cal - fat_cal
        else:
            protein_g = round(weight_kg * 1.6)
            fat_pct = 0.30
            protein_cal = protein_g * 4
            fat_cal = calories * fat_pct
            carb_cal = calories - protein_cal - fat_cal

        return {
            "protein_g": max(50, protein_g),
            "fat_g": max(30, round(fat_cal / 9)),
            "carbs_g": max(50, round(carb_cal / 4)),
        }

    # ─────────────────────────────────────────────
    # FOOD RECOMMENDATIONS (from nutrition.csv)
    # ─────────────────────────────────────────────
    def recommend_foods(self, goal: str, health_conditions: list) -> list:
        df = self.nutrition_df.copy()

        goal_rules = {
            "weight loss": {"max_calories": 200, "min_fiber": 2, "max_fat": 15},
            "weight gain": {"min_protein": 10, "min_calories": 150},
            "maintenance": {"max_calories": 300},
        }

        rules = goal_rules.get(goal, {})

        if "max_calories" in rules:
            df = df[df["Calories"] <= rules["max_calories"]]
        if "min_calories" in rules:
            df = df[df["Calories"] >= rules["min_calories"]]
        if "min_fiber" in rules and "Fiber" in df.columns:
            df = df[pd.to_numeric(df["Fiber"], errors="coerce") >= rules["min_fiber"]]
        if "max_fat" in rules and "Fat" in df.columns:
            df = df[pd.to_numeric(df["Fat"], errors="coerce") <= rules["max_fat"]]
        if "min_protein" in rules and "Protein" in df.columns:
            df = df[pd.to_numeric(df["Protein"], errors="coerce") >= rules["min_protein"]]

        # Filter by health conditions
        if "diabetes" in health_conditions:
            if "Carbs" in df.columns:
                df = df[pd.to_numeric(df["Carbs"], errors="coerce") <= 20]
        if "hypertension" in health_conditions:
            if "Category" in df.columns:
                df = df[~df["Category"].str.lower().str.contains("processed|snack", na=False)]

        # Sample up to 8 foods across categories
        if len(df) == 0:
            df = self.nutrition_df.sample(min(8, len(self.nutrition_df)))

        if "Category" in df.columns:
            cats = df["Category"].dropna().unique()
            selected = []
            for cat in cats[:6]:
                sub = df[df["Category"] == cat]
                selected.append(sub.sample(min(2, len(sub))).iloc[0])
            df_out = pd.DataFrame(selected) if selected else df.head(8)
        else:
            df_out = df.sample(min(8, len(df)))

        foods = []
        for _, row in df_out.iterrows():
            food = {
                "name": str(row.get("Food", "Unknown")),
                "measure": str(row.get("Measure", "1 serving")),
                "calories": int(row["Calories"]) if not pd.isna(row["Calories"]) else 0,
                "protein": str(row.get("Protein", "N/A")),
                "fat": str(row.get("Fat", "N/A")),
                "fiber": str(row.get("Fiber", "N/A")),
                "carbs": str(row.get("Carbs", "N/A")),
                "category": str(row.get("Category", "General")),
            }
            foods.append(food)
        return foods

    # ─────────────────────────────────────────────
    # MEAL PLAN (3 meals + 2 snacks)
    # ─────────────────────────────────────────────
    def build_meal_plan(self, target_calories: int, goal: str) -> dict:
        """Create a structured daily meal plan from nutrition data."""
        df = self.nutrition_df.copy()

        def pick(category_hint: str, max_cal: int, n: int = 1):
            sub = df[df["Category"].str.lower().str.contains(category_hint, na=False)]
            sub = sub[pd.to_numeric(sub["Calories"], errors="coerce") <= max_cal]
            if len(sub) == 0:
                sub = df[pd.to_numeric(df["Calories"], errors="coerce") <= max_cal]
            if len(sub) == 0:
                sub = df
            rows = sub.sample(min(n, len(sub)))
            return [
                f"{r['Food']} ({r['Measure']}, {int(r['Calories'])} kcal)"
                for _, r in rows.iterrows()
            ]

        breakfast_cal = round(target_calories * 0.25)
        lunch_cal = round(target_calories * 0.35)
        dinner_cal = round(target_calories * 0.30)
        snack_cal = round(target_calories * 0.05)

        return {
            "breakfast": pick("dairy|grain|fruit", breakfast_cal, 2),
            "lunch": pick("meat|vegetable|legume", lunch_cal, 2),
            "dinner": pick("fish|poultry|vegetable", dinner_cal, 2),
            "snack_am": pick("fruit|nut", snack_cal, 1),
            "snack_pm": pick("dairy|vegetable", snack_cal, 1),
        }

    # ─────────────────────────────────────────────
    # FITNESS PLAN (from MET + fitness_activity data)
    # ─────────────────────────────────────────────
    def recommend_workouts(self, goal: str, activity_level: str,
                           weight_kg: float, age: int) -> list:
        """Select exercises from MET dataset matched to goal."""
        goal_categories = {
            "weight loss": ["Cardio", "Strength"],
            "weight gain": ["Strength", "Cardio"],
            "maintenance": ["Cardio", "Strength", "Sports"],
        }
        preferred = goal_categories.get(goal, ["Cardio", "Strength"])

        # Higher intensity for very active, lower for sedentary
        intensity_map = {
            "sedentary": (3, 6),
            "lightly active": (4, 8),
            "moderately active": (5, 10),
            "very active": (6, 12),
            "extremely active": (7, 14),
        }
        met_min, met_max = intensity_map.get(activity_level, (4, 9))

        if age > 60:
            met_max = min(met_max, 7)

        workouts = []
        for cat in preferred:
            subset = self.met_df[
                (self.met_df["category"] == cat) &
                (self.met_df["met"] >= met_min) &
                (self.met_df["met"] <= met_max)
            ]
            if len(subset) == 0:
                subset = self.met_df[self.met_df["category"] == cat]
            sample = subset.sample(min(3, len(subset)))
            for _, row in sample.iterrows():
                duration_min = 30 if goal == "weight loss" else 20
                cal_burned = round(row["met"] * weight_kg * (duration_min / 60))
                workouts.append({
                    "name": row["name"],
                    "category": row["category"],
                    "met": row["met"],
                    "duration_min": duration_min,
                    "calories_burned": cal_burned,
                })
        return workouts[:8]

    def build_weekly_plan(self, goal: str, activity_level: str) -> dict:
        """7-day workout schedule."""
        schedules = {
            "weight loss": {
                "Monday": "Cardio (45 min) + Core",
                "Tuesday": "Strength Training – Upper Body",
                "Wednesday": "Active Recovery – Walking / Yoga",
                "Thursday": "Cardio (45 min) + HIIT",
                "Friday": "Strength Training – Lower Body",
                "Saturday": "Cardio (60 min) – Long walk / Swim",
                "Sunday": "Rest / Gentle Stretching",
            },
            "weight gain": {
                "Monday": "Strength – Push (Chest, Shoulders, Triceps)",
                "Tuesday": "Strength – Pull (Back, Biceps)",
                "Wednesday": "Rest / Light Cardio",
                "Thursday": "Strength – Legs & Core",
                "Friday": "Strength – Full Body Compound",
                "Saturday": "Sports / Active Play",
                "Sunday": "Rest",
            },
            "maintenance": {
                "Monday": "Cardio 30 min",
                "Tuesday": "Strength (Full Body)",
                "Wednesday": "Flexibility / Yoga",
                "Thursday": "Cardio 30 min",
                "Friday": "Strength (Full Body)",
                "Saturday": "Outdoor Activity",
                "Sunday": "Rest",
            },
        }
        return schedules.get(goal, schedules["maintenance"])

    def steps_recommendation(self, activity_level: str, goal: str) -> dict:
        """Data-driven daily steps target using fitness_activity dataset."""
        col = "Steps"
        if col not in self.fitness_df.columns:
            base = 8000
        else:
            base = int(self.fitness_df[col].dropna().median())

        multipliers = {
            "sedentary": 0.7,
            "lightly active": 0.9,
            "moderately active": 1.0,
            "very active": 1.2,
            "extremely active": 1.4,
        }
        goal_bump = {"weight loss": 1500, "weight gain": 0, "maintenance": 500}
        target = round(base * multipliers.get(activity_level, 1.0)) + goal_bump.get(goal, 0)
        return {
            "daily_steps_target": target,
            "dataset_median": base,
            "active_minutes_target": 30 if goal != "weight gain" else 20,
        }

    # ─────────────────────────────────────────────
    # LIFESTYLE INSIGHTS (from lifestyle.csv)
    # ─────────────────────────────────────────────
    def lifestyle_insights(self, sleep_hours: float, stress_level: int,
                           goal: str) -> dict:
        df = self.lifestyle_df.copy()

        # Find similar sleep patterns in dataset
        if "SLEEP_HOURS" in df.columns:
            similar = df[abs(df["SLEEP_HOURS"] - sleep_hours) <= 1]
            avg_stress = similar["DAILY_STRESS"].mean() if len(similar) > 0 else stress_level
            avg_wlb = similar["WORK_LIFE_BALANCE_SCORE"].mean() if len(similar) > 0 else 600
        else:
            avg_stress = stress_level
            avg_wlb = 600

        tips = []
        if sleep_hours < 7:
            tips.append("📌 Aim for 7–9 hours of sleep. Poor sleep raises cortisol and hinders fat loss.")
        if sleep_hours > 9:
            tips.append("📌 Sleeping more than 9 hrs may indicate fatigue — check iron and vitamin D levels.")
        if stress_level >= 4:
            tips.append("📌 High stress elevates cortisol — try 10 min daily meditation or deep breathing.")
        if stress_level <= 2:
            tips.append("📌 Great stress management! Keep up mindfulness practices.")

        if goal == "weight loss":
            tips.append("💡 Eating in a 500 kcal deficit and 7+ hrs sleep yields optimal fat loss.")
        elif goal == "weight gain":
            tips.append("💡 Sleep 8+ hrs to maximize muscle protein synthesis and recovery.")

        return {
            "sleep_quality": "Good" if 7 <= sleep_hours <= 9 else "Needs improvement",
            "stress_category": ["Low", "Low", "Moderate", "Moderate", "High", "High"][min(stress_level, 5)],
            "similar_users_avg_stress": round(avg_stress, 1) if not math.isnan(avg_stress) else stress_level,
            "similar_users_avg_wlb": round(avg_wlb, 1) if not math.isnan(avg_wlb) else 600,
            "tips": tips,
        }

    # ─────────────────────────────────────────────
    # HYDRATION & SUPPLEMENTS
    # ─────────────────────────────────────────────
    def hydration_recommendation(self, weight_kg: float, activity_level: str) -> dict:
        base_liters = weight_kg * 0.033
        bonus = {"sedentary": 0, "lightly active": 0.3, "moderately active": 0.5,
                 "very active": 0.8, "extremely active": 1.0}
        total = round(base_liters + bonus.get(activity_level, 0.3), 1)
        return {
            "daily_water_liters": total,
            "glasses_8oz": round(total * 1000 / 237),
        }

    def supplement_suggestions(self, goal: str, age: int, health_conditions: list) -> list:
        suggestions = []
        if goal in ["weight loss", "maintenance"]:
            suggestions.append({"name": "Whey Protein", "reason": "Supports muscle preservation during deficit"})
        if goal == "weight gain":
            suggestions.append({"name": "Creatine Monohydrate", "reason": "Clinically proven for strength & muscle gain"})
            suggestions.append({"name": "Mass Gainer Shake", "reason": "Easy calories post-workout"})
        if age > 40:
            suggestions.append({"name": "Vitamin D3 + K2", "reason": "Bone health and immune function"})
        if "diabetes" in health_conditions:
            suggestions.append({"name": "Berberine (consult doctor)", "reason": "May support blood sugar regulation"})
        suggestions.append({"name": "Omega-3 Fish Oil", "reason": "Anti-inflammatory, heart health"})
        suggestions.append({"name": "Magnesium Glycinate", "reason": "Sleep quality and muscle recovery"})
        return suggestions

    # ─────────────────────────────────────────────
    # PROGRESS MILESTONES
    # ─────────────────────────────────────────────
    def progress_milestones(self, goal: str, weight_kg: float,
                            bmi: float) -> list:
        milestones = []
        if goal == "weight loss":
            for weeks, pct in [(4, 0.02), (8, 0.04), (12, 0.06), (24, 0.10)]:
                target_w = round(weight_kg * (1 - pct), 1)
                milestones.append({
                    "week": weeks,
                    "target_weight_kg": target_w,
                    "note": f"Week {weeks}: Target {target_w} kg"
                })
        elif goal == "weight gain":
            for weeks, kg in [(4, 0.8), (8, 1.6), (12, 2.4), (24, 4.0)]:
                target_w = round(weight_kg + kg, 1)
                milestones.append({
                    "week": weeks,
                    "target_weight_kg": target_w,
                    "note": f"Week {weeks}: Target {target_w} kg"
                })
        else:
            milestones = [
                {"week": 4, "note": "Establish consistent workout routine"},
                {"week": 8, "note": "Track energy levels and adjust calories"},
                {"week": 12, "note": "Reassess body composition"},
                {"week": 24, "note": "Full lifestyle integration achieved"},
            ]
        return milestones

    # ─────────────────────────────────────────────
    # MAIN ENTRY POINT
    # ─────────────────────────────────────────────
    def generate_recommendations(self, age, height_cm, weight_kg, gender,
                                 goal, activity_level, health_conditions,
                                 sleep_hours, stress_level) -> dict:
        bmi = self.calculate_bmi(weight_kg, height_cm)
        bmi_category = self.get_bmi_category(bmi)
        bmr = self.calculate_bmr(weight_kg, height_cm, age, gender)
        tdee = self.calculate_tdee(bmr, activity_level)
        cal_info = self.calorie_target(tdee, goal)
        macros = self.calculate_macros(cal_info["target_calories"], goal, weight_kg)
        ideal_low, ideal_high = self.ideal_weight_range(height_cm)

        foods = self.recommend_foods(goal, health_conditions)
        meal_plan = self.build_meal_plan(cal_info["target_calories"], goal)
        workouts = self.recommend_workouts(goal, activity_level, weight_kg, age)
        weekly_plan = self.build_weekly_plan(goal, activity_level)
        steps = self.steps_recommendation(activity_level, goal)
        lifestyle = self.lifestyle_insights(sleep_hours, stress_level, goal)
        hydration = self.hydration_recommendation(weight_kg, activity_level)
        supplements = self.supplement_suggestions(goal, age, health_conditions)
        milestones = self.progress_milestones(goal, weight_kg, bmi)

        return {
            "metrics": {
                "bmi": bmi,
                "bmi_category": bmi_category,
                "bmr": round(bmr),
                "tdee": round(tdee),
                "ideal_weight_range": {"low_kg": ideal_low, "high_kg": ideal_high},
                "target_calories": cal_info["target_calories"],
                "calorie_rate": cal_info["rate"],
            },
            "macros": macros,
            "diet": {
                "recommended_foods": foods,
                "meal_plan": meal_plan,
            },
            "fitness": {
                "workouts": workouts,
                "weekly_schedule": weekly_plan,
                "steps": steps,
            },
            "lifestyle": lifestyle,
            "hydration": hydration,
            "supplements": supplements,
            "milestones": milestones,
        }
