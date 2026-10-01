#!/usr/bin/env python3
"""Weight + meal tracker: static file server + JSON API, stdlib only (sqlite3 + ssl)."""
import base64
import binascii
import datetime
import json
import os
import re
import sqlite3
import ssl
import uuid
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote

DATA_DIR = os.environ.get("DATA_DIR", "/data")
STATIC_DIR = os.environ.get("STATIC_DIR", "/static")
PORT = int(os.environ.get("PORT", "8420"))
DB_PATH = os.path.join(DATA_DIR, "tracker.db")
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")
MAX_PHOTO_BYTES = 8 * 1024 * 1024
TLS_CERT = os.environ.get("TLS_CERT", "/tls/cert.pem")
TLS_KEY = os.environ.get("TLS_KEY", "/tls/key.pem")
USDA_API_KEY = os.environ.get("USDA_API_KEY", "DEMO_KEY")
HA_URL = os.environ.get("HA_URL", "").rstrip("/")
HA_TOKEN = os.environ.get("HA_TOKEN", "")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "").rstrip("/")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = "claude-opus-5"
ANTHROPIC_BASE_URL = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")

NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
BARCODE_RE = re.compile(r"^[0-9]{6,14}$")

# Micronutrients tracked alongside calories/protein/carbs/fat/sodium/sugar/fiber on every
# food record (custom_foods, diary_entries, food_cache) — same normalization pattern as
# the original macros, just more of them.
EXTRA_NUTRIENTS = [
    "cholesterol", "potassium", "calcium", "iron",
    "vitamin_a", "vitamin_c", "saturated_fat", "trans_fat",
]
MEALS = ("breakfast", "lunch", "dinner", "snack")
NUTRIENT_COLS = ["sodium", "sugar", "fiber"] + EXTRA_NUTRIENTS


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = get_db()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS people (
            name TEXT PRIMARY KEY
        );
        CREATE TABLE IF NOT EXISTS weight_entries (
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            lb REAL NOT NULL,
            PRIMARY KEY (person, date)
        );
        CREATE TABLE IF NOT EXISTS goals (
            person TEXT PRIMARY KEY,
            calories REAL, protein REAL, carbs REAL, fat REAL
        );
        CREATE TABLE IF NOT EXISTS custom_foods (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            name TEXT NOT NULL,
            brand TEXT,
            serving_qty REAL NOT NULL,
            serving_unit TEXT NOT NULL,
            calories REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS diary_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            meal TEXT NOT NULL,
            name TEXT NOT NULL,
            brand TEXT,
            serving_qty REAL NOT NULL,
            serving_unit TEXT NOT NULL,
            servings_logged REAL NOT NULL,
            calories REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL,
            source TEXT
        );
        CREATE TABLE IF NOT EXISTS food_cache (
            barcode TEXT PRIMARY KEY,
            name TEXT, brand TEXT,
            serving_qty REAL, serving_unit TEXT,
            calories REAL, protein REAL, carbs REAL, fat REAL
        );
        CREATE TABLE IF NOT EXISTS water_entries (
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            oz REAL NOT NULL DEFAULT 0,
            PRIMARY KEY (person, date)
        );
        CREATE TABLE IF NOT EXISTS exercise_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            activity TEXT NOT NULL,
            duration_min REAL,
            calories_burned REAL NOT NULL
        );
        CREATE TABLE IF NOT EXISTS planned_meals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            meal TEXT NOT NULL,
            name TEXT NOT NULL,
            brand TEXT,
            serving_qty REAL NOT NULL,
            serving_unit TEXT NOT NULL,
            servings_planned REAL NOT NULL,
            calories REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL,
            source TEXT
        );
        CREATE TABLE IF NOT EXISTS bp_readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT,
            systolic INTEGER NOT NULL,
            diastolic INTEGER NOT NULL,
            pulse INTEGER,
            notes TEXT
        );
        CREATE TABLE IF NOT EXISTS medications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            name TEXT NOT NULL,
            dosage TEXT,
            schedule TEXT
        );
        CREATE TABLE IF NOT EXISTS medication_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            medication_id INTEGER,
            name TEXT NOT NULL,
            dosage TEXT,
            date TEXT NOT NULL,
            time TEXT NOT NULL,
            notes TEXT
        );
        CREATE TABLE IF NOT EXISTS sleep_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            bedtime TEXT,
            wake_time TEXT,
            duration_hours REAL NOT NULL,
            quality TEXT,
            notes TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_diary_person_date ON diary_entries(person, date);
        CREATE INDEX IF NOT EXISTS idx_exercise_person_date ON exercise_entries(person, date);
        CREATE INDEX IF NOT EXISTS idx_plan_person_date ON planned_meals(person, date);
        CREATE INDEX IF NOT EXISTS idx_bp_person_date ON bp_readings(person, date);
        CREATE INDEX IF NOT EXISTS idx_medlog_person_date ON medication_log(person, date);
        CREATE INDEX IF NOT EXISTS idx_sleep_person_date ON sleep_entries(person, date);
        CREATE TABLE IF NOT EXISTS health_synopsis (
            person TEXT PRIMARY KEY,
            generated_date TEXT NOT NULL,
            period_start TEXT NOT NULL,
            period_end TEXT NOT NULL,
            going_well TEXT,
            needs_attention TEXT
        );
        CREATE TABLE IF NOT EXISTS workout_suggestion (
            person TEXT PRIMARY KEY,
            generated_date TEXT NOT NULL,
            week_start TEXT NOT NULL,
            days TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS planned_exercises (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT,
            activity TEXT NOT NULL,
            duration_min REAL,
            notes TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_planned_ex_person_date ON planned_exercises(person, date);
        CREATE TABLE IF NOT EXISTS earned_badges (
            person TEXT NOT NULL,
            badge_id TEXT NOT NULL,
            earned_date TEXT NOT NULL,
            PRIMARY KEY (person, badge_id)
        );
        """
    )
    # additive migrations for columns introduced after the initial release;
    # ALTER TABLE ADD COLUMN errors if the column already exists, so probe first.
    def add_column_if_missing(table, column, decl):
        cols = [r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")

    for table in ("custom_foods", "diary_entries", "food_cache", "planned_meals"):
        for col in ("sodium", "sugar", "fiber", *EXTRA_NUTRIENTS):
            add_column_if_missing(table, col, "REAL NOT NULL DEFAULT 0")
    add_column_if_missing("goals", "sodium", "REAL")
    add_column_if_missing("goals", "water_oz", "REAL")
    for col in EXTRA_NUTRIENTS:
        add_column_if_missing("goals", col, "REAL")
    for meal in MEALS:
        add_column_if_missing("goals", f"{meal}_cal", "REAL")
    add_column_if_missing("planned_meals", "ingredients", "TEXT")
    add_column_if_missing("planned_meals", "instructions", "TEXT")
    add_column_if_missing("goals", "height_in", "REAL")
    add_column_if_missing("goals", "age", "INTEGER")
    add_column_if_missing("goals", "equipment", "TEXT")
    add_column_if_missing("goals", "workout_time", "TEXT")
    add_column_if_missing("goals", "conditions", "TEXT")
    add_column_if_missing("weight_entries", "photo_filename", "TEXT")
    conn.commit()
    conn.close()
    os.makedirs(PHOTOS_DIR, exist_ok=True)


def safe_name(name):
    return name if name and NAME_RE.match(name) else None


def num(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _ha_add_shopping_item(item_text):
    url = f"{HA_URL}/api/services/todo/add_item"
    body = json.dumps({"entity_id": "todo.shopping_list", "item": item_text}).encode()
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        resp.read()


def _ha_get_active_shopping_items():
    """Summaries of shopping-list items not yet checked off. Checked-off items
    don't count as 'already there' -- he bought and used it, a new plan cycle
    should be free to ask for it again."""
    url = f"{HA_URL}/api/services/todo/get_items?return_response"
    body = json.dumps({"entity_id": "todo.shopping_list"}).encode()
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Bearer {HA_TOKEN}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        data = json.loads(resp.read())
    items = data.get("service_response", {}).get("todo.shopping_list", {}).get("items", [])
    return [it["summary"] for it in items if it.get("status") != "completed"]


def _normalize_shopping_label(text):
    # Our own generated labels are "Name (Brand) xN" -- strip the count suffix
    # then a trailing brand parenthetical, so "Chicken breast (Tyson) x2" and
    # a plain "Chicken breast" someone typed by hand are recognized as the same item.
    t = re.sub(r"\s*x\d+\s*$", "", text, flags=re.IGNORECASE)
    t = re.sub(r"\s*\([^)]*\)\s*$", "", t)
    return t.strip().lower()


MEAL_PLAN_TOOL = {
    "name": "propose_meal_plan",
    "description": (
        "Propose a concrete meal plan once the conversation has enough context "
        "(how many days, which meals, any health/dietary constraints, preferences). "
        "Use short, specific, realistic dish names a home cook can make -- do NOT "
        "include calorie or nutrition numbers, the app looks up real nutrition data "
        "separately for each dish."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "summary": {"type": "string", "description": "One short sentence describing this plan"},
            "days": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "day_offset": {"type": "integer", "description": "0 = first day of the plan, 1 = second day, etc."},
                        "meal": {"type": "string", "enum": list(MEALS)},
                        "dish": {"type": "string", "description": "Short, specific dish name, 3-8 words"},
                        "ingredients": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": (
                                "The actual grocery items needed for this dish, 2-6 of them -- "
                                "these are what get pushed to the shopping list, not the dish "
                                "name, so they must be things a person can put in a cart. Each "
                                "one should carry whatever dietary qualifier actually matters "
                                "for this person's health conditions or preferences (e.g. 'low "
                                "sodium wheat bread', 'unsalted butter', 'low-fat cottage "
                                "cheese') rather than a bare generic term."
                            ),
                        },
                    },
                    "required": ["day_offset", "meal", "dish", "ingredients"],
                },
            },
        },
        "required": ["summary", "days"],
    },
}

GET_PLANNED_TOOL = {
    "name": "get_planned_meals",
    "description": (
        "Look up what meals are already planned for this person in a date range, so "
        "you don't suggest duplicates and can see what's already decided before "
        "proposing anything new."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "start_date": {"type": "string", "description": "YYYY-MM-DD"},
            "end_date": {"type": "string", "description": "YYYY-MM-DD"},
        },
        "required": ["start_date", "end_date"],
    },
}

GET_SHOPPING_TOOL = {
    "name": "get_shopping_list",
    "description": (
        "Look up what's currently on this person's shopping list (not yet checked "
        "off), so you can plan around ingredients already being bought and avoid "
        "redundant suggestions."
    ),
    "input_schema": {"type": "object", "properties": {}},
}

MEAL_PLAN_CHAT_TOOLS = [MEAL_PLAN_TOOL, GET_PLANNED_TOOL, GET_SHOPPING_TOOL]

PARSE_MEAL_TOOL = {
    "name": "parse_food_items",
    "description": (
        "Break a free-text meal description into individual food items, each with "
        "a realistic household portion. Use plain food names a nutrition database "
        "would recognize (e.g. 'cheerios cereal', 'whole milk') and common portion "
        "units (cup, bowl, slice, tbsp, oz, piece, serving). Do NOT include calorie "
        "or nutrition numbers -- the app looks up real nutrition data separately "
        "for each item."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "food_name": {"type": "string"},
                        "quantity": {"type": "number", "description": "e.g. 1, 0.5, 2"},
                        "unit": {"type": "string", "description": "e.g. cup, bowl, slice, tbsp, oz, piece, serving"},
                    },
                    "required": ["food_name", "quantity", "unit"],
                },
            },
        },
        "required": ["items"],
    },
}

# Units the app can convert to grams directly, no lookup or estimate needed.
DIRECT_UNIT_GRAMS = {
    "g": 1, "gram": 1, "grams": 1,
    "oz": 28.3495, "ounce": 28.3495, "ounces": 28.3495,
    "lb": 453.592, "lbs": 453.592, "pound": 453.592, "pounds": 453.592,
}

# Loose per-unit sanity ceilings, grams per single count -- a backstop against a
# bad model estimate (e.g. "450g" for one bowl of cereal), not a real density
# model. Only applied to the last-resort estimated path below; USDA's own
# portion weights and the direct-unit conversions above are trusted as-is.
UNIT_GRAM_CAPS = {
    "tsp": 10, "teaspoon": 10, "teaspoons": 10,
    "tbsp": 20, "tablespoon": 20, "tablespoons": 20,
    "slice": 60, "slices": 60,
    "piece": 250, "pieces": 250,
    "cup": 300, "cups": 300, "bowl": 300, "bowls": 300, "glass": 350, "glasses": 350,
}
DEFAULT_UNIT_GRAM_CAP = 400


def _get_planned_meals_for_range(person, start, end):
    conn = get_db()
    rows = conn.execute(
        "SELECT date, meal, name, brand FROM planned_meals "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, meal",
        (person, start, end),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _classify_bp(sys_, dia):
    """Mirrors classifyBP() in static/index.html -- keep the two in sync."""
    if sys_ >= 180 or dia >= 120:
        return "Hypertensive Crisis"
    if sys_ >= 140 or dia >= 90:
        return "Hypertension Stage 2"
    if sys_ >= 130 or dia >= 80:
        return "Hypertension Stage 1"
    if sys_ >= 120 and dia < 80:
        return "Elevated"
    if sys_ < 90 or dia < 60:
        return "Low"
    return "Normal"


def _build_synopsis_stats_text(person, start, today, goals):
    conn = get_db()
    diary_rows = conn.execute(
        "SELECT date, calories, protein, carbs, fat, sodium FROM diary_entries "
        "WHERE person=? AND date>=? AND date<=?", (person, start, today),
    ).fetchall()
    by_day = {}
    for r in diary_rows:
        d = by_day.setdefault(r["date"], {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "sodium": 0})
        for k in ("calories", "protein", "carbs", "fat", "sodium"):
            d[k] += r[k] or 0
    logged_days = len(by_day)
    def avg(key):
        return sum(d[key] for d in by_day.values()) / logged_days if logged_days else 0
    today_totals = by_day.get(today, {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "sodium": 0})

    weight_rows = conn.execute(
        "SELECT date, lb FROM weight_entries WHERE person=? AND date>=? AND date<=? ORDER BY date",
        (person, start, today),
    ).fetchall()
    latest_weight = weight_rows[-1]["lb"] if weight_rows else None
    weight_change = (weight_rows[-1]["lb"] - weight_rows[0]["lb"]) if len(weight_rows) > 1 else None

    exercise_rows = conn.execute(
        "SELECT date, calories_burned FROM exercise_entries WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    exercise_days = len({r["date"] for r in exercise_rows})
    exercise_total = sum(r["calories_burned"] or 0 for r in exercise_rows)

    water_rows = conn.execute(
        "SELECT date, oz FROM water_entries WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    water_avg = sum(r["oz"] for r in water_rows) / len(water_rows) if water_rows else 0

    bp_rows = conn.execute(
        "SELECT date, systolic, diastolic FROM bp_readings WHERE person=? AND date>=? AND date<=? ORDER BY date",
        (person, start, today),
    ).fetchall()

    sleep_rows = conn.execute(
        "SELECT date, duration_hours FROM sleep_entries WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    sleep_avg = sum(r["duration_hours"] for r in sleep_rows) / len(sleep_rows) if sleep_rows else 0

    med_days = len({r["date"] for r in conn.execute(
        "SELECT DISTINCT date FROM medication_log WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()})
    conn.close()

    lines = [f"Period: {start} to {today} (7 days)", f"Days with food logged: {logged_days}/7"]
    if logged_days:
        lines.append(f"Average daily calories: {avg('calories'):.0f}"
                      + (f" (goal {goals['calories']:.0f})" if goals.get("calories") else ""))
        lines.append(f"Average daily protein: {avg('protein'):.0f}g"
                      + (f" (goal {goals['protein']:.0f}g)" if goals.get("protein") else ""))
        lines.append(f"Average daily sodium: {avg('sodium'):.0f}mg"
                      + (f" (goal {goals['sodium']:.0f}mg)" if goals.get("sodium") else ""))
    lines.append(f"Today's calories so far: {today_totals['calories']:.0f}")
    lines.append(f"Today's sodium so far: {today_totals['sodium']:.0f}mg"
                  + (f" (goal {goals['sodium']:.0f}mg)" if goals.get("sodium") else ""))
    if latest_weight is not None:
        change_note = f", changed {weight_change:+.1f} lb over the period" if weight_change is not None else ""
        lines.append(f"Latest weight: {latest_weight:.1f} lb{change_note}")
        height_in = goals.get("height_in") or 0
        if height_in:
            bmi = 703 * latest_weight / (height_in * height_in)
            lines.append(f"Current BMI: {bmi:.1f}")
    lines.append(f"Exercise: active on {exercise_days}/7 days, {exercise_total:.0f} kcal burned total")
    if water_rows:
        lines.append(f"Average daily water: {water_avg:.0f} oz"
                      + (f" (goal {goals['water_oz']:.0f} oz)" if goals.get("water_oz") else ""))
    if bp_rows:
        bp_desc = "; ".join(f"{r['date']}: {r['systolic']}/{r['diastolic']} ({_classify_bp(r['systolic'], r['diastolic'])})" for r in bp_rows)
        lines.append(f"Blood pressure readings this period: {bp_desc}")
    if sleep_rows:
        lines.append(f"Average sleep: {sleep_avg:.1f} hours/night across {len(sleep_rows)} night(s) logged")
    if med_days:
        lines.append(f"Medication doses logged on {med_days}/7 days")
    return "\n".join(lines)


def _ollama_generate_synopsis(stats_text, timeout=45):
    prompt = (
        "You are a friendly, encouraging health coach reviewing someone's own tracked "
        "data from the last 7 days. Use ONLY the numbers given below -- never invent "
        "numbers or values not present here, and never give medical diagnoses, medication "
        "advice, or treatment recommendations.\n\n"
        f"Data:\n{stats_text}\n\n"
        "Respond in exactly this format and nothing else:\n"
        "GOING WELL\n"
        "(2 to 4 short bullets, one per line, plain text, no numbering or dashes, "
        "each under 20 words, specific and using the numbers above)\n"
        "NEEDS ATTENTION\n"
        "(2 to 4 short bullets, one per line, plain text, no numbering or dashes, "
        "each under 20 words, specific and using the numbers above)"
    )
    url = f"{OLLAMA_URL}/api/generate"
    body = json.dumps({"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "think": False}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    text = data.get("response", "")
    upper = text.upper()
    g_idx = upper.find("GOING WELL")
    n_idx = upper.find("NEEDS ATTENTION")
    if g_idx == -1 or n_idx == -1 or n_idx < g_idx:
        return [], []

    def clean(block, cap=4):
        out = []
        for line in block.splitlines():
            line = line.strip(" -*\t•:")
            line = re.sub(r"^\d+[.)]\s*", "", line).strip()
            if line:
                out.append(line)
        return out[:cap]

    going_well = clean(text[g_idx + len("GOING WELL"):n_idx])
    needs_attention = clean(text[n_idx + len("NEEDS ATTENTION"):])
    return going_well, needs_attention


WORKOUT_DAYS = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]

BADGES = [
    {"id": "first_log", "label": "First Log", "desc": "Log your first meal"},
    {"id": "first_workout", "label": "First Workout", "desc": "Log your first workout"},
    {"id": "streak_7_food", "label": "7-Day Streak", "desc": "Log food 7 days in a row"},
    {"id": "streak_30_food", "label": "30-Day Streak", "desc": "Log food 30 days in a row"},
    {"id": "streak_7_exercise", "label": "Workout Week", "desc": "Log a workout 7 days in a row"},
    {"id": "week_3_workouts", "label": "Triple Threat", "desc": "Log 3 workouts in one week"},
    {"id": "weigh_in_10", "label": "Consistent Tracker", "desc": "Log 10 weigh-ins"},
    {"id": "goal_hit_streak_3", "label": "On Target", "desc": "Hit your calorie goal 3 days running"},
]


def _current_streak(dates_set, today_str):
    """Consecutive days ending today, or ending yesterday if today hasn't been
    logged yet -- so the streak doesn't look broken before the day is even over."""
    today = datetime.date.fromisoformat(today_str)
    d = today if today_str in dates_set else today - datetime.timedelta(days=1)
    streak = 0
    while d.isoformat() in dates_set:
        streak += 1
        d -= datetime.timedelta(days=1)
    return streak


def _build_coach_profile_text(person, goals):
    """The 'see the whole person' profile for the workout coach -- not just
    recent exercise, but weight/BMI trend, BP, sleep, medication adherence,
    food-logging consistency, and a week-by-week exercise breakdown so a real
    coach-style call (progress the load, or don't) is actually possible."""
    conn = get_db()
    today = datetime.date.today()
    window_start = (today - datetime.timedelta(days=27)).isoformat()

    weight_rows = conn.execute(
        "SELECT date, lb FROM weight_entries WHERE person=? AND date>=? ORDER BY date",
        (person, window_start),
    ).fetchall()
    exercise_rows = conn.execute(
        "SELECT date, activity, duration_min FROM exercise_entries WHERE person=? AND date>=? ORDER BY date",
        (person, window_start),
    ).fetchall()
    bp_rows = conn.execute(
        "SELECT date, systolic, diastolic FROM bp_readings WHERE person=? AND date>=? ORDER BY date",
        (person, window_start),
    ).fetchall()
    sleep_rows = conn.execute(
        "SELECT duration_hours FROM sleep_entries WHERE person=? AND date>=?", (person, window_start),
    ).fetchall()
    diary_rows = conn.execute(
        "SELECT date, calories, protein, sodium FROM diary_entries WHERE person=? AND date>=?",
        (person, window_start),
    ).fetchall()
    med_count = conn.execute("SELECT COUNT(*) c FROM medications WHERE person=?", (person,)).fetchone()["c"]
    med_days = len({r["date"] for r in conn.execute(
        "SELECT date FROM medication_log WHERE person=? AND date>=?", (person, window_start)).fetchall()})
    conn.close()

    lines = []
    age = goals.get("age") or 0
    lines.append(f"Age: {age:.0f}" if age else "Age: not given")

    if weight_rows:
        latest_weight = weight_rows[-1]["lb"]
        change_note = ""
        if len(weight_rows) > 1:
            delta = weight_rows[-1]["lb"] - weight_rows[0]["lb"]
            change_note = f" ({delta:+.1f} lb over the last {len(weight_rows)} logged entries, ~4 weeks)"
        lines.append(f"Latest weight: {latest_weight:.1f} lb{change_note}")
        height_in = goals.get("height_in") or 0
        if height_in:
            bmi_now = 703 * latest_weight / (height_in * height_in)
            bmi_note = ""
            if len(weight_rows) > 1:
                bmi_then = 703 * weight_rows[0]["lb"] / (height_in * height_in)
                bmi_note = f" (was {bmi_then:.1f} ~4 weeks ago)"
            lines.append(f"Current BMI: {bmi_now:.1f}{bmi_note}")
    else:
        lines.append("No weight logged in the last 4 weeks")

    conditions = (goals.get("conditions") or "").strip()
    lines.append(f"Health conditions: {conditions}" if conditions else "Health conditions: none on file")
    equipment = (goals.get("equipment") or "").strip()
    lines.append(f"Equipment available at home: {equipment}" if equipment
                 else "Equipment available at home: not specified, assume bodyweight-only")
    lines.append(f"Preferred daily workout start time: {_workout_start_time(goals)}")

    if bp_rows:
        latest = bp_rows[-1]
        lines.append(
            f"Latest blood pressure: {latest['systolic']}/{latest['diastolic']} "
            f"({_classify_bp(latest['systolic'], latest['diastolic'])}), "
            f"{len(bp_rows)} reading(s) logged in the last 4 weeks"
        )
    else:
        lines.append("No blood pressure readings in the last 4 weeks")

    if sleep_rows:
        avg_sleep = sum(r["duration_hours"] for r in sleep_rows) / len(sleep_rows)
        lines.append(f"Average sleep: {avg_sleep:.1f} hours/night across {len(sleep_rows)} night(s) logged")

    if med_count:
        lines.append(f"Medications on file: {med_count}, doses logged on {med_days}/28 days")

    logged_days = len({r["date"] for r in diary_rows})
    if logged_days:
        by_day = {}
        for r in diary_rows:
            d = by_day.setdefault(r["date"], {"calories": 0, "protein": 0, "sodium": 0})
            for k in ("calories", "protein", "sodium"):
                d[k] += r[k] or 0
        avg_cal = sum(d["calories"] for d in by_day.values()) / logged_days
        avg_pro = sum(d["protein"] for d in by_day.values()) / logged_days
        goal_note = f" (goal {goals['calories']:.0f})" if goals.get("calories") else ""
        lines.append(
            f"Food logging: {logged_days}/28 days logged, avg {avg_cal:.0f} kcal{goal_note}, "
            f"avg {avg_pro:.0f}g protein"
        )
    else:
        lines.append("Food logging: nothing logged in the last 4 weeks")

    if exercise_rows:
        weeks = {}
        for r in exercise_rows:
            week_start = (datetime.date.fromisoformat(r["date"])
                          - datetime.timedelta(days=datetime.date.fromisoformat(r["date"]).weekday()))
            w = weeks.setdefault(week_start.isoformat(), {})
            a = w.setdefault(r["activity"], {"count": 0, "total_min": 0})
            a["count"] += 1
            a["total_min"] += r["duration_min"] or 0
        week_lines = []
        for week_start in sorted(weeks):
            acts = weeks[week_start]
            desc = "; ".join(f"{name} x{a['count']}, avg {a['total_min']/a['count']:.0f} min"
                              for name, a in acts.items())
            week_lines.append(f"  Week of {week_start}: {desc}")
        lines.append("Exercise history, oldest to most recent week (use this to judge whether to "
                      "hold, increase, or ease the load -- this is the whole point of asking):")
        lines.extend(week_lines)
    else:
        lines.append("Exercise history: nothing logged in the last 4 weeks -- treat as sedentary/starting fresh")
    return "\n".join(lines)


def _workout_start_time(goals):
    t = (goals.get("workout_time") or "").strip()
    return t if re.match(r"^\d{2}:\d{2}$", t) else "09:00"


def _schedule_day_segments(segments, start_time):
    """Chains segment durations into real clock times from start_time. Times
    are always computed here, never trusted from the model -- same rule as
    every other number in this app (the model suggests content, the app does
    the math)."""
    h, m = (int(x) for x in start_time.split(":"))
    cursor = h * 60 + m
    out = []
    for seg in segments:
        hh, mm = divmod(int(cursor) % (24 * 60), 60)
        out.append({"time": f"{hh:02d}:{mm:02d}", "activity": seg["activity"], "duration_min": seg["duration_min"]})
        cursor += seg["duration_min"]
    return out


def _claude_generate_workout_plan(stats_text, timeout=90):
    prompt = (
        "You are an experienced personal trainer and health coach, building this "
        "person's workout schedule for the coming week. You're given their whole "
        "recent picture below -- weight/BMI trend, blood pressure, sleep, "
        "medication adherence, food-logging consistency, and a week-by-week "
        "exercise history -- specifically so you can make a real coaching "
        "judgment call, not just repeat last week's plan. Use ONLY the numbers "
        "given below -- never invent numbers not present here, and never give "
        "medical diagnoses, medical clearance, or treatment advice. Do not state "
        "or estimate calories burned -- the app computes that separately once a "
        "workout is actually logged.\n\n"
        "How to actually coach this, not just template it:\n"
        "- If the exercise history shows the same activity/duration held steady "
        "for 1-2+ weeks with no missed sessions, progress it -- a modest step up "
        "in duration (e.g. +5 min) or a slightly harder variant, not a huge jump.\n"
        "- If sessions were missed, duration dropped, or this is the first week "
        "with real data, hold steady or ease back rather than pushing harder.\n"
        "- Weigh their listed health conditions, BP trend, sleep, and BMI trend "
        "together, not just exercise history in isolation -- e.g. rising BP or "
        "poor sleep is a reason to keep intensity conservative even if exercise "
        "history alone would suggest progressing.\n"
        "- Favor their available equipment when it fits the exercise, use "
        "lower-impact options and gradual starts if age/BMI/conditions indicate "
        "elevated risk, and include at least 1-2 full rest days across the week.\n"
        "- For each active day, break the session into short segments in order "
        "-- a brief warm-up/stretch, the main activity, a brief cooldown -- so "
        "it reads like a schedule starting at their preferred time. Give only "
        "each segment's duration, never a clock time -- the app computes the "
        "actual schedule from the start time and these durations.\n\n"
        f"Data:\n{stats_text}\n\n"
        "Respond in exactly this format and nothing else: each of the 7 days (Monday through "
        "Sunday, in order) as its own line-starting heading, followed by either the single word "
        "'Rest' on its own line, or 2-4 lines of '<segment name> - <duration minutes>':\n"
        + "\n".join(f"{d}\n<segments or Rest>" for d in WORKOUT_DAYS)
    )
    url = f"{ANTHROPIC_BASE_URL}/v1/messages"
    body = json.dumps({
        "model": ANTHROPIC_MODEL, "max_tokens": 1500,
        "messages": [{"role": "user", "content": prompt}],
    }).encode()
    req = urllib.request.Request(
        url, data=body, method="POST",
        headers={
            "Content-Type": "application/json",
            "x-api-key": ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    text = "\n".join(b["text"] for b in data.get("content", []) if b.get("type") == "text")

    # Split on day-name headings to get each day's raw block of lines.
    positions = []
    for day in WORKOUT_DAYS:
        m = re.search(rf"^\s*{day}\s*$", text, re.IGNORECASE | re.MULTILINE)
        if m:
            positions.append((day, m.end()))
    positions.sort(key=lambda p: p[1])

    blocks = {}
    for i, (day, end) in enumerate(positions):
        stop = positions[i + 1][1] - len(positions[i + 1][0]) if i + 1 < len(positions) else len(text)
        blocks[day] = text[end:stop]

    days = []
    for day in WORKOUT_DAYS:
        block = blocks.get(day, "")
        segments = []
        for line in block.splitlines():
            line = line.strip(" -\t*")
            if not line or line.lower() == "rest":
                continue
            parts = [p.strip() for p in line.rsplit("-", 1)]
            if len(parts) != 2:
                continue
            dur_match = re.search(r"\d+", parts[1])
            if not dur_match:
                continue
            segments.append({"activity": parts[0].strip(" -"), "duration_min": int(dur_match.group())})
        days.append({"day": day.title(), "segments": segments})
    return days


def _anthropic_tools_to_ollama(tools):
    return [
        {"type": "function", "function": {
            "name": t["name"], "description": t.get("description", ""),
            "parameters": t.get("input_schema", {"type": "object", "properties": {}}),
        }}
        for t in (tools or [])
    ]


def _anthropic_messages_to_ollama(messages, system):
    out = [{"role": "system", "content": system}] if system else []
    for m in messages:
        role, content = m["role"], m["content"]
        if isinstance(content, str):
            out.append({"role": role, "content": content})
            continue
        text_parts, tool_calls, tool_results = [], [], []
        for block in content:
            btype = block.get("type")
            if btype == "text":
                text_parts.append(block["text"])
            elif btype == "tool_use":
                tool_calls.append({"function": {"name": block["name"], "arguments": block.get("input", {})}})
            elif btype == "tool_result":
                tool_results.append(block.get("content", ""))
        if tool_results:
            for r in tool_results:
                out.append({"role": "tool", "content": r if isinstance(r, str) else json.dumps(r)})
        else:
            entry = {"role": role, "content": "\n".join(text_parts)}
            if tool_calls:
                entry["tool_calls"] = tool_calls
            out.append(entry)
    return out


def _ollama_chat(messages, system=None, tools=None, timeout=90):
    """Local model backing the meal-planner chat, in the same Anthropic-style
    {"content": [blocks]} shape the chat loop and its persisted message
    history already use, so the rest of h_post_plan_chat and the frontend's
    stored mealChatHistory don't need to change. Ollama tool calls carry no
    id, so we mint one here purely so this app's existing tool_use_id/
    tool_result matching keeps working unchanged."""
    ollama_messages = _anthropic_messages_to_ollama(messages, system)
    body = {"model": OLLAMA_MODEL, "messages": ollama_messages, "stream": False, "think": False}
    if tools:
        body["tools"] = _anthropic_tools_to_ollama(tools)
    url = f"{OLLAMA_URL}/api/chat"
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                  headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    msg = data.get("message", {})
    content = []
    if msg.get("content"):
        content.append({"type": "text", "text": msg["content"]})
    for tc in (msg.get("tool_calls") or []):
        fn = tc.get("function", {})
        content.append({
            "type": "tool_use", "id": f"local_{uuid.uuid4().hex[:12]}",
            "name": fn.get("name"), "input": fn.get("arguments") or {},
        })
    return {"content": content}


def _ollama_generate_lines(prompt, timeout=20):
    """Local LLM host (see OLLAMA_URL), typically a GPU box on the LAN.
    Used ONLY for creative dish-name ideas -- every nutrition number shown to
    the user still comes from USDA/OFF, never from the model, since a small local
    model has no business inventing calorie counts for a health tracker."""
    url = f"{OLLAMA_URL}/api/generate"
    body = json.dumps({"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "think": False}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    text = data.get("response", "")
    lines = [l.strip(" -*\t•") for l in text.splitlines()]
    return [l for l in lines if l]


# Whole fresh produce a person buys as one piece, never fewer -- extend this
# list if another one comes up (garlic cloves, lemon wedges, etc. all hit the
# same problem). Kept as a plain list, not an AI call: two live trials of
# asking the local model to do this same judgment gave two different wrong
# answers (once it stripped every line's count, once it edited the wrong line
# entirely) -- not safe to point at a real shopping list. A fixed list is
# less clever but actually correct every time.
WHOLE_PRODUCE_ITEMS = [
    "avocado", "onion", "garlic", "lemon", "lime", "tomato", "bell pepper",
    "cucumber", "apple", "banana", "orange", "potato",
]

_PRODUCE_PORTION_RE = re.compile(
    r"\b(slice|sliced|wedge|piece|mashed|diced|chopped|minced|cubed?|"
    r"grated|shredded|half|quarter)\b"
)
_PRODUCE_WEIGHT_RE = re.compile(r"^\s*\d+(\.\d+)?\s*(g|gram|grams|oz|ounce|ounces)\b")
_PRODUCE_FRACTION_RE = re.compile(r"^\s*\d+/\d+\s")


def _simplify_produce_line(name):
    """'50g mashed avocado' or '1/4 avocado, sliced' names a per-serving
    fraction of a whole piece of produce, not a real shopping quantity -- an
    avocado is bought whole regardless of how many sandwiches used a slice of
    it (a real case: someone hand-editing 'Avocado slice x5' down to plain
    'Avocado' after every push). Returns the plain produce name to
    substitute, or None to leave the line untouched -- e.g. a bare '2
    avocados' with no portion wording is already a real shopping quantity."""
    low = name.lower()
    for produce in WHOLE_PRODUCE_ITEMS:
        if produce not in low:
            continue
        if re.fullmatch(rf"(\d+\s+)?{re.escape(produce)}s?", low.strip()):
            return None
        if (
            _PRODUCE_PORTION_RE.search(low)
            or _PRODUCE_WEIGHT_RE.match(low)
            or _PRODUCE_FRACTION_RE.match(low)
        ):
            return produce.title()
    return None


# A tablespoon/teaspoon measurement is a fraction of a bottle or jar someone
# already buys whole -- nobody shops for "1 tablespoon of ranch dressing",
# they check if they have the bottle. Unlike whole produce this doesn't need
# a per-item word list at all: the unit itself is the tell, since virtually
# everything measured in spoonfuls for a home recipe (condiments, spreads,
# oils, sauces, honey/syrup) is bought as one container regardless of how
# many spoonfuls a recipe uses. Deliberately NOT extended to "cup" -- a cup
# is ambiguous (a cup of milk is poured from a jug, but a cup of yogurt is
# often literally one purchased single-serve container), so leave cup-based
# lines alone rather than guess wrong.
_SPOON_UNIT_RE = re.compile(
    r"^\s*\d+(\.\d+|\s*/\s*\d+)?\s*(tablespoons?|tbsp\.?|teaspoons?|tsp\.?)\s+(of\s+)?",
    re.IGNORECASE,
)


def _simplify_spoon_measured_line(name):
    """'1 tablespoon low-fat ranch dressing' -> 'Low-fat ranch dressing'.
    Returns None (line untouched) if it doesn't start with a tablespoon/
    teaspoon quantity, or if stripping that prefix leaves nothing."""
    m = _SPOON_UNIT_RE.match(name)
    if not m:
        return None
    rest = name[m.end():].strip(" ,")
    if not rest:
        return None
    return rest[0].upper() + rest[1:]


def _simplify_shopping_line(name):
    """Dispatches to whichever line-simplification rule applies (whole
    produce, then spoon-measured condiments), or None if neither does."""
    return _simplify_produce_line(name) or _simplify_spoon_measured_line(name)


def _ollama_generate_recipe(dish, timeout=25):
    """Home-cook-level ingredients + prep steps for a planned meal. Same
    accuracy stance as dish ideas above -- this is for 'how do I make this',
    not a nutrition source, so the local model is fine here."""
    prompt = (
        f'Give a simple home-cook recipe for "{dish}". '
        "Respond in exactly this format and nothing else:\n"
        "INGREDIENTS\n"
        "(2 to 6 ingredients, one per line, plain text, no numbering or dashes)\n"
        "INSTRUCTIONS\n"
        "(3 to 6 short steps, one per line, plain text, no numbering or dashes)"
    )
    url = f"{OLLAMA_URL}/api/generate"
    body = json.dumps({"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "think": False}).encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    text = data.get("response", "")
    upper = text.upper()
    i_idx = upper.find("INGREDIENTS")
    s_idx = upper.find("INSTRUCTIONS")
    if i_idx == -1 or s_idx == -1 or s_idx < i_idx:
        return [], []

    def clean(block, max_len, cap):
        out = []
        for line in block.splitlines():
            line = line.strip(" -*\t•:")
            line = re.sub(r"^\d+[.)]\s*", "", line).strip()
            if line and len(line) < max_len:
                out.append(line)
        return out[:cap]

    ingredients = clean(text[i_idx + len("INGREDIENTS"):s_idx], 60, 6)
    instructions = clean(text[s_idx + len("INSTRUCTIONS"):], 200, 8)
    return ingredients, instructions


def _ollama_parse_meal_text(text, timeout=30):
    """Breaks free text like 'a bowl of cereal with milk' into individual food
    items + household portions. Same non-negotiable rule as everywhere else in
    this app: the model never sees or returns a nutrition number -- it only
    names items and portions, which get resolved to real USDA/OFF data below."""
    system = (
        "Break the user's meal description into individual food items, each with "
        "a realistic household portion (quantity + unit). Always call "
        "parse_food_items with the result."
    )
    messages = [{"role": "user", "content": [{"type": "text", "text": text}]}]
    result = _ollama_chat(messages, system=system, tools=[PARSE_MEAL_TOOL], timeout=timeout)
    for block in result.get("content", []):
        if block.get("type") == "tool_use" and block.get("name") == "parse_food_items":
            return block.get("input", {}).get("items", []) or []
    return []


def _usda_food_detail(fdc_id, timeout=6):
    if not fdc_id:
        return None
    try:
        url = f"https://api.nal.usda.gov/fdc/v1/food/{fdc_id}?api_key={USDA_API_KEY}"
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return json.loads(resp.read())
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None


def _resolve_portion_grams(fdc_id, food_name, unit, quantity):
    """Converts a parsed quantity+unit into grams, most-accurate source first:
    a direct unit (oz/g/lb) needs no lookup; a household measure (cup, bowl,
    slice...) is matched against USDA's own per-food portion weights when that
    food has them; only when neither applies does the local model estimate a
    gram weight -- flagged 'estimated' so the UI can be upfront about it, same
    fail-soft-with-a-note convention as the rest of this app."""
    unit_key = (unit or "").strip().lower()
    if unit_key in DIRECT_UNIT_GRAMS:
        return quantity * DIRECT_UNIT_GRAMS[unit_key], "exact"

    detail = _usda_food_detail(fdc_id)
    if detail:
        for p in detail.get("foodPortions", []) or []:
            desc = f"{p.get('modifier','')} {(p.get('measureUnit') or {}).get('name','')}".strip().lower()
            if unit_key and p.get("gramWeight") and (unit_key in desc or desc in unit_key):
                return quantity * p["gramWeight"], "usda_portion"

    try:
        lines = _ollama_generate_lines(
            f"How many grams is {quantity} {unit} of {food_name}? "
            "Reply with ONLY the number of grams, nothing else."
        )
        for line in lines:
            m = re.search(r"[\d.]+", line)
            if m:
                grams = float(m.group())  # prompt already asked for the total, not per-unit
                cap = quantity * UNIT_GRAM_CAPS.get(unit_key, DEFAULT_UNIT_GRAM_CAP)
                return min(grams, cap), "estimated"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
        pass
    return quantity * 100, "estimated"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    # ---------- response helpers ----------
    def _json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, msg, status=400):
        self._json({"error": msg}, status)

    def _file(self, path, content_type):
        try:
            with open(path, "rb") as f:
                body = f.read()
        except OSError:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw)

    # ---------- routing ----------
    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
        elif path == "/zxing.min.js":
            self._file(os.path.join(STATIC_DIR, "zxing.min.js"), "application/javascript")
        elif path == "/api/people":
            self.h_get_people()
        elif path == "/api/weight":
            self.h_get_weight(qs)
        elif path == "/api/weight-photo":
            self.h_get_weight_photo(qs)
        elif path == "/api/goals":
            self.h_get_goals(qs)
        elif path == "/api/custom-foods":
            self.h_get_custom_foods(qs)
        elif path == "/api/diary":
            self.h_get_diary(qs)
        elif path == "/api/diary-summary":
            self.h_get_diary_summary(qs)
        elif path == "/api/recent-foods":
            self.h_get_recent_foods(qs)
        elif path == "/api/plan":
            self.h_get_plan(qs)
        elif path == "/api/water":
            self.h_get_water(qs)
        elif path == "/api/exercise":
            self.h_get_exercise(qs)
        elif path == "/api/exercise-summary":
            self.h_get_exercise_summary(qs)
        elif path == "/api/planned-exercise":
            self.h_get_planned_exercise(qs)
        elif path == "/api/bp":
            self.h_get_bp(qs)
        elif path == "/api/medications":
            self.h_get_medications(qs)
        elif path == "/api/medication-log":
            self.h_get_medication_log(qs)
        elif path == "/api/sleep":
            self.h_get_sleep(qs)
        elif path == "/api/health-synopsis":
            self.h_get_health_synopsis(qs)
        elif path == "/api/workout-suggestion":
            self.h_get_workout_suggestion(qs)
        elif path == "/api/badges":
            self.h_get_badges(qs)
        elif path == "/api/food-search":
            self.h_food_search(qs)
        elif path.startswith("/api/barcode/"):
            self.h_barcode(path.rsplit("/", 1)[-1])
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._body_json()
        except json.JSONDecodeError:
            self._error("bad json")
            return

        if path == "/api/people":
            self.h_post_person(body)
        elif path == "/api/weight":
            self.h_post_weight(body)
        elif path == "/api/weight-photo":
            self.h_post_weight_photo(body)
        elif path == "/api/goals":
            self.h_post_goals(body)
        elif path == "/api/custom-foods":
            self.h_post_custom_food(body)
        elif path == "/api/diary":
            self.h_post_diary(body)
        elif path == "/api/water":
            self.h_post_water(body)
        elif path == "/api/exercise":
            self.h_post_exercise(body)
        elif path == "/api/planned-exercise":
            self.h_post_planned_exercise(body)
        elif path == "/api/planned-exercise/generate-week":
            self.h_post_planned_exercise_generate_week(body)
        elif path == "/api/plan":
            self.h_post_plan(body)
        elif path == "/api/plan/shopping-list":
            self.h_post_plan_shopping_list(body)
        elif path == "/api/plan/generate-recipe":
            self.h_post_plan_generate_recipe(body)
        elif path == "/api/shopping-list/add-item":
            self.h_post_shopping_list_add_item(body)
        elif path == "/api/wizard-ai-ideas":
            self.h_post_wizard_ai_ideas(body)
        elif path == "/api/plan/chat":
            self.h_post_plan_chat(body)
        elif path == "/api/parse-meal-text":
            self.h_post_parse_meal_text(body)
        elif path == "/api/bp":
            self.h_post_bp(body)
        elif path == "/api/medications":
            self.h_post_medications(body)
        elif path == "/api/medication-log":
            self.h_post_medication_log(body)
        elif path == "/api/sleep":
            self.h_post_sleep(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        path = parsed.path

        if path == "/api/weight":
            self.h_delete_weight(qs)
        elif path == "/api/weight-photo":
            self.h_delete_weight_photo(qs)
        elif path == "/api/custom-foods":
            self.h_delete_custom_food(qs)
        elif path == "/api/diary":
            self.h_delete_diary(qs)
        elif path == "/api/exercise":
            self.h_delete_exercise(qs)
        elif path == "/api/planned-exercise":
            self.h_delete_planned_exercise(qs)
        elif path == "/api/plan":
            self.h_delete_plan(qs)
        elif path == "/api/bp":
            self.h_delete_bp(qs)
        elif path == "/api/medications":
            self.h_delete_medications(qs)
        elif path == "/api/medication-log":
            self.h_delete_medication_log(qs)
        elif path == "/api/sleep":
            self.h_delete_sleep(qs)
        else:
            self.send_response(404)
            self.end_headers()

    # ---------- people ----------
    def h_get_people(self):
        conn = get_db()
        rows = conn.execute("SELECT name FROM people ORDER BY name").fetchall()
        conn.close()
        self._json([r["name"] for r in rows])

    def h_post_person(self, body):
        name = safe_name(body.get("name", "").strip())
        if not name:
            return self._error("invalid name")
        conn = get_db()
        conn.execute("INSERT OR IGNORE INTO people(name) VALUES (?)", (name,))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- weight ----------
    def h_get_weight(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT date, lb, photo_filename FROM weight_entries WHERE person=? ORDER BY date", (person,)
        ).fetchall()
        conn.close()
        self._json([{"date": r["date"], "lb": r["lb"], "has_photo": bool(r["photo_filename"])} for r in rows])

    def h_post_weight(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        lb = num(body.get("lb"), None)
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or lb is None:
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO weight_entries(person, date, lb) VALUES (?,?,?) "
            "ON CONFLICT(person, date) DO UPDATE SET lb=excluded.lb",
            (person, date, lb),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_weight(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        date = (qs.get("date") or [""])[0]
        if not person or not date:
            return self._error("invalid params")
        conn = get_db()
        row = conn.execute(
            "SELECT photo_filename FROM weight_entries WHERE person=? AND date=?", (person, date)
        ).fetchone()
        conn.execute("DELETE FROM weight_entries WHERE person=? AND date=?", (person, date))
        conn.commit()
        conn.close()
        if row and row["photo_filename"]:
            try:
                os.remove(os.path.join(PHOTOS_DIR, row["photo_filename"]))
            except OSError:
                pass
        self._json({"ok": True})

    # ---------- weight photo ----------
    # Stored as a plain file (not a DB blob) under PHOTOS_DIR, named
    # deterministically from person+date so there's never more than one photo
    # per entry and re-upload just overwrites. photo_filename on the row is
    # still needed so h_get_weight can report has_photo without touching disk.
    def h_post_weight_photo(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        image_b64 = body.get("image_base64", "")
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not image_b64:
            return self._error("invalid payload")
        try:
            raw = base64.b64decode(image_b64, validate=True)
        except (binascii.Error, ValueError):
            return self._error("invalid image data")
        if not raw or len(raw) > MAX_PHOTO_BYTES:
            return self._error("image too large")
        conn = get_db()
        exists = conn.execute(
            "SELECT 1 FROM weight_entries WHERE person=? AND date=?", (person, date)
        ).fetchone()
        if not exists:
            conn.close()
            return self._error("no weight entry for that date -- log the weight first")
        filename = f"{person}_{date}.jpg"
        with open(os.path.join(PHOTOS_DIR, filename), "wb") as f:
            f.write(raw)
        conn.execute(
            "UPDATE weight_entries SET photo_filename=? WHERE person=? AND date=?",
            (filename, person, date),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_get_weight_photo(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        date = (qs.get("date") or [""])[0]
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            self.send_response(404)
            self.end_headers()
            return
        self._file(os.path.join(PHOTOS_DIR, f"{person}_{date}.jpg"), "image/jpeg")

    def h_delete_weight_photo(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        date = (qs.get("date") or [""])[0]
        if not person or not date:
            return self._error("invalid params")
        conn = get_db()
        conn.execute(
            "UPDATE weight_entries SET photo_filename=NULL WHERE person=? AND date=?", (person, date)
        )
        conn.commit()
        conn.close()
        try:
            os.remove(os.path.join(PHOTOS_DIR, f"{person}_{date}.jpg"))
        except OSError:
            pass
        self._json({"ok": True})

    # ---------- goals ----------
    GOAL_COLS = (["calories", "protein", "carbs", "fat", "sodium", "water_oz", "height_in", "age"]
                 + EXTRA_NUTRIENTS + [f"{m}_cal" for m in MEALS])
    GOAL_TEXT_COLS = ["equipment", "workout_time", "conditions"]

    def h_get_goals(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?", (person,)
        ).fetchone()
        conn.close()
        self._json(dict(row) if row else None)

    def h_post_goals(self, body):
        person = safe_name(body.get("person", ""))
        if not person:
            return self._error("invalid person")
        vals = tuple(num(body.get(c)) for c in self.GOAL_COLS) + tuple(
            (body.get(c) or "").strip()[:500] for c in self.GOAL_TEXT_COLS
        )
        cols = self.GOAL_COLS + self.GOAL_TEXT_COLS
        placeholders = ",".join("?" * len(cols))
        update_clause = ", ".join(f"{c}=excluded.{c}" for c in cols)
        conn = get_db()
        conn.execute(
            f"INSERT INTO goals(person, {', '.join(cols)}) VALUES (?,{placeholders}) "
            f"ON CONFLICT(person) DO UPDATE SET {update_clause}",
            (person,) + vals,
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- custom foods ----------
    def h_get_custom_foods(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, name, brand, serving_qty, serving_unit, calories, protein, carbs, "
            f"fat, {', '.join(NUTRIENT_COLS)} FROM custom_foods WHERE person=? ORDER BY name",
            (person,),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_custom_food(self, body):
        person = safe_name(body.get("person", ""))
        name = (body.get("name") or "").strip()
        if not person or not name:
            return self._error("invalid payload")
        nutrient_vals = tuple(num(body.get(c)) for c in NUTRIENT_COLS)
        conn = get_db()
        cur = conn.execute(
            "INSERT INTO custom_foods(person, name, brand, serving_qty, serving_unit, "
            f"calories, protein, carbs, fat, {', '.join(NUTRIENT_COLS)}) "
            f"VALUES (?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))})",
            (person, name, body.get("brand"), num(body.get("serving_qty"), 1),
             body.get("serving_unit") or "serving", num(body.get("calories")),
             num(body.get("protein")), num(body.get("carbs")), num(body.get("fat")))
            + nutrient_vals,
        )
        conn.commit()
        new_id = cur.lastrowid
        conn.close()
        self._json({"ok": True, "id": new_id})

    def h_delete_custom_food(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        food_id = (qs.get("id") or [""])[0]
        if not person or not food_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM custom_foods WHERE id=? AND person=?", (food_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- diary ----------
    def h_get_diary(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        date = (qs.get("date") or [""])[0]
        if not person or not date:
            return self._error("invalid params")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, meal, name, brand, serving_qty, serving_unit, servings_logged, "
            f"calories, protein, carbs, fat, {', '.join(NUTRIENT_COLS)} FROM diary_entries "
            "WHERE person=? AND date=? ORDER BY id", (person, date)
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_diary(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        meal = body.get("meal", "")
        name = (body.get("name") or "").strip()
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not name:
            return self._error("invalid payload")
        if meal not in MEALS:
            return self._error("invalid meal")
        nutrient_vals = tuple(num(body.get(c)) for c in NUTRIENT_COLS)
        conn = get_db()
        conn.execute(
            "INSERT INTO diary_entries(person, date, meal, name, brand, serving_qty, "
            f"serving_unit, servings_logged, calories, protein, carbs, fat, "
            f"{', '.join(NUTRIENT_COLS)}, source) "
            f"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))},?)",
            (person, date, meal, name, body.get("brand"),
             num(body.get("serving_qty"), 1), body.get("serving_unit") or "serving",
             num(body.get("servings_logged"), 1), num(body.get("calories")),
             num(body.get("protein")), num(body.get("carbs")), num(body.get("fat")))
            + nutrient_vals + (body.get("source"),),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_diary(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM diary_entries WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_get_recent_foods(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        try:
            limit = min(max(int((qs.get("limit") or ["12"])[0]), 1), 50)
        except ValueError:
            limit = 12
        nutrient_select = ", ".join(f"{c}/servings_logged AS {c}" for c in NUTRIENT_COLS)
        conn = get_db()
        rows = conn.execute(
            "SELECT name, brand, serving_qty, serving_unit, "
            "calories/servings_logged AS calories, protein/servings_logged AS protein, "
            f"carbs/servings_logged AS carbs, fat/servings_logged AS fat, {nutrient_select}, source "
            "FROM ( "
            "  SELECT *, ROW_NUMBER() OVER ( "
            "    PARTITION BY name, COALESCE(brand,'') ORDER BY id DESC "
            "  ) AS rn "
            "  FROM diary_entries WHERE person=? AND servings_logged > 0 "
            ") WHERE rn = 1 "
            "ORDER BY id DESC LIMIT ?",
            (person, limit),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_get_diary_summary(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        rng = (qs.get("range") or ["week"])[0]
        if not person:
            return self._error("invalid person")
        days = {"week": 7, "month": 30, "year": 365}.get(rng, 7)
        conn = get_db()
        rows = conn.execute(
            "SELECT date, SUM(calories) c, SUM(protein) p, SUM(carbs) cb, SUM(fat) f, "
            "SUM(sodium) na, SUM(sugar) sg, SUM(fiber) fb "
            "FROM diary_entries WHERE person=? AND date >= date('now', ?) "
            "GROUP BY date ORDER BY date",
            (person, f"-{days} days"),
        ).fetchall()
        conn.close()
        self._json([
            {"date": r["date"], "calories": r["c"], "protein": r["p"],
             "carbs": r["cb"], "fat": r["f"], "sodium": r["na"],
             "sugar": r["sg"], "fiber": r["fb"]}
            for r in rows
        ])

    # ---------- meal planning ----------
    def h_get_plan(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        start = (qs.get("start") or [""])[0]
        end = (qs.get("end") or [""])[0]
        if not person or not start or not end:
            return self._error("invalid params")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, date, meal, name, brand, serving_qty, serving_unit, servings_planned, "
            f"calories, protein, carbs, fat, ingredients, instructions, {', '.join(NUTRIENT_COLS)} "
            "FROM planned_meals WHERE person=? AND date >= ? AND date <= ? ORDER BY date, id",
            (person, start, end),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            try:
                d["ingredients"] = json.loads(d["ingredients"]) if d["ingredients"] else []
            except (json.JSONDecodeError, TypeError):
                d["ingredients"] = []
            try:
                d["instructions"] = json.loads(d["instructions"]) if d["instructions"] else []
            except (json.JSONDecodeError, TypeError):
                d["instructions"] = []
            out.append(d)
        self._json(out)

    def h_post_plan(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        meal = body.get("meal", "")
        name = (body.get("name") or "").strip()
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not name:
            return self._error("invalid payload")
        if meal not in MEALS:
            return self._error("invalid meal")
        nutrient_vals = tuple(num(body.get(c)) for c in NUTRIENT_COLS)
        ingredients = body.get("ingredients")
        ingredients_json = (
            json.dumps([i for i in ingredients if isinstance(i, str) and i.strip()])
            if isinstance(ingredients, list) else None
        )
        conn = get_db()
        conn.execute(
            "INSERT INTO planned_meals(person, date, meal, name, brand, serving_qty, "
            f"serving_unit, servings_planned, calories, protein, carbs, fat, ingredients, "
            f"{', '.join(NUTRIENT_COLS)}, source) "
            f"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))},?)",
            (person, date, meal, name, body.get("brand"),
             num(body.get("serving_qty"), 1), body.get("serving_unit") or "serving",
             num(body.get("servings_planned"), 1), num(body.get("calories")),
             num(body.get("protein")), num(body.get("carbs")), num(body.get("fat")), ingredients_json)
            + nutrient_vals + (body.get("source"),),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_plan(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM planned_meals WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_post_plan_shopping_list(self, body):
        person = safe_name(body.get("person", ""))
        start = body.get("start", "")
        end = body.get("end", "")
        if not person or not start or not end:
            return self._error("invalid payload")
        if not HA_URL or not HA_TOKEN:
            return self._error("shopping list isn't configured on this server", 501)
        conn = get_db()
        rows = conn.execute(
            "SELECT name, brand, ingredients FROM planned_meals "
            "WHERE person=? AND date >= ? AND date <= ?",
            (person, start, end),
        ).fetchall()
        conn.close()
        if not rows:
            return self._json({"ok": True, "added": 0, "skipped": 0})

        # Prefer real ingredients (what you'd actually buy) over the dish name --
        # "Egg sandwich" isn't a shopping item, "low sodium wheat bread" is. Falls
        # back to the dish/food name for rows with no ingredients on file (e.g.
        # picked from the quick wizard, which doesn't break dishes into ingredients).
        # Whole-produce and spoon-measured-condiment lines (see
        # _simplify_shopping_line) get normalized to their bare item name
        # *before* counting, so e.g. "50g mashed avocado" and "1/4 avocado,
        # sliced" collapse into one "Avocado" line, not two.
        counts = {}
        bare_names = set()
        for r in rows:
            items = []
            if r["ingredients"]:
                try:
                    items = [i for i in json.loads(r["ingredients"]) if isinstance(i, str) and i.strip()]
                except (json.JSONDecodeError, TypeError):
                    items = []
            keys = [(i.strip(), None) for i in items] if items else [(r["name"], r["brand"])]
            for name, brand in keys:
                simplified = _simplify_shopping_line(name)
                if simplified:
                    name, brand = simplified, None
                    bare_names.add(name)
                k = (name, brand)
                counts[k] = counts.get(k, 0) + 1

        try:
            existing = {_normalize_shopping_label(s) for s in _ha_get_active_shopping_items()}
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"could not reach Home Assistant: {e}", 502)

        labels = []
        for (name, brand), cnt in counts.items():
            label = name
            if brand:
                label += f" ({brand})"
            if cnt > 1 and name not in bare_names:
                label += f" x{cnt}"
            labels.append(label)

        added = 0
        skipped = []
        errors = []
        for label in labels:
            norm = _normalize_shopping_label(label)
            if norm in existing:
                skipped.append(label)
                continue
            try:
                _ha_add_shopping_item(label)
                added += 1
                existing.add(norm)
            except (urllib.error.URLError, TimeoutError) as e:
                errors.append(str(e))
        if errors and added == 0 and not skipped:
            return self._error(f"could not reach Home Assistant: {errors[0]}", 502)
        self._json({"ok": True, "added": added, "skipped": len(skipped), "errors": errors})

    def h_post_shopping_list_add_item(self, body):
        person = safe_name(body.get("person", ""))
        name = (body.get("name") or "").strip()
        if not person or not name:
            return self._error("invalid payload")
        if not HA_URL or not HA_TOKEN:
            return self._error("shopping list isn't configured on this server", 501)
        label = name
        if body.get("brand"):
            label += f" ({body['brand']})"
        count = int(num(body.get("count"), 1))
        if count > 1:
            label += f" x{count}"
        try:
            existing = {_normalize_shopping_label(s) for s in _ha_get_active_shopping_items()}
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"could not reach Home Assistant: {e}", 502)
        if _normalize_shopping_label(label) in existing:
            return self._json({"ok": True, "added": False})
        try:
            _ha_add_shopping_item(label)
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"could not reach Home Assistant: {e}", 502)
        self._json({"ok": True, "added": True})

    def h_post_plan_generate_recipe(self, body):
        person = safe_name(body.get("person", ""))
        entry_id = body.get("id")
        if not person or not isinstance(entry_id, int):
            return self._error("invalid params")
        conn = get_db()
        row = conn.execute(
            "SELECT id, name, brand, ingredients, instructions FROM planned_meals WHERE id=? AND person=?",
            (entry_id, person),
        ).fetchone()
        if not row:
            conn.close()
            return self._error("not found", 404)

        def parsed(col):
            try:
                return json.loads(row[col]) if row[col] else []
            except (json.JSONDecodeError, TypeError):
                return []

        existing_ingredients = parsed("ingredients")
        existing_instructions = parsed("instructions")
        if existing_ingredients and existing_instructions:
            conn.close()
            return self._json({"ingredients": existing_ingredients, "instructions": existing_instructions})
        if not OLLAMA_URL:
            conn.close()
            return self._error("local AI isn't configured on this server", 501)

        dish = row["name"] + (f" ({row['brand']})" if row["brand"] else "")
        try:
            gen_ingredients, gen_instructions = _ollama_generate_recipe(dish)
        except (urllib.error.URLError, TimeoutError) as e:
            conn.close()
            return self._error(f"could not reach local AI: {e}", 502)

        ingredients = existing_ingredients or gen_ingredients
        instructions = existing_instructions or gen_instructions
        updates, params = [], []
        if not existing_ingredients and ingredients:
            updates.append("ingredients=?")
            params.append(json.dumps(ingredients))
        if not existing_instructions and instructions:
            updates.append("instructions=?")
            params.append(json.dumps(instructions))
        if updates:
            params.append(entry_id)
            conn.execute(f"UPDATE planned_meals SET {', '.join(updates)} WHERE id=?", params)
            conn.commit()
        conn.close()
        self._json({"ingredients": ingredients, "instructions": instructions})

    def h_post_wizard_ai_ideas(self, body):
        meal = body.get("meal") or "dinner"
        protein = body.get("protein") or ""
        if not OLLAMA_URL:
            return self._error("local AI isn't configured on this server", 501)
        protein_label = {
            "chicken": "chicken", "beef": "beef", "pork": "pork",
            "fish": "fish or seafood", "vegetarian": "vegetarian",
        }.get(protein)
        if protein_label:
            prompt = (
                f"Suggest 5 short, specific {meal} ideas featuring {protein_label}. "
                "One idea per line, 3-6 words each, no numbering, no extra commentary."
            )
        else:
            prompt = (
                f"Suggest 5 short, varied, specific {meal} ideas for a home cook. "
                "One idea per line, 3-6 words each, no numbering, no extra commentary."
            )
        try:
            ideas = _ollama_generate_lines(prompt)
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"could not reach local AI: {e}", 502)
        self._json({"ideas": ideas[:5]})

    def h_post_plan_chat(self, body):
        person = safe_name(body.get("person", ""))
        history = body.get("messages", [])
        if not person or not isinstance(history, list) or not history:
            return self._error("invalid payload")
        if not OLLAMA_URL:
            return self._error("local AI isn't configured on this server", 501)

        conn = get_db()
        goals_row = conn.execute(
            "SELECT calories, protein, carbs, fat, sodium FROM goals WHERE person=?", (person,)
        ).fetchone()
        conn.close()
        goals_txt = "No daily nutrition targets are set for them yet."
        if goals_row:
            parts = []
            if goals_row["calories"]:
                parts.append(f"{goals_row['calories']:.0f} kcal")
            if goals_row["protein"]:
                parts.append(f"{goals_row['protein']:.0f}g protein")
            if goals_row["carbs"]:
                parts.append(f"{goals_row['carbs']:.0f}g carbs")
            if goals_row["fat"]:
                parts.append(f"{goals_row['fat']:.0f}g fat")
            if goals_row["sodium"]:
                parts.append(f"sodium under {goals_row['sodium']:.0f}mg/day")
            if parts:
                goals_txt = f"Their daily targets: {', '.join(parts)}."

        # Use the client's local date, not the server's -- a container's clock is
        # typically UTC, which would silently point "today" at tomorrow every evening
        # in a west-of-UTC timezone, same bug already fixed client-side for the rest
        # of this app (see localDateStr()).
        today = body.get("client_date") or "an unspecified date"
        system = (
            f"You are a friendly, knowledgeable meal-planning assistant inside {person}'s "
            f"personal nutrition tracking app. Today's date is {today}. Have a brief, "
            "natural conversation to understand what they want planned: how many days, "
            "which meals, any health conditions, allergies, dietary preferences, foods to "
            "avoid or favor, what's already on hand, etc. Ask only what you actually need, "
            "one or two questions at a time, not a long intake form. "
            f"{goals_txt} Keep any health conditions they mention (e.g. diabetes, "
            "hypertension) and these targets in mind when planning -- favor lower glycemic-"
            "impact, consistent-carb meals for diabetes, and lower-sodium/DASH-style choices "
            "for hypertension, without being asked to restate the obvious every message. "
            "You have tools to look up what's already planned in a date range and what's "
            "currently on the shopping list -- use them before proposing anything, so you "
            "don't duplicate a meal that's already planned or an ingredient already queued "
            "to be bought, and so you can build on what's already decided. "
            "Once you have enough context, call propose_meal_plan with a full plan: short, "
            "specific, realistic dish names a home cook can actually make, favoring variety "
            "across days and meals and against whatever you already found planned. For every "
            "dish, also give its actual shopping-list ingredients (2-6 real grocery items, "
            "each with whatever specific qualifier matters for their conditions -- 'low "
            "sodium wheat bread' and 'unsalted butter', not just 'bread' and 'butter') -- "
            "these ingredients are what actually get pushed to the shopping list, so a dish "
            "name alone with no ingredients is not useful, always fill them in. Do not state "
            "or invent specific calorie/macro numbers yourself in your reply text -- the app "
            "looks up real nutrition data for whatever you suggest. Keep chat replies short "
            "and conversational, a few sentences at most."
        )

        messages = list(history)
        MAX_TOOL_ROUNDS = 6
        for _ in range(MAX_TOOL_ROUNDS):
            try:
                resp = _ollama_chat(messages, system=system, tools=MEAL_PLAN_CHAT_TOOLS)
            except urllib.error.HTTPError as e:
                return self._error(f"local AI error: {e.read().decode()[:300]}", 502)
            except (urllib.error.URLError, TimeoutError) as e:
                return self._error(f"could not reach local AI: {e}", 502)

            content = resp.get("content", [])
            plan_tool_use = next(
                (b for b in content if b.get("type") == "tool_use" and b.get("name") == "propose_meal_plan"),
                None,
            )
            read_tool_uses = [
                b for b in content
                if b.get("type") == "tool_use" and b.get("name") in ("get_planned_meals", "get_shopping_list")
            ]
            reply_text = "\n".join(b["text"] for b in content if b.get("type") == "text").strip()

            if plan_tool_use:
                plan_input = plan_tool_use.get("input", {})
                resolved_days, unresolved = [], []
                for d in plan_input.get("days", []):
                    dish = (d.get("dish") or "").strip()
                    if not dish:
                        continue
                    results = _usda_search(dish, page_size=3)
                    if results:
                        ingredients = [
                            i.strip() for i in (d.get("ingredients") or [])
                            if isinstance(i, str) and i.strip()
                        ]
                        resolved_days.append({
                            "day_offset": int(num(d.get("day_offset"), 0)),
                            "meal": d.get("meal") if d.get("meal") in MEALS else "dinner",
                            "dish": dish,
                            "ingredients": ingredients,
                            "food": results[0],
                        })
                    else:
                        unresolved.append(dish)
                messages.append({"role": "assistant", "content": content})
                messages.append({"role": "user", "content": [
                    {"type": "tool_result", "tool_use_id": plan_tool_use.get("id"),
                     "content": "Plan shown to the user for review."}
                ]})
                return self._json({
                    "type": "plan_proposal",
                    "reply_text": reply_text,
                    "summary": plan_input.get("summary", ""),
                    "days": resolved_days,
                    "unresolved": unresolved,
                    "messages": messages,
                })

            if read_tool_uses:
                messages.append({"role": "assistant", "content": content})
                tool_results = []
                for tu in read_tool_uses:
                    if tu["name"] == "get_planned_meals":
                        inp = tu.get("input", {})
                        rows = _get_planned_meals_for_range(
                            person, inp.get("start_date", today), inp.get("end_date", today)
                        )
                        result_text = json.dumps(rows) if rows else "Nothing planned in that range."
                    else:  # get_shopping_list
                        if not HA_URL or not HA_TOKEN:
                            result_text = "Shopping list isn't connected right now."
                        else:
                            try:
                                items = _ha_get_active_shopping_items()
                                result_text = json.dumps(items) if items else "Shopping list is empty."
                            except (urllib.error.URLError, TimeoutError):
                                result_text = "Couldn't reach the shopping list right now."
                    tool_results.append({"type": "tool_result", "tool_use_id": tu["id"], "content": result_text})
                messages.append({"role": "user", "content": tool_results})
                continue  # loop again with the tool results in context

            # plain text, no tool use -- conversation continues, hand back to the user
            messages.append({"role": "assistant", "content": content})
            return self._json({"type": "message", "reply_text": reply_text, "messages": messages})

        return self._error("The meal planner is taking too many steps -- try rephrasing your request.", 502)

    # ---------- water ----------
    def h_get_water(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        date = (qs.get("date") or [""])[0]
        if not person or not date:
            return self._error("invalid params")
        conn = get_db()
        row = conn.execute(
            "SELECT oz FROM water_entries WHERE person=? AND date=?", (person, date)
        ).fetchone()
        conn.close()
        self._json({"oz": row["oz"] if row else 0})

    def h_post_water(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        delta = num(body.get("delta"), None)
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or delta is None:
            return self._error("invalid payload")
        conn = get_db()
        row = conn.execute(
            "SELECT oz FROM water_entries WHERE person=? AND date=?", (person, date)
        ).fetchone()
        new_oz = max(0.0, (row["oz"] if row else 0.0) + delta)
        conn.execute(
            "INSERT INTO water_entries(person, date, oz) VALUES (?,?,?) "
            "ON CONFLICT(person, date) DO UPDATE SET oz=excluded.oz",
            (person, date, new_oz),
        )
        conn.commit()
        conn.close()
        self._json({"oz": new_oz})

    # ---------- exercise ----------
    def h_get_exercise(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        date = (qs.get("date") or [""])[0]
        start = (qs.get("start") or [""])[0]
        end = (qs.get("end") or [""])[0]
        if not person or not (date or (start and end)):
            return self._error("invalid params")
        conn = get_db()
        if date:
            rows = conn.execute(
                "SELECT id, date, activity, duration_min, calories_burned FROM exercise_entries "
                "WHERE person=? AND date=? ORDER BY id", (person, date)
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, date, activity, duration_min, calories_burned FROM exercise_entries "
                "WHERE person=? AND date>=? AND date<=? ORDER BY date, id", (person, start, end)
            ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_exercise(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        activity = (body.get("activity") or "").strip()
        calories_burned = num(body.get("calories_burned"), None)
        if (not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date)
                or not activity or calories_burned is None):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO exercise_entries(person, date, activity, duration_min, "
            "calories_burned) VALUES (?,?,?,?,?)",
            (person, date, activity, num(body.get("duration_min"), None), calories_burned),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_exercise(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM exercise_entries WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- planned exercise (workout calendar) ----------
    def h_get_planned_exercise(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        start = (qs.get("start") or [""])[0]
        end = (qs.get("end") or [""])[0]
        if not person or not start or not end:
            return self._error("invalid params")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, date, time, activity, duration_min, notes FROM planned_exercises "
            "WHERE person=? AND date>=? AND date<=? ORDER BY date, time, id", (person, start, end),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_planned_exercise(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        activity = (body.get("activity") or "").strip()
        time_ = (body.get("time") or "").strip()
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not activity:
            return self._error("invalid payload")
        if time_ and not re.match(r"^\d{2}:\d{2}$", time_):
            return self._error("invalid time")
        conn = get_db()
        conn.execute(
            "INSERT INTO planned_exercises(person, date, time, activity, duration_min, notes) VALUES (?,?,?,?,?,?)",
            (person, date, time_ or None, activity, num(body.get("duration_min"), None), body.get("notes")),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_planned_exercise(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM planned_exercises WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_post_planned_exercise_generate_week(self, body):
        """Fills the empty days of the given week with a real coaching pass --
        Claude, given this person's whole recent picture (weight/BMI trend, BP,
        sleep, medication adherence, food-logging consistency, week-by-week
        exercise history), written as real planned_exercises rows on real dates
        instead of an ephemeral summary. Never touches a day that already has
        something planned or already logged -- generating twice, or generating
        after manually adding a day, must not duplicate or overwrite what's
        already decided."""
        person = safe_name(body.get("person", ""))
        start = body.get("start", "")
        end = body.get("end", "")
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", start) or not re.match(r"^\d{4}-\d{2}-\d{2}$", end):
            return self._error("invalid payload")
        if not ANTHROPIC_API_KEY:
            return self._error("the workout coach isn't configured on this server", 501)

        conn = get_db()
        planned_dates = {r["date"] for r in conn.execute(
            "SELECT DISTINCT date FROM planned_exercises WHERE person=? AND date>=? AND date<=?",
            (person, start, end),
        ).fetchall()}
        logged_dates = {r["date"] for r in conn.execute(
            "SELECT DISTINCT date FROM exercise_entries WHERE person=? AND date>=? AND date<=?",
            (person, start, end),
        ).fetchall()}
        goals_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?", (person,)
        ).fetchone()
        goals = dict(goals_row) if goals_row else {}
        conn.close()

        stats_text = _build_coach_profile_text(person, goals)
        try:
            suggested = _claude_generate_workout_plan(stats_text)
        except urllib.error.HTTPError as e:
            return self._error(f"workout coach API error: {e.read().decode()[:300]}", 502)
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"could not reach the workout coach: {e}", 502)

        start_time = _workout_start_time(goals)
        week_dates = [(datetime.date.fromisoformat(start) + datetime.timedelta(days=i)).isoformat() for i in range(7)]
        created = []
        conn = get_db()
        for date, day in zip(week_dates, suggested):
            if date in planned_dates or date in logged_dates or not day["segments"]:
                continue
            for seg in _schedule_day_segments(day["segments"], start_time):
                conn.execute(
                    "INSERT INTO planned_exercises(person, date, time, activity, duration_min, notes) VALUES (?,?,?,?,?,?)",
                    (person, date, seg["time"], seg["activity"], seg["duration_min"], None),
                )
                created.append({"date": date, "time": seg["time"], "activity": seg["activity"], "duration_min": seg["duration_min"]})
        conn.commit()
        conn.close()
        self._json({"created": created})

    def h_get_exercise_summary(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        rng = (qs.get("range") or ["week"])[0]
        if not person:
            return self._error("invalid person")
        days = {"week": 7, "month": 30, "year": 365}.get(rng, 7)
        conn = get_db()
        rows = conn.execute(
            "SELECT date, SUM(calories_burned) c FROM exercise_entries "
            "WHERE person=? AND date >= date('now', ?) GROUP BY date ORDER BY date",
            (person, f"-{days} days"),
        ).fetchall()
        conn.close()
        self._json([{"date": r["date"], "calories_burned": r["c"]} for r in rows])

    # ---------- medical: blood pressure ----------
    def h_get_bp(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, date, time, systolic, diastolic, pulse, notes FROM bp_readings "
            "WHERE person=? AND date >= date('now', '-2 years') ORDER BY date, time",
            (person,),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_bp(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        systolic = num(body.get("systolic"), None)
        diastolic = num(body.get("diastolic"), None)
        if (not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date)
                or systolic is None or diastolic is None or systolic <= 0 or diastolic <= 0):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO bp_readings(person, date, time, systolic, diastolic, pulse, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (person, date, body.get("time") or None, int(systolic), int(diastolic),
             int(num(body.get("pulse"))) if body.get("pulse") not in (None, "") else None,
             body.get("notes") or None),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_bp(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM bp_readings WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- medical: medications ----------
    def h_get_medications(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, name, dosage, schedule FROM medications WHERE person=? ORDER BY name",
            (person,),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_medications(self, body):
        person = safe_name(body.get("person", ""))
        name = (body.get("name") or "").strip()
        if not person or not name:
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO medications(person, name, dosage, schedule) VALUES (?,?,?,?)",
            (person, name, (body.get("dosage") or "").strip() or None,
             (body.get("schedule") or "").strip() or None),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_medications(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM medications WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- medical: medication dose log ----------
    def h_get_medication_log(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, medication_id, name, dosage, date, time, notes FROM medication_log "
            "WHERE person=? AND date >= date('now', '-2 years') ORDER BY date, time",
            (person,),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_medication_log(self, body):
        person = safe_name(body.get("person", ""))
        name = (body.get("name") or "").strip()
        date = body.get("date", "")
        time_ = body.get("time", "")
        if not person or not name or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not time_:
            return self._error("invalid payload")
        medication_id = body.get("medication_id")
        conn = get_db()
        conn.execute(
            "INSERT INTO medication_log(person, medication_id, name, dosage, date, time, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (person, medication_id if isinstance(medication_id, int) else None, name,
             (body.get("dosage") or "").strip() or None, date, time_, (body.get("notes") or "").strip() or None),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_medication_log(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM medication_log WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- sleep ----------
    def h_get_sleep(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, date, bedtime, wake_time, duration_hours, quality, notes FROM sleep_entries "
            "WHERE person=? AND date >= date('now', '-2 years') ORDER BY date",
            (person,),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_sleep(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        duration = num(body.get("duration_hours"), None)
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or duration is None or duration <= 0:
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO sleep_entries(person, date, bedtime, wake_time, duration_hours, quality, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (person, date, body.get("bedtime") or None, body.get("wake_time") or None,
             duration, body.get("quality") or None, (body.get("notes") or "").strip() or None),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_sleep(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM sleep_entries WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- health synopsis (Home page) ----------
    def h_get_health_synopsis(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        today = (qs.get("client_date") or [""])[0]
        force = (qs.get("force") or [""])[0] == "1"
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid params")
        conn = get_db()
        cached = conn.execute("SELECT * FROM health_synopsis WHERE person=?", (person,)).fetchone()

        def cached_response(stale=False):
            out = {
                "generated_date": cached["generated_date"],
                "going_well": json.loads(cached["going_well"] or "[]"),
                "needs_attention": json.loads(cached["needs_attention"] or "[]"),
            }
            if stale:
                out["stale"] = True
            self._json(out)

        if cached and not force and cached["generated_date"] == today:
            conn.close()
            cached_response()
            return

        if not OLLAMA_URL:
            conn.close()
            if cached:
                cached_response(stale=True)
            else:
                self._error("local AI isn't configured on this server", 501)
            return

        start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=6)).isoformat()
        goals_row = conn.execute(f"SELECT {', '.join(self.GOAL_COLS)} FROM goals WHERE person=?", (person,)).fetchone()
        goals = dict(goals_row) if goals_row else {}
        conn.close()
        stats_text = _build_synopsis_stats_text(person, start, today, goals)

        try:
            going_well, needs_attention = _ollama_generate_synopsis(stats_text)
        except (urllib.error.URLError, TimeoutError) as e:
            if cached:
                cached_response(stale=True)
            else:
                self._error(f"could not reach local AI: {e}", 502)
            return

        conn = get_db()
        conn.execute(
            "INSERT INTO health_synopsis(person, generated_date, period_start, period_end, going_well, needs_attention) "
            "VALUES (?,?,?,?,?,?) ON CONFLICT(person) DO UPDATE SET "
            "generated_date=excluded.generated_date, period_start=excluded.period_start, "
            "period_end=excluded.period_end, going_well=excluded.going_well, needs_attention=excluded.needs_attention",
            (person, today, start, today, json.dumps(going_well), json.dumps(needs_attention)),
        )
        conn.commit()
        conn.close()
        self._json({"generated_date": today, "going_well": going_well, "needs_attention": needs_attention})

    def h_get_workout_suggestion(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        today = (qs.get("client_date") or [""])[0]
        force = (qs.get("force") or [""])[0] == "1"
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid params")
        week_start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=datetime.date.fromisoformat(today).weekday())).isoformat()

        conn = get_db()
        cached = conn.execute("SELECT * FROM workout_suggestion WHERE person=?", (person,)).fetchone()

        def cached_response(stale=False):
            out = {"generated_date": cached["generated_date"], "week_start": cached["week_start"],
                   "days": json.loads(cached["days"] or "[]")}
            if stale:
                out["stale"] = True
            self._json(out)

        if cached and not force and cached["week_start"] == week_start:
            conn.close()
            cached_response()
            return

        if not ANTHROPIC_API_KEY:
            conn.close()
            if cached:
                cached_response(stale=True)
            else:
                self._error("the workout coach isn't configured on this server", 501)
            return

        goals_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?", (person,)
        ).fetchone()
        goals = dict(goals_row) if goals_row else {}
        conn.close()
        stats_text = _build_coach_profile_text(person, goals)

        try:
            raw_days = _claude_generate_workout_plan(stats_text)
        except urllib.error.HTTPError as e:
            if cached:
                cached_response(stale=True)
            else:
                self._error(f"workout coach API error: {e.read().decode()[:300]}", 502)
            return
        except (urllib.error.URLError, TimeoutError) as e:
            if cached:
                cached_response(stale=True)
            else:
                self._error(f"could not reach the workout coach: {e}", 502)
            return

        start_time = _workout_start_time(goals)
        days = [{"day": d["day"], "schedule": _schedule_day_segments(d["segments"], start_time)} for d in raw_days]

        conn = get_db()
        conn.execute(
            "INSERT INTO workout_suggestion(person, generated_date, week_start, days) VALUES (?,?,?,?) "
            "ON CONFLICT(person) DO UPDATE SET generated_date=excluded.generated_date, "
            "week_start=excluded.week_start, days=excluded.days",
            (person, today, week_start, json.dumps(days)),
        )
        conn.commit()
        conn.close()
        self._json({"generated_date": today, "week_start": week_start, "days": days})

    def h_get_badges(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        today = (qs.get("client_date") or [""])[0]
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid params")
        conn = get_db()
        food_dates = {r["date"] for r in conn.execute(
            "SELECT DISTINCT date FROM diary_entries WHERE person=?", (person,)).fetchall()}
        exercise_dates = {r["date"] for r in conn.execute(
            "SELECT DISTINCT date FROM exercise_entries WHERE person=?", (person,)).fetchall()}
        weigh_in_count = conn.execute(
            "SELECT COUNT(*) c FROM weight_entries WHERE person=?", (person,)).fetchone()["c"]
        last7 = [(datetime.date.fromisoformat(today) - datetime.timedelta(days=i)).isoformat() for i in range(7)]
        workouts_this_week = len([d for d in last7 if d in exercise_dates])

        cal_goal_row = conn.execute("SELECT calories FROM goals WHERE person=?", (person,)).fetchone()
        cal_goal = (cal_goal_row["calories"] if cal_goal_row else 0) or 0
        goal_streak = 0
        if cal_goal:
            by_day = {}
            for r in conn.execute("SELECT date, calories FROM diary_entries WHERE person=?", (person,)).fetchall():
                by_day[r["date"]] = by_day.get(r["date"], 0) + (r["calories"] or 0)

            def hit(date_str):
                return abs(by_day.get(date_str, 0) - cal_goal) <= cal_goal * 0.15 and by_day.get(date_str, 0) > 0

            today_date = datetime.date.fromisoformat(today)
            d = today_date if hit(today) else today_date - datetime.timedelta(days=1)
            while hit(d.isoformat()):
                goal_streak += 1
                d -= datetime.timedelta(days=1)

        food_streak = _current_streak(food_dates, today)
        exercise_streak = _current_streak(exercise_dates, today)

        earned_rows = {r["badge_id"]: r["earned_date"] for r in conn.execute(
            "SELECT badge_id, earned_date FROM earned_badges WHERE person=?", (person,)).fetchall()}

        checks = {
            "first_log": len(food_dates) > 0,
            "first_workout": len(exercise_dates) > 0,
            "streak_7_food": food_streak >= 7,
            "streak_30_food": food_streak >= 30,
            "streak_7_exercise": exercise_streak >= 7,
            "week_3_workouts": workouts_this_week >= 3,
            "weigh_in_10": weigh_in_count >= 10,
            "goal_hit_streak_3": goal_streak >= 3,
        }
        newly_earned = []
        for badge_id, satisfied in checks.items():
            if satisfied and badge_id not in earned_rows:
                conn.execute(
                    "INSERT INTO earned_badges(person, badge_id, earned_date) VALUES (?,?,?)",
                    (person, badge_id, today),
                )
                earned_rows[badge_id] = today
                newly_earned.append(badge_id)
        if newly_earned:
            conn.commit()

        out = [{
            "id": b["id"], "label": b["label"], "desc": b["desc"],
            "earned": b["id"] in earned_rows, "earned_date": earned_rows.get(b["id"]),
            "new": b["id"] in newly_earned,
        } for b in BADGES]
        conn.close()
        self._json({"badges": out, "food_streak": food_streak, "exercise_streak": exercise_streak})

    # ---------- external food lookups ----------
    def h_food_search(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        query = (qs.get("q") or [""])[0].strip()
        if not query:
            return self._json({"custom": [], "usda": []})

        custom = []
        if person:
            conn = get_db()
            rows = conn.execute(
                "SELECT id, name, brand, serving_qty, serving_unit, calories, protein, "
                f"carbs, fat, {', '.join(NUTRIENT_COLS)} FROM custom_foods "
                "WHERE person=? AND name LIKE ? ORDER BY name",
                (person, f"%{query}%"),
            ).fetchall()
            conn.close()
            custom = [dict(r) for r in rows]

        self._json({"custom": custom, "usda": _usda_search(query)})

    def h_post_parse_meal_text(self, body):
        person = safe_name(body.get("person", ""))
        text = (body.get("text") or "").strip()
        if not text:
            return self._error("enter a description")

        # If the whole phrase already matches one of the person's own saved foods
        # (their real recipe, already accurate), use that directly instead of
        # decomposing it into raw USDA ingredients -- e.g. "tuna fish sandwich on
        # wheat bread" shouldn't get split apart when "Tuna Fish Sandwich on Wheat"
        # is already sitting in custom_foods with the right numbers.
        if person:
            conn = get_db()
            custom_match = conn.execute(
                "SELECT id, name, brand, serving_qty, serving_unit, calories, protein, "
                f"carbs, fat, {', '.join(NUTRIENT_COLS)} FROM custom_foods "
                "WHERE person=? AND (? LIKE '%'||name||'%' OR name LIKE '%'||?||'%') "
                "ORDER BY length(name) DESC LIMIT 1",
                (person, text, text),
            ).fetchone()
            conn.close()
            if custom_match:
                food = dict(custom_match)
                food["source"] = "custom"
                food["portion_note"] = "your saved food"
                return self._json({"items": [food], "unresolved": []})

        if not OLLAMA_URL:
            return self._error("local AI not configured", 503)

        try:
            parsed_items = _ollama_parse_meal_text(text)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            return self._error("local AI unreachable -- is your Ollama host reachable?", 502)

        resolved, unresolved = [], []
        for item in parsed_items[:8]:
            food_name = (item.get("food_name") or "").strip()
            if not food_name:
                continue
            quantity = num(item.get("quantity"), 1) or 1
            unit = (item.get("unit") or "serving").strip() or "serving"
            matches = _usda_search(food_name, page_size=1)
            if not matches:
                unresolved.append(food_name)
                continue
            food = matches[0]
            grams, basis = _resolve_portion_grams(food.get("source_ref"), food_name, unit, quantity)
            scale = grams / 100.0
            for k in ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS:
                food[k] = food.get(k, 0) * scale
            food["serving_qty"] = round(grams, 1)
            food["serving_unit"] = "g"
            food["portion_note"] = f"{quantity:g} {unit} ≈ {grams:.0f}g" + (
                " (estimated)" if basis == "estimated" else ""
            )
            resolved.append(food)
        self._json({"items": resolved, "unresolved": unresolved})

    def h_barcode(self, barcode):
        if not BARCODE_RE.match(barcode):
            return self._error("invalid barcode")
        conn = get_db()
        row = conn.execute("SELECT * FROM food_cache WHERE barcode=?", (barcode,)).fetchone()
        if row:
            conn.close()
            return self._json(dict(row))

        try:
            url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
            req = urllib.request.Request(url, headers={"User-Agent": "WeightTracker/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            conn.close()
            return self._error("lookup failed", 502)

        if data.get("status") != 1:
            conn.close()
            return self._error("not found", 404)

        food = _normalize_off(data.get("product", {}), barcode)
        nutrient_vals = tuple(food.get(c, 0) for c in NUTRIENT_COLS)
        conn.execute(
            "INSERT OR REPLACE INTO food_cache(barcode, name, brand, serving_qty, "
            f"serving_unit, calories, protein, carbs, fat, {', '.join(NUTRIENT_COLS)}) "
            f"VALUES (?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))})",
            (barcode, food["name"], food["brand"], food["serving_qty"],
             food["serving_unit"], food["calories"], food["protein"],
             food["carbs"], food["fat"]) + nutrient_vals,
        )
        conn.commit()
        conn.close()
        self._json(food)


def _nutrient(food_nutrients, names):
    # USDA reports "Energy" twice per food -- once in kJ, once in KCAL -- and
    # matching by name alone can grab whichever one happens to sort first,
    # silently overreporting calories ~4.18x. No other tracked nutrient is
    # ever reported in kJ, so this filter is safe generically, not just for energy.
    for n in food_nutrients:
        if n.get("nutrientName") in names and n.get("unitName", "").lower() != "kj":
            return n.get("value", 0)
    return 0


def _usda_search(query, page_size=15):
    try:
        url = (
            "https://api.nal.usda.gov/fdc/v1/foods/search?"
            f"api_key={USDA_API_KEY}&pageSize={page_size}&query={quote(query)}"
        )
        with urllib.request.urlopen(url, timeout=6) as resp:
            data = json.loads(resp.read())
        return [_normalize_usda(f) for f in data.get("foods", [])]
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError):
        return []


def _normalize_usda(f):
    nutrients = f.get("foodNutrients", [])
    return {
        "name": f.get("description", "Unknown"),
        "brand": f.get("brandOwner") or f.get("brandName"),
        "serving_qty": 100,
        "serving_unit": "g",
        "calories": _nutrient(nutrients, ["Energy"]),
        "protein": _nutrient(nutrients, ["Protein"]),
        "carbs": _nutrient(nutrients, ["Carbohydrate, by difference"]),
        "fat": _nutrient(nutrients, ["Total lipid (fat)"]),
        "sodium": _nutrient(nutrients, ["Sodium, Na"]),
        "sugar": _nutrient(nutrients, ["Sugars, total including NLEA", "Sugars, total"]),
        "fiber": _nutrient(nutrients, ["Fiber, total dietary"]),
        "cholesterol": _nutrient(nutrients, ["Cholesterol"]),
        "potassium": _nutrient(nutrients, ["Potassium, K"]),
        "calcium": _nutrient(nutrients, ["Calcium, Ca"]),
        "iron": _nutrient(nutrients, ["Iron, Fe"]),
        "vitamin_a": _nutrient(nutrients, ["Vitamin A, RAE"]),
        "vitamin_c": _nutrient(nutrients, ["Vitamin C, total ascorbic acid"]),
        "saturated_fat": _nutrient(nutrients, ["Fatty acids, total saturated"]),
        "trans_fat": _nutrient(nutrients, ["Fatty acids, total trans"]),
        "source": "usda",
        "source_ref": str(f.get("fdcId", "")),
    }


def _normalize_off(product, barcode):
    n = product.get("nutriments", {})
    has_serving = "energy-kcal_serving" in n
    if has_serving:
        qty_label = product.get("serving_size", "1 serving")
        suffix = "_serving"
    else:
        qty_label = "100 g"
        suffix = "_100g"
    cal = n.get("energy-kcal" + suffix, 0)
    pro = n.get("proteins" + suffix, 0)
    carb = n.get("carbohydrates" + suffix, 0)
    fat = n.get("fat" + suffix, 0)
    sugar = n.get("sugars" + suffix, 0)
    fiber = n.get("fiber" + suffix, 0)
    # OFF reports these minerals in grams; convert to mg to match USDA's convention.
    sodium_g = n.get("sodium" + suffix, 0)
    cholesterol_g = n.get("cholesterol" + suffix, 0)
    potassium_g = n.get("potassium" + suffix, 0)
    calcium_g = n.get("calcium" + suffix, 0)
    iron_g = n.get("iron" + suffix, 0)
    vitamin_a = n.get("vitamin-a" + suffix, 0)
    vitamin_c = n.get("vitamin-c" + suffix, 0)
    saturated_fat = n.get("saturated-fat" + suffix, 0)
    trans_fat = n.get("trans-fat" + suffix, 0)
    return {
        "name": product.get("product_name") or "Unknown product",
        "brand": product.get("brands"),
        "serving_qty": 1,
        "serving_unit": qty_label,
        "calories": cal, "protein": pro, "carbs": carb, "fat": fat,
        "sodium": sodium_g * 1000, "sugar": sugar, "fiber": fiber,
        "cholesterol": cholesterol_g * 1000, "potassium": potassium_g * 1000,
        "calcium": calcium_g * 1000, "iron": iron_g * 1000,
        "vitamin_a": vitamin_a, "vitamin_c": vitamin_c,
        "saturated_fat": saturated_fat, "trans_fat": trans_fat,
        "source": "off", "source_ref": barcode,
    }


if __name__ == "__main__":
    init_db()
    httpd = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    if os.path.exists(TLS_CERT) and os.path.exists(TLS_KEY):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(TLS_CERT, TLS_KEY)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        print(f"tracker serving HTTPS on :{PORT}, db={DB_PATH}")
    else:
        print(f"tracker serving HTTP (no cert found) on :{PORT}, db={DB_PATH}")
    httpd.serve_forever()
