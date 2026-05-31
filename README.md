# NutriPulse — Diet & Fitness Recommendation System

## Project Structure

```
diet_fitness_app/
├── app.py                    # Flask server & API routes
├── recommendation_engine.py  # Core logic — all dataset processing
├── requirements.txt
├── templates/
│   └── index.html            # Full frontend UI
└── data/
    ├── fitness_activity.csv  # FitBit activity data (steps, calories burned)
    ├── lifestyle.csv         # Wellbeing survey (sleep, stress, BMI)
    ├── nutrition.csv         # Food nutrition table (calories, macros)
    ├── usda_food.csv         # USDA food database
    └── met_values.json       # MET values for 114 exercises
```

## Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Place your data files in the `data/` folder
All 5 files are already there if you copied them.

### 3. Run the server
```bash
python app.py
```

### 4. Open in browser
```
http://127.0.0.1:5000
```

---

## API Endpoints

### POST /api/recommend
Send user profile, get full recommendations.

**Request body:**
```json
{
  "age": 28,
  "gender": "male",
  "height_cm": 175,
  "weight_kg": 72,
  "goal": "weight loss",
  "activity_level": "moderately active",
  "sleep_hours": 7,
  "stress_level": 3,
  "health_conditions": ["diabetes"]
}
```

**Response:**
```json
{
  "metrics": { "bmi": 23.5, "bmi_category": "Normal weight", ... },
  "macros": { "protein_g": 158, "fat_g": 71, "carbs_g": 180 },
  "diet": { "recommended_foods": [...], "meal_plan": {...} },
  "fitness": { "workouts": [...], "weekly_schedule": {...}, "steps": {...} },
  "lifestyle": { "sleep_quality": "Good", "tips": [...] },
  "hydration": { "daily_water_liters": 2.7, "glasses_8oz": 11 },
  "supplements": [...],
  "milestones": [...]
}
```

### POST /api/bmi
Quick BMI calculation.

---

## How Each Dataset Is Used

| Dataset | Usage |
|---|---|
| `fitness_activity.csv` | Derives median steps target, active minutes benchmarks |
| `lifestyle.csv` | Finds peer groups by sleep pattern, computes WL balance scores |
| `nutrition.csv` | Selects goal-matched foods, builds meal plans |
| `usda_food.csv` | Extended food database reference |
| `met_values.json` | Matches exercises to goal/intensity, calculates calories burned |

---

## Additional Datasets (Optional Upgrades)

Download these to further enhance recommendations:

1. **USDA Nutrients** — detailed nutrient data per food
   - https://fdc.nal.usda.gov/download-foods.html

2. **CDC Physical Activity Guidelines** — age-based activity norms
   - https://www.cdc.gov/nchs/nhanes/index.htm

3. **Body Fat % Reference** — for body composition recommendations
   - Kaggle: "Body Fat Prediction Dataset"

4. **MyFitnessPal food logs** (synthetic)
   - Kaggle: "Food Nutritional Values Dataset"

---

## Features

- ✅ BMI, BMR, TDEE calculation (Mifflin–St Jeor)
- ✅ Goal-based calorie targets (deficit/surplus)
- ✅ Macro split (protein/fat/carbs) per goal
- ✅ Food recommendations from nutrition dataset
- ✅ 5-meal daily meal plan generator
- ✅ Exercise recommendations from MET dataset (114 activities)
- ✅ 7-day workout schedule
- ✅ Steps target from real FitBit dataset median
- ✅ Lifestyle insights from wellbeing survey
- ✅ Hydration calculator
- ✅ Supplement suggestions
- ✅ Progress milestones (4/8/12/24 weeks)
- ✅ Health condition filters (diabetes, hypertension, etc.)
- ✅ Print/export to PDF
- ✅ Dark-mode UI with live BMI preview
