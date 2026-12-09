import json
import os
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd
import streamlit as st
from groq import Groq

# ---------------------------------------------------------------------------
# Page Configuration & Persistence
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="SehatLog — Pakistani Calorie Tracker",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

DATA_FILE = Path("tracker_data.json")
GROQ_MODEL = "llama-3.3-70b-versatile"

MEAL_TYPES = ["Breakfast", "Lunch", "Dinner", "Snacks"]

ACTIVITY_LEVELS = {
    "Sedentary (little or no exercise)": 1.2,
    "Lightly Active (light exercise 1–3 days/week)": 1.375,
    "Moderately Active (moderate exercise 3–5 days/week)": 1.55,
    "Very Active (hard exercise 6–7 days/week)": 1.725,
    "Extra Active (physical job or twice-daily training)": 1.9,
}

GOALS = {
    "Maintain Weight": 0,
    "Gradual Weight Loss (~0.35 kg/week)": -350,
    "Gradual Weight Gain (~0.3 kg/week)": 300,
}

# ---------------------------------------------------------------------------
# Built-in Pakistani Household Food Database (52 common items)
# ---------------------------------------------------------------------------
DEFAULT_FOODS = [
    {"name": "Roti / Chapati (Whole Wheat)", "category": "Breads & Rice", "portion": "1 medium roti", "grams": 60, "calories": 170, "protein": 5.5, "carbs": 34.0, "fat": 1.2},
    {"name": "Tandoori Roti", "category": "Breads & Rice", "portion": "1 medium roti", "grams": 75, "calories": 210, "protein": 6.5, "carbs": 42.0, "fat": 1.5},
    {"name": "Plain Paratha", "category": "Breads & Rice", "portion": "1 medium paratha", "grams": 90, "calories": 290, "protein": 6.0, "carbs": 38.0, "fat": 12.0},
    {"name": "Aloo Paratha", "category": "Breads & Rice", "portion": "1 medium paratha", "grams": 140, "calories": 340, "protein": 7.0, "carbs": 48.0, "fat": 13.0},
    {"name": "Naan (Plain)", "category": "Breads & Rice", "portion": "1 medium naan", "grams": 100, "calories": 290, "protein": 8.5, "carbs": 52.0, "fat": 5.0},
    {"name": "Garlic Naan", "category": "Breads & Rice", "portion": "1 medium naan", "grams": 110, "calories": 330, "protein": 9.0, "carbs": 54.0, "fat": 8.5},
    {"name": "Puri", "category": "Breads & Rice", "portion": "1 medium puri", "grams": 45, "calories": 160, "protein": 3.0, "carbs": 19.0, "fat": 8.0},
    {"name": "Halwa Puri (2 Puris + Chana + Halwa)", "category": "Breads & Rice", "portion": "1 plate", "grams": 320, "calories": 720, "protein": 14.0, "carbs": 92.0, "fat": 32.0},
    {"name": "Boiled White Rice (Chawal)", "category": "Breads & Rice", "portion": "1 cup cooked", "grams": 160, "calories": 205, "protein": 4.2, "carbs": 45.0, "fat": 0.4},
    {"name": "Zeera Rice", "category": "Breads & Rice", "portion": "1 cup cooked", "grams": 170, "calories": 245, "protein": 4.5, "carbs": 45.0, "fat": 5.0},
    {"name": "Chicken Biryani", "category": "Breads & Rice", "portion": "1 plate", "grams": 300, "calories": 480, "protein": 24.0, "carbs": 58.0, "fat": 16.0},
    {"name": "Mutton Biryani", "category": "Breads & Rice", "portion": "1 plate", "grams": 300, "calories": 540, "protein": 25.0, "carbs": 56.0, "fat": 23.0},
    {"name": "Chicken Pulao", "category": "Breads & Rice", "portion": "1 plate", "grams": 280, "calories": 420, "protein": 22.0, "carbs": 52.0, "fat": 13.0},
    {"name": "Daal Masoor (Cooked)", "category": "Daal & Lentils", "portion": "1 katori / cup", "grams": 200, "calories": 180, "protein": 11.0, "carbs": 26.0, "fat": 3.5},
    {"name": "Daal Chana (Cooked)", "category": "Daal & Lentils", "portion": "1 katori / cup", "grams": 200, "calories": 210, "protein": 12.0, "carbs": 29.0, "fat": 5.0},
    {"name": "Daal Maash (Fry)", "category": "Daal & Lentils", "portion": "1 katori / cup", "grams": 200, "calories": 230, "protein": 11.0, "carbs": 27.0, "fat": 8.5},
    {"name": "Daal Moong (Cooked)", "category": "Daal & Lentils", "portion": "1 katori / cup", "grams": 200, "calories": 165, "protein": 10.0, "carbs": 24.0, "fat": 3.0},
    {"name": "Chana Masala (Cholay)", "category": "Daal & Lentils", "portion": "1 katori / cup", "grams": 200, "calories": 240, "protein": 10.0, "carbs": 33.0, "fat": 7.5},
    {"name": "Rajma (Red Kidney Beans)", "category": "Daal & Lentils", "portion": "1 katori / cup", "grams": 200, "calories": 220, "protein": 12.0, "carbs": 32.0, "fat": 4.5},
    {"name": "Chicken Salan / Karahi", "category": "Meat & Curries", "portion": "1 katori / cup", "grams": 200, "calories": 310, "protein": 26.0, "carbs": 8.0, "fat": 19.0},
    {"name": "Chicken Qorma", "category": "Meat & Curries", "portion": "1 katori / cup", "grams": 200, "calories": 350, "protein": 24.0, "carbs": 10.0, "fat": 24.0},
    {"name": "Mutton Karahi", "category": "Meat & Curries", "portion": "1 katori / cup", "grams": 200, "calories": 390, "protein": 25.0, "carbs": 7.0, "fat": 29.0},
    {"name": "Beef Nihari", "category": "Meat & Curries", "portion": "1 bowl", "grams": 250, "calories": 430, "protein": 28.0, "carbs": 12.0, "fat": 30.0},
    {"name": "Haleem (Chicken / Beef)", "category": "Meat & Curries", "portion": "1 bowl", "grams": 250, "calories": 360, "protein": 22.0, "carbs": 34.0, "fat": 15.0},
    {"name": "Keema (Minced Beef Curry)", "category": "Meat & Curries", "portion": "1 katori / cup", "grams": 200, "calories": 320, "protein": 24.0, "carbs": 8.0, "fat": 21.0},
    {"name": "Seekh Kabab", "category": "Meat & Curries", "portion": "2 pieces", "grams": 120, "calories": 260, "protein": 22.0, "carbs": 4.0, "fat": 17.0},
    {"name": "Shami Kabab", "category": "Meat & Curries", "portion": "2 pieces", "grams": 110, "calories": 240, "protein": 16.0, "carbs": 14.0, "fat": 13.0},
    {"name": "Chicken Tikka (Grilled)", "category": "Meat & Curries", "portion": "1 piece", "grams": 150, "calories": 250, "protein": 32.0, "carbs": 3.0, "fat": 12.0},
    {"name": "Palak Paneer", "category": "Vegetables & Sides", "portion": "1 katori / cup", "grams": 200, "calories": 260, "protein": 12.0, "carbs": 10.0, "fat": 19.0},
    {"name": "Aloo Gobhi", "category": "Vegetables & Sides", "portion": "1 katori / cup", "grams": 180, "calories": 175, "protein": 4.0, "carbs": 22.0, "fat": 8.0},
    {"name": "Bhindi Masala (Okra)", "category": "Vegetables & Sides", "portion": "1 katori / cup", "grams": 160, "calories": 165, "protein": 3.5, "carbs": 16.0, "fat": 9.5},
    {"name": "Aloo Matar", "category": "Vegetables & Sides", "portion": "1 katori / cup", "grams": 200, "calories": 195, "protein": 5.5, "carbs": 28.0, "fat": 7.0},
    {"name": "Mix Sabzi", "category": "Vegetables & Sides", "portion": "1 katori / cup", "grams": 180, "calories": 150, "protein": 4.0, "carbs": 18.0, "fat": 7.0},
    {"name": "Plain Dahi (Yogurt)", "category": "Dairy & Eggs", "portion": "1 katori / cup", "grams": 150, "calories": 95, "protein": 5.5, "carbs": 7.0, "fat": 5.0},
    {"name": "Raita (Cucumber / Mint)", "category": "Vegetables & Sides", "portion": "1 katori / cup", "grams": 150, "calories": 85, "protein": 4.5, "carbs": 6.0, "fat": 4.5},
    {"name": "Kachumber Salad", "category": "Vegetables & Sides", "portion": "1 bowl", "grams": 150, "calories": 45, "protein": 1.5, "carbs": 9.0, "fat": 0.4},
    {"name": "Boiled Egg", "category": "Dairy & Eggs", "portion": "1 large egg", "grams": 50, "calories": 72, "protein": 6.3, "carbs": 0.4, "fat": 5.0},
    {"name": "Omelette (2 Eggs, 1 tsp Oil)", "category": "Dairy & Eggs", "portion": "1 omelette", "grams": 110, "calories": 190, "protein": 13.0, "carbs": 2.0, "fat": 14.0},
    {"name": "Doodh Patti Chai", "category": "Drinks", "portion": "1 cup", "grams": 220, "calories": 125, "protein": 4.0, "carbs": 14.0, "fat": 5.5},
    {"name": "Regular Chai (Milk & Sugar)", "category": "Drinks", "portion": "1 cup", "grams": 200, "calories": 85, "protein": 2.5, "carbs": 12.0, "fat": 2.8},
    {"name": "Green Tea / Kahwa (Unsweetened)", "category": "Drinks", "portion": "1 cup", "grams": 200, "calories": 2, "protein": 0.0, "carbs": 0.5, "fat": 0.0},
    {"name": "Sweet Lassi", "category": "Drinks", "portion": "1 glass", "grams": 250, "calories": 210, "protein": 6.5, "carbs": 28.0, "fat": 7.5},
    {"name": "Namkeen Lassi", "category": "Drinks", "portion": "1 glass", "grams": 250, "calories": 115, "protein": 6.0, "carbs": 8.0, "fat": 6.5},
    {"name": "Samosa (Aloo / Keema)", "category": "Snacks & Sweets", "portion": "1 piece", "grams": 75, "calories": 220, "protein": 4.5, "carbs": 24.0, "fat": 12.0},
    {"name": "Pakora (Mix Veg)", "category": "Snacks & Sweets", "portion": "4 pieces", "grams": 100, "calories": 260, "protein": 5.0, "carbs": 26.0, "fat": 15.0},
    {"name": "Chana Chaat", "category": "Snacks & Sweets", "portion": "1 bowl", "grams": 200, "calories": 230, "protein": 9.0, "carbs": 36.0, "fat": 5.5},
    {"name": "Kheer", "category": "Snacks & Sweets", "portion": "1 small bowl", "grams": 150, "calories": 240, "protein": 6.0, "carbs": 36.0, "fat": 8.0},
    {"name": "Gulab Jamun", "category": "Snacks & Sweets", "portion": "1 piece", "grams": 50, "calories": 175, "protein": 2.5, "carbs": 27.0, "fat": 6.5},
    {"name": "Mango", "category": "Fruits & Nuts", "portion": "1 medium", "grams": 200, "calories": 120, "protein": 1.6, "carbs": 30.0, "fat": 0.8},
    {"name": "Banana", "category": "Fruits & Nuts", "portion": "1 medium", "grams": 120, "calories": 105, "protein": 1.3, "carbs": 27.0, "fat": 0.4},
    {"name": "Dates (Khajoor)", "category": "Fruits & Nuts", "portion": "3 pieces", "grams": 25, "calories": 70, "protein": 0.6, "carbs": 18.0, "fat": 0.1},
    {"name": "Almonds (Badam)", "category": "Fruits & Nuts", "portion": "10 pieces", "grams": 12, "calories": 70, "protein": 2.5, "carbs": 2.5, "fat": 6.0},
]


# ---------------------------------------------------------------------------
# Data Persistence Helpers
# ---------------------------------------------------------------------------
def default_data() -> dict:
    return {
        "theme": "Light",
        "profile": {
            "age": 28,
            "sex": "Female",
            "height_unit": "cm",
            "height_cm": 163.0,
            "height_ft": 5,
            "height_in": 4,
            "weight_kg": 62.0,
            "activity": "Lightly Active (light exercise 1–3 days/week)",
            "goal": "Maintain Weight",
            "pregnant_or_breastfeeding": False,
        },
        "custom_foods": [],
        "logs": {},  # {"YYYY-MM-DD": [{"id": ..., "meal": ..., "name": ..., ...}]}
    }


def load_data() -> dict:
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
            base = default_data()
            base.update({k: v for k, v in saved.items() if k in base})
            base["profile"].update(saved.get("profile", {}))
            return base
        except (json.JSONDecodeError, OSError):
            pass
    return default_data()


def save_data(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Nutrition & Safety Calculations
# ---------------------------------------------------------------------------
def get_height_cm(profile: dict) -> float:
    if profile["height_unit"] == "cm":
        return float(profile["height_cm"])
    total_inches = int(profile["height_ft"]) * 12 + float(profile["height_in"])
    return round(total_inches * 2.54, 1)


def calculate_target(profile: dict) -> dict:
    age = int(profile["age"])
    sex = profile["sex"]
    weight = float(profile["weight_kg"])
    height_cm = get_height_cm(profile)
    pregnant_or_bf = bool(profile.get("pregnant_or_breastfeeding", False))

    if age < 18 or pregnant_or_bf:
        reason = (
            "under 18 years old"
            if age < 18
            else "pregnant or breastfeeding"
        )
        return {
            "eligible": False,
            "reason": reason,
            "height_cm": height_cm,
            "bmr": None,
            "tdee": None,
            "adjustment": None,
            "target": None,
            "clamped_to_safe_min": False,
            "safe_min": None,
        }

    sex_constant = 5 if sex == "Male" else -161
    bmr = (10 * weight) + (6.25 * height_cm) - (5 * age) + sex_constant
    activity_factor = ACTIVITY_LEVELS[profile["activity"]]
    tdee = bmr * activity_factor
    adjustment = GOALS[profile["goal"]]
    raw_target = tdee + adjustment

    safe_min = 1500 if sex == "Male" else 1200
    clamped = raw_target < safe_min
    final_target = max(raw_target, safe_min)

    return {
        "eligible": True,
        "reason": None,
        "height_cm": height_cm,
        "sex_constant": sex_constant,
        "activity_factor": activity_factor,
        "bmr": round(bmr),
        "tdee": round(tdee),
        "adjustment": adjustment,
        "raw_target": round(raw_target),
        "target": round(final_target),
        "clamped_to_safe_min": clamped,
        "safe_min": safe_min,
    }


# ---------------------------------------------------------------------------
# Groq AI Helpers (Free Groq Model)
# ---------------------------------------------------------------------------
def get_groq_api_key() -> str:
    try:
        if "GROQ_API_KEY" in st.secrets:
            return st.secrets["GROQ_API_KEY"]
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY", st.session_state.get("groq_api_key_input", ""))


def groq_parse_meal(description: str, api_key: str) -> list[dict]:
    client = Groq(api_key=api_key)
    prompt = f"""You are a helpful Pakistani nutrition assistant.
Convert the user's meal description into a JSON array of food items using standard Pakistani household portions.
Each object in the JSON array MUST have these exact keys:
- "name": string (food name)
- "portion": string (household portion, e.g., "1 medium roti", "1 katori")
- "grams": number
- "calories": number
- "protein": number
- "carbs": number
- "fat": number

Return ONLY valid JSON (an array), no markdown fences or extra text.
Meal description: {description}"""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
        max_tokens=700,
    )
    raw = response.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.startswith("json"):
            raw = raw[4:].strip()
    items = json.loads(raw)
    if isinstance(items, dict):
        items = [items]
    return items


def groq_daily_tip(eaten: dict, target_info: dict, api_key: str) -> str:
    client = Groq(api_key=api_key)
    target_cal = target_info["target"] if target_info["eligible"] else "not set (safety guidance)"
    prompt = f"""You are a warm, supportive nutrition assistant for an adult tracking Pakistani meals.
Never use shaming, guilt, or judgmental language. Keep your response to 2-3 short, practical sentences.
Today's intake so far: {eaten['calories']:.0f} kcal, {eaten['protein']:.0f}g protein, {eaten['carbs']:.0f}g carbs, {eaten['fat']:.0f}g fat.
Daily calorie target: {target_cal}.
Give one gentle, practical suggestion for their next meal or snack using everyday Pakistani foods (like dahi, daal, roti, chana chaat, boiled egg, grilled chicken, salad, or lassi)."""

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.6,
        max_tokens=200,
    )
    return response.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Theme & Clean Large-Button Styling
# ---------------------------------------------------------------------------
def apply_theme(theme_name: str) -> None:
    if theme_name == "Dark":
        bg = "#0F172A"
        card_bg = "#1E293B"
        text = "#F1F5F9"
        subtext = "#94A3B8"
        border = "#334155"
        accent = "#10B981"
        btn_text = "#0F172A"
    else:
        bg = "#F8FAFC"
        card_bg = "#FFFFFF"
        text = "#0F172A"
        subtext = "#475569"
        border = "#E2E8F0"
        accent = "#059669"
        btn_text = "#FFFFFF"

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-color: {bg};
            color: {text};
        }}
        [data-testid="stSidebar"] {{
            background-color: {card_bg};
            border-right: 1px solid {border};
        }}
        .stMetric {{
            background-color: {card_bg};
            border: 1px solid {border};
            border-radius: 12px;
            padding: 16px;
        }}
        .stButton > button {{
            min-height: 48px;
            font-size: 1rem;
            font-weight: 600;
            border-radius: 10px;
            padding: 0.5rem 1.2rem;
        }}
        .stButton > button[kind="primary"] {{
            background-color: {accent};
            color: {btn_text};
            border: none;
        }}
        .calc-box {{
            background-color: {card_bg};
            border: 1px solid {border};
            border-radius: 12px;
            padding: 16px;
            margin: 8px 0 16px 0;
            color: {text};
        }}
        .muted-text {{
            color: {subtext};
            font-size: 0.92rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Initialize Session State
# ---------------------------------------------------------------------------
if "data" not in st.session_state:
    st.session_state.data = load_data()

data = st.session_state.data
apply_theme(data["theme"])

# ---------------------------------------------------------------------------
# Sidebar: Theme, Date, & Optional Groq Key
# ---------------------------------------------------------------------------
with st.sidebar:
    st.title("🍽️ SehatLog")
    st.caption("Simple Pakistani Meal & Calorie Tracker")

    theme_choice = st.radio(
        "Appearance",
        ["Light", "Dark"],
        index=0 if data["theme"] == "Light" else 1,
        horizontal=True,
    )
    if theme_choice != data["theme"]:
        data["theme"] = theme_choice
        save_data(data)
        st.rerun()

    selected_date = st.date_input("Log Date", value=date.today())
    date_str = selected_date.isoformat()

    st.divider()
    st.subheader("Groq AI Assistant")
    if not get_groq_api_key():
        st.text_input(
            "Groq API Key (optional)",
            type="password",
            key="groq_api_key_input",
            help="Free at console.groq.com. Enables AI meal parsing and gentle meal tips.",
        )
    else:
        st.success("Groq AI connected", icon="✨")

    st.divider()
    st.download_button(
        "Download Backup (JSON)",
        data=json.dumps(data, indent=2, ensure_ascii=False),
        file_name="sehatlog_backup.json",
        mime="application/json",
        use_container_width=True,
    )

# ---------------------------------------------------------------------------
# Compute Daily Target & Today's Totals
# ---------------------------------------------------------------------------
profile = data["profile"]
target_info = calculate_target(profile)
all_foods = DEFAULT_FOODS + data["custom_foods"]
day_logs = data["logs"].get(date_str, [])

totals = {
    "calories": sum(item["calories"] for item in day_logs),
    "protein": sum(item["protein"] for item in day_logs),
    "carbs": sum(item["carbs"] for item in day_logs),
    "fat": sum(item["fat"] for item in day_logs),
}

# ---------------------------------------------------------------------------
# Main Navigation Tabs
# ---------------------------------------------------------------------------
tab_dash, tab_log, tab_foods, tab_profile = st.tabs(
    ["📊 Dashboard", "📝 Food Log", "🍲 Food Database & Custom", "👤 Profile & Target"]
)

# ===========================================================================
# TAB 1: DASHBOARD
# ===========================================================================
with tab_dash:
    st.header(f"Daily Overview — {selected_date.strftime('%a, %d %b %Y')}")

    if not target_info["eligible"]:
        st.info(
            f"Because you indicated you are **{target_info['reason']}**, daily calorie targets are "
            "intentionally turned off. Please consult a **registered dietitian or doctor** for safe, "
            "personalized nutrition guidance. You can still log your meals below to notice patterns.",
            icon="🩺",
        )
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Calories Eaten", f"{totals['calories']:.0f} kcal")
        c2.metric("Protein", f"{totals['protein']:.1f} g")
        c3.metric("Carbs", f"{totals['carbs']:.1f} g")
        c4.metric("Fat", f"{totals['fat']:.1f} g")
    else:
        target_cal = target_info["target"]
        remaining = target_cal - totals["calories"]

        c1, c2, c3 = st.columns(3)
        c1.metric("Calories Eaten", f"{totals['calories']:.0f} kcal")
        c2.metric("Daily Target", f"{target_cal} kcal")
        if remaining >= 0:
            c3.metric("Remaining", f"{remaining:.0f} kcal")
        else:
            c3.metric("Above Target", f"+{abs(remaining):.0f} kcal")

        progress = min(totals["calories"] / target_cal, 1.0) if target_cal > 0 else 0.0
        st.progress(progress)

        if remaining < 0:
            st.caption(
                "You're slightly above today's estimate—that's completely normal. "
                "Focus on steady, balanced meals over the week rather than any single day."
            )

        m1, m2, m3 = st.columns(3)
        m1.metric("Protein", f"{totals['protein']:.1f} g")
        m2.metric("Carbs", f"{totals['carbs']:.1f} g")
        m3.metric("Fat", f"{totals['fat']:.1f} g")

    # Optional Groq AI Gentle Meal Tip
    groq_key = get_groq_api_key()
    if groq_key:
        if st.button("✨ Get Gentle Meal Tip (Groq AI)", use_container_width=False):
            with st.spinner("Thinking of a balanced Pakistani meal idea..."):
                try:
                    tip = groq_daily_tip(totals, target_info, groq_key)
                    st.success(tip)
                except Exception as e:
                    st.warning(f"Could not reach Groq right now: {e}")

    st.subheader("7-Day Calorie Trend")
    trend_rows = []
    for offset in range(6, -1, -1):
        d = selected_date - timedelta(days=offset)
        d_str = d.isoformat()
        day_cals = sum(item["calories"] for item in data["logs"].get(d_str, []))
        trend_rows.append({"Date": d.strftime("%d %b"), "Calories Eaten": round(day_cals)})

    trend_df = pd.DataFrame(trend_rows).set_index("Date")
    st.bar_chart(trend_df, height=280)


# ===========================================================================
# TAB 2: FOOD LOG (Breakfast, Lunch, Dinner, Snacks — Add, Edit, Delete)
# ===========================================================================
with tab_log:
    st.header(f"Food Log — {selected_date.strftime('%d %b %Y')}")

    # --- Quick Add from Database ---
    with st.container(border=True):
        st.subheader("Add Food")
        col_meal, col_food, col_qty = st.columns([1.2, 2.5, 1])

        meal_choice = col_meal.selectbox("Meal", MEAL_TYPES, key="add_meal_type")
        food_labels = [
            f"{f['name']} — {f['portion']} ({f['calories']} kcal)" for f in all_foods
        ]
        selected_idx = col_food.selectbox(
            "Search Food",
            range(len(all_foods)),
            format_func=lambda i: food_labels[i],
            key="add_food_idx",
        )
        servings = col_qty.number_input(
            "Servings", min_value=0.25, max_value=10.0, value=1.0, step=0.25, key="add_qty"
        )

        chosen = all_foods[selected_idx]
        st.caption(
            f"Preview: **{chosen['calories'] * servings:.0f} kcal** | "
            f"P: {chosen['protein'] * servings:.1f}g · "
            f"C: {chosen['carbs'] * servings:.1f}g · "
            f"F: {chosen['fat'] * servings:.1f}g "
            f"({chosen['grams'] * servings:.0f}g)"
        )

        if st.button("➕ Add to Meal Log", type="primary", use_container_width=True):
            entry = {
                "id": str(uuid.uuid4()),
                "meal": meal_choice,
                "name": chosen["name"],
                "portion": chosen["portion"],
                "servings": float(servings),
                "grams": round(chosen["grams"] * servings, 1),
                "calories": round(chosen["calories"] * servings, 1),
                "protein": round(chosen["protein"] * servings, 1),
                "carbs": round(chosen["carbs"] * servings, 1),
                "fat": round(chosen["fat"] * servings, 1),
            }
            data["logs"].setdefault(date_str, []).append(entry)
            save_data(data)
            st.rerun()

    # --- AI Meal Parser (Groq) ---
    if groq_key:
        with st.expander("✨ Log by Typing Naturally (Groq AI)"):
            ai_meal = st.selectbox("Add to Meal", MEAL_TYPES, key="ai_meal_type")
            ai_text = st.text_input(
                "Describe what you ate",
                placeholder="e.g., 2 medium rotis, 1 katori chicken salan, and 1 cup doodh patti chai",
            )
            if st.button("Estimate & Add with Groq AI", use_container_width=True):
                if ai_text.strip():
                    with st.spinner("Estimating Pakistani portions..."):
                        try:
                            parsed_items = groq_parse_meal(ai_text, groq_key)
                            for p in parsed_items:
                                data["logs"].setdefault(date_str, []).append(
                                    {
                                        "id": str(uuid.uuid4()),
                                        "meal": ai_meal,
                                        "name": p["name"],
                                        "portion": p["portion"],
                                        "servings": 1.0,
                                        "grams": float(p.get("grams", 0)),
                                        "calories": float(p.get("calories", 0)),
                                        "protein": float(p.get("protein", 0)),
                                        "carbs": float(p.get("carbs", 0)),
                                        "fat": float(p.get("fat", 0)),
                                    }
                                )
                            save_data(data)
                            st.success(f"Added {len(parsed_items)} item(s) to {ai_meal}!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Could not parse meal: {e}")

    # --- Display Meals with Edit & Delete ---
    st.divider()
    for meal in MEAL_TYPES:
        meal_items = [item for item in day_logs if item["meal"] == meal]
        meal_cals = sum(item["calories"] for item in meal_items)
        st.subheader(f"{meal} ({meal_cals:.0f} kcal)")

        if not meal_items:
            st.caption("Nothing logged yet.")
            continue

        for item in meal_items:
            with st.container(border=True):
                c_info, c_edit, c_del = st.columns([4, 1.2, 1.2])
                c_info.markdown(
                    f"**{item['name']}** — {item['servings']} × {item['portion']} ({item['grams']:.0f}g)  \n"
                    f"**{item['calories']:.0f} kcal** · P: {item['protein']:.1f}g · "
                    f"C: {item['carbs']:.1f}g · F: {item['fat']:.1f}g"
                )

                if c_edit.button("✏️ Edit", key=f"edit_{item['id']}", use_container_width=True):
                    st.session_state[f"editing_{item['id']}"] = True

                if c_del.button("🗑️ Delete", key=f"del_{item['id']}", use_container_width=True):
                    data["logs"][date_str] = [
                        x for x in data["logs"][date_str] if x["id"] != item["id"]
                    ]
                    save_data(data)
                    st.rerun()

                if st.session_state.get(f"editing_{item['id']}", False):
                    ec1, ec2, ec3 = st.columns([1.5, 1.5, 1])
                    new_meal = ec1.selectbox(
                        "Meal",
                        MEAL_TYPES,
                        index=MEAL_TYPES.index(item["meal"]),
                        key=f"em_{item['id']}",
                    )
                    new_servings = ec2.number_input(
                        "Servings",
                        min_value=0.25,
                        max_value=10.0,
                        value=float(item["servings"]),
                        step=0.25,
                        key=f"es_{item['id']}",
                    )
                    if ec3.button("Save", key=f"save_{item['id']}", type="primary", use_container_width=True):
                        ratio = new_servings / float(item["servings"]) if item["servings"] else 1.0
                        item["meal"] = new_meal
                        item["servings"] = float(new_servings)
                        item["grams"] = round(item["grams"] * ratio, 1)
                        item["calories"] = round(item["calories"] * ratio, 1)
                        item["protein"] = round(item["protein"] * ratio, 1)
                        item["carbs"] = round(item["carbs"] * ratio, 1)
                        item["fat"] = round(item["fat"] * ratio, 1)
                        st.session_state[f"editing_{item['id']}"] = False
                        save_data(data)
                        st.rerun()


# ===========================================================================
# TAB 3: FOOD DATABASE & CUSTOM FOODS
# ===========================================================================
with tab_foods:
    st.header("Pakistani Food Database & Custom Foods")

    with st.container(border=True):
        st.subheader("Add a Custom Food")
        with st.form("custom_food_form", clear_on_submit=True):
            cf1, cf2 = st.columns(2)
            cf_name = cf1.text_input("Food Name", placeholder="e.g., Homemade Chicken Shawarma")
            cf_portion = cf2.text_input("Household Portion", placeholder="e.g., 1 wrap")

            cf3, cf4, cf5, cf6, cf7 = st.columns(5)
            cf_grams = cf3.number_input("Grams", min_value=1, value=150)
            cf_cal = cf4.number_input("Calories", min_value=0, value=320)
            cf_p = cf5.number_input("Protein (g)", min_value=0.0, value=20.0, step=0.5)
            cf_c = cf6.number_input("Carbs (g)", min_value=0.0, value=32.0, step=0.5)
            cf_f = cf7.number_input("Fat (g)", min_value=0.0, value=11.0, step=0.5)

            submitted = st.form_submit_button("➕ Save Custom Food", type="primary", use_container_width=True)
            if submitted:
                if not cf_name.strip() or not cf_portion.strip():
                    st.warning("Please enter both a food name and a portion size.")
                else:
                    data["custom_foods"].append(
                        {
                            "name": cf_name.strip(),
                            "category": "Custom",
                            "portion": cf_portion.strip(),
                            "grams": float(cf_grams),
                            "calories": float(cf_cal),
                            "protein": float(cf_p),
                            "carbs": float(cf_c),
                            "fat": float(cf_f),
                        }
                    )
                    save_data(data)
                    st.success(f"Saved **{cf_name.strip()}** to your food list!")
                    st.rerun()

    if data["custom_foods"]:
        st.subheader("Your Custom Foods")
        for idx, cf in enumerate(data["custom_foods"]):
            c_left, c_right = st.columns([5, 1])
            c_left.write(
                f"**{cf['name']}** ({cf['portion']}, {cf['grams']:.0f}g) — "
                f"{cf['calories']:.0f} kcal | P: {cf['protein']}g · C: {cf['carbs']}g · F: {cf['fat']}g"
            )
            if c_right.button("Remove", key=f"rm_cf_{idx}", use_container_width=True):
                data["custom_foods"].pop(idx)
                save_data(data)
                st.rerun()

    st.subheader(f"Built-in Foods ({len(DEFAULT_FOODS)} items)")
    search_q = st.text_input("Filter foods", placeholder="Type roti, daal, biryani, chai...")
    filtered = [
        f for f in DEFAULT_FOODS if search_q.strip().lower() in f["name"].lower()
    ]
    df_foods = pd.DataFrame(filtered)[
        ["name", "category", "portion", "grams", "calories", "protein", "carbs", "fat"]
    ]
    st.dataframe(df_foods, use_container_width=True, hide_index=True)


# ===========================================================================
# TAB 4: PROFILE & DAILY TARGET (WITH STEP-BY-STEP CALCULATION)
# ===========================================================================
with tab_profile:
    st.header("Your Profile & Daily Target")

    with st.form("profile_form"):
        p1, p2, p3 = st.columns(3)
        age = p1.number_input("Age (years)", min_value=10, max_value=110, value=int(profile["age"]))
        sex = p2.selectbox("Sex", ["Female", "Male"], index=0 if profile["sex"] == "Female" else 1)
        weight_kg = p3.number_input(
            "Weight (kg)", min_value=30.0, max_value=250.0, value=float(profile["weight_kg"]), step=0.5
        )

        h_unit = st.radio(
            "Height Unit",
            ["cm", "ft/in"],
            index=0 if profile["height_unit"] == "cm" else 1,
            horizontal=True,
        )
        if h_unit == "cm":
            height_cm = st.number_input(
                "Height (cm)", min_value=100.0, max_value=240.0, value=float(profile["height_cm"]), step=0.5
            )
            height_ft, height_in = profile["height_ft"], profile["height_in"]
        else:
            hc1, hc2 = st.columns(2)
            height_ft = hc1.number_input("Feet", min_value=3, max_value=8, value=int(profile["height_ft"]))
            height_in = hc2.number_input("Inches", min_value=0, max_value=11, value=int(profile["height_in"]))
            height_cm = profile["height_cm"]

        activity = st.selectbox(
            "Activity Level",
            list(ACTIVITY_LEVELS.keys()),
            index=list(ACTIVITY_LEVELS.keys()).index(profile["activity"]),
        )
        goal = st.selectbox(
            "Goal",
            list(GOALS.keys()),
            index=list(GOALS.keys()).index(profile["goal"]),
        )
        pregnant_or_bf = st.checkbox(
            "I am currently pregnant or breastfeeding",
            value=bool(profile.get("pregnant_or_breastfeeding", False)),
        )

        save_prof = st.form_submit_button("💾 Save Profile & Update Target", type="primary", use_container_width=True)
        if save_prof:
            data["profile"] = {
                "age": int(age),
                "sex": sex,
                "height_unit": h_unit,
                "height_cm": float(height_cm),
                "height_ft": int(height_ft),
                "height_in": int(height_in),
                "weight_kg": float(weight_kg),
                "activity": activity,
                "goal": goal,
                "pregnant_or_breastfeeding": bool(pregnant_or_bf),
            }
            save_data(data)
            st.success("Profile saved!")
            st.rerun()

    st.subheader("How Your Daily Target Is Calculated")
    if not target_info["eligible"]:
        st.warning(
            f"Calorie targets are disabled because you indicated you are **{target_info['reason']}**. "
            "Please work with a registered dietitian or physician for safe, individualized care."
        )
    else:
        sign_str = "+ 5" if profile["sex"] == "Male" else "- 161"
        adj = target_info["adjustment"]
        adj_str = f"+ {adj}" if adj > 0 else (f"- {abs(adj)}" if adj < 0 else "+ 0")

        st.markdown(
            f"""
            <div class="calc-box">
            <strong>1. Basal Metabolic Rate (Mifflin-St Jeor Equation)</strong><br>
            BMR = (10 × {profile['weight_kg']:.1f} kg) + (6.25 × {target_info['height_cm']:.1f} cm) − (5 × {profile['age']} yrs) {sign_str}<br>
            <strong>BMR = {target_info['bmr']} kcal/day</strong><br><br>

            <strong>2. Maintenance Calories (TDEE)</strong><br>
            TDEE = {target_info['bmr']} × {target_info['activity_factor']} ({profile['activity'].split(' (')[0]})<br>
            <strong>TDEE = {target_info['tdee']} kcal/day</strong><br><br>

            <strong>3. Goal Adjustment</strong><br>
            {target_info['tdee']} {adj_str} kcal = <strong>{target_info['raw_target']} kcal/day</strong><br><br>

            <strong>Final Daily Target: {target_info['target']} kcal/day</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if target_info["clamped_to_safe_min"]:
            st.info(
                f"For your safety and steady energy, your target was kept at the minimum safe intake of "
                f"**{target_info['safe_min']} kcal/day**.",
                icon="🛡️",
            )