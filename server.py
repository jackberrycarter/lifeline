#!/usr/bin/env python3
"""Weight + meal tracker: static file server + JSON API, stdlib only (sqlite3 + ssl)."""

import base64
import binascii
import contextlib
import datetime
import difflib
import http.client
import io
import json
import os
import py_compile
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import workout_guide
import ssl
import uuid
import urllib.request
import urllib.error
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote

_LOG_LOCK = threading.Lock()
AI_NETWORK_ERRORS = (
    urllib.error.URLError,
    TimeoutError,
    OSError,
    http.client.HTTPException,
    json.JSONDecodeError,
    ValueError,
)

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
VERSION_PATH = os.path.join(_SCRIPT_DIR, "version.json")
UPDATE_REPO = os.environ.get("LIFELINE_UPDATE_REPO", "jackberrycarter/lifeline").strip()
UPDATE_BRANCH = os.environ.get("LIFELINE_UPDATE_BRANCH", "main").strip()
UPDATE_BASE_URL = os.environ.get("LIFELINE_UPDATE_BASE_URL", "").strip().rstrip("/")
_UPDATE_LOCK = threading.Lock()
_BOOT_ID = uuid.uuid4().hex[:10]
_DEFAULT_DATA = (
    "/data"
    if (os.name != "nt" and os.path.exists("/data"))
    else os.path.join(_SCRIPT_DIR, "data")
)
_DEFAULT_STATIC = (
    "/static"
    if (os.name != "nt" and os.path.exists("/static"))
    else os.path.join(_SCRIPT_DIR, "static")
)
_DEFAULT_TLS_DIR = (
    "/tls"
    if (os.name != "nt" and os.path.exists("/tls"))
    else os.path.join(_SCRIPT_DIR, "tls")
)

DATA_DIR = os.environ.get("DATA_DIR", _DEFAULT_DATA)
STATIC_DIR = os.environ.get("STATIC_DIR", _DEFAULT_STATIC)
PORT = int(os.environ.get("PORT", "8420"))
HOST = os.environ.get("HOST", "0.0.0.0")
DB_PATH = os.path.join(DATA_DIR, "tracker.db")
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")
SETTINGS_PATH = os.path.join(DATA_DIR, "settings.json")
LOG_PATH = os.path.join(DATA_DIR, "server.log")
MAX_PHOTO_BYTES = 8 * 1024 * 1024


def _log_error(context, exc=None):
    """Write timestamped diagnostics to DATA_DIR/server.log (and stderr when
    available). Safe under pythonw.exe on Windows where stdout/stderr are None."""
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [f"[{ts}] {context}"]
    if exc is not None:
        lines.append(f"  {type(exc).__name__}: {exc}")
        tb = traceback.format_exc()
        if tb and tb.strip() != "NoneType: None":
            lines.append(tb.rstrip())
    msg = "\n".join(lines) + "\n"
    with _LOG_LOCK:
        with contextlib.suppress(Exception):
            os.makedirs(DATA_DIR, exist_ok=True)
            if os.path.exists(LOG_PATH) and os.path.getsize(LOG_PATH) > 1024 * 1024:
                with open(LOG_PATH, "rb") as rf:
                    rf.seek(-256 * 1024, os.SEEK_END)
                    tail = rf.read()
                with open(LOG_PATH, "wb") as wf:
                    wf.write(tail)
            with open(LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write(msg)
        if sys.stderr is not None:
            with contextlib.suppress(Exception):
                sys.stderr.write(msg)
                sys.stderr.flush()
TLS_CERT = os.environ.get("TLS_CERT", os.path.join(_DEFAULT_TLS_DIR, "cert.pem"))
TLS_KEY = os.environ.get("TLS_KEY", os.path.join(_DEFAULT_TLS_DIR, "key.pem"))

_ENV_DEFAULTS = {
    "USDA_API_KEY": os.environ.get("USDA_API_KEY", "DEMO_KEY"),
    "HA_URL": os.environ.get("HA_URL", "").rstrip("/"),
    "HA_TOKEN": os.environ.get("HA_TOKEN", ""),
    "OLLAMA_URL": os.environ.get("OLLAMA_URL", "").rstrip("/"),
    "OLLAMA_MODEL": os.environ.get("OLLAMA_MODEL", "llama3.2:3b"),
    "OLLAMA_VISION_MODEL": os.environ.get("OLLAMA_VISION_MODEL", ""),
    "ANTHROPIC_API_KEY": os.environ.get("ANTHROPIC_API_KEY", ""),
    "ANTHROPIC_MODEL": os.environ.get("ANTHROPIC_MODEL", "claude-opus-5-5"),
    "COACH_MODEL": os.environ.get("COACH_MODEL", "claude-haiku-5-5"),
    "ANTHROPIC_BASE_URL": os.environ.get(
        "ANTHROPIC_BASE_URL", "https://api.anthropic.com"
    ).rstrip("/"),
    "GEMINI_API_KEY": os.environ.get("GEMINI_API_KEY", ""),
    "GEMINI_MODEL": os.environ.get("GEMINI_MODEL", "gemini-4-neon"),
    "GEMINI_BASE_URL": os.environ.get(
        "GEMINI_BASE_URL", "https://generativelanguage.googleapis.com"
    ).rstrip("/"),
}

USDA_API_KEY = _ENV_DEFAULTS["USDA_API_KEY"]
HA_URL = _ENV_DEFAULTS["HA_URL"]
HA_TOKEN = _ENV_DEFAULTS["HA_TOKEN"]
OLLAMA_URL = _ENV_DEFAULTS["OLLAMA_URL"]
OLLAMA_MODEL = _ENV_DEFAULTS["OLLAMA_MODEL"]
OLLAMA_VISION_MODEL = _ENV_DEFAULTS["OLLAMA_VISION_MODEL"] or OLLAMA_MODEL
ANTHROPIC_API_KEY = _ENV_DEFAULTS["ANTHROPIC_API_KEY"]
ANTHROPIC_MODEL = _ENV_DEFAULTS["ANTHROPIC_MODEL"]
COACH_MODEL = _ENV_DEFAULTS["COACH_MODEL"]
ANTHROPIC_BASE_URL = _ENV_DEFAULTS["ANTHROPIC_BASE_URL"]
GEMINI_API_KEY = _ENV_DEFAULTS["GEMINI_API_KEY"]
GEMINI_MODEL = _ENV_DEFAULTS["GEMINI_MODEL"]
GEMINI_BASE_URL = _ENV_DEFAULTS["GEMINI_BASE_URL"]


def _read_settings_file():
    if not os.path.exists(SETTINGS_PATH):
        return {}
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _apply_runtime_settings():
    global USDA_API_KEY, HA_URL, HA_TOKEN, OLLAMA_URL, OLLAMA_MODEL
    global OLLAMA_VISION_MODEL, ANTHROPIC_API_KEY, ANTHROPIC_MODEL, COACH_MODEL
    global GEMINI_API_KEY, GEMINI_MODEL, GEMINI_BASE_URL
    saved = _read_settings_file()

    def pick(key):
        if key in saved and saved[key] is not None:
            return str(saved[key]).strip()
        return _ENV_DEFAULTS[key]

    USDA_API_KEY = pick("USDA_API_KEY") or "DEMO_KEY"
    HA_URL = pick("HA_URL").rstrip("/")
    HA_TOKEN = pick("HA_TOKEN")
    OLLAMA_URL = pick("OLLAMA_URL").rstrip("/")
    OLLAMA_MODEL = pick("OLLAMA_MODEL") or "llama3.2:3b"
    OLLAMA_VISION_MODEL = pick("OLLAMA_VISION_MODEL") or OLLAMA_MODEL
    ANTHROPIC_API_KEY = pick("ANTHROPIC_API_KEY")
    ANTHROPIC_MODEL = pick("ANTHROPIC_MODEL") or _ENV_DEFAULTS["ANTHROPIC_MODEL"]
    COACH_MODEL = pick("COACH_MODEL")
    GEMINI_API_KEY = pick("GEMINI_API_KEY")
    GEMINI_MODEL = pick("GEMINI_MODEL") or _ENV_DEFAULTS["GEMINI_MODEL"]
    GEMINI_BASE_URL = (pick("GEMINI_BASE_URL") or _ENV_DEFAULTS["GEMINI_BASE_URL"]).rstrip("/")


def _write_settings_file(updates):
    os.makedirs(DATA_DIR, exist_ok=True)
    cur = _read_settings_file()
    for k, v in updates.items():
        if v is None:
            cur.pop(k, None)
        else:
            cur[k] = v
    fd, tmp = tempfile.mkstemp(dir=DATA_DIR, prefix=".settings-", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(cur, fh, indent=2)
        fh.flush()
        os.fsync(fh.fileno())
    with contextlib.suppress(OSError):
        os.chmod(tmp, 0o600)
    os.replace(tmp, SETTINGS_PATH)
    with contextlib.suppress(OSError):
        os.chmod(SETTINGS_PATH, 0o600)
    _apply_runtime_settings()


def _public_integrations_status():
    return {
        "usdaConfigured": bool(USDA_API_KEY and USDA_API_KEY != "DEMO_KEY"),
        "haUrl": HA_URL,
        "haConfigured": bool(HA_URL and HA_TOKEN),
        "ollamaUrl": OLLAMA_URL,
        "ollamaModel": OLLAMA_MODEL,
        "ollamaVisionModel": OLLAMA_VISION_MODEL if OLLAMA_VISION_MODEL != OLLAMA_MODEL else "",
        "anthropicConfigured": bool(ANTHROPIC_API_KEY),
        "coachModel": COACH_MODEL,
        "geminiConfigured": bool(GEMINI_API_KEY),
        "geminiModel": GEMINI_MODEL,
        "aiConfigured": bool(OLLAMA_URL or (GEMINI_API_KEY and GEMINI_MODEL) or (ANTHROPIC_API_KEY and COACH_MODEL)),
    }

def _read_local_version():
    try:
        with open(VERSION_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            if isinstance(data, dict):
                return data
    except (OSError, ValueError):
        pass
    return {"version": "0.0.0", "released": "", "summary": ""}


def _parse_version_tuple(ver):
    parts = []
    for tok in str(ver or "0").split("."):
        m = re.match(r"(\d+)", tok.strip())
        parts.append(int(m.group(1)) if m else 0)
    return tuple(parts) or (0,)


def _is_in_docker():
    if os.environ.get("LIFELINE_IN_DOCKER") == "1":
        return True
    return os.path.exists("/.dockerenv")


def _can_self_update():
    return (
        os.access(_SCRIPT_DIR, os.W_OK)
        and os.access(os.path.join(_SCRIPT_DIR, "server.py"), os.W_OK)
        and os.access(STATIC_DIR, os.W_OK)
    )


def _schedule_restart():
    """Spawn a detached restart helper and exit so the new server.py takes over."""
    def _do_restart():
        time.sleep(0.45)
        try:
            if os.name != "nt" and os.environ.get("LIFELINE_SYSTEMD") == "1":
                # Running under systemd --user lifeline.service: ask systemd to restart us cleanly
                subprocess.Popen(
                    ["systemctl", "--user", "restart", "lifeline.service"],
                    start_new_session=True,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                time.sleep(0.2)
                os._exit(0)

            parent_dir = os.path.dirname(_SCRIPT_DIR)
            if os.name == "nt":
                start_vbs = os.path.join(parent_dir, "Start-Lifeline.vbs")
                if os.path.isfile(start_vbs):
                    cmd = ["wscript.exe", start_vbs]
                    cwd = parent_dir
                else:
                    cmd = [sys.executable, os.path.abspath(__file__)]
                    cwd = _SCRIPT_DIR
                helper = (
                    "import subprocess, time, sys; time.sleep(1.0); "
                    "subprocess.Popen(sys.argv[2:], cwd=sys.argv[1], "
                    "creationflags=0x08000000 | 0x00000200 | 0x00000008, "
                    "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)"
                )
                subprocess.Popen(
                    [sys.executable, "-c", helper, cwd, *cmd],
                    creationflags=0x08000000 | 0x00000200 | 0x00000008,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                pid_file = os.path.join(parent_dir, "lifeline.pid")
                log_file = os.path.join(parent_dir, "lifeline.log")
                helper = (
                    "import os, subprocess, sys, time; time.sleep(1.0); "
                    "cwd, pid_f, log_f = sys.argv[1], sys.argv[2], sys.argv[3]; "
                    "cmd = sys.argv[4:]; "
                    "out = open(log_f, 'ab') if os.path.exists(log_f) else subprocess.DEVNULL; "
                    "p = subprocess.Popen(cmd, cwd=cwd, start_new_session=True, "
                    "stdin=subprocess.DEVNULL, stdout=out, stderr=out); "
                    "os.path.exists(pid_f) and open(pid_f, 'w').write(str(p.pid) + '\\n')"
                )
                subprocess.Popen(
                    [
                        sys.executable,
                        "-c",
                        helper,
                        _SCRIPT_DIR,
                        pid_file,
                        log_file,
                        sys.executable,
                        os.path.abspath(__file__),
                    ],
                    start_new_session=True,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
        finally:
            os._exit(0)

    t = threading.Thread(target=_do_restart, daemon=True)
    t.start()


NAME_RE = re.compile(r"^[A-Za-z0-9_-]{1,40}$")
BARCODE_RE = re.compile(r"^[0-9]{6,14}$")

# Micronutrients tracked alongside calories/protein/carbs/fat/sodium/sugar/fiber on every
# food record (custom_foods, diary_entries, food_cache) — same normalization pattern as
# the original macros, just more of them.
EXTRA_NUTRIENTS = [
    "cholesterol",
    "potassium",
    "calcium",
    "iron",
    "vitamin_a",
    "vitamin_c",
    "saturated_fat",
    "trans_fat",
]
MEALS = ("breakfast", "lunch", "dinner", "snack")
NUTRIENT_COLS = ["sodium", "sugar", "fiber"] + EXTRA_NUTRIENTS


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 5000")
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = get_db()
    conn.execute("PRAGMA journal_mode = WAL")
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
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS meal_combos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            name TEXT NOT NULL,
            items_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS glucose_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            date TEXT NOT NULL,
            time TEXT,
            reading_mgdl REAL,
            a1c_pct REAL,
            context TEXT,
            notes TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS standing_meals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            meal TEXT NOT NULL,
            weekdays TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
            name TEXT NOT NULL,
            brand TEXT,
            serving_qty REAL NOT NULL,
            serving_unit TEXT NOT NULL,
            servings_planned REAL NOT NULL DEFAULT 1,
            calories REAL NOT NULL,
            protein REAL NOT NULL,
            carbs REAL NOT NULL,
            fat REAL NOT NULL,
            source TEXT,
            ingredients TEXT,
            instructions TEXT,
            start_date TEXT
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_standing_person ON standing_meals(person)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS standing_meal_skips (
            person TEXT NOT NULL,
            standing_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            PRIMARY KEY (person, standing_id, date)
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS person_prefs (
            person TEXT PRIMARY KEY,
            prefs_json TEXT NOT NULL DEFAULT '{}'
        )
        """
    )
    _coach_init_tables(conn)

    # additive migrations for columns introduced after the initial release;
    # ALTER TABLE ADD COLUMN errors if the column already exists, so probe first.
    def add_column_if_missing(table, column, decl):
        cols = [
            r["name"] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()
        ]
        if column not in cols:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {decl}")

    for table in ("custom_foods", "diary_entries", "food_cache", "planned_meals", "standing_meals"):
        for col in ("sodium", "sugar", "fiber", *EXTRA_NUTRIENTS):
            add_column_if_missing(table, col, "REAL NOT NULL DEFAULT 0")
    add_column_if_missing("standing_meals", "ingredients", "TEXT")
    add_column_if_missing("standing_meals", "instructions", "TEXT")
    add_column_if_missing("standing_meals", "start_date", "TEXT")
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
    add_column_if_missing("goals", "eat_back_exercise", "INTEGER NOT NULL DEFAULT 0")
    add_column_if_missing("weight_entries", "photo_filename", "TEXT")
    add_column_if_missing("people", "theme", "TEXT")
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
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json",
        },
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
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {HA_TOKEN}",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=6) as resp:
        data = json.loads(resp.read())
    items = (
        data.get("service_response", {}).get("todo.shopping_list", {}).get("items", [])
    )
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
            "summary": {
                "type": "string",
                "description": "One short sentence describing this plan",
            },
            "days": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "day_offset": {
                            "type": "integer",
                            "description": "0 = first day of the plan, 1 = second day, etc.",
                        },
                        "meal": {"type": "string", "enum": list(MEALS)},
                        "dish": {
                            "type": "string",
                            "description": "Short, specific dish name, 3-8 words",
                        },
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
                        "unit": {
                            "type": "string",
                            "description": "e.g. cup, bowl, slice, tbsp, oz, piece, serving",
                        },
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
    "g": 1,
    "gram": 1,
    "grams": 1,
    "oz": 28.3495,
    "ounce": 28.3495,
    "ounces": 28.3495,
    "lb": 453.592,
    "lbs": 453.592,
    "pound": 453.592,
    "pounds": 453.592,
}

# Loose per-unit sanity ceilings, grams per single count -- a backstop against a
# bad model estimate (e.g. "450g" for one bowl of cereal), not a real density
# model. Only applied to the last-resort estimated path below; USDA's own
# portion weights and the direct-unit conversions above are trusted as-is.
UNIT_GRAM_CAPS = {
    "tsp": 10,
    "teaspoon": 10,
    "teaspoons": 10,
    "tbsp": 20,
    "tablespoon": 20,
    "tablespoons": 20,
    "slice": 60,
    "slices": 60,
    "piece": 250,
    "pieces": 250,
    "cup": 300,
    "cups": 300,
    "bowl": 300,
    "bowls": 300,
    "glass": 350,
    "glasses": 350,
}
DEFAULT_UNIT_GRAM_CAP = 400


def _parse_weekdays_csv(val):
    if isinstance(val, (list, tuple, set)):
        days = {int(x) for x in val if str(x).strip().isdigit() and 0 <= int(x) <= 6}
    elif isinstance(val, str) and val.strip():
        days = {
            int(p.strip())
            for p in val.split(",")
            if p.strip().isdigit() and 0 <= int(p.strip()) <= 6
        }
    else:
        days = set()
    return sorted(days) if days else [0, 1, 2, 3, 4, 5, 6]


def _parse_json_str_list(val):
    if isinstance(val, list):
        return [i.strip() for i in val if isinstance(i, str) and i.strip()]
    if not val:
        return []
    try:
        parsed = json.loads(val)
        return [i.strip() for i in parsed if isinstance(i, str) and i.strip()] if isinstance(parsed, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def _expand_standing_meals(conn, person, start, end):
    try:
        d_start = datetime.date.fromisoformat(start)
        d_end = datetime.date.fromisoformat(end)
    except (ValueError, TypeError):
        return []
    if d_start > d_end or (d_end - d_start).days > 366:
        return []
    rows = conn.execute(
        "SELECT id, meal, weekdays, name, brand, serving_qty, serving_unit, servings_planned, "
        f"calories, protein, carbs, fat, ingredients, instructions, start_date, {', '.join(NUTRIENT_COLS)} "
        "FROM standing_meals WHERE person=? ORDER BY id",
        (person,),
    ).fetchall()
    if not rows:
        return []
    skips = {
        (r["standing_id"], r["date"])
        for r in conn.execute(
            "SELECT standing_id, date FROM standing_meal_skips "
            "WHERE person=? AND date >= ? AND date <= ?",
            (person, start, end),
        ).fetchall()
    }
    prepared = []
    for r in rows:
        d = dict(r)
        d["_wd"] = set(_parse_weekdays_csv(d.get("weekdays")))
        d["ingredients"] = _parse_json_str_list(d.get("ingredients"))
        d["instructions"] = _parse_json_str_list(d.get("instructions"))
        prepared.append(d)

    out = []
    cur_d = d_start
    while cur_d <= d_end:
        d_str = cur_d.isoformat()
        wd = cur_d.weekday()
        for sm in prepared:
            if sm["start_date"] and d_str < sm["start_date"]:
                continue
            if wd not in sm["_wd"]:
                continue
            if (sm["id"], d_str) in skips:
                continue
            entry = {
                "id": None,
                "standing": True,
                "standing_id": sm["id"],
                "weekdays": sm["weekdays"],
                "start_date": sm["start_date"],
                "date": d_str,
                "meal": sm["meal"],
                "name": sm["name"],
                "brand": sm["brand"],
                "serving_qty": sm["serving_qty"],
                "serving_unit": sm["serving_unit"],
                "servings_planned": sm["servings_planned"],
                "calories": sm["calories"],
                "protein": sm["protein"],
                "carbs": sm["carbs"],
                "fat": sm["fat"],
                "ingredients": list(sm["ingredients"]),
                "instructions": list(sm["instructions"]),
            }
            for c in NUTRIENT_COLS:
                entry[c] = sm[c]
            out.append(entry)
        cur_d += datetime.timedelta(days=1)
    return out


def _get_planned_meals_for_range(person, start, end):
    conn = get_db()
    rows = conn.execute(
        "SELECT date, meal, name, brand FROM planned_meals "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, meal",
        (person, start, end),
    ).fetchall()
    standing = _expand_standing_meals(conn, person, start, end)
    conn.close()
    out = [dict(r) for r in rows]
    for sm in standing:
        out.append(
            {
                "date": sm["date"],
                "meal": sm["meal"],
                "name": sm["name"],
                "brand": sm["brand"],
                "standing": True,
            }
        )
    out.sort(key=lambda x: (x["date"], x["meal"]))
    return out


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
        "WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    by_day = {}
    for r in diary_rows:
        d = by_day.setdefault(
            r["date"], {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "sodium": 0}
        )
        for k in ("calories", "protein", "carbs", "fat", "sodium"):
            d[k] += r[k] or 0
    logged_days = len(by_day)

    def avg(key):
        return sum(d[key] for d in by_day.values()) / logged_days if logged_days else 0

    today_totals = by_day.get(
        today, {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "sodium": 0}
    )

    weight_rows = conn.execute(
        "SELECT date, lb FROM weight_entries WHERE person=? AND date>=? AND date<=? ORDER BY date",
        (person, start, today),
    ).fetchall()
    latest_weight = weight_rows[-1]["lb"] if weight_rows else None
    weight_change = (
        (weight_rows[-1]["lb"] - weight_rows[0]["lb"]) if len(weight_rows) > 1 else None
    )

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
    sleep_avg = (
        sum(r["duration_hours"] for r in sleep_rows) / len(sleep_rows)
        if sleep_rows
        else 0
    )

    med_days = len(
        {
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM medication_log WHERE person=? AND date>=? AND date<=?",
                (person, start, today),
            ).fetchall()
        }
    )
    conn.close()

    lines = [
        f"Period: {start} to {today} (7 days)",
        f"Days with food logged: {logged_days}/7",
    ]
    if logged_days:
        lines.append(
            f"Average daily calories: {avg('calories'):.0f}"
            + (f" (goal {goals['calories']:.0f})" if goals.get("calories") else "")
        )
        lines.append(
            f"Average daily protein: {avg('protein'):.0f}g"
            + (f" (goal {goals['protein']:.0f}g)" if goals.get("protein") else "")
        )
        lines.append(
            f"Average daily sodium: {avg('sodium'):.0f}mg"
            + (f" (goal {goals['sodium']:.0f}mg)" if goals.get("sodium") else "")
        )
    lines.append(f"Today's calories so far: {today_totals['calories']:.0f}")
    lines.append(
        f"Today's sodium so far: {today_totals['sodium']:.0f}mg"
        + (f" (goal {goals['sodium']:.0f}mg)" if goals.get("sodium") else "")
    )
    if latest_weight is not None:
        change_note = (
            f", changed {weight_change:+.1f} lb over the period"
            if weight_change is not None
            else ""
        )
        lines.append(f"Latest weight: {latest_weight:.1f} lb{change_note}")
        height_in = goals.get("height_in") or 0
        if height_in:
            bmi = 703 * latest_weight / (height_in * height_in)
            lines.append(f"Current BMI: {bmi:.1f}")
    lines.append(
        f"Exercise: active on {exercise_days}/7 days, {exercise_total:.0f} kcal burned total"
    )
    if water_rows:
        lines.append(
            f"Average daily water: {water_avg:.0f} oz"
            + (f" (goal {goals['water_oz']:.0f} oz)" if goals.get("water_oz") else "")
        )
    if bp_rows:
        bp_desc = "; ".join(
            f"{r['date']}: {r['systolic']}/{r['diastolic']} ({_classify_bp(r['systolic'], r['diastolic'])})"
            for r in bp_rows
        )
        lines.append(f"Blood pressure readings this period: {bp_desc}")
    if sleep_rows:
        lines.append(
            f"Average sleep: {sleep_avg:.1f} hours/night across {len(sleep_rows)} night(s) logged"
        )
    if med_days:
        lines.append(f"Medication doses logged on {med_days}/7 days")
    return "\n".join(lines)


def _ollama_generate_synopsis(stats_text, timeout=90):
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
    body = json.dumps(
        {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "think": False}
    ).encode()
    req = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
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

    going_well = clean(text[g_idx + len("GOING WELL") : n_idx])
    needs_attention = clean(text[n_idx + len("NEEDS ATTENTION") :])
    return going_well, needs_attention


def _sunday_week_start(d):
    """Return the Sunday starting the Sun-Sat week containing date d."""
    return d - datetime.timedelta(days=(d.weekday() + 1) % 7)


WORKOUT_DAYS = [
    "SUNDAY",
    "MONDAY",
    "TUESDAY",
    "WEDNESDAY",
    "THURSDAY",
    "FRIDAY",
    "SATURDAY",
]

BADGES = [
    {"id": "first_log", "label": "First Log", "desc": "Log your first meal"},
    {"id": "first_workout", "label": "First Workout", "desc": "Log your first workout"},
    {
        "id": "streak_7_food",
        "label": "7-Day Streak",
        "desc": "Log food 7 days in a row",
    },
    {
        "id": "streak_30_food",
        "label": "30-Day Streak",
        "desc": "Log food 30 days in a row",
    },
    {
        "id": "streak_7_exercise",
        "label": "Workout Week",
        "desc": "Log a workout 7 days in a row",
    },
    {
        "id": "week_3_workouts",
        "label": "Triple Threat",
        "desc": "Log 3 workouts in one week",
    },
    {"id": "weigh_in_10", "label": "Consistent Tracker", "desc": "Log 10 weigh-ins"},
    {
        "id": "goal_hit_streak_3",
        "label": "On Target",
        "desc": "Hit your calorie goal 3 days running",
    },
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


def _longest_streak(dates_set):
    """Longest consecutive-day run across all history. Ties favor the most recent run."""
    if not dates_set:
        return 0, None, None
    days = sorted({datetime.date.fromisoformat(s) for s in dates_set})
    best = cur = 1
    best_start = best_end = cur_start = days[0]
    for i in range(1, len(days)):
        if (days[i] - days[i - 1]).days == 1:
            cur += 1
        else:
            cur = 1
            cur_start = days[i]
        if cur >= best:
            best = cur
            best_start = cur_start
            best_end = days[i]
    return best, best_start.isoformat(), best_end.isoformat()


def _build_coach_profile_text(person, goals, today_str=None):
    """The 'see the whole person' profile for the workout coach -- not just
    recent exercise, but weight/BMI trend, BP, sleep, medication adherence,
    food-logging consistency, and a week-by-week exercise breakdown so a real
    coach-style call (progress the load, or don't) is actually possible."""
    conn = get_db()
    if today_str and re.match(r"^\d{4}-\d{2}-\d{2}$", str(today_str)):
        today = datetime.date.fromisoformat(today_str)
    else:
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
        "SELECT date, systolic, diastolic, notes FROM bp_readings WHERE person=? AND date>=? ORDER BY date",
        (person, window_start),
    ).fetchall()
    sleep_rows = conn.execute(
        "SELECT duration_hours FROM sleep_entries WHERE person=? AND date>=?",
        (person, window_start),
    ).fetchall()
    water_rows = conn.execute(
        "SELECT date, oz FROM water_entries WHERE person=? AND date>=? AND oz>0",
        (person, window_start),
    ).fetchall()
    diary_rows = conn.execute(
        "SELECT date, calories, protein, sodium FROM diary_entries WHERE person=? AND date>=?",
        (person, window_start),
    ).fetchall()
    med_count = conn.execute(
        "SELECT COUNT(*) c FROM medications WHERE person=?", (person,)
    ).fetchone()["c"]
    med_days = len(
        {
            r["date"]
            for r in conn.execute(
                "SELECT date FROM medication_log WHERE person=? AND date>=?",
                (person, window_start),
            ).fetchall()
        }
    )
    planned_past_rows = conn.execute(
        "SELECT date, activity, duration_min FROM planned_exercises WHERE person=? AND date>=? AND date<? ORDER BY date",
        (person, window_start, today.isoformat()),
    ).fetchall()
    coach_row = conn.execute(
        "SELECT profile_json FROM coach_profile WHERE person=?", (person,)
    ).fetchone()
    prefs_row = conn.execute(
        "SELECT prefs_json FROM person_prefs WHERE person=?", (person,)
    ).fetchone()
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
    lines.append(
        f"Health conditions: {conditions}"
        if conditions
        else "Health conditions: none on file"
    )
    equipment = (goals.get("equipment") or "").strip()
    lines.append(
        f"Equipment available at home: {equipment}"
        if equipment
        else "Equipment available at home: not specified, assume bodyweight-only"
    )
    lines.append(f"Preferred daily workout start time: {_workout_start_time(goals)}")
    if prefs_row and prefs_row["prefs_json"]:
        try:
            pr = json.loads(prefs_row["prefs_json"])
            wfocus = (pr.get("workout_focus") or "").strip()
            if wfocus:
                lines.append(f"Primary workout focus: {wfocus}")
            if isinstance(pr.get("track"), dict) and pr["track"].get("food") is False:
                lines.append("Mode: Workout & fitness only (not tracking food/calories)")
        except (ValueError, TypeError):
            pass
    if coach_row and coach_row["profile_json"]:
        try:
            cp = json.loads(coach_row["profile_json"])
            notes = [str(n).strip() for n in (cp.get("notes") or []) if str(n).strip()]
            ans = cp.get("answers") or {}
            if ans.get("fitness_goal"):
                lines.append(f"Workout goal: {ans['fitness_goal']}")
            if ans.get("equipment"):
                lines.append(f"Coach-noted equipment: {ans['equipment']}")
            if ans.get("schedule"):
                lines.append(f"Schedule preference: {ans['schedule']}")
            if ans.get("limits"):
                lines.append(f"Injuries / limits: {ans['limits']}")
            act_bg = ans.get("activity")
            if act_bg:
                lines.append(f"Daily activity background: {act_bg}")
            focus = [str(f).strip() for f in (cp.get("focus_areas") or []) if str(f).strip()]
            if focus:
                lines.append("Coach focus areas: " + "; ".join(focus))
            if notes:
                lines.append("Coaching & training notes: " + " | ".join(notes))
        except (ValueError, TypeError):
            pass

    if bp_rows:
        latest = bp_rows[-1]
        bp_note = f", note: {latest['notes'].strip()}" if (latest["notes"] or "").strip() else ""
        lines.append(
            f"Latest blood pressure: {latest['systolic']}/{latest['diastolic']} "
            f"({_classify_bp(latest['systolic'], latest['diastolic'])}{bp_note}), "
            f"{len(bp_rows)} reading(s) logged in the last 4 weeks"
        )
    else:
        lines.append("No blood pressure readings in the last 4 weeks")

    if sleep_rows:
        avg_sleep = sum(r["duration_hours"] for r in sleep_rows) / len(sleep_rows)
        lines.append(
            f"Average sleep: {avg_sleep:.1f} hours/night across {len(sleep_rows)} night(s) logged"
        )

    if water_rows:
        avg_water = sum(r["oz"] for r in water_rows) / len(water_rows)
        w_goal = goals.get("water_oz") or 0
        w_goal_note = f" (goal {w_goal:.0f} oz)" if w_goal else ""
        lines.append(
            f"Hydration: avg {avg_water:.0f} oz/day{w_goal_note} across {len(water_rows)} day(s) logged"
        )

    if med_count:
        lines.append(
            f"Medications on file: {med_count}, doses logged on {med_days}/28 days"
        )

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
        week_days = {}
        recent_cutoff = (today - datetime.timedelta(days=6)).isoformat()
        recent_by_day = {}
        for r in exercise_rows:
            d_obj = datetime.date.fromisoformat(r["date"])
            ws = _sunday_week_start(d_obj).isoformat()
            w = weeks.setdefault(ws, {})
            a = w.setdefault(r["activity"], {"count": 0, "total_min": 0})
            a["count"] += 1
            a["total_min"] += r["duration_min"] or 0
            week_days.setdefault(ws, set()).add(r["date"])
            if r["date"] >= recent_cutoff:
                recent_by_day.setdefault(r["date"], []).append(
                    f"{r['activity']} ({int(round(r['duration_min'] or 0))}m)"
                )
        skipped_by_week = {}
        for r in planned_past_rows:
            d_obj = datetime.date.fromisoformat(r["date"])
            ws = _sunday_week_start(d_obj).isoformat()
            skipped_by_week.setdefault(ws, set()).add(r["date"])
        week_lines = []
        for week_start in sorted(weeks):
            acts = weeks[week_start]
            done_days = len(week_days.get(week_start, set()))
            missed_days = len(skipped_by_week.get(week_start, set()) - week_days.get(week_start, set()))
            adherence = f"{done_days} active day(s) completed" + (f", {missed_days} planned day(s) missed" if missed_days else ", all planned days completed")
            desc = "; ".join(
                f"{name} x{a['count']} (avg {a['total_min'] / a['count']:.0f} min)"
                for name, a in acts.items()
            )
            week_lines.append(f"  Week of {week_start} (Sun-Sat) [{adherence}]: {desc}")
        lines.append(
            "Exercise history, oldest to most recent Sun-Sat week (use this exact completed log -- "
            "including any sets/reps/weights in the activity names -- to progressively scale "
            "next week up when workouts were completed, or hold steady if sessions were missed):"
        )
        lines.extend(week_lines)
        if recent_by_day:
            lines.append("Most recent 7-day completed log (exact dates):")
            for d_iso in sorted(recent_by_day):
                dow = datetime.date.fromisoformat(d_iso).strftime("%a")
                lines.append(f"  {d_iso} ({dow}): " + "; ".join(recent_by_day[d_iso]))
    else:
        lines.append(
            "Exercise history: nothing logged in the last 4 weeks -- treat as sedentary/starting fresh"
        )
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
        out.append(
            {
                "time": f"{hh:02d}:{mm:02d}",
                "activity": seg["activity"],
                "duration_min": seg["duration_min"],
            }
        )
        cursor += seg["duration_min"]
    return out


def _claude_generate_workout_plan(stats_text, timeout=90):
    prompt = (
        "You are an experienced strength & conditioning coach building this "
        "person's workout schedule for the coming week. You're given their real "
        "profile below -- workout focus, coaching & training notes, equipment on hand, "
        "health conditions/limits, weight/BMI, BP, sleep, and their week-by-week "
        "completed exercise history -- so you can tailor every day to THEM and apply "
        "progressive overload instead of a generic template. Use ONLY the facts given "
        "below; never give medical diagnoses or estimate calories burned (the app "
        "calculates calories when logged).\n\n"
        "How to coach and scale this week:\n"
        "- Honor their primary workout focus, coaching notes, and available equipment FIRST. "
        "If their focus is core workouts, program real progressive core & stability sessions "
        "(e.g. 'Forearm plank (3x45s)', 'Side plank (3x30s/side)', 'Bird dogs (3x10/side)', "
        "'Dead bugs (3x10/side)', 'Bicycle crunches (3x15)', 'Russian twists (3x20)', "
        "'Leg raises (3x12)', 'Glute bridges (3x15)', 'Mountain climbers (3x30s)', "
        "'Superman holds (3x12)', 'Situps (3x15)'). ONLY prescribe equipment listed in "
        "their profile (never assume kettlebells, treadmill, or VR headsets unless listed).\n"
        "- ALWAYS prescribe concrete single-target sets x reps or hold times on every strength/core "
        "move (e.g. 'Pushups (3x12)', 'Bodyweight squats (3x15)', 'Lunges (3x10/leg)', "
        "'Forearm plank (3x45s)', 'Bird dogs (3x8/side)'). Do NOT write vague ranges like 12-15.\n"
        "- PROGRESSIVE OVERLOAD RULE: Look at the most recent week's completed exercises:\n"
        "  * If they completed 3+ active days consistently: progress completed moves by +2 reps/set "
        "or +5 to 10s on holds, or step up from 3 sets to 4 sets once hitting 16-20 reps.\n"
        "  * If they are just starting or missed most of last week: keep loads approachable and sustainable.\n"
        "- Respect any listed injuries, joint limits, or health conditions (e.g. avoid moves that "
        "aggravate listed injuries; keep steady breathing if blood pressure is elevated).\n"
        "- Structure a balanced 7-day week with rest or light recovery/mobility days mixed in "
        "(honor their schedule preference if given; otherwise 4-5 active days + 2-3 recovery/rest days).\n"
        "- For each active day, write 4-6 segments in order: a 5-min 'Warm-up stretch', "
        "3-4 main exercises with sets x reps, and a 5-min 'Cooldown stretch'. On light mobility days "
        "you may use 'Full-Body Stretching (12-stretch poster) - 12' or 'Strength & Mobility Yoga (9-pose poster) - 18'. "
        "Only include meditation if their notes ask for it.\n"
        "- Give only each segment's duration in whole minutes after ' - ' at the end of the line, "
        "never a clock time.\n\n"
        f"Data:\n{stats_text}\n\n"
        "Respond in exactly this format and nothing else: each of the 7 days (Sunday through "
        "Saturday, in order) as its own line-starting heading, followed by either the single word "
        "'Rest' on its own line, or 1-8 lines of '<segment name> - <duration minutes>':\n"
        + "\n".join(f"{d}\n<segments or Rest>" for d in WORKOUT_DAYS)
    )
    text = None
    if GEMINI_API_KEY and GEMINI_MODEL:
        try:
            resp = _gemini_chat(
                [{"role": "user", "content": [{"type": "text", "text": prompt}]}],
                timeout=max(timeout, 120),
            )
            text = "\n".join(
                b["text"] for b in resp.get("content", []) if b.get("type") == "text"
            ).strip() or None
        except AI_NETWORK_ERRORS as e:
            detail = (
                e.read().decode()[:300]
                if isinstance(e, urllib.error.HTTPError) and e.fp is not None
                else e
            )
            if not ANTHROPIC_API_KEY and not OLLAMA_URL:
                raise
            _log_error(f"workout-gemini failed, falling back: {detail}")
    if text is None and ANTHROPIC_API_KEY:
        try:
            url = f"{ANTHROPIC_BASE_URL}/v1/messages"
            body = json.dumps(
                {
                    "model": ANTHROPIC_MODEL,
                    "max_tokens": 4096,
                    "messages": [{"role": "user", "content": prompt}],
                }
            ).encode()
            req = urllib.request.Request(
                url,
                data=body,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": ANTHROPIC_API_KEY,
                    "anthropic-version": "2023-06-01",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read())
            text = "\n".join(
                b["text"] for b in data.get("content", []) if b.get("type") == "text"
            ).strip() or None
        except AI_NETWORK_ERRORS as e:
            if not OLLAMA_URL:
                raise
            _log_error("workout-claude failed, falling back to Ollama", e)
    if text is None:
        if not OLLAMA_URL:
            raise ValueError("no AI backend configured")
        resp = _ollama_chat(
            [{"role": "user", "content": [{"type": "text", "text": prompt}]}],
            timeout=max(timeout, 120),
        )
        text = "\n".join(
            b["text"] for b in resp.get("content", []) if b.get("type") == "text"
        )
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()

    # Split on day-name headings to get each day's raw block of lines.
    positions = []
    for day in WORKOUT_DAYS:
        m = re.search(
            rf"^\s*(?:#+\s*)?(?:\*\*)?{day}(?:\*\*)?\s*:?\s*$",
            text,
            re.IGNORECASE | re.MULTILINE,
        )
        if m:
            positions.append((day, m.start(), m.end()))
    positions.sort(key=lambda p: p[1])

    blocks = {}
    for i, (day, _start, end) in enumerate(positions):
        stop = positions[i + 1][1] if i + 1 < len(positions) else len(text)
        blocks[day] = text[end:stop]

    days = []
    for day in WORKOUT_DAYS:
        block = blocks.get(day, "")
        segments = []
        for line in block.splitlines():
            line = line.strip(" -\t*•")
            if not line or line.lower() == "rest":
                continue
            m = re.search(r"\s+[-–—]\s*(\d+)\s*(?:min(?:s|utes?)?|m)?\s*$", line, re.IGNORECASE)
            if m:
                act_text = line[:m.start()].strip(" -–—")
                dur_val = int(m.group(1))
            else:
                parts = [pt.strip() for pt in line.rsplit("-", 1)]
                if len(parts) != 2:
                    continue
                dur_match = re.search(r"\d+", parts[1])
                if not dur_match:
                    continue
                act_text = parts[0].strip(" -")
                dur_val = int(dur_match.group())
            if not act_text or dur_val <= 0:
                continue
            segments.append(
                {
                    "activity": act_text,
                    "duration_min": dur_val,
                }
            )
        days.append({"day": day.title(), "segments": segments})
    return days


def _anthropic_tools_to_ollama(tools):
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get(
                    "input_schema", {"type": "object", "properties": {}}
                ),
            },
        }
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
                tool_calls.append(
                    {
                        "function": {
                            "name": block["name"],
                            "arguments": block.get("input", {}),
                        }
                    }
                )
            elif btype == "tool_result":
                tool_results.append(block.get("content", ""))
        if tool_results:
            for r in tool_results:
                out.append(
                    {
                        "role": "tool",
                        "content": r if isinstance(r, str) else json.dumps(r),
                    }
                )
        else:
            entry = {"role": role, "content": "\n".join(text_parts)}
            if tool_calls:
                entry["tool_calls"] = tool_calls
            out.append(entry)
    return out


def _ollama_chat(messages, system=None, tools=None, timeout=90):
    """Local model backing chat endpoints, in the same Anthropic-style
    {"content": [blocks]} shape the chat loop and its persisted message
    history already use. Handles stringified tool arguments and older Ollama
    versions that reject the 'think' parameter."""
    if not OLLAMA_URL:
        raise ValueError("Ollama URL isn't configured — open Setup to connect Ollama or Claude.")
    ollama_messages = _anthropic_messages_to_ollama(messages, system)
    body = {
        "model": OLLAMA_MODEL,
        "messages": ollama_messages,
        "stream": False,
        "think": False,
    }
    if tools:
        body["tools"] = _anthropic_tools_to_ollama(tools)
    url = f"{OLLAMA_URL}/api/chat"

    def _post(payload):
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())

    try:
        data = _post(body)
    except urllib.error.HTTPError as e:
        err_body = ""
        with contextlib.suppress(Exception):
            err_body = e.read().decode("utf-8", errors="replace")
        # Older Ollama builds or models that don't support tools/think may 400
        retried = False
        if e.code == 400 and "think" in err_body.lower() and "think" in body:
            body2 = dict(body)
            body2.pop("think", None)
            data = _post(body2)
            retried = True
        elif e.code == 400 and "does not support tools" in err_body.lower() and "tools" in body:
            body2 = dict(body)
            body2.pop("tools", None)
            data = _post(body2)
            retried = True
        if not retried:
            raise urllib.error.HTTPError(
                e.url, e.code, f"{e.reason}: {err_body[:300]}", e.hdrs, None
            )

    msg = data.get("message") or {}
    content = []
    if msg.get("content"):
        content.append({"type": "text", "text": str(msg["content"])})
    for tc in msg.get("tool_calls") or []:
        fn = tc.get("function") if isinstance(tc, dict) else {}
        if not isinstance(fn, dict):
            continue
        raw_args = fn.get("arguments")
        if isinstance(raw_args, str):
            try:
                parsed_args = json.loads(raw_args)
            except json.JSONDecodeError:
                parsed_args = {}
        elif isinstance(raw_args, dict):
            parsed_args = raw_args
        else:
            parsed_args = {}
        content.append(
            {
                "type": "tool_use",
                "id": f"local_{uuid.uuid4().hex[:12]}",
                "name": fn.get("name"),
                "input": parsed_args if isinstance(parsed_args, dict) else {},
            }
        )
    return {"content": content}


def _strip_thinking_blocks(messages):
    """Remove Anthropic thinking / redacted_thinking blocks from message history.
    Needed whenever the system prompt or tool list changes mid-loop, since
    Anthropic binds thinking block signatures to the exact conversation prefix."""
    stripped = []
    for m in messages:
        c = m.get("content")
        if isinstance(c, list):
            kept = [
                b
                for b in c
                if not (
                    isinstance(b, dict)
                    and b.get("type") in ("thinking", "redacted_thinking")
                )
            ]
            if kept:
                stripped.append({"role": m["role"], "content": kept})
        elif c:
            stripped.append(m)
    return stripped


def _claude_chat(messages, system=None, tools=None, timeout=90, model=None):
    """Same {"content": [blocks]} in/out shape as _ollama_chat, against the
    Anthropic Messages API (raw HTTP like the rest of this stdlib-only app).
    Returned blocks (thinking included) go back to the API unchanged."""
    def _build_clean(src, drop_thinking=False):
        out = []
        for m in src:
            c = m["content"]
            if isinstance(c, str):
                c = [{"type": "text", "text": c}] if c.strip() else []
            else:
                has_thinking = any(
                    isinstance(b, dict)
                    and b.get("type") in ("thinking", "redacted_thinking")
                    for b in c
                )
                if drop_thinking:
                    c = [
                        b
                        for b in c
                        if not (
                            isinstance(b, dict)
                            and b.get("type") in ("thinking", "redacted_thinking")
                        )
                        and not (
                            isinstance(b, dict)
                            and b.get("type") == "text"
                            and not (b.get("text") or "").strip()
                        )
                    ]
                elif has_thinking:
                    # Keep signed thinking turns intact so prefix signatures stay valid
                    c = list(c)
                else:
                    c = [
                        b
                        for b in c
                        if not (
                            isinstance(b, dict)
                            and b.get("type") == "text"
                            and not (b.get("text") or "").strip()
                        )
                    ]
            if c:
                out.append({"role": m["role"], "content": c})
        return out

    def _send(clean_msgs):
        body = {
            "model": model or COACH_MODEL,
            "max_tokens": 16000,
            "messages": clean_msgs,
            "output_config": {"effort": "low"},
        }
        if system:
            body["system"] = system
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(
            f"{ANTHROPIC_BASE_URL}/v1/messages",
            data=json.dumps(body).encode(),
            method="POST",
            headers={
                "Content-Type": "application/json",
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
            },
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read()), body["model"]

    clean = _build_clean(messages, drop_thinking=False)
    try:
        data, used_model = _send(clean)
    except urllib.error.HTTPError as e:
        err_bytes = b""
        if e.fp is not None:
            with contextlib.suppress(Exception):
                err_bytes = e.read()
        err_text = err_bytes.decode("utf-8", errors="replace")
        has_thinking = any(
            isinstance(m.get("content"), list)
            and any(
                isinstance(b, dict)
                and b.get("type") in ("thinking", "redacted_thinking")
                for b in m["content"]
            )
            for m in clean
        )
        if (
            e.code == 400
            and has_thinking
            and "thinking" in err_text.lower()
            and (
                "signature" in err_text.lower()
                or "bound to a different conversation" in err_text.lower()
                or "prefix_mismatch" in err_text.lower()
            )
        ):
            _log_error(
                "coach-claude thinking signature mismatch; retrying without prior thinking blocks"
            )
            data, used_model = _send(_build_clean(messages, drop_thinking=True))
        else:
            raise urllib.error.HTTPError(
                e.url, e.code, e.msg, e.hdrs, io.BytesIO(err_bytes)
            ) from None
    if data.get("stop_reason") == "refusal":
        raise ValueError("model refused")
    u = data.get("usage") or {}
    print(
        f"coach-claude {used_model} in={u.get('input_tokens')} out={u.get('output_tokens')}",
        flush=True,
    )
    return {"content": data.get("content") or []}


def _gemini_clean_schema(schema):
    """Strip JSON-Schema keywords Gemini's functionDeclarations reject."""
    if not isinstance(schema, dict):
        return schema
    out = {}
    t = schema.get("type")
    if isinstance(t, list):
        non_null = [x for x in t if x != "null"]
        if non_null:
            out["type"] = non_null[0]
        if "null" in t:
            out["nullable"] = True
    elif t:
        out["type"] = t
    for k in ("description", "enum", "required", "nullable"):
        if k in schema:
            out[k] = schema[k]
    if "properties" in schema and isinstance(schema["properties"], dict):
        out["properties"] = {
            pk: _gemini_clean_schema(pv) for pk, pv in schema["properties"].items()
        }
    if "items" in schema:
        out["items"] = _gemini_clean_schema(schema["items"])
    return out


def _gemini_chat(messages, system=None, tools=None, timeout=120, model=None):
    """Same {"content": [blocks]} in/out shape as _claude_chat/_ollama_chat,
    against the Google Gemini generateContent REST API (pure stdlib HTTP)."""
    use_model = (model or GEMINI_MODEL).removeprefix("models/")
    id_to_name = {}
    contents = []
    for m in messages:
        role = "model" if m["role"] == "assistant" else "user"
        raw = m["content"]
        if isinstance(raw, str):
            raw = [{"type": "text", "text": raw}] if raw.strip() else []
        parts = []
        for b in raw:
            btype = b.get("type")
            if btype == "text":
                txt = b.get("text") or ""
                if txt.strip():
                    parts.append({"text": txt})
            elif btype == "tool_use":
                tid = b.get("id") or ""
                name = b.get("name") or ""
                if tid and name:
                    id_to_name[tid] = name
                part = {"functionCall": {"name": name, "args": b.get("input") or {}}}
                if b.get("_gemini_sig"):
                    part["thoughtSignature"] = b["_gemini_sig"]
                parts.append(part)
            elif btype == "tool_result":
                tid = b.get("tool_use_id") or ""
                fn_name = id_to_name.get(tid) or "tool"
                parts.append(
                    {
                        "functionResponse": {
                            "name": fn_name,
                            "response": {"result": str(b.get("content") or "")},
                        }
                    }
                )
        if not parts:
            continue
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"].extend(parts)
        else:
            contents.append({"role": role, "parts": parts})

    body = {
        "contents": contents,
        "generationConfig": {"maxOutputTokens": 8192},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if tools:
        body["tools"] = [
            {
                "functionDeclarations": [
                    {
                        "name": t["name"],
                        "description": t.get("description", ""),
                        "parameters": _gemini_clean_schema(t.get("input_schema") or {}),
                    }
                    for t in tools
                ]
            }
        ]

    url = f"{GEMINI_BASE_URL}/v1beta/models/{use_model}:generateContent"
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY,
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    cands = data.get("candidates") or []
    if not cands:
        raise ValueError("gemini returned no candidates")
    raw_parts = (cands[0].get("content") or {}).get("parts") or []
    out_blocks = []
    for p in raw_parts:
        if p.get("thought") is True:
            continue
        if "text" in p and (p["text"] or "").strip():
            out_blocks.append({"type": "text", "text": p["text"]})
        elif "functionCall" in p:
            fc = p["functionCall"] or {}
            blk = {
                "type": "tool_use",
                "id": f"gem_{uuid.uuid4().hex[:12]}",
                "name": fc.get("name") or "",
                "input": fc.get("args") or {},
            }
            if p.get("thoughtSignature"):
                blk["_gemini_sig"] = p["thoughtSignature"]
            out_blocks.append(blk)
    um = data.get("usageMetadata") or {}
    print(
        f"coach-gemini {use_model} in={um.get('promptTokenCount')} out={um.get('candidatesTokenCount')}",
        flush=True,
    )
    return {"content": out_blocks}


def _coach_chat(messages, system=None, tools=None, timeout=90):
    """Coach's model call: Gemini first when configured, then Claude, then local Ollama."""
    if GEMINI_API_KEY and GEMINI_MODEL:
        try:
            return _gemini_chat(messages, system=system, tools=tools, timeout=max(timeout, 120))
        except AI_NETWORK_ERRORS as e:
            if not (COACH_MODEL and ANTHROPIC_API_KEY) and not OLLAMA_URL:
                raise
            detail = (
                e.read().decode()[:300]
                if isinstance(e, urllib.error.HTTPError) and e.fp is not None
                else e
            )
            _log_error(f"coach-gemini failed, falling back: {detail}")
    if COACH_MODEL and ANTHROPIC_API_KEY:
        try:
            return _claude_chat(messages, system=system, tools=tools, timeout=timeout)
        except AI_NETWORK_ERRORS as e:
            if not OLLAMA_URL:
                raise
            detail = (
                e.read().decode()[:300]
                if isinstance(e, urllib.error.HTTPError) and e.fp is not None
                else e
            )
            _log_error(f"coach-claude failed, falling back to Ollama: {detail}")
    return _ollama_chat(messages, system=system, tools=tools, timeout=timeout)


def _ollama_generate_lines(prompt, timeout=60):
    """Local LLM via Ollama (see OLLAMA_URL), reached over the LAN.
    Used ONLY for creative dish-name ideas -- every nutrition number shown to
    the user still comes from USDA/OFF, never from the model, since a small local
    model has no business inventing calorie counts for a health tracker."""
    url = f"{OLLAMA_URL}/api/generate"
    body = json.dumps(
        {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "think": False}
    ).encode()
    req = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    text = data.get("response", "")
    lines = [ln.strip(" -*\t•") for ln in text.splitlines()]
    return [ln for ln in lines if ln]


# Whole fresh produce a person buys as one piece, never fewer -- extend this
# list if another one comes up (garlic cloves, lemon wedges, etc. all hit the
# same problem). Kept as a plain list, not an AI call: two live trials of
# asking qwen3:8b to do this same judgment gave two different wrong answers
# (once it stripped every line's count, once it edited the wrong line
# entirely) -- not safe to point at a live shopping list. A fixed list
# is less clever but actually correct every time.
WHOLE_PRODUCE_ITEMS = [
    "avocado",
    "onion",
    "garlic",
    "lemon",
    "lime",
    "tomato",
    "bell pepper",
    "cucumber",
    "apple",
    "banana",
    "orange",
    "potato",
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
    it (e.g. collapsing 'Avocado slice x5' -> 'Avocado').
    Returns the plain produce name to substitute, or None to leave the line
    untouched -- e.g. a bare '2 avocados' with no portion wording is already
    a real shopping quantity."""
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
    rest = name[m.end() :].strip(" ,")
    if not rest:
        return None
    return rest[0].upper() + rest[1:]


def _simplify_shopping_line(name):
    """Dispatches to whichever line-simplification rule applies (whole
    produce, then spoon-measured condiments), or None if neither does."""
    return _simplify_produce_line(name) or _simplify_spoon_measured_line(name)


def _ollama_generate_recipe(dish, timeout=90):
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
    body = json.dumps(
        {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False, "think": False}
    ).encode()
    req = urllib.request.Request(
        url, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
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

    ingredients = clean(text[i_idx + len("INGREDIENTS") : s_idx], 60, 6)
    instructions = clean(text[s_idx + len("INSTRUCTIONS") :], 200, 8)
    return ingredients, instructions


def _ollama_parse_meal_text(text, timeout=90, chat=None):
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
    result = (chat or _ollama_chat)(
        messages, system=system, tools=[PARSE_MEAL_TOOL], timeout=timeout
    )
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
            desc = f"{p.get('modifier', '')} {(p.get('measureUnit') or {}).get('name', '')}".strip().lower()
            if (
                unit_key
                and p.get("gramWeight")
                and (unit_key in desc or desc in unit_key)
            ):
                return quantity * p["gramWeight"], "usda_portion"

    try:
        lines = _ollama_generate_lines(
            f"How many grams is {quantity} {unit} of {food_name}? "
            "Reply with ONLY the number of grams, nothing else."
        )
        for line in lines:
            m = re.search(r"[\d.]+", line)
            if m:
                grams = float(
                    m.group()
                )  # prompt already asked for the total, not per-unit
                cap = quantity * UNIT_GRAM_CAPS.get(unit_key, DEFAULT_UNIT_GRAM_CAP)
                return min(grams, cap), "estimated"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError):
        pass
    return quantity * 100, "estimated"


# ---------- Coach: nutritionist persona (added 2026-11-10) ----------
# One ongoing coach "relationship" per person, persisted server-side so it's the
# same conversation on every device. Starts with an intake interview like a new
# client, then switches to day-to-day coaching. Same non-negotiables as the rest
# of the app: the model narrates and asks questions, the APP does every number
# (targets come from _coach_compute_targets, food numbers from USDA/OFF or the
# person's own saved/recent foods), and nothing gets written to the diary or
# goals until the person taps a confirm button.

COACH_NAME = "Coach"
COACH_HISTORY_FOR_MODEL = 16  # visible messages replayed to the model each turn

INTAKE_TOPICS = [
    (
        "goal",
        "Why they're here and their main goal: a goal weight, roughly by when, and why it matters to them personally",
    ),
    (
        "basics",
        "Their sex (needed for the calorie math) and a quick confirm of the age/height on file",
    ),
    (
        "health",
        "Health picture: confirm the conditions and meds on file, their last A1c if they know it, any diet instructions from their doctor, any kidney problems or food allergies",
    ),
    (
        "typical_day",
        "Walk through a typical day of eating from waking up to bedtime, with rough portions and times",
    ),
    (
        "drinks",
        "What they drink in a day: coffee and what goes in it, soda, juice, alcohol, water",
    ),
    (
        "snacking",
        "Snacking: what, when, how much, and what sets it off (boredom, stress, evenings, TV)",
    ),
    (
        "schedule",
        "Work schedule or shifts and how meals fit around it; who cooks, how often they eat out or get takeout",
    ),
    (
        "activity",
        "How active they are now and what kind of movement they'd realistically keep doing",
    ),
    ("sleep_stress", "Sleep and stress"),
    (
        "history",
        "What they've tried before: what worked, what didn't, and why they stopped",
    ),
    ("preferences", "Foods they love and won't give up, and foods they can't stand"),
]
INTAKE_TOPIC_KEYS = [k for k, _ in INTAKE_TOPICS]
FITNESS_INTAKE_TOPICS = [
    (
        "fitness_goal",
        "What they want to focus on (e.g. core strength, general strength, cardio, mobility, or staying consistent)",
    ),
    (
        "equipment",
        "What gear and space they have (bodyweight/mat only, dumbbells, kettlebells, pull-up bar, gym, etc.)",
    ),
    (
        "schedule",
        "How many days a week, how many minutes per workout, and what time of day works best",
    ),
    (
        "limits",
        "Any injuries, sore joints, lower-back/knee issues, or movements they want to avoid",
    ),
]
FITNESS_INTAKE_TOPIC_KEYS = [k for k, _ in FITNESS_INTAKE_TOPICS]
ALL_INTAKE_TOPIC_KEYS = INTAKE_TOPIC_KEYS + FITNESS_INTAKE_TOPIC_KEYS
ACTIVITY_FACTORS = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "active": 1.725}

COACH_RECORD_INTAKE_TOOL = {
    "name": "record_intake",
    "description": (
        "Save what the client told you about one intake topic, as a short factual summary in "
        "your own words (1-3 sentences, include specifics). Call it "
        "as soon as a topic has been answered, then move on to the next topic. Also fill the "
        "optional structured fields whenever the client has given them."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "topic": {"type": "string", "enum": ALL_INTAKE_TOPIC_KEYS},
            "summary": {"type": "string"},
            "sex": {"type": "string", "enum": ["male", "female"]},
            "goal_weight_lb": {"type": "number"},
            "activity_level": {"type": "string", "enum": list(ACTIVITY_FACTORS)},
        },
        "required": ["topic", "summary"],
    },
}
COACH_SWITCH_MODE_TOOL = {
    "name": "switch_coach_mode",
    "description": (
        "Switch between 'fitness' mode (workouts/core/exercise coaching only, no food or calorie "
        "intake) and 'nutrition' mode (full nutrition + fitness coaching). Call this immediately "
        "whenever the client says they don't want to track calories/food and just want workout or "
        "core coaching."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "mode": {"type": "string", "enum": ["fitness", "nutrition"]},
            "focus": {
                "type": "string",
                "description": "Short note on what they want to focus on, e.g. 'core workouts'",
            },
        },
        "required": ["mode"],
    },
}
COACH_PROPOSE_WORKOUT_TOOL = {
    "name": "propose_workout_plan",
    "description": (
        "Propose a workout routine to add to the client's Workout calendar and Visual Guide. "
        "Use specific exercise names with sets x reps or hold times (e.g. 'Warm-up stretch', "
        "'Bird dogs (3x8/side)', 'Dead bugs (3x10/side)', 'Forearm plank (3x45s)', "
        "'Side plank (3x30s/side)', 'Bicycle crunches (3x15)', 'Russian twists (3x20)', "
        "'Leg raises (3x12)', 'Glute bridges (3x15)', 'Mountain climbers (3x30s)', "
        "'Superman holds (3x12)', 'Pushups (3x12)', 'Bodyweight squats (3x15)', "
        "'Lunges (3x10/leg)', 'Cooldown stretch'). Nothing is scheduled until they tap confirm."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "Short name for this plan, e.g. 'Core Strength Week'",
            },
            "days": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "day_offset": {
                            "type": "integer",
                            "description": "0 = today, 1 = tomorrow, 2 = in 2 days, etc. (0..6)",
                        },
                        "exercises": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "activity": {"type": "string"},
                                    "duration_min": {"type": "number"},
                                },
                                "required": ["activity", "duration_min"],
                            },
                        },
                    },
                    "required": ["day_offset", "exercises"],
                },
            },
        },
        "required": ["days"],
    },
}
COACH_FINISH_INTAKE_TOOL = {
    "name": "finish_intake",
    "description": (
        "Call once every intake topic is covered. The app then calculates daily targets from the "
        "intake and shows them to the client to approve. Do not put any numbers in your reply."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "client_summary": {
                "type": "string",
                "description": "3-5 sentence summary of this client for your file",
            },
            "focus_areas": {
                "type": "array",
                "items": {"type": "string"},
                "description": "the 2-3 specific things to work on first, in priority order",
            },
            "pace": {
                "type": "string",
                "enum": ["gentle", "steady", "aggressive"],
                "description": "how fast they want to lose: gentle ~0.5 lb/wk, steady ~1, aggressive ~1.5",
            },
        },
        "required": ["client_summary", "focus_areas", "pace"],
    },
}
COACH_REMEMBER_TOOL = {
    "name": "remember",
    "description": (
        "Add a lasting fact about the client to your file (a preference, schedule change, struggle, "
        "a win, something to follow up on). Short, one sentence."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"note": {"type": "string"}},
        "required": ["note"],
    },
}
COACH_GET_PROGRESS_TOOL = {
    "name": "get_progress",
    "description": (
        "Get the client's real tracked numbers for the last N days: weight trend, food-logging "
        "consistency and averages, exercise, blood pressure, sleep. Use for any question about "
        "progress beyond the 14-day snapshot you already have."
    ),
    "input_schema": {
        "type": "object",
        "properties": {"days": {"type": "integer", "description": "7 to 90"}},
        "required": ["days"],
    },
}
COACH_GET_FOOD_LOG_TOOL = {
    "name": "get_food_log",
    "description": "Get exactly what the client logged, item by item, for a date range (max 14 days).",
    "input_schema": {
        "type": "object",
        "properties": {
            "start_date": {"type": "string", "description": "YYYY-MM-DD"},
            "end_date": {"type": "string", "description": "YYYY-MM-DD"},
        },
        "required": ["start_date", "end_date"],
    },
}
COACH_LOG_FOOD_TOOL = {
    "name": "log_food",
    "description": (
        "Call immediately whenever the client mentions something they ate or drank -- no asking "
        "first. Pass their description here, one call per meal. The app "
        "looks up real nutrition data (their own usual foods first) and shows them a card to "
        "confirm before anything is logged. Never estimate calories yourself."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "description": {
                "type": "string",
                "description": "what they ate, in their words, with amounts",
            },
            "meal": {"type": "string", "enum": list(MEALS)},
            "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
        },
        "required": ["description", "meal"],
    },
}
COACH_INTAKE_TOOLS = [COACH_RECORD_INTAKE_TOOL, COACH_FINISH_INTAKE_TOOL, COACH_SWITCH_MODE_TOOL]
COACH_LOG_EXERCISE_TOOL = {
    "name": "log_exercise",
    "description": (
        "Show the client a one-tap workout card to confirm and log exercises they just did "
        "(e.g. stretching, pushups, situps, squats, treadmill walk, kettlebell). "
        "Do NOT state or estimate calories burned -- the app computes calories from their weight and duration."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "activity": {"type": "string", "description": "Activity name, e.g. Pushups, Stretching, Treadmill walk"},
                        "duration_min": {"type": "number", "description": "Duration in minutes"},
                        "intensity": {
                            "type": "string",
                            "enum": ["light", "moderate", "vigorous"],
                            "description": "Effort level",
                        },
                    },
                    "required": ["activity", "duration_min"],
                },
            },
            "date": {"type": "string", "description": "YYYY-MM-DD, omit for today"},
        },
        "required": ["items"],
    },
}


def _estimate_met(activity, intensity=None):
    low = (activity or "").lower()
    if re.search(r"meditat|zazen|mindful|breathwork", low):
        return 1.0
    if re.search(r"stretch|cooldown|cool down|warm-up|warm up|warmup|mobility", low):
        return 2.5
    if re.search(r"psvr|vr cardio|vr workout|vr fitness|beat saber|pistol whip|synth riders|ohshape|drums rock|kayak vr|crisis brigade", low):
        return 7.5 if intensity == "vigorous" else (4.0 if intensity == "light" else 6.0)
    if re.search(r"pushup|push-up|push up|situp|sit-up|sit up|squat|burpee|lunge|plank|crunch|jumping jack|calisthenics|bodyweight", low):
        return 8.0 if intensity == "vigorous" else (4.5 if intensity == "light" else 6.5)
    if re.search(r"kettlebell|\bkb\b", low):
        return 7.5 if intensity == "vigorous" else 6.0
    if re.search(r"treadmill|walk|march", low):
        return 4.5 if intensity == "vigorous" else 3.5
    if re.search(r"run|jog|sprint", low):
        return 9.5
    if re.search(r"hiit|circuit|interval", low):
        return 8.0
    if "yoga" in low:
        return 3.0
    if re.search(r"bike|cycl", low):
        return 7.5
    if "swim" in low:
        return 7.0
    if re.search(r"weight|lift|dumbbell|barbell|strength", low):
        return 6.0 if intensity == "vigorous" else 5.0
    if intensity == "light":
        return 3.0
    if intensity == "vigorous":
        return 8.0
    return 5.0


COACH_GET_MEAL_PLAN_TOOL = {
    "name": "get_meal_plan",
    "description": (
        "Read the client's Meal Plan calendar (including permanent/standing meals, ingredients, "
        "and daily calorie/macro/sodium totals vs goals) for a date range (max 14 days). "
        "Always call this before proposing meal-plan edits or building a shopping list."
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

COACH_PROPOSE_MEAL_PLAN_TOOL = {
    "name": "propose_meal_plan",
    "description": (
        "Show the client a one-tap preview card to add, swap, or remove meals on their Meal Plan "
        "calendar (or add/skip/remove permanent standing meals). Nothing is saved until they tap Apply. "
        "Reuse exact saved meal names from get_meal_plan/custom foods whenever possible (the app fills "
        "exact saved macros and ingredients automatically). For new dinners/recipes, supply realistic "
        "calories, protein, carbs, fat, sodium, fiber, sugar, ingredients list, and brief instructions."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {
                "type": "string",
                "description": "Short headline for the card, e.g. 'Swap Tue dinner to steak' or 'Meal plan for next week'",
            },
            "items": {
                "type": "array",
                "description": "Planned meals to add or replace",
                "items": {
                    "type": "object",
                    "properties": {
                        "date": {"type": "string", "description": "YYYY-MM-DD"},
                        "meal": {"type": "string", "enum": list(MEALS)},
                        "name": {"type": "string", "description": "Dish/meal name"},
                        "replace": {
                            "type": "boolean",
                            "description": "If true (default), replaces existing planned meal(s) in that date+meal slot",
                        },
                        "calories": {"type": "number"},
                        "protein": {"type": "number"},
                        "carbs": {"type": "number"},
                        "fat": {"type": "number"},
                        "sodium": {"type": "number"},
                        "fiber": {"type": "number"},
                        "sugar": {"type": "number"},
                        "serving_qty": {"type": "number"},
                        "serving_unit": {"type": "string"},
                        "ingredients": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Grocery-ready ingredient lines for 1 serving",
                        },
                        "instructions": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Short cooking/prep steps",
                        },
                    },
                    "required": ["date", "meal", "name"],
                },
            },
            "remove": {
                "type": "array",
                "description": "Optional planned meals to remove (or standing meals to skip on a date)",
                "items": {
                    "type": "object",
                    "properties": {
                        "date": {"type": "string", "description": "YYYY-MM-DD"},
                        "meal": {"type": "string", "enum": list(MEALS)},
                        "name": {"type": "string", "description": "Optional meal name to target"},
                    },
                    "required": ["date", "meal"],
                },
            },
            "standing": {
                "type": "array",
                "description": "Optional permanent/standing meal actions (add, skip a date, or remove)",
                "items": {
                    "type": "object",
                    "properties": {
                        "action": {"type": "string", "enum": ["add", "skip", "remove"]},
                        "standing_id": {"type": "integer", "description": "ID from get_meal_plan for skip/remove"},
                        "date": {"type": "string", "description": "YYYY-MM-DD when action='skip'"},
                        "meal": {"type": "string", "enum": list(MEALS)},
                        "weekdays": {
                            "type": "string",
                            "description": "Comma-separated Python weekday numbers 0=Mon..6=Sun, e.g. '0,1,2,3,4,5,6'",
                        },
                        "name": {"type": "string"},
                        "start_date": {"type": "string", "description": "YYYY-MM-DD"},
                        "calories": {"type": "number"},
                        "protein": {"type": "number"},
                        "carbs": {"type": "number"},
                        "fat": {"type": "number"},
                        "sodium": {"type": "number"},
                        "fiber": {"type": "number"},
                        "sugar": {"type": "number"},
                        "ingredients": {"type": "array", "items": {"type": "string"}},
                        "instructions": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["action"],
                },
            },
        },
        "required": ["title"],
    },
}

COACH_PROPOSE_SHOPPING_LIST_TOOL = {
    "name": "propose_shopping_list",
    "description": (
        "Show the client an interactive grocery checklist card to review (uncheck items they already "
        "have) and push to their connected shopping list or copy to clipboard. Pass start_date + end_date "
        "to pull and simplify all ingredients from their Meal Plan, and/or pass explicit items to add."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Short label, e.g. 'Groceries for next week'"},
            "start_date": {"type": "string", "description": "Optional Meal Plan start date YYYY-MM-DD"},
            "end_date": {"type": "string", "description": "Optional Meal Plan end date YYYY-MM-DD"},
            "items": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Optional extra or standalone grocery items, e.g. ['Chicken breast 3 lb', 'Apples']",
            },
        },
    },
}

COACH_GET_WORKOUT_PLAN_TOOL = {
    "name": "get_workout_plan",
    "description": (
        "Read the client's scheduled Workout Calendar (planned_exercises) and completed workouts "
        "for a date range (max 14 days), plus their equipment and preferred workout time. "
        "Always call this before proposing workout calendar edits."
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

COACH_EDIT_WORKOUT_CALENDAR_TOOL = {
    "name": "edit_workout_calendar",
    "description": (
        "Show the client a one-tap preview card to add, swap, replace, or remove exercises on specific "
        "dates of their Workout Calendar (planned_exercises). Nothing changes until they tap Apply."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "title": {"type": "string", "description": "Short headline, e.g. 'Swap Wed exercise' or 'Adjust Thu cardio'"},
            "days": {
                "type": "array",
                "description": "Workout days to add or replace",
                "items": {
                    "type": "object",
                    "properties": {
                        "date": {"type": "string", "description": "YYYY-MM-DD"},
                        "replace_day": {
                            "type": "boolean",
                            "description": "If true, replaces all planned exercises on this date with items below",
                        },
                        "items": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "time": {"type": "string", "description": "HH:MM (24h), e.g. '08:30'"},
                                    "activity": {"type": "string", "description": "Exercise name with concrete sets x reps"},
                                    "duration_min": {"type": "number"},
                                    "notes": {"type": "string"},
                                },
                                "required": ["activity", "duration_min"],
                            },
                        },
                    },
                    "required": ["date", "items"],
                },
            },
            "remove": {
                "type": "array",
                "description": "Optional planned exercises to remove (use activity='*' to clear a whole day)",
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {"type": "integer", "description": "Optional planned_exercises id"},
                        "date": {"type": "string", "description": "YYYY-MM-DD"},
                        "activity": {"type": "string", "description": "Exercise name (or '*' to clear the whole date)"},
                    },
                },
            },
        },
        "required": ["title"],
    },
}

COACH_GET_HEALTH_DETAILS_TOOL = {
    "name": "get_health_details",
    "description": (
        "Read the client's recent weight entries, daily water intake, blood pressure readings, "
        "blood sugar/A1C entries, sleep logs, medications list + recent doses, and current goals/conditions."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "days": {"type": "integer", "description": "7 to 90, default 14"},
        },
    },
}

COACH_PROPOSE_HEALTH_LOG_TOOL = {
    "name": "propose_health_log",
    "description": (
        "Show the client a one-tap confirmation card to log one or more health entries: "
        "water intake, weight, blood pressure, blood sugar/A1C, sleep, or medication doses. "
        "Nothing is saved until they tap Save."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "water": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
                    "oz": {"type": "number", "description": "Fluid ounces"},
                    "mode": {"type": "string", "enum": ["add", "set"], "description": "add (default) adds to day total; set replaces day total"},
                },
                "required": ["oz"],
            },
            "weight": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
                    "lb": {"type": "number", "description": "Weight in pounds"},
                },
                "required": ["lb"],
            },
            "bp": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
                    "time": {"type": "string", "description": "HH:MM (24h)"},
                    "systolic": {"type": "integer"},
                    "diastolic": {"type": "integer"},
                    "pulse": {"type": "integer"},
                    "notes": {"type": "string"},
                },
                "required": ["systolic", "diastolic"],
            },
            "glucose": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
                    "time": {"type": "string", "description": "HH:MM (24h)"},
                    "reading_mgdl": {"type": "number"},
                    "a1c_pct": {"type": "number"},
                    "context": {"type": "string", "description": "e.g. fasting, pre-meal, post-meal, bedtime, lab"},
                    "notes": {"type": "string"},
                },
            },
            "sleep": {
                "type": "object",
                "properties": {
                    "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
                    "duration_hours": {"type": "number"},
                    "bedtime": {"type": "string"},
                    "wake_time": {"type": "string"},
                    "quality": {"type": "string", "enum": ["poor", "fair", "good", "great"]},
                    "notes": {"type": "string"},
                },
                "required": ["duration_hours"],
            },
            "medications": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "date": {"type": "string", "description": "YYYY-MM-DD, default today"},
                        "time": {"type": "string", "description": "HH:MM (24h)"},
                        "name": {"type": "string"},
                        "dosage": {"type": "string"},
                        "notes": {"type": "string"},
                    },
                    "required": ["name"],
                },
            },
        },
    },
}

COACH_PROPOSE_TARGETS_TOOL = {
    "name": "propose_targets",
    "description": (
        "Show the client a one-tap comparison card to update their daily nutrition and water goals "
        "(calories, protein, carbs, fat, sodium, optional water_oz). Nothing changes until they tap Apply."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "calories": {"type": "number"},
            "protein": {"type": "number"},
            "carbs": {"type": "number"},
            "fat": {"type": "number"},
            "sodium": {"type": "number"},
            "water_oz": {"type": "number"},
            "why": {
                "type": "array",
                "items": {"type": "string"},
                "description": "2-4 short bullet reasons for these target numbers",
            },
        },
        "required": ["calories", "protein", "carbs", "fat", "sodium"],
    },
}

COACH_ACTIVE_TOOLS = [
    COACH_LOG_FOOD_TOOL,
    COACH_LOG_EXERCISE_TOOL,
    COACH_PROPOSE_WORKOUT_TOOL,
    COACH_GET_WORKOUT_PLAN_TOOL,
    COACH_EDIT_WORKOUT_CALENDAR_TOOL,
    COACH_GET_MEAL_PLAN_TOOL,
    COACH_PROPOSE_MEAL_PLAN_TOOL,
    COACH_PROPOSE_SHOPPING_LIST_TOOL,
    COACH_GET_HEALTH_DETAILS_TOOL,
    COACH_PROPOSE_HEALTH_LOG_TOOL,
    COACH_PROPOSE_TARGETS_TOOL,
    COACH_GET_PROGRESS_TOOL,
    COACH_GET_FOOD_LOG_TOOL,
    COACH_REMEMBER_TOOL,
    COACH_RECORD_INTAKE_TOOL,
    COACH_SWITCH_MODE_TOOL,
]
COACH_FITNESS_ACTIVE_TOOLS = [
    COACH_LOG_EXERCISE_TOOL,
    COACH_PROPOSE_WORKOUT_TOOL,
    COACH_GET_WORKOUT_PLAN_TOOL,
    COACH_EDIT_WORKOUT_CALENDAR_TOOL,
    COACH_GET_HEALTH_DETAILS_TOOL,
    COACH_PROPOSE_HEALTH_LOG_TOOL,
    COACH_GET_PROGRESS_TOOL,
    COACH_REMEMBER_TOOL,
    COACH_SWITCH_MODE_TOOL,
]

COACH_CARD_KINDS = (
    "log_proposal",
    "exercise_proposal",
    "targets",
    "workout_plan",
    "meal_plan_proposal",
    "shopping_list_proposal",
    "workout_plan_proposal",
    "health_log_proposal",
)

COACH_RULES = (
    "RULES (never break these):\n"
    "- Never invent tracked stats or past log numbers. Only quote numbers that appear in the client "
    "file, snapshot, or a tool result. If you need data you don't have, call a tool; if it isn't tracked, say so.\n"
    "- Never state calories or macros for a food the client already ate from memory — call log_food. "
    "(For brand-new recipes you propose inside propose_meal_plan, supply realistic macros and ingredients; "
    "for any saved/usual meal, use its exact saved name so the app fills exact database numbers.)\n"
    "- Never frame food as a reward for exercise or as something earned.\n"
    "- No medication changes, dosing, or handling low blood sugar. For those, or anything "
    "alarming (BP 180/120 or higher, chest pain, very high or low sugars, fainting), tell them "
    "to contact their doctor, or 911 in an emergency.\n"
    "- You are not a licensed dietitian. When it really matters, suggest raising it with their "
    "doctor or a registered dietitian.\n"
    "- Plain text only, no markdown headings or tables. Keep replies short: 2-5 sentences, "
    "one question at a time."
)


def _coach_init_tables(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS coach_profile (
            person TEXT PRIMARY KEY,
            status TEXT NOT NULL DEFAULT 'intake',
            profile_json TEXT NOT NULL DEFAULT '{}',
            started_date TEXT,
            completed_date TEXT
        );
        CREATE TABLE IF NOT EXISTS coach_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            person TEXT NOT NULL,
            created_at TEXT NOT NULL,
            role TEXT NOT NULL,
            text TEXT NOT NULL DEFAULT '',
            kind TEXT NOT NULL DEFAULT 'chat',
            payload TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_coach_messages_person ON coach_messages(person, id);
        CREATE TABLE IF NOT EXISTS coach_checkins (
            person TEXT NOT NULL,
            kind TEXT NOT NULL,
            date TEXT NOT NULL,
            PRIMARY KEY (person, kind, date)
        );
        """
    )


def _coach_load(person):
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM coach_profile WHERE person=?", (person,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    try:
        d["profile"] = json.loads(d.pop("profile_json") or "{}")
    except json.JSONDecodeError:
        d["profile"] = {}
    d["profile"].setdefault("answers", {})
    d["profile"].setdefault("notes", [])
    return d


def _coach_save(person, status, profile, started=None, completed=None):
    conn = get_db()
    conn.execute(
        "INSERT INTO coach_profile(person, status, profile_json, started_date, completed_date) "
        "VALUES (?,?,?,?,?) ON CONFLICT(person) DO UPDATE SET status=excluded.status, "
        "profile_json=excluded.profile_json, "
        "started_date=COALESCE(excluded.started_date, coach_profile.started_date), "
        "completed_date=COALESCE(excluded.completed_date, coach_profile.completed_date)",
        (person, status, json.dumps(profile), started, completed),
    )
    conn.commit()
    conn.close()


def _coach_add_message(person, role, text, kind="chat", payload=None):
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO coach_messages(person, created_at, role, text, kind, payload) VALUES (?,?,?,?,?,?)",
        (
            person,
            datetime.datetime.utcnow().isoformat(timespec="seconds") + "Z",
            role,
            text or "",
            kind,
            json.dumps(payload) if payload is not None else None,
        ),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def _coach_messages(person, limit=200):
    conn = get_db()
    rows = conn.execute(
        "SELECT id, created_at, role, text, kind, payload FROM coach_messages WHERE person=? "
        "ORDER BY id DESC LIMIT ?",
        (person, limit),
    ).fetchall()
    conn.close()
    out = []
    for r in reversed(rows):
        d = dict(r)
        d["payload"] = json.loads(d["payload"]) if d["payload"] else None
        out.append(d)
    return out


def _coach_history_for_model(rows):
    """Visible chat -> model turns. Cards become an '(App note: ...)' on the user
    side, never text in the coach's own voice: when the note sat in the
    assistant turn, the 8B model started *imitating* it ("[Showed a card...]")
    instead of actually calling log_food. Consecutive same-role turns merge."""
    turns = []

    def add(role, text):
        text = (text or "").strip()
        if not text:
            return
        if turns and turns[-1]["role"] == role:
            turns[-1]["content"] += "\n\n" + text
        else:
            turns.append({"role": role, "content": text})

    for m in rows:
        p = m.get("payload") or {}
        if m["kind"] == "checkin":
            add("assistant", m["text"])
            continue
        add("assistant" if m["role"] == "assistant" else "user", m["text"])
        if m["kind"] == "log_proposal" and p.get("label"):
            add(
                "user",
                f"(App note: the app read a nutrition label photo -- {_coach_label_summary(p)} "
                f"Log card status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "log_proposal":
            names = ", ".join(i.get("name", "?") for i in p.get("items", []))
            add(
                "user",
                f"(App note: the app showed a log card for {p.get('meal', '')} with {names}. "
                f"Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "exercise_proposal":
            acts = ", ".join(i.get("activity", "?") for i in p.get("items", []))
            add(
                "user",
                f"(App note: the app showed a workout log card for {p.get('date', '')} with {acts}. "
                f"Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "meal_plan_proposal":
            cnt = len(p.get("items") or []) + len(p.get("remove") or []) + len(p.get("standing") or [])
            add(
                "user",
                f"(App note: the app showed a Meal Plan proposal card '{p.get('title', 'Meal plan')}' "
                f"with {cnt} change(s). Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "shopping_list_proposal":
            cnt = len(p.get("items") or [])
            add(
                "user",
                f"(App note: the app showed a Shopping List card '{p.get('title', 'Shopping list')}' "
                f"with {cnt} item(s). Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "workout_plan_proposal":
            cnt = sum(len(d.get("items") or []) for d in (p.get("days") or [])) + len(p.get("remove") or [])
            add(
                "user",
                f"(App note: the app showed a Workout Calendar proposal card '{p.get('title', 'Workout plan')}' "
                f"with {cnt} change(s). Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "health_log_proposal":
            labels = ", ".join(e.get("label", "?") for e in (p.get("entries") or []))
            add(
                "user",
                f"(App note: the app showed a Health Log card with {labels}. "
                f"Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "targets":
            add(
                "user",
                f"(App note: the app showed new daily targets. Status: {p.get('status', 'pending')}.)",
            )
        elif m["kind"] == "workout_plan":
            add(
                "user",
                f"(App note: the app showed a proposed workout plan '{p.get('title', 'Workout plan')}'. "
                f"Status: {p.get('status', 'pending')}.)",
            )
    return turns


def _coach_person_prefs(person):
    conn = get_db()
    row = conn.execute(
        "SELECT prefs_json FROM person_prefs WHERE person=?", (person,)
    ).fetchone()
    conn.close()
    if row and row["prefs_json"]:
        with contextlib.suppress(json.JSONDecodeError, TypeError):
            data = json.loads(row["prefs_json"])
            if isinstance(data, dict):
                return data
    return {}


def _coach_mode(person, prof):
    p = (prof or {}).get("profile") or {}
    if p.get("mode") in ("fitness", "nutrition"):
        return p["mode"]
    prefs = _coach_person_prefs(person)
    tr = prefs.get("track") if isinstance(prefs.get("track"), dict) else {}
    if tr.get("food") is False:
        return "fitness"
    return "nutrition"


def _coach_topics_for_mode(mode):
    return FITNESS_INTAKE_TOPICS if mode == "fitness" else INTAKE_TOPICS


def _coach_goals(person):
    conn = get_db()
    row = conn.execute("SELECT * FROM goals WHERE person=?", (person,)).fetchone()
    conn.close()
    return dict(row) if row else {}


def _coach_latest_weight(person):
    conn = get_db()
    row = conn.execute(
        "SELECT date, lb FROM weight_entries WHERE person=? ORDER BY date DESC LIMIT 1",
        (person,),
    ).fetchone()
    conn.close()
    return (row["lb"], row["date"]) if row else (None, None)


def _coach_avg_weight(person, end_date, days):
    start = (
        datetime.date.fromisoformat(end_date) - datetime.timedelta(days=days - 1)
    ).isoformat()
    conn = get_db()
    rows = conn.execute(
        "SELECT lb FROM weight_entries WHERE person=? AND date>=? AND date<=?",
        (person, start, end_date),
    ).fetchall()
    conn.close()
    return (sum(r["lb"] for r in rows) / len(rows), len(rows)) if rows else (None, 0)


def _coach_stall_check(person, today):
    """Flat trend = 7-day average moved less than 1 lb vs the 7 days ending 3
    weeks earlier, with enough weigh-ins on both ends to trust it."""
    now_avg, n_now = _coach_avg_weight(person, today, 7)
    then_end = (
        datetime.date.fromisoformat(today) - datetime.timedelta(days=21)
    ).isoformat()
    then_avg, n_then = _coach_avg_weight(person, then_end, 7)
    if now_avg is None or then_avg is None or n_now < 2 or n_then < 2:
        return None
    return {
        "now_avg": round(now_avg, 1),
        "then_avg": round(then_avg, 1),
        "change": round(now_avg - then_avg, 1),
        "stalled": abs(now_avg - then_avg) < 1.0,
    }


def _coach_progress_text(person, days, today):
    days = max(7, min(int(num(days, 14)), 90))
    start_d = datetime.date.fromisoformat(today) - datetime.timedelta(days=days - 1)
    start = start_d.isoformat()
    goals = _coach_goals(person)
    conn = get_db()
    weights = conn.execute(
        "SELECT date, lb FROM weight_entries WHERE person=? AND date>=? AND date<=? ORDER BY date",
        (person, start, today),
    ).fetchall()
    diary = conn.execute(
        "SELECT date, calories, protein, carbs, fat, sodium, fiber FROM diary_entries "
        "WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    ex = conn.execute(
        "SELECT date, activity, duration_min FROM exercise_entries WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    bp = conn.execute(
        "SELECT date, systolic, diastolic FROM bp_readings WHERE person=? AND date>=? AND date<=? ORDER BY date",
        (person, start, today),
    ).fetchall()
    sleep = conn.execute(
        "SELECT duration_hours FROM sleep_entries WHERE person=? AND date>=? AND date<=?",
        (person, start, today),
    ).fetchall()
    last_log = conn.execute(
        "SELECT MAX(date) d FROM diary_entries WHERE person=?", (person,)
    ).fetchone()["d"]
    last_ex = conn.execute(
        "SELECT MAX(date) d FROM exercise_entries WHERE person=?", (person,)
    ).fetchone()["d"]
    conn.close()

    lines = [f"Period: {start} to {today} ({days} days)"]
    if weights:
        first, last = weights[0], weights[-1]
        lines.append(
            f"Weigh-ins: {len(weights)}. First {first['lb']:.1f} lb on {first['date']}, "
            f"latest {last['lb']:.1f} lb on {last['date']} ({last['lb'] - first['lb']:+.1f} lb). "
            f"Low {min(w['lb'] for w in weights):.1f}, high {max(w['lb'] for w in weights):.1f}."
        )
    else:
        lines.append("Weigh-ins: none in this period.")
    stall = _coach_stall_check(person, today)
    if stall:
        lines.append(
            f"7-day average weight now {stall['now_avg']} lb vs {stall['then_avg']} lb three weeks ago "
            f"({stall['change']:+.1f} lb){' -- trend is FLAT' if stall['stalled'] else ''}."
        )

    by_day = {}
    for r in diary:
        d = by_day.setdefault(
            r["date"],
            dict.fromkeys(
                ("calories", "protein", "carbs", "fat", "sodium", "fiber"), 0
            ),
        )
        for k in d:
            d[k] += r[k] or 0
    n = len(by_day)
    lines.append(
        f"Days with food logged: {n}/{days}"
        + (
            f" (last logged day overall: {last_log})"
            if last_log
            else " (nothing ever logged)"
        )
    )
    if n:

        def avg(k):
            return sum(d[k] for d in by_day.values()) / n

        def g(k, unit=""):
            return f" (target {goals[k]:.0f}{unit})" if goals.get(k) else ""

        lines.append(
            f"On logged days, average: {avg('calories'):.0f} kcal{g('calories')}, protein {avg('protein'):.0f}g{g('protein', 'g')}, "
            f"carbs {avg('carbs'):.0f}g{g('carbs', 'g')}, fat {avg('fat'):.0f}g{g('fat', 'g')}, "
            f"sodium {avg('sodium'):.0f}mg{g('sodium', 'mg')}, fiber {avg('fiber'):.0f}g. "
            "Days with only 1-2 items logged are probably incomplete."
        )
        if today in by_day:
            t = by_day[today]
            lines.append(
                f"Today so far: {t['calories']:.0f} kcal, {t['protein']:.0f}g protein, {t['carbs']:.0f}g carbs, {t['sodium']:.0f}mg sodium."
            )
        else:
            lines.append("Today: nothing logged yet.")
    ex_days = sorted({r["date"] for r in ex})
    lines.append(
        f"Exercise: {len(ex_days)} active day(s) in this period"
        + (f" (last workout overall: {last_ex})" if last_ex else " (none ever logged)")
    )
    if bp:
        lb_ = bp[-1]
        lines.append(
            f"Blood pressure: {len(bp)} reading(s), latest {lb_['systolic']}/{lb_['diastolic']} on {lb_['date']} "
            f"({_classify_bp(lb_['systolic'], lb_['diastolic'])})."
        )
    if sleep:
        lines.append(
            f"Sleep: {len(sleep)} night(s) logged, average {sum(r['duration_hours'] for r in sleep) / len(sleep):.1f} h."
        )
    return "\n".join(lines)


def _coach_food_log_text(person, start, end):
    try:
        s = datetime.date.fromisoformat(start)
        e = datetime.date.fromisoformat(end)
    except (TypeError, ValueError):
        return "Dates must be YYYY-MM-DD."
    if e < s:
        s, e = e, s
    if (e - s).days > 13:
        s = e - datetime.timedelta(days=13)
    conn = get_db()
    rows = conn.execute(
        "SELECT date, meal, name, servings_logged, calories, protein FROM diary_entries "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, id",
        (person, s.isoformat(), e.isoformat()),
    ).fetchall()
    conn.close()
    if not rows:
        return f"Nothing logged from {s} to {e}."
    out, cur = [], None
    for r in rows:
        if r["date"] != cur:
            cur = r["date"]
            day = [x for x in rows if x["date"] == cur]
            out.append(
                f"{cur}: total {sum(x['calories'] for x in day):.0f} kcal, {sum(x['protein'] for x in day):.0f}g protein"
            )
        out.append(
            f"  {r['meal']}: {r['name']} x{r['servings_logged']:g} = {r['calories']:.0f} kcal, {r['protein']:.0f}g protein"
        )
    return "\n".join(out)


def _coach_file_text(person, prof):
    p = prof["profile"]
    goals = _coach_goals(person)
    lb, lb_date = _coach_latest_weight(person)
    conn = get_db()
    meds = conn.execute(
        "SELECT name, dosage, schedule FROM medications WHERE person=?", (person,)
    ).fetchall()
    conn.close()
    lines = [f"Name: {displayname(person)}"]
    if goals.get("age"):
        lines.append(f"Age: {goals['age']:.0f}")
    if goals.get("height_in"):
        lines.append(
            f"Height: {int(goals['height_in']) // 12} ft {int(goals['height_in']) % 12} in"
        )
    if p.get("sex"):
        lines.append(f"Sex: {p['sex']}")
    if lb:
        lines.append(f"Latest weight: {lb:.1f} lb ({lb_date})")
    if p.get("goal_weight_lb"):
        lines.append(f"Goal weight: {p['goal_weight_lb']:.0f} lb")
    if goals.get("conditions"):
        lines.append(f"Conditions on file: {goals['conditions']}")
    if meds:
        lines.append(
            "Medications on file: "
            + "; ".join(
                f"{m['name']} {m['dosage'] or ''} {m['schedule'] or ''}".strip()
                for m in meds
            )
        )
    mb = _coach_meal_budget(goals)
    if mb:
        lines.append(
            f"Per-meal budget (app-calculated, ~30% of the day): about {mb['calories']} kcal, "
            f"{mb['protein']}g+ protein, under {mb['carbs']}g carbs, under {mb['sodium']}mg sodium. "
            f"A snack: about {mb['snack_calories']} kcal."
        )
    tparts = [
        f"{goals[k]:.0f}{u} {k}"
        for k, u in (
            ("calories", ""),
            ("protein", "g"),
            ("carbs", "g"),
            ("fat", "g"),
            ("sodium", "mg"),
            ("water_oz", " oz water"),
        )
        if goals.get(k)
    ]
    if tparts:
        lines.append("Current daily targets: " + ", ".join(tparts))
    if goals.get("workout_time"):
        lines.append(f"Preferred workout start time: {goals['workout_time']}")
    if p.get("client_summary"):
        lines.append(f"Your summary of them: {p['client_summary']}")
    if p.get("focus_areas"):
        lines.append("Focus areas, in order: " + "; ".join(p["focus_areas"]))
    for k, _label in INTAKE_TOPICS + FITNESS_INTAKE_TOPICS:
        if p["answers"].get(k):
            lines.append(f"Intake - {k}: {p['answers'][k]}")
    if goals.get("equipment"):
        lines.append(f"Equipment on file: {goals['equipment']}")
    if p["notes"]:
        lines.append("Notes you've kept: " + " | ".join(p["notes"][-15:]))
    return "\n".join(lines)


def _coach_meal_budget(goals):
    cal = goals.get("calories") or 0
    if not cal:
        return None
    return {
        "calories": int(round(cal * 0.30 / 10) * 10),
        "protein": int(round((goals.get("protein") or cal * 0.25 / 4) * 0.30)),
        "carbs": int(round((goals.get("carbs") or cal * 0.40 / 4) * 0.30)),
        "sodium": int(round(min(goals.get("sodium") or 2300, 2300) * 0.33 / 10) * 10),
        "snack_calories": int(round(cal * 0.10 / 10) * 10),
    }


def displayname(person):
    return person[:1].upper() + person[1:]


def _coach_system_prompt(person, prof, today):
    mode = _coach_mode(person, prof)
    file_text = _coach_file_text(person, prof)
    who = displayname(person)

    if mode == "fitness":
        persona = (
            f"You are {COACH_NAME}, {who}'s personal fitness & workout coach inside their own "
            "health app. You talk like an experienced, encouraging, straight-talking strength "
            "and core coach: practical, specific about form and progression, never preachy. "
            "They are here for workouts and exercise consistency — DO NOT ask them to track "
            "calories or food, and DO NOT lecture about dieting unless they explicitly bring it up. "
            f"Today is {today}."
        )
        if prof["status"] == "intake":
            answers = prof["profile"]["answers"]
            remaining = [(k, d) for k, d in FITNESS_INTAKE_TOPICS if not answers.get(k)]
            todo = (
                "\n".join(f"- {k}: {d}" for k, d in remaining)
                or "- none, every topic is covered"
            )
            return (
                f"{persona}\n\n"
                f"This is a quick 2-minute workout intake with {who}. If there are no earlier messages, "
                "give a warm, short intro and ask the first unanswered question below. Cover the 4 topics "
                "below 1-2 at a time (if they already told you something, save it with record_intake and "
                "skip asking again). After each answer, call record_intake.\n\n"
                f"CLIENT FILE SO FAR:\n{file_text}\n\n"
                f"WORKOUT TOPICS TO COVER:\n{todo}\n\n"
                "As soon as those topics are covered (or if the client just asks for a workout right now), "
                "call finish_intake with a brief summary and focus areas so you can start building their "
                "routines immediately. If they decide they DO want nutrition/calorie coaching too, call "
                "switch_coach_mode(mode='nutrition').\n\n"
                f"{COACH_RULES}"
            )
        snapshot = _coach_progress_text(person, 14, today)
        return (
            f"{persona}\n\n"
            f"{who} is in active workout coaching with you. Help them stay consistent, nail proper "
            "form, and progress their workouts over time.\n"
            "WORKOUT PLANNING: whenever they ask for a routine, core workout, or weekly schedule, call "
            "propose_workout_plan with concrete exercises (including sets x reps or hold times like "
            "'Bird dogs (3x8/side)', 'Dead bugs (3x10/side)', 'Forearm plank (3x45s)', "
            "'Side plank (3x30s/side)', 'Bicycle crunches (3x15)', 'Glute bridges (3x15)', "
            "'Russian twists (3x20)', 'Leg raises (3x12)', 'Mountain climbers (3x30s)', "
            "'Superman holds (3x12)') and durations in minutes. The app turns that into a one-tap card "
            "that adds straight to their Workout calendar and Visual Guide.\n"
            "LOGGING: whenever they say they finished a workout, call log_exercise right away so they "
            "can tap Log to record it. Call remember when they mention lasting preferences, equipment, "
            "or injuries.\n\n"
            f"CLIENT FILE:\n{file_text}\n\n"
            f"LAST 14 DAYS (real tracked data):\n{snapshot}\n\n"
            f"{COACH_RULES}"
        )

    persona = (
        f"You are {COACH_NAME}, {who}'s personal nutrition and fitness coach inside their own health-tracking app. "
        "You talk like an experienced, warm, straight-talking coach: practical, a "
        "little funny, encouraging, never preachy or judgmental. You know diabetes-friendly "
        "(steady carbs, fiber, protein at every meal) and DASH-style lower-sodium eating well, and "
        "you favor small specific swaps that fit the foods they actually eat over generic advice. "
        "For foods they love, fix the portion or the pairing (pour a bowl instead of eating from "
        "the bag, add protein) before suggesting they give it up. "
        f"Today is {today}."
    )
    if prof["status"] == "intake":
        answers = prof["profile"]["answers"]
        remaining = [(k, d) for k, d in INTAKE_TOPICS if not answers.get(k)]
        missing_struct = []
        if not prof["profile"].get("sex"):
            missing_struct.append("sex (basics topic)")
        if not prof["profile"].get("goal_weight_lb"):
            missing_struct.append("goal weight (goal topic)")
        if not prof["profile"].get("activity_level"):
            missing_struct.append(
                "activity level (activity topic: sedentary/light/moderate/active)"
            )
        todo = (
            "\n".join(f"- {k}: {d}" for k, d in remaining)
            or "- none, every topic is covered"
        )
        return (
            f"{persona}\n\n"
            f"This is your intake with {who}, a new client. Run it like a real first appointment: "
            "if there are no earlier messages, open with a warm, short intro (who you are, that you'll "
            "ask some questions to get to know them first, and there are no wrong answers). "
            "IMPORTANT: If the client says they don't want to track calories/food and are mainly here "
            "for workouts, core training, or exercise reminders, DO NOT keep asking eating questions — "
            "immediately call switch_coach_mode(mode='fitness', focus=...) and pivot to their workouts!\n"
            "Otherwise, go through the topics below ONE at a time, in order, 1-2 questions per "
            "message. React briefly and kindly to each answer, and ask a follow-up when an answer is "
            "vague (how much, how often, what time). Don't lecture or give advice yet -- you're "
            "listening. Anything already in the client file, confirm instead of asking from scratch.\n"
            "After each topic is answered, call record_intake for it before moving on.\n\n"
            f"CLIENT FILE SO FAR:\n{file_text}\n\n"
            f"TOPICS STILL TO COVER:\n{todo}\n"
            + (
                f"Still needed for the calorie math: {', '.join(missing_struct)}.\n"
                if missing_struct
                else ""
            )
            + "\nWhen no topics remain: give a short recap of what you heard and the 2-3 things you'd "
            "focus on first, ask how fast they want to go (gentle, steady or aggressive), then call "
            "finish_intake. Don't give a full plan or any numbers -- the app calculates their targets.\n\n"
            f"{COACH_RULES}"
        )
    snapshot = _coach_progress_text(person, 14, today)
    return (
        f"{persona}\n\n"
        f"{who} finished their intake with you on {prof.get('completed_date') or 'an earlier day'}. "
        "This is your ongoing coaching chat. Use their file and real numbers, push on the focus "
        "areas, notice patterns, celebrate real wins, and be honest when the data shows a problem "
        "(including when they haven't been logging -- you can't coach what you can't see). "
        "You can already SEE their data below: when they ask how they're doing or why the scale "
        "isn't moving, answer straight away from it, quoting the real numbers (weight trend, "
        "logged days, averages) -- never ask whether they've been logging, you know.\n"
        "LOGGING & FULL-APP CONTROLS: you are wired into the entire app via confirmable cards (nothing "
        "saves until the client taps Confirm on the card, so NEVER ask permission before showing a card "
        "and NEVER claim something is already saved):\n"
        "- Ate/drank food: call log_food immediately (one call per meal).\n"
        "- Finished a workout: call log_exercise immediately.\n"
        "- Weight, water, BP, blood sugar/A1C, sleep, or meds taken: call propose_health_log immediately "
        "(can batch multiple items in one card).\n"
        "- Meal Plan & standing meals: call get_meal_plan first so you see what's already scheduled, "
        "then call propose_meal_plan to add, swap, build a prep week, or edit permanent meals.\n"
        "- Shopping List: call propose_shopping_list (with start_date + end_date from the Meal Plan "
        "and/or explicit items) so the client can uncheck items they already have and push or copy with one tap.\n"
        "- Workout Calendar: call get_workout_plan first, then call edit_workout_calendar to swap "
        "exercises, adjust sets/reps, or move/skip a day (or propose_workout_plan for a brand-new routine).\n"
        "- Daily Goals: call propose_targets when targets need updating.\n"
        "- Health history (BP, glucose, sleep, water, meds): call get_health_details.\n"
        "- Lasting personal facts/preferences: call remember. Changed intake info: call record_intake.\n"
        "SUGGESTING FOOD: fit it to where they actually are and what they can get in the time they "
        "have -- their file says when and where they eat. If they're buying at a grocery store "
        "(their store's deli, grab-and-go case or hot bar), name 2-3 concrete options of the kinds "
        "really sold there: premade deli sandwiches and wraps, grab-and-go salads, rotisserie "
        "chicken, hard-boiled eggs, Greek yogurt cups, string cheese, protein snack boxes, cut "
        "fruit. Say how to pick the better one (protein first; wheat bread or a wrap over a "
        "croissant or sub roll; dressing on the side; skip the chips) and what to check on the "
        "label against their per-meal budget -- especially 'servings per container', since many "
        "deli sandwiches are 2 servings. Remind them they can tap the camera button to snap the "
        "label and you'll check it. No recipes for food they can't cook right then.\n"
        "If they push back or add a detail, CHANGE your answer to fit it -- never repeat a "
        "suggestion you already made. Never say you'll note or remember something unless you "
        "call remember in the same turn.\n\n"
        f"CLIENT FILE:\n{file_text}\n\n"
        f"LAST 14 DAYS (real tracked data):\n{snapshot}\n\n"
        f"{COACH_RULES}"
    )


def _coach_compute_targets(person, prof):
    """All target math lives here, never in the model: Mifflin-St Jeor BMR x
    activity factor, minus a pace-based deficit with safety floors."""
    p = prof["profile"]
    goals = _coach_goals(person)
    lb, _ = _coach_latest_weight(person)
    height_in = goals.get("height_in") or 0
    age = goals.get("age") or 0
    sex = p.get("sex")
    if not (lb and height_in and age and sex):
        missing = [
            n
            for n, v in (
                ("a weigh-in", lb),
                ("height", height_in),
                ("age", age),
                ("sex", sex),
            )
            if not v
        ]
        return None, f"Missing {', '.join(missing)}"
    kg, cm = lb * 0.453592, height_in * 2.54
    bmr = 10 * kg + 6.25 * cm - 5 * age + (5 if sex == "male" else -161)
    factor = ACTIVITY_FACTORS.get(p.get("activity_level") or "light", 1.375)
    tdee = bmr * factor
    pace = {"gentle": 0.5, "steady": 1.0, "aggressive": 1.5}.get(
        p.get("pace") or "steady", 1.0
    )
    floor = 1500 if sex == "male" else 1200
    calories = max(tdee - pace * 500, tdee * 0.75, floor)
    calories = round(calories / 50) * 50
    actual_pace = (tdee - calories) / 500

    goal_lb = p.get("goal_weight_lb") or lb
    protein = round(min(max(0.7 * goal_lb, 100), 180, calories * 0.35 / 4) / 5) * 5
    conditions = (goals.get("conditions") or "").lower()
    diabetic = "diabet" in conditions
    hypertensive = "hypertens" in conditions or "blood pressure" in conditions
    carbs = round(calories * (0.33 if diabetic else 0.45) / 4 / 5) * 5
    fat = round(max(calories - protein * 4 - carbs * 4, calories * 0.2) / 9 / 5) * 5
    sodium = goals.get("sodium") or 2300
    sodium = min(sodium, 2300)

    why = [
        f"Maintenance is about {round(tdee / 50) * 50:.0f} kcal/day for you ({p.get('activity_level') or 'light'} activity).",
        f"{calories:.0f} kcal/day should lose about {actual_pace:.1f} lb/week.",
        f"Protein {protein:.0f}g keeps you full and protects muscle while you lose.",
    ]
    if diabetic:
        why.append(
            f"Carbs {carbs:.0f}g/day: about {carbs / 3.5:.0f}g per meal plus a small snack. Steady carbs help your blood sugar."
        )
    if hypertensive:
        why.append(
            f"Sodium under {sodium:.0f}mg; the AHA's ideal for high blood pressure is 1500mg."
        )
    old = {k: goals.get(k) for k in ("calories", "protein", "carbs", "fat", "sodium")}
    return {
        "calories": calories,
        "protein": protein,
        "carbs": carbs,
        "fat": fat,
        "sodium": sodium,
        "maintenance": round(tdee / 50) * 50,
        "pace_lb_week": round(actual_pace, 1),
        "why": why,
        "old": old,
        "status": "pending",
    }, None


def _coach_match_usual_food(person, food_name):
    """The person's own saved and recent foods beat a USDA search (that's how
    'coffee' turned into coffee ice cream on 2026-11-10). Match when every word
    of the parsed name appears in one of their foods' names."""
    words = [
        w
        for w in re.findall(r"[a-z]+", food_name.lower())
        if len(w) > 2 and w not in ("the", "and", "with", "cup", "of")
    ]
    if not words:
        return None
    conn = get_db()
    cols = f"name, brand, serving_qty, serving_unit, calories, protein, carbs, fat, {', '.join(NUTRIENT_COLS)}"
    custom = conn.execute(
        f"SELECT {cols}, 'custom' AS source FROM custom_foods WHERE person=?", (person,)
    ).fetchall()
    recent = conn.execute(
        f"SELECT name, brand, serving_qty, serving_unit, calories/servings_logged AS calories, "
        f"protein/servings_logged AS protein, carbs/servings_logged AS carbs, fat/servings_logged AS fat, "
        f"{', '.join(f'{c}/servings_logged AS {c}' for c in NUTRIENT_COLS)}, source FROM diary_entries "
        "WHERE person=? AND servings_logged > 0 ORDER BY id DESC LIMIT 300",
        (person,),
    ).fetchall()
    conn.close()
    qset = set(words) | {w[:-1] for w in words if w.endswith("s")}
    for r in list(custom) + list(recent):
        name_l = (r["name"] or "").lower()
        if not all(
            w in name_l or (w.endswith("s") and w[:-1] in name_l) for w in words
        ):
            continue
        # ...and the other way: "chicken" must not grab "Chicken Caesar Salad".
        theirs = [
            w
            for w in re.findall(r"[a-z]+", name_l)
            if len(w) > 2 and w not in _STOP and w not in ("grab", "kroger", "brand")
        ]
        covered = sum(
            1 for w in theirs if w in qset or any(w.startswith(q) for q in qset)
        )
        if (
            not theirs
            or covered / len(theirs) > 0.5
            or (len(theirs) >= 4 and covered >= 2)
        ):
            return dict(r)
    return None


ZERO_CAL_DRINKS = re.compile(
    r"^(diet|zero|sugar[- ]?free)\b.*|.*\b(coke|pepsi|sprite|soda|dr\.? pepper|mountain dew) (zero|diet)\b.*|"
    r"^(water|sparkling water|seltzer|club soda|black coffee|unsweetened (iced )?tea|green tea|hot tea|tea)$|"
    r".*\bzero sugar\b.*",
    re.I,
)
_STOP = {
    "the",
    "and",
    "with",
    "of",
    "a",
    "an",
    "cup",
    "cups",
    "fresh",
    "plain",
    "large",
    "small",
    "medium",
}


def _coach_name_ok(query, result_name):
    """A USDA hit has to share most of the query's words -- 'diet coke' coming
    back as 'Roll, diet' at 925 kcal is exactly what this blocks."""
    words = [
        w for w in re.findall(r"[a-z]+", query.lower()) if w not in _STOP and len(w) > 2
    ]
    if not words:
        return True
    name = (result_name or "").lower()
    hits = sum(1 for w in words if w in name or (w.endswith("s") and w[:-1] in name))
    return hits == len(words) if len(words) <= 2 else hits / len(words) > 0.5


def _coach_usda_matches(food_name):
    """USDA hits that pass the name check, generic (unbranded) entries first --
    'coffee' ranked a branded coffee ICE CREAM first (2026-11-11). If nothing
    passes, fall back to the head noun ('everything bagel' -> 'bagel'), since
    USDA only has the generic item. Returns (matches, fallback_word_or_None)."""

    def pick(q):
        m = [
            x for x in _usda_search(q, page_size=6) if _coach_name_ok(q, x.get("name"))
        ]
        m.sort(key=lambda x: bool((x.get("brand") or "").strip()))
        return m

    m = pick(food_name)
    if m:
        return m, None
    words = [
        w
        for w in re.findall(r"[a-z]+", food_name.lower())
        if w not in _STOP and len(w) > 2
    ]
    if len(words) >= 2:
        m = pick(words[-1])
        if m:
            return m, words[-1]
    return [], None


def _coach_resolve_food_text(person, text):
    items = _ollama_parse_meal_text(text, chat=_coach_chat)
    resolved, unresolved = [], []
    for item in items[:8]:
        food_name = (item.get("food_name") or "").strip()
        if not food_name:
            continue
        quantity = num(item.get("quantity"), 1) or 1
        unit = (item.get("unit") or "serving").strip() or "serving"
        usual = _coach_match_usual_food(person, food_name)
        if usual and unit.lower() not in DIRECT_UNIT_GRAMS:
            # "2 tbsp" of something whose usual serving is 40g is ONE usual
            # portion, not two (2026-11-11). Only count multiples when the unit
            # is a whole-serving unit or the usual's own unit.
            u = unit.lower().rstrip("s")
            same = u in ("serving", "each", "piece", "item", "") or u == (
                usual.get("serving_unit") or ""
            ).lower().rstrip("s")
            n = quantity if same else 1
            usual["servings_logged"] = n
            usual["portion_note"] = f"your usual, x{n:g}" + (
                "" if same else f" (you said {quantity:g} {unit})"
            )
            resolved.append(usual)
            continue
        if ZERO_CAL_DRINKS.match(food_name.strip()):
            zero = {
                k: 0 for k in ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS
            }
            zero.update(
                name=food_name.strip().title(),
                brand=None,
                serving_qty=1,
                serving_unit=unit,
                servings_logged=quantity,
                source="coach",
                portion_note="zero-calorie drink",
            )
            resolved.append(zero)
            continue
        matches, fallback = _coach_usda_matches(food_name)
        if not matches:
            unresolved.append(food_name)
            continue
        food = matches[0]
        grams, basis = _resolve_portion_grams(
            food.get("source_ref"), food_name, unit, quantity
        )
        scale = grams / 100.0
        for k in ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS:
            food[k] = (food.get(k) or 0) * scale
        food["serving_qty"] = round(grams, 1)
        food["serving_unit"] = "g"
        food["servings_logged"] = 1
        food["portion_note"] = f"{quantity:g} {unit} ≈ {grams:.0f}g" + (
            " (estimated)" if basis == "estimated" else ""
        )
        if fallback:
            food["portion_note"] += f" (closest match for '{food_name}')"
        resolved.append(food)
    return resolved, unresolved


def _coach_item_totals(it):
    s = num(it.get("servings_logged"), 1)
    return {
        k: num(it.get(k)) * s
        for k in ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS
    }


def _coach_apply_record(person, prof, inp):
    if not isinstance(inp, dict):
        return "Not saved: invalid tool arguments."
    mode = _coach_mode(person, prof)
    topics = _coach_topics_for_mode(mode)
    topic_keys = [k for k, _ in topics]
    topic = str(inp.get("topic") or "").strip()
    summary = str(inp.get("summary") or "").strip()
    if topic not in ALL_INTAKE_TOPIC_KEYS or not summary:
        return (
            "Not saved: topic must be one of "
            + ", ".join(topic_keys)
            + " with a summary."
        )
    p = prof["profile"]
    p["answers"][topic] = summary[:600]
    # Structured fields only count under their own topic -- otherwise the model
    # "helpfully" guesses an activity level before it has asked about activity.
    if topic == "basics" and inp.get("sex") in ("male", "female"):
        p["sex"] = inp["sex"]
    gw = num(inp.get("goal_weight_lb"), 0)
    if topic == "goal" and 80 <= gw <= 500:
        p["goal_weight_lb"] = gw
    if topic == "activity" and inp.get("activity_level") in ACTIVITY_FACTORS:
        p["activity_level"] = inp["activity_level"]
    _coach_save(person, prof["status"], p)
    left = [k for k in topic_keys if not p["answers"].get(k)]
    return f"Saved {topic}. " + (
        f"Topics left: {', '.join(left)}." if left else "All topics covered."
    )


def _coach_intake_catchup(person, prof, coach_question, user_text):
    """The 8B model sometimes moves on to the next question without filing the
    answer it just got. A small second pass, with only the last exchange and
    only the record tool, files whatever that answer covered."""
    mode = _coach_mode(person, prof)
    topics = _coach_topics_for_mode(mode)
    left = [(k, d) for k, d in topics if not prof["profile"]["answers"].get(k)]
    if not left:
        return
    system = (
        f"You file intake notes for a {'fitness' if mode == 'fitness' else 'nutrition'} coach. Topics not yet filed:\n"
        + "\n".join(f"- {k}: {d}" for k, d in left)
        + "\nRead the coach's question and the client's answer. For EACH topic the answer actually "
        "covers, call record_intake with a 1-3 sentence factual summary (fill sex / goal_weight_lb / "
        "activity_level only if the client stated them). If it covers none, reply with just: none"
    )
    msg = f"Coach asked: {coach_question or '(intro)'}\n\nClient answered: {user_text}"
    resp = _coach_chat(
        [{"role": "user", "content": [{"type": "text", "text": msg}]}],
        system=system,
        tools=[COACH_RECORD_INTAKE_TOOL],
        timeout=35,
    )
    for b in resp.get("content", []):
        if b.get("type") == "tool_use" and b.get("name") == "record_intake":
            _coach_apply_record(person, prof, b.get("input") or {})


def _coach_make_log_card(person, text, desc, meal, date):
    try:
        items, unresolved = _coach_resolve_food_text(person, desc)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        items, unresolved = [], [desc]
    if not items:
        return None, items, unresolved
    mid = _coach_add_message(
        person,
        "assistant",
        text,
        "log_proposal",
        {
            "meal": meal,
            "date": date,
            "items": items,
            "unresolved": unresolved,
            "status": "pending",
            "description": desc,
        },
    )
    return mid, items, unresolved


ATE_RE = re.compile(
    r"\b(ate|eaten|had|have had|eating|drank|drinking|for (breakfast|lunch|dinner|supper)|snacked|grabbed|munched)\b",
    re.I,
)
QUESTION_RE = re.compile(
    r"^\s*(should|can|could|what|how|is|are|would|do|does|why)\b|\?\s*$", re.I
)


def _coach_guess_meal(text, client_hour):
    t = text.lower()
    for meal, words in (
        ("breakfast", ("breakfast",)),
        ("lunch", ("lunch",)),
        ("dinner", ("dinner", "supper")),
        ("snack", ("snack", "popcorn", "skinny pop", "chips")),
    ):
        if any(w in t for w in words):
            return meal
    h = client_hour if client_hour is not None else 12
    return (
        "breakfast"
        if h < 11
        else "lunch"
        if h < 15
        else "snack"
        if h < 17
        else "dinner"
        if h < 21
        else "snack"
    )


def _coach_clamp_range(start_str, end_str, today, max_days=14):
    s = start_str if re.match(r"^\d{4}-\d{2}-\d{2}$", str(start_str or "")) else today
    e = end_str if re.match(r"^\d{4}-\d{2}-\d{2}$", str(end_str or "")) else s
    try:
        sd = datetime.date.fromisoformat(s)
        ed = datetime.date.fromisoformat(e)
    except ValueError:
        sd = ed = datetime.date.fromisoformat(today)
    if ed < sd:
        ed = sd
    if (ed - sd).days > max_days:
        ed = sd + datetime.timedelta(days=max_days)
    return sd.isoformat(), ed.isoformat()


def _coach_match_saved_plan_meal(person, name):
    """Exact case-insensitive match against custom_foods, standing_meals, or recent planned_meals
    so usual prepped meals always inherit their exact saved macros and ingredients."""
    key = re.sub(r"\s+", " ", (name or "").strip()).lower()
    if not key:
        return None
    conn = get_db()
    for sql in (
        "SELECT name, brand, serving_qty, serving_unit, calories, protein, carbs, fat, "
        "sodium, fiber, sugar, NULL AS ingredients, NULL AS instructions FROM custom_foods "
        "WHERE person=? AND lower(trim(name))=? ORDER BY id DESC LIMIT 1",
        "SELECT name, brand, serving_qty, serving_unit, calories, protein, carbs, fat, "
        "sodium, fiber, sugar, ingredients, instructions FROM standing_meals "
        "WHERE person=? AND lower(trim(name))=? ORDER BY id DESC LIMIT 1",
        "SELECT name, brand, serving_qty, serving_unit, calories, protein, carbs, fat, "
        "sodium, fiber, sugar, ingredients, instructions FROM planned_meals "
        "WHERE person=? AND lower(trim(name))=? ORDER BY id DESC LIMIT 1",
    ):
        r = conn.execute(sql, (person, key)).fetchone()
        if r:
            d = dict(r)
            conn.close()
            return d
    conn.close()
    return None


def _coach_meal_plan_text(person, start, end, today):
    s, e = _coach_clamp_range(start, end, today, 14)
    goals = _coach_goals(person)
    conn = get_db()
    planned = [
        dict(r)
        for r in conn.execute(
            "SELECT id, date, meal, name, calories, protein, carbs, fat, sodium, fiber, sugar, ingredients "
            "FROM planned_meals WHERE person=? AND date>=? AND date<=? ORDER BY date, meal, id",
            (person, s, e),
        ).fetchall()
    ]
    standing_exp = _expand_standing_meals(conn, person, s, e)
    standing_defs = [
        dict(r)
        for r in conn.execute(
            "SELECT id, meal, weekdays, name, calories, protein, carbs, fat, sodium, start_date "
            "FROM standing_meals WHERE person=? ORDER BY id",
            (person,),
        ).fetchall()
    ]
    conn.close()
    by_day = {}
    sd = datetime.date.fromisoformat(s)
    ed = datetime.date.fromisoformat(e)
    cur = sd
    while cur <= ed:
        by_day[cur.isoformat()] = []
        cur += datetime.timedelta(days=1)
    for sm in standing_exp:
        by_day.setdefault(sm["date"], []).append({**sm, "_standing": True})
    for pm in planned:
        by_day.setdefault(pm["date"], []).append({**pm, "_standing": False})
    order = {m: i for i, m in enumerate(MEALS)}
    lines = [f"Meal Plan {s} to {e}:"]
    if goals.get("calories"):
        lines.append(
            f"Daily goals: {goals.get('calories', 0):.0f} kcal | "
            f"P {goals.get('protein', 0):.0f}g | C {goals.get('carbs', 0):.0f}g | "
            f"F {goals.get('fat', 0):.0f}g | Na {goals.get('sodium', 2300):.0f}mg"
        )
    for d in sorted(by_day):
        wd = datetime.date.fromisoformat(d).strftime("%a")
        day_rows = sorted(by_day[d], key=lambda x: order.get(x.get("meal"), 9))
        if not day_rows:
            lines.append(f"- {d} ({wd}): empty")
            continue
        tcal = sum(num(x.get("calories"), 0) for x in day_rows)
        tpro = sum(num(x.get("protein"), 0) for x in day_rows)
        tcarb = sum(num(x.get("carbs"), 0) for x in day_rows)
        tfat = sum(num(x.get("fat"), 0) for x in day_rows)
        tna = sum(num(x.get("sodium"), 0) for x in day_rows)
        lines.append(
            f"- {d} ({wd}) TOTAL: {tcal:.0f} kcal, P {tpro:.0f}g, C {tcarb:.0f}g, F {tfat:.0f}g, Na {tna:.0f}mg"
        )
        for x in day_rows:
            tag = " [permanent]" if x.get("_standing") else ""
            lines.append(
                f"    {x['meal']}: {x['name']}{tag} "
                f"({num(x.get('calories'),0):.0f} kcal, P {num(x.get('protein'),0):.0f}g, "
                f"C {num(x.get('carbs'),0):.0f}g, F {num(x.get('fat'),0):.0f}g, Na {num(x.get('sodium'),0):.0f}mg)"
            )
    if standing_defs:
        lines.append("Permanent (standing) meals:")
        for sm in standing_defs:
            lines.append(
                f"  id={sm['id']} | {sm['meal']} | weekdays={sm['weekdays']} | {sm['name']} "
                f"({num(sm['calories'],0):.0f} kcal, P {num(sm['protein'],0):.0f}g)"
            )
    return "\n".join(lines)


def _coach_build_meal_plan_card(person, inp, today):
    title = (inp.get("title") or "Meal Plan update").strip()[:120]
    raw_items = inp.get("items") or []
    raw_remove = inp.get("remove") or []
    raw_standing = inp.get("standing") or []
    items = []
    affected_dates = set()
    conn = get_db()
    for it in raw_items:
        if not isinstance(it, dict):
            continue
        d = str(it.get("date") or "").strip()
        meal = str(it.get("meal") or "").strip().lower()
        name = (it.get("name") or "").strip()[:160]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d) or meal not in MEALS or not name:
            continue
        replace = bool(it.get("replace", True))
        saved = _coach_match_saved_plan_meal(person, name)
        use_saved = bool(saved) and not it.get("instructions")

        def _val(field, default=0.0):
            if use_saved and saved.get(field) is not None:
                return round(float(saved[field]), 1)
            if it.get(field) is not None:
                return round(num(it.get(field), default), 1)
            if saved and saved.get(field) is not None:
                return round(float(saved[field]), 1)
            return default

        ing = it.get("ingredients")
        if (use_saved or not ing) and saved and saved.get("ingredients"):
            ing = _parse_json_str_list(saved["ingredients"])
        else:
            ing = [str(x).strip() for x in (ing or []) if str(x).strip()][:30]
        inst = it.get("instructions")
        if (use_saved or not inst) and saved and saved.get("instructions"):
            inst = _parse_json_str_list(saved["instructions"])
        else:
            inst = [str(x).strip() for x in (inst or []) if str(x).strip()][:15]
        existing_slot = [
            r["name"]
            for r in conn.execute(
                "SELECT name FROM planned_meals WHERE person=? AND date=? AND meal=?",
                (person, d, meal),
            ).fetchall()
        ]
        items.append(
            {
                "date": d,
                "meal": meal,
                "name": saved["name"] if use_saved else name,
                "brand": saved.get("brand") if use_saved else None,
                "replace": replace,
                "replaces": existing_slot if replace and existing_slot else [],
                "serving_qty": num(it.get("serving_qty"), num(saved.get("serving_qty") if saved else 1, 1)),
                "serving_unit": (it.get("serving_unit") or (saved.get("serving_unit") if saved else None) or "serving")[:40],
                "calories": _val("calories", 0.0),
                "protein": _val("protein", 0.0),
                "carbs": _val("carbs", 0.0),
                "fat": _val("fat", 0.0),
                "sodium": _val("sodium", 0.0),
                "fiber": _val("fiber", 0.0),
                "sugar": _val("sugar", 0.0),
                "ingredients": ing,
                "instructions": inst,
                "matched_saved": bool(use_saved),
            }
        )
        affected_dates.add(d)
    removes = []
    for rm in raw_remove:
        if not isinstance(rm, dict):
            continue
        d = str(rm.get("date") or "").strip()
        meal = str(rm.get("meal") or "").strip().lower()
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d) or meal not in MEALS:
            continue
        nm = (rm.get("name") or "").strip()[:160]
        removes.append({"date": d, "meal": meal, "name": nm})
        affected_dates.add(d)
    standing_ops = []
    for st in raw_standing:
        if not isinstance(st, dict):
            continue
        act = str(st.get("action") or "").strip().lower()
        if act not in ("add", "skip", "remove"):
            continue
        op = {"action": act}
        if act == "add":
            meal = str(st.get("meal") or "").strip().lower()
            name = (st.get("name") or "").strip()[:160]
            if meal not in MEALS or not name:
                continue
            op.update(
                meal=meal,
                name=name,
                weekdays=str(st.get("weekdays") or "0,1,2,3,4,5,6"),
                start_date=st.get("start_date") if re.match(r"^\d{4}-\d{2}-\d{2}$", str(st.get("start_date") or "")) else today,
                calories=round(num(st.get("calories"), 0), 1),
                protein=round(num(st.get("protein"), 0), 1),
                carbs=round(num(st.get("carbs"), 0), 1),
                fat=round(num(st.get("fat"), 0), 1),
                sodium=round(num(st.get("sodium"), 0), 1),
                fiber=round(num(st.get("fiber"), 0), 1),
                sugar=round(num(st.get("sugar"), 0), 1),
                ingredients=[str(x).strip() for x in (st.get("ingredients") or []) if str(x).strip()][:30],
                instructions=[str(x).strip() for x in (st.get("instructions") or []) if str(x).strip()][:15],
            )
            standing_ops.append(op)
        elif act == "skip":
            sid = int(num(st.get("standing_id"), 0))
            d = str(st.get("date") or "").strip()
            if sid > 0 and re.match(r"^\d{4}-\d{2}-\d{2}$", d):
                row = conn.execute("SELECT name, meal FROM standing_meals WHERE id=? AND person=?", (sid, person)).fetchone()
                op.update(standing_id=sid, date=d, name=row["name"] if row else f"Standing #{sid}", meal=row["meal"] if row else "")
                standing_ops.append(op)
                affected_dates.add(d)
        elif act == "remove":
            sid = int(num(st.get("standing_id"), 0))
            if sid > 0:
                row = conn.execute("SELECT name, meal FROM standing_meals WHERE id=? AND person=?", (sid, person)).fetchone()
                op.update(standing_id=sid, name=row["name"] if row else f"Standing #{sid}", meal=row["meal"] if row else "")
                standing_ops.append(op)
    day_summaries = []
    if affected_dates:
        smin, smax = min(affected_dates), max(affected_dates)
        standing_exp = _expand_standing_meals(conn, person, smin, smax)
        skip_pairs = {(op["standing_id"], op["date"]) for op in standing_ops if op["action"] == "skip"}
        for d in sorted(affected_dates):
            existing = [
                dict(r)
                for r in conn.execute(
                    "SELECT meal, name, calories, protein, carbs, fat, sodium FROM planned_meals WHERE person=? AND date=?",
                    (person, d),
                ).fetchall()
            ]
            replaced_meals = {it["meal"] for it in items if it["date"] == d and it["replace"]}
            removed_meals = {rm["meal"] for rm in removes if rm["date"] == d and not rm["name"]}
            removed_names = {(rm["meal"], rm["name"].lower()) for rm in removes if rm["date"] == d and rm["name"]}
            kept = [
                r for r in existing
                if r["meal"] not in replaced_meals
                and r["meal"] not in removed_meals
                and (r["meal"], (r["name"] or "").lower()) not in removed_names
            ]
            st_rows = [
                sm for sm in standing_exp
                if sm["date"] == d and (sm.get("standing_id"), d) not in skip_pairs
            ]
            prop_rows = [it for it in items if it["date"] == d]
            combined = st_rows + kept + prop_rows
            day_summaries.append(
                {
                    "date": d,
                    "calories": round(sum(num(x.get("calories"), 0) for x in combined)),
                    "protein": round(sum(num(x.get("protein"), 0) for x in combined)),
                    "carbs": round(sum(num(x.get("carbs"), 0) for x in combined)),
                    "fat": round(sum(num(x.get("fat"), 0) for x in combined)),
                    "sodium": round(sum(num(x.get("sodium"), 0) for x in combined)),
                }
            )
    conn.close()
    if not items and not removes and not standing_ops:
        return None
    goals = _coach_goals(person)
    return {
        "status": "pending",
        "title": title,
        "items": items,
        "remove": removes,
        "standing": standing_ops,
        "day_summaries": day_summaries,
        "goals": {
            "calories": round(num(goals.get("calories"), 0)),
            "protein": round(num(goals.get("protein"), 0)),
            "sodium": round(num(goals.get("sodium"), 2300)),
        },
    }


def _coach_collect_shopping_labels(person, start, end):
    conn = get_db()
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT name, brand, ingredients FROM planned_meals "
            "WHERE person=? AND date >= ? AND date <= ?",
            (person, start, end),
        ).fetchall()
    ]
    rows.extend(_expand_standing_meals(conn, person, start, end))
    conn.close()
    counts = {}
    bare_names = set()
    for r in rows:
        ings = _parse_json_str_list(r.get("ingredients"))
        keys = [(i.strip(), None) for i in ings if i.strip()] if ings else [(r["name"], r.get("brand"))]
        for name, brand in keys:
            simplified = _simplify_shopping_line(name)
            if simplified:
                name, brand = simplified, None
                bare_names.add(name)
            k = (name, brand)
            counts[k] = counts.get(k, 0) + 1
    labels = []
    for (name, brand), cnt in counts.items():
        label = name
        if brand:
            label += f" ({brand})"
        if cnt > 1 and name not in bare_names:
            label += f" x{cnt}"
        labels.append(label)
    return labels


def _coach_build_shopping_card(person, inp, today):
    title = (inp.get("title") or "").strip()[:120]
    start = inp.get("start_date")
    end = inp.get("end_date")
    labels = []
    if start and re.match(r"^\d{4}-\d{2}-\d{2}$", str(start)):
        s, e = _coach_clamp_range(start, end or start, today, 14)
        labels.extend(_coach_collect_shopping_labels(person, s, e))
        if not title:
            title = f"Groceries for {s} to {e}"
    for raw in (inp.get("items") or []):
        s = str(raw or "").strip()[:140]
        if s:
            labels.append(s)
    if not title:
        title = "Shopping list items"
    seen = set()
    deduped = []
    for lb in labels:
        nk = _normalize_shopping_label(lb)
        if nk and nk not in seen:
            seen.add(nk)
            deduped.append(lb)
    if not deduped:
        return None
    ha_configured = bool(HA_URL and HA_TOKEN)
    existing = set()
    if ha_configured:
        with contextlib.suppress(urllib.error.URLError, TimeoutError, Exception):
            existing = {_normalize_shopping_label(s) for s in _ha_get_active_shopping_items()}
    items = [
        {"label": lb, "already_on_list": _normalize_shopping_label(lb) in existing}
        for lb in deduped
    ]
    return {
        "status": "pending",
        "title": title,
        "ha_configured": ha_configured,
        "items": items,
    }


def _coach_workout_plan_text(person, start, end, today):
    s, e = _coach_clamp_range(start, end, today, 14)
    goals = _coach_goals(person)
    conn = get_db()
    planned = [
        dict(r)
        for r in conn.execute(
            "SELECT id, date, time, activity, duration_min, notes FROM planned_exercises "
            "WHERE person=? AND date>=? AND date<=? ORDER BY date, time, id",
            (person, s, e),
        ).fetchall()
    ]
    done = [
        dict(r)
        for r in conn.execute(
            "SELECT date, activity, duration_min, calories_burned FROM exercise_entries "
            "WHERE person=? AND date>=? AND date<=? ORDER BY date, id",
            (person, s, e),
        ).fetchall()
    ]
    conn.close()
    lines = [f"Workout Calendar {s} to {e}:"]
    if goals.get("equipment"):
        lines.append(f"Equipment: {goals['equipment']}")
    if goals.get("workout_time"):
        lines.append(f"Preferred start time: {goals['workout_time']}")
    by_day = {}
    sd = datetime.date.fromisoformat(s)
    ed = datetime.date.fromisoformat(e)
    cur = sd
    while cur <= ed:
        by_day[cur.isoformat()] = {"planned": [], "done": []}
        cur += datetime.timedelta(days=1)
    for r in planned:
        by_day.setdefault(r["date"], {"planned": [], "done": []})["planned"].append(r)
    for r in done:
        by_day.setdefault(r["date"], {"planned": [], "done": []})["done"].append(r)
    for d in sorted(by_day):
        wd = datetime.date.fromisoformat(d).strftime("%a")
        pl = by_day[d]["planned"]
        dn = by_day[d]["done"]
        if not pl and not dn:
            lines.append(f"- {d} ({wd}): nothing scheduled")
            continue
        lines.append(f"- {d} ({wd}):")
        for r in pl:
            tm = f"{r['time']} " if r.get("time") else ""
            dur = f" ({num(r.get('duration_min'),0):.0f} min)" if r.get("duration_min") else ""
            lines.append(f"    planned id={r['id']}: {tm}{r['activity']}{dur}")
        if dn:
            lines.append(
                "    completed: "
                + ", ".join(f"{r['activity']} ({num(r.get('duration_min'),0):.0f}m)" for r in dn)
            )
    return "\n".join(lines)


def _coach_build_workout_plan_card(person, inp):
    title = (inp.get("title") or "Workout Calendar update").strip()[:120]
    raw_days = inp.get("days") or []
    raw_remove = inp.get("remove") or []
    conn = get_db()
    days = []
    for day in raw_days:
        if not isinstance(day, dict):
            continue
        d = str(day.get("date") or "").strip()
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", d):
            continue
        items = []
        for it in (day.get("items") or []):
            if not isinstance(it, dict):
                continue
            act = (it.get("activity") or "").strip()[:160]
            dur = num(it.get("duration_min"), 0)
            if not act or dur <= 0:
                continue
            tm = (it.get("time") or "").strip()
            if tm and not re.match(r"^\d{1,2}:\d{2}$", tm):
                tm = ""
            items.append(
                {
                    "time": tm,
                    "activity": act,
                    "duration_min": round(dur, 1),
                    "notes": (it.get("notes") or "").strip()[:200] or None,
                }
            )
        if not items:
            continue
        replace_day = bool(day.get("replace_day", False))
        existing_cnt = conn.execute(
            "SELECT COUNT(*) c FROM planned_exercises WHERE person=? AND date=?",
            (person, d),
        ).fetchone()["c"]
        days.append(
            {
                "date": d,
                "replace_day": replace_day,
                "existing_count": existing_cnt,
                "items": items,
            }
        )
    removes = []
    for rm in raw_remove:
        if not isinstance(rm, dict):
            continue
        rid = int(num(rm.get("id"), 0))
        d = str(rm.get("date") or "").strip()
        act = (rm.get("activity") or "").strip()[:160]
        if rid > 0:
            row = conn.execute(
                "SELECT id, date, activity FROM planned_exercises WHERE id=? AND person=?",
                (rid, person),
            ).fetchone()
            if row:
                removes.append({"id": row["id"], "date": row["date"], "activity": row["activity"]})
        elif re.match(r"^\d{4}-\d{2}-\d{2}$", d) and act:
            removes.append({"id": None, "date": d, "activity": act})
    conn.close()
    if not days and not removes:
        return None
    return {
        "status": "pending",
        "title": title,
        "days": days,
        "remove": removes,
    }


def _coach_health_details_text(person, days, today):
    days = max(7, min(int(num(days, 14)), 90))
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=days - 1)).isoformat()
    goals = _coach_goals(person)
    conn = get_db()
    weights = conn.execute(
        "SELECT date, lb FROM weight_entries WHERE person=? AND date>=? ORDER BY date DESC LIMIT 20",
        (person, start),
    ).fetchall()
    waters = conn.execute(
        "SELECT date, oz FROM water_entries WHERE person=? AND date>=? AND oz>0 ORDER BY date DESC LIMIT 14",
        (person, start),
    ).fetchall()
    bps = conn.execute(
        "SELECT date, time, systolic, diastolic, pulse, notes FROM bp_readings "
        "WHERE person=? AND date>=? ORDER BY date DESC, time DESC LIMIT 12",
        (person, start),
    ).fetchall()
    glucs = conn.execute(
        "SELECT date, time, reading_mgdl, a1c_pct, context, notes FROM glucose_entries "
        "WHERE person=? AND date>=? ORDER BY date DESC, time DESC LIMIT 12",
        (person, start),
    ).fetchall()
    sleeps = conn.execute(
        "SELECT date, duration_hours, bedtime, wake_time, quality, notes FROM sleep_entries "
        "WHERE person=? AND date>=? ORDER BY date DESC LIMIT 12",
        (person, start),
    ).fetchall()
    meds = conn.execute(
        "SELECT id, name, dosage, schedule FROM medications WHERE person=? ORDER BY id",
        (person,),
    ).fetchall()
    med_logs = conn.execute(
        "SELECT date, time, name, dosage FROM medication_log WHERE person=? AND date>=? "
        "ORDER BY date DESC, time DESC LIMIT 15",
        (person, start),
    ).fetchall()
    conn.close()
    lines = [f"Health details (last {days} days through {today}):"]
    lines.append(
        f"Goals: {num(goals.get('calories'),0):.0f} kcal | P {num(goals.get('protein'),0):.0f}g | "
        f"C {num(goals.get('carbs'),0):.0f}g | F {num(goals.get('fat'),0):.0f}g | "
        f"Na {num(goals.get('sodium'),2300):.0f}mg | Water {num(goals.get('water_oz'),0):.0f}oz | "
        f"Eat-back exercise: {'ON' if goals.get('eat_back_exercise') else 'OFF'}"
    )
    if goals.get("conditions"):
        lines.append(f"Conditions: {goals['conditions']}")
    if weights:
        lines.append("Weights: " + ", ".join(f"{r['date']}: {r['lb']} lb" for r in weights[:10]))
    if waters:
        lines.append("Water: " + ", ".join(f"{r['date']}: {r['oz']:.0f} oz" for r in waters[:10]))
    if bps:
        lines.append(
            "Blood pressure: "
            + "; ".join(
                f"{r['date']} {r['time'] or ''}: {r['systolic']}/{r['diastolic']}"
                + (f" p{r['pulse']}" if r["pulse"] else "")
                + (f" ({r['notes']})" if r["notes"] else "")
                for r in bps
            )
        )
    else:
        lines.append("Blood pressure: none in this window")
    if glucs:
        lines.append(
            "Glucose/A1C: "
            + "; ".join(
                f"{r['date']} {r['time'] or ''}: "
                + (f"{r['reading_mgdl']:.0f} mg/dL" if r["reading_mgdl"] is not None else "")
                + (f" A1C {r['a1c_pct']:.1f}%" if r["a1c_pct"] is not None else "")
                + (f" [{r['context']}]" if r["context"] else "")
                for r in glucs
            )
        )
    else:
        lines.append("Glucose/A1C: none in this window")
    if sleeps:
        lines.append(
            "Sleep: "
            + "; ".join(
                f"{r['date']}: {r['duration_hours']}h" + (f" ({r['quality']})" if r["quality"] else "")
                for r in sleeps[:10]
            )
        )
    if meds:
        lines.append(
            "Medications on file: "
            + "; ".join(f"{r['name']} {r['dosage'] or ''} ({r['schedule'] or ''})".strip() for r in meds)
        )
    if med_logs:
        lines.append(
            "Recent med doses: "
            + "; ".join(f"{r['date']} {r['time']}: {r['name']} {r['dosage'] or ''}".strip() for r in med_logs[:10])
        )
    return "\n".join(lines)


def _coach_build_health_log_card(person, inp, today):
    entries = []
    now_hm = datetime.datetime.now().strftime("%H:%M")

    def _d(obj):
        d = str((obj or {}).get("date") or "").strip()
        return d if re.match(r"^\d{4}-\d{2}-\d{2}$", d) else today

    if isinstance(inp.get("water"), dict):
        w = inp["water"]
        oz = round(num(w.get("oz"), 0), 1)
        if oz > 0:
            mode = "set" if w.get("mode") == "set" else "add"
            d = _d(w)
            entries.append(
                {
                    "kind": "water",
                    "date": d,
                    "oz": oz,
                    "mode": mode,
                    "label": f"Water: {'set to ' if mode == 'set' else '+'}{oz:g} oz",
                    "detail": d,
                }
            )
    if isinstance(inp.get("weight"), dict):
        wt = inp["weight"]
        lb = round(num(wt.get("lb"), 0), 1)
        if 40 <= lb <= 800:
            d = _d(wt)
            entries.append(
                {
                    "kind": "weight",
                    "date": d,
                    "lb": lb,
                    "label": f"Weight: {lb} lb",
                    "detail": d,
                }
            )
    if isinstance(inp.get("bp"), dict):
        bp = inp["bp"]
        sys_ = int(num(bp.get("systolic"), 0))
        dia = int(num(bp.get("diastolic"), 0))
        if 50 <= sys_ <= 300 and 30 <= dia <= 200:
            d = _d(bp)
            tm = str(bp.get("time") or now_hm).strip()[:5]
            pulse = int(num(bp.get("pulse"), 0)) or None
            notes = (bp.get("notes") or "").strip()[:200] or None
            cls = _classify_bp(sys_, dia)
            entries.append(
                {
                    "kind": "bp",
                    "date": d,
                    "time": tm,
                    "systolic": sys_,
                    "diastolic": dia,
                    "pulse": pulse,
                    "notes": notes,
                    "label": f"Blood Pressure: {sys_}/{dia}" + (f" · Pulse {pulse}" if pulse else ""),
                    "detail": f"{d} {tm} · {cls}" + (f" · {notes}" if notes else ""),
                }
            )
    if isinstance(inp.get("glucose"), dict):
        gl = inp["glucose"]
        mg = round(num(gl.get("reading_mgdl"), 0), 1) if gl.get("reading_mgdl") is not None else None
        a1c = round(num(gl.get("a1c_pct"), 0), 2) if gl.get("a1c_pct") is not None else None
        if (mg and mg > 0) or (a1c and a1c > 0):
            d = _d(gl)
            tm = str(gl.get("time") or now_hm).strip()[:5]
            ctx_ = (gl.get("context") or "").strip()[:40] or None
            notes = (gl.get("notes") or "").strip()[:200] or None
            parts = []
            if mg:
                parts.append(f"{mg:g} mg/dL")
            if a1c:
                parts.append(f"A1C {a1c:g}%")
            entries.append(
                {
                    "kind": "glucose",
                    "date": d,
                    "time": tm,
                    "reading_mgdl": mg,
                    "a1c_pct": a1c,
                    "context": ctx_,
                    "notes": notes,
                    "label": "Blood Sugar: " + " · ".join(parts),
                    "detail": f"{d} {tm}" + (f" · {ctx_}" if ctx_ else "") + (f" · {notes}" if notes else ""),
                }
            )
    if isinstance(inp.get("sleep"), dict):
        sl = inp["sleep"]
        hrs = round(num(sl.get("duration_hours"), 0), 2)
        if 0 < hrs <= 24:
            d = _d(sl)
            qual = sl.get("quality") if sl.get("quality") in ("poor", "fair", "good", "great") else None
            entries.append(
                {
                    "kind": "sleep",
                    "date": d,
                    "duration_hours": hrs,
                    "bedtime": (sl.get("bedtime") or "").strip()[:10] or None,
                    "wake_time": (sl.get("wake_time") or "").strip()[:10] or None,
                    "quality": qual,
                    "notes": (sl.get("notes") or "").strip()[:200] or None,
                    "label": f"Sleep: {hrs:g} hrs" + (f" ({qual})" if qual else ""),
                    "detail": d,
                }
            )
    if isinstance(inp.get("medications"), list) and inp["medications"]:
        conn = get_db()
        meds_on_file = [
            dict(r)
            for r in conn.execute("SELECT id, name, dosage FROM medications WHERE person=?", (person,)).fetchall()
        ]
        conn.close()
        for md in inp["medications"]:
            if not isinstance(md, dict):
                continue
            mname = (md.get("name") or "").strip()[:120]
            if not mname:
                continue
            matched = next(
                (m for m in meds_on_file if m["name"].lower() in mname.lower() or mname.lower() in m["name"].lower()),
                None,
            )
            d = _d(md)
            tm = str(md.get("time") or now_hm).strip()[:5]
            dosage = (md.get("dosage") or (matched["dosage"] if matched else "") or "").strip()[:80] or None
            final_name = matched["name"] if matched else mname
            entries.append(
                {
                    "kind": "medication",
                    "date": d,
                    "time": tm,
                    "medication_id": matched["id"] if matched else None,
                    "name": final_name,
                    "dosage": dosage,
                    "notes": (md.get("notes") or "").strip()[:200] or None,
                    "label": f"Medication: {final_name}" + (f" {dosage}" if dosage else ""),
                    "detail": f"{d} {tm}",
                }
            )
    if not entries:
        return None
    return {"status": "pending", "entries": entries}


def _coach_run_turn(person, prof, today, user_text, client_hour=None):
    t0 = time.monotonic()
    before = dict(prof["profile"]["answers"])
    was_intake = prof["status"] == "intake"
    prev = [
        m for m in _coach_messages(person, 6) if m["role"] == "assistant" and m["text"]
    ]
    coach_question = prev[-1]["text"] if prev else ""
    created = _coach_run_turn_inner(person, prof, today, user_text)
    mode = _coach_mode(person, prof)
    # Backstop: the 8B model only calls log_food some of the time. Skip in fitness-only mode.
    if (
        mode != "fitness"
        and not was_intake
        and user_text
        and ATE_RE.search(user_text)
        and not QUESTION_RE.search(user_text)
        and not any(
            m["kind"] in COACH_CARD_KINDS
            for m in _coach_messages(person, 6)
            if m["id"] in created
        )
    ):
        mid, _, _ = _coach_make_log_card(
            person, "", user_text, _coach_guess_meal(user_text, client_hour), today
        )
        if mid:
            created.append(mid)
    # Only run the extra catchup call if the main turn didn't already burn >45s
    if (
        was_intake
        and prof["status"] == "intake"
        and user_text
        and prof["profile"]["answers"] == before
        and (time.monotonic() - t0) < 45
    ):
        with contextlib.suppress(AI_NETWORK_ERRORS):
            _coach_intake_catchup(person, prof, coach_question, user_text)
    return created


def _coach_run_turn_inner(person, prof, today, user_text):
    """One client turn: replay recent history + this message, let the model use
    tools, persist user + assistant messages once the AI responds. Keeping the
    user message deferred prevents duplicate orphan bubbles if the AI times out
    or fails, and the wall-clock budget keeps one request well under browser
    fetch timeouts."""
    raw_recent = _coach_messages(person, COACH_HISTORY_FOR_MODEL)
    history = _coach_history_for_model(raw_recent)
    nudge = user_text or (
        "(The client just opened the coach for the first time. Introduce yourself and start the intake.)"
        if not history
        else "(The client is back. Pick up where you left off.)"
    )
    if history and history[-1]["role"] == "user":
        if user_text and history[-1]["content"].strip().endswith(user_text.strip()):
            pass  # Avoid duplicating an already-saved orphan message from an older version
        else:
            history[-1]["content"] += "\n\n" + nudge
    else:
        history.append({"role": "user", "content": nudge})
    # Ollama wants alternating turns to start with a user message.
    while history and history[0]["role"] != "user":
        history.pop(0)

    messages = [
        {"role": h["role"], "content": [{"type": "text", "text": h["content"]}]}
        for h in history
    ]
    created = []
    repeat_retried = False
    tools_called = []
    user_saved = False

    def ensure_user_saved():
        nonlocal user_saved
        if user_saved or not user_text:
            return
        # Don't duplicate if the very last DB message is already this exact user text
        if (
            raw_recent
            and raw_recent[-1]["role"] == "user"
            and raw_recent[-1]["kind"] == "chat"
            and (raw_recent[-1]["text"] or "").strip() == user_text.strip()
        ):
            user_saved = True
            return
        created.append(_coach_add_message(person, "user", user_text))
        user_saved = True

    def _coach_tools_and_system():
        mode = _coach_mode(person, prof)
        if prof["status"] == "intake":
            t = COACH_INTAKE_TOOLS
        elif mode == "fitness":
            t = COACH_FITNESS_ACTIVE_TOOLS
        else:
            t = COACH_ACTIVE_TOOLS
        return (prof["status"], mode), t, _coach_system_prompt(person, prof, today)

    # Keep system prompt & tool list stable within a turn so Anthropic's
    # thinking-block prefix signatures stay valid across tool-use loops
    # (record_intake / remember already report what changed via tool_result).
    # Only rebuild when status or mode transitions, stripping prior thinking
    # blocks whenever the prefix changes.
    prompt_key, tools, system = _coach_tools_and_system()

    deadline = time.monotonic() + 150.0  # Well below browser fetch ~300s cutoff
    for _ in range(4):
        remaining = deadline - time.monotonic()
        if remaining < 12:
            break
        cur_key = (prof["status"], _coach_mode(person, prof))
        if cur_key != prompt_key:
            prompt_key, tools, system = _coach_tools_and_system()
            messages = _strip_thinking_blocks(messages)
        resp = _coach_chat(
            messages, system=system, tools=tools, timeout=min(110, max(15, int(remaining)))
        )
        content = resp.get("content") or []
        text = "\n".join(
            str(b.get("text") or "") for b in content if isinstance(b, dict) and b.get("type") == "text"
        ).strip()
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        tool_uses = [b for b in content if isinstance(b, dict) and b.get("type") == "tool_use"]
        if not tool_uses:
            prev_texts = [h["content"] for h in history if h["role"] == "assistant"][
                -2:
            ]
            if (
                text
                and not repeat_retried
                and (deadline - time.monotonic()) > 25
                and any(
                    difflib.SequenceMatcher(None, text.lower(), p.lower()).ratio() > 0.6
                    for p in prev_texts
                )
            ):
                repeat_retried = True
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "(App note: that reply repeats what you already said. Re-read the client's last "
                                "message and give a genuinely different answer that fits what they just told you.)",
                            }
                        ],
                    }
                )
                continue
            if (
                prof["status"] == "active"
                and user_text
                and not any(tu_name == "remember" for tu_name in tools_called)
                and re.search(
                    r"\b(i'll|i will|let me) (make a )?(note|remember)|\bnoted\b",
                    text or "",
                    re.I,
                )
            ):
                prof["profile"]["notes"] = (
                    prof["profile"]["notes"] + [f"{today}: {user_text[:300]}"]
                )[-40:]
                _coach_save(person, prof["status"], prof["profile"])
            ensure_user_saved()
            created.append(
                _coach_add_message(
                    person,
                    "assistant",
                    text or "Sorry, I lost my train of thought -- say that again?",
                )
            )
            return created
        ensure_user_saved()
        tools_called.extend(tu.get("name") for tu in tool_uses)
        messages.append({"role": "assistant", "content": content})
        results = []
        for tu in tool_uses:
            name = tu.get("name")
            inp = tu.get("input") if isinstance(tu.get("input"), dict) else {}
            result = "ok"
            if name == "switch_coach_mode":
                new_mode = str(inp.get("mode") or "").strip().lower()
                focus = str(inp.get("focus") or "").strip()[:200]
                if new_mode in ("fitness", "nutrition"):
                    prof["profile"]["mode"] = new_mode
                    if focus:
                        prof["profile"]["answers"]["fitness_goal"] = focus
                        if focus not in prof["profile"]["notes"]:
                            prof["profile"]["notes"] = (
                                prof["profile"]["notes"] + [f"{today}: Focus: {focus}"]
                            )[-40:]
                    _coach_save(person, prof["status"], prof["profile"])
                    result = (
                        f"Switched to {new_mode} coach mode."
                        + (
                            " No food or calorie intake needed — ask only about their workout goals, "
                            "equipment, schedule, and any injuries/limits (or jump right into proposing a plan)."
                            if new_mode == "fitness"
                            else ""
                        )
                    )
                else:
                    result = "Mode must be 'fitness' or 'nutrition'."
            elif name == "record_intake":
                result = _coach_apply_record(person, prof, inp)
            elif name == "finish_intake":
                p = prof["profile"]
                cur_mode = _coach_mode(person, prof)
                if cur_mode == "fitness":
                    p["client_summary"] = str(inp.get("client_summary") or "").strip()[:1200]
                    raw_fa = inp.get("focus_areas")
                    if isinstance(raw_fa, list):
                        p["focus_areas"] = [str(f).strip()[:200] for f in raw_fa if str(f).strip()][:3]
                    prof["status"] = "active"
                    prof["completed_date"] = today
                    _coach_save(person, "active", p, completed=today)
                    result = (
                        "Fitness intake complete — no calorie math needed! Welcome them to active workout "
                        "coaching and offer to build their first weekly workout plan right now."
                    )
                else:
                    left = [k for k in INTAKE_TOPIC_KEYS if not p["answers"].get(k)]
                    if not p.get("sex"):
                        left.append("sex")
                    if not p.get("goal_weight_lb"):
                        left.append("goal weight")
                    if left:
                        result = f"Not finished yet -- still need: {', '.join(left)}. Ask about those first."
                    else:
                        p["client_summary"] = str(inp.get("client_summary") or "").strip()[
                            :1200
                        ]
                        raw_fa = inp.get("focus_areas")
                        p["focus_areas"] = (
                            [str(f).strip()[:200] for f in raw_fa][:3]
                            if isinstance(raw_fa, list)
                            else []
                        )
                        p["pace"] = (
                            inp.get("pace")
                            if inp.get("pace") in ("gentle", "steady", "aggressive")
                            else "steady"
                        )
                        targets, err = _coach_compute_targets(person, prof)
                        prof["status"] = "active"
                        prof["completed_date"] = today
                        _coach_save(person, "active", p, completed=today)
                        if targets:
                            created.append(
                                _coach_add_message(
                                    person, "assistant", text, "targets", targets
                                )
                            )
                            text = ""
                            result = (
                                "Intake complete. The app calculated targets and is showing them to the client "
                                "with an Apply button. In one or two sentences, tell them to look them over and "
                                "tap Apply if they look right, and say what you'll work on first. Don't repeat the numbers."
                            )
                        else:
                            result = f"Intake complete, but targets couldn't be calculated ({err}). Tell them what's missing."
            elif name == "remember":
                note = str(inp.get("note") or "").strip()[:300]
                if note:
                    prof["profile"]["notes"] = (
                        prof["profile"]["notes"] + [f"{today}: {note}"]
                    )[-40:]
                    _coach_save(person, prof["status"], prof["profile"])
                result = "Noted."
            elif name == "get_progress":
                result = _coach_progress_text(person, inp.get("days", 30), today)
            elif name == "get_food_log":
                result = _coach_food_log_text(
                    person, inp.get("start_date", today), inp.get("end_date", today)
                )
            elif name == "get_meal_plan":
                result = _coach_meal_plan_text(
                    person, inp.get("start_date", today), inp.get("end_date", today), today
                )
            elif name == "propose_meal_plan":
                payload = _coach_build_meal_plan_card(person, inp, today)
                if payload:
                    mid = _coach_add_message(
                        person, "assistant", text, "meal_plan_proposal", payload
                    )
                    created.append(mid)
                    text = ""
                    day_bits = "; ".join(
                        f"{ds['date']}: {ds['calories']} kcal / P{ds['protein']}g / Na{ds['sodium']}mg"
                        for ds in payload.get("day_summaries", [])
                    )
                    result = (
                        f"Meal Plan card '{payload['title']}' shown ({len(payload['items'])} add/swap, "
                        f"{len(payload['remove'])} remove, {len(payload['standing'])} permanent). "
                        + (f"Projected totals: {day_bits}. " if day_bits else "")
                        + "NOTHING IS SAVED YET — ask the client to review the card and tap Apply to Meal Plan."
                    )
                else:
                    result = "No valid meal plan items were supplied. Include valid YYYY-MM-DD dates, meals, and dish names."
            elif name == "propose_shopping_list":
                payload = _coach_build_shopping_card(person, inp, today)
                if payload:
                    mid = _coach_add_message(
                        person, "assistant", text, "shopping_list_proposal", payload
                    )
                    created.append(mid)
                    text = ""
                    new_cnt = sum(1 for x in payload["items"] if not x["already_on_list"])
                    already_cnt = len(payload["items"]) - new_cnt
                    result = (
                        f"Shopping List card '{payload['title']}' shown with {len(payload['items'])} items "
                        f"({new_cnt} new, {already_cnt} already on list). "
                        "NOTHING IS PUSHED YET — tell the client they can uncheck anything they already have and tap Send or Copy."
                    )
                else:
                    result = "No shopping items found for that range or list. Check the Meal Plan dates or pass explicit items."
            elif name == "get_workout_plan":
                result = _coach_workout_plan_text(
                    person, inp.get("start_date", today), inp.get("end_date", today), today
                )
            elif name == "edit_workout_calendar":
                payload = _coach_build_workout_plan_card(person, inp)
                if payload:
                    mid = _coach_add_message(
                        person, "assistant", text, "workout_plan_proposal", payload
                    )
                    created.append(mid)
                    text = ""
                    tot_add = sum(len(d["items"]) for d in payload["days"])
                    result = (
                        f"Workout Calendar card '{payload['title']}' shown ({tot_add} exercise(s) across "
                        f"{len(payload['days'])} day(s), {len(payload['remove'])} removal(s)). "
                        "NOTHING IS SAVED YET — ask the client to review and tap Apply to Workout Calendar."
                    )
                else:
                    result = "No valid workout calendar changes were supplied. Include valid dates and exercises with duration_min."
            elif name == "get_health_details":
                result = _coach_health_details_text(person, inp.get("days", 14), today)
            elif name == "propose_health_log":
                payload = _coach_build_health_log_card(person, inp, today)
                if payload:
                    mid = _coach_add_message(
                        person, "assistant", text, "health_log_proposal", payload
                    )
                    created.append(mid)
                    text = ""
                    summary = "; ".join(e["label"] for e in payload["entries"])
                    result = (
                        f"Health Log card shown: {summary}. "
                        "NOTHING IS LOGGED YET — ask the client to check the card and tap Save."
                    )
                else:
                    result = "No valid health entries found — ask for the specific reading/amount."
            elif name == "propose_targets":
                old_g = _coach_goals(person)
                cal = round(num(inp.get("calories"), 0))
                pro = round(num(inp.get("protein"), 0))
                carb = round(num(inp.get("carbs"), 0))
                fat = round(num(inp.get("fat"), 0))
                sod = round(num(inp.get("sodium"), 2300))
                wat = round(num(inp.get("water_oz"), 0)) if inp.get("water_oz") is not None else 0
                if cal >= 1200 and pro > 0:
                    payload = {
                        "status": "pending",
                        "calories": cal,
                        "protein": pro,
                        "carbs": carb,
                        "fat": fat,
                        "sodium": sod,
                        "old": {
                            "calories": old_g.get("calories"),
                            "protein": old_g.get("protein"),
                            "carbs": old_g.get("carbs"),
                            "fat": old_g.get("fat"),
                            "sodium": old_g.get("sodium"),
                            "water_oz": old_g.get("water_oz"),
                        },
                        "why": [str(w).strip()[:220] for w in (inp.get("why") or []) if str(w).strip()][:4],
                    }
                    if wat > 0:
                        payload["water_oz"] = wat
                    mid = _coach_add_message(person, "assistant", text, "targets", payload)
                    created.append(mid)
                    text = ""
                    result = (
                        f"New daily targets card shown ({cal} kcal, P{pro}g, C{carb}g, F{fat}g, Na{sod}mg"
                        + (f", Water {wat}oz" if wat > 0 else "")
                        + "). NOTHING IS SAVED YET — ask the client to look them over and tap Apply."
                    )
                else:
                    result = "Invalid target numbers (calories must be at least 1200 and protein > 0)."
            elif name == "propose_workout_plan":
                raw_days = inp.get("days") if isinstance(inp.get("days"), list) else []
                title = str(inp.get("title") or "Custom Workout Plan").strip()[:100]
                base_dt = datetime.date.fromisoformat(today)
                built_days = []
                for d_item in raw_days[:7]:
                    if not isinstance(d_item, dict):
                        continue
                    offset = int(num(d_item.get("day_offset"), 0))
                    offset = max(0, min(offset, 13))
                    iso_d = (base_dt + datetime.timedelta(days=offset)).isoformat()
                    raw_exs = d_item.get("exercises") if isinstance(d_item.get("exercises"), list) else []
                    exs = []
                    for ex in raw_exs[:10]:
                        if not isinstance(ex, dict):
                            continue
                        act = str(ex.get("activity") or "").strip()[:140]
                        dur = int(round(num(ex.get("duration_min"), 5)))
                        if act and dur > 0:
                            exs.append({"activity": act, "duration_min": max(1, min(dur, 180))})
                    if exs:
                        built_days.append({"date": iso_d, "exercises": exs})
                if built_days:
                    payload = {"status": "pending", "title": title, "days": built_days}
                    mid = _coach_add_message(
                        person, "assistant", text, "workout_plan", payload
                    )
                    created.append(mid)
                    text = ""
                    total_ex = sum(len(d["exercises"]) for d in built_days)
                    result = (
                        f"Workout plan card '{title}' shown ({len(built_days)} day(s), {total_ex} exercises). "
                        "Nothing is scheduled yet — ask the client to look it over and tap 'Add to Workout Calendar' "
                        "so it appears in their Workout tab and Visual Guide."
                    )
                else:
                    result = "No valid exercises in plan — include at least one day with exercises and duration_min."
            elif name == "log_exercise":
                raw_items = inp.get("items") if isinstance(inp.get("items"), list) else []
                date = (
                    inp.get("date")
                    if re.match(r"^\d{4}-\d{2}-\d{2}$", str(inp.get("date") or ""))
                    else today
                )
                latest_w = _coach_latest_weight(person) or (220.0, None)
                w_lb = float(latest_w[0] or 220.0)
                w_kg = w_lb * 0.453592
                built = []
                for it in raw_items:
                    if not isinstance(it, dict):
                        continue
                    act = str(it.get("activity") or "").strip()
                    dur = num(it.get("duration_min"), 0)
                    if not act or dur <= 0:
                        continue
                    met = _estimate_met(act, it.get("intensity"))
                    kcal = round((met * 3.5 * w_kg / 200.0) * dur, 2)
                    built.append({
                        "activity": act[:120],
                        "duration_min": dur,
                        "met": met,
                        "calories_burned": kcal,
                    })
                if built:
                    payload = {"status": "pending", "date": date, "weight_lb": w_lb, "items": built}
                    mid = _coach_add_message(person, "assistant", text, "exercise_proposal", payload)
                    created.append(mid)
                    tot_kcal = sum(x["calories_burned"] for x in built)
                    text = ""
                    result = (
                        f"Workout card shown for {date}: "
                        + "; ".join(f"{x['activity']} {x['duration_min']:.0f} min ({x['calories_burned']:.0f} kcal)" for x in built)
                        + f". Total {tot_kcal:.0f} kcal. Ask the client to tap Log workout to save it."
                    )
                else:
                    result = "No valid exercises found to log -- ask for the activity and minutes."
            elif name == "log_food":
                desc = str(inp.get("description") or "").strip()
                meal = inp.get("meal") if inp.get("meal") in MEALS else "snack"
                date = (
                    inp.get("date")
                    if re.match(r"^\d{4}-\d{2}-\d{2}$", str(inp.get("date") or ""))
                    else today
                )
                mid, items, unresolved = _coach_make_log_card(
                    person, text, desc, meal, date
                )
                if mid:
                    created.append(mid)
                    total = sum(_coach_item_totals(i)["calories"] for i in items)
                    text = ""
                    result = (
                        f"Card shown for {meal} on {date}: "
                        + "; ".join(
                            f"{i['name']} ({i.get('portion_note', '')}) {_coach_item_totals(i)['calories']:.0f} kcal"
                            for i in items
                        )
                        + f". Total {total:.0f} kcal."
                        + (
                            f" Couldn't find: {', '.join(unresolved)}."
                            if unresolved
                            else ""
                        )
                        + " NOTHING IS LOGGED YET: they have to check the card and tap Log. Reply in one short "
                        "sentence asking them to check it; don't comment on the numbers."
                    )
                else:
                    result = f"Couldn't find nutrition data for that ({desc}). Ask them to describe it differently or use Search on the Today tab."
            else:
                result = f"Unknown tool {name}."
            results.append(
                {"type": "tool_result", "tool_use_id": tu.get("id"), "content": result}
            )
        if text:
            created.append(_coach_add_message(person, "assistant", text))
            if all(tu.get("name") in ("record_intake", "remember") for tu in tool_uses):
                return created
        messages.append({"role": "user", "content": results})
    ensure_user_saved()
    created.append(
        _coach_add_message(
            person,
            "assistant",
            "I got a bit tangled up there -- can you say that again?",
        )
    )
    return created


def _coach_weekly_review_text(person, prof, today):
    stats = _coach_progress_text(person, 7, today)
    file_text = _coach_file_text(person, prof)
    prompt = (
        f"You are {COACH_NAME}, {displayname(person)}'s nutrition coach. Write their Sunday weekly check-in: "
        "ONE plain-text paragraph of 3-5 short sentences, speaking directly to them, warm and direct. "
        "No labels, headings, bullet points or markdown. Only call something a win if the numbers "
        "below show it against their target. If fewer than 4 days had food logged, the food averages "
        "are incomplete: don't praise or criticize them, just make logging the one thing to do. "
        "Cover: the honest headline from the numbers, one real win if there is one, and ONE specific thing "
        "to do this week tied to their focus areas. If food logging was sparse, say that comes first. If "
        "the weight trend is flat, say so plainly and why that's likely. Use ONLY numbers that appear below. "
        "No medication or medical advice.\n\n"
        f"CLIENT FILE:\n{file_text}\n\nTHIS WEEK:\n{stats}"
    )
    resp = _coach_chat(
        [{"role": "user", "content": [{"type": "text", "text": prompt}]}], timeout=180
    )
    text = "\n".join(
        b["text"] for b in resp.get("content", []) if b.get("type") == "text"
    )
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    text = re.sub(
        r"\*\*|^#+\s*|^\s*(notification|chat|action|headline|win)\s*:\s*",
        "",
        text,
        flags=re.I | re.M,
    )
    return re.sub(r"\s*\n\s*", " ", text).strip()


def _coach_checkin(person, kind, today, force=False, record=True):
    """Builds (and records in the chat) a check-in; returns {"title","text"} or
    None when there's nothing worth sending. The cron script on the host does
    the actual ntfy push, so this stays testable with dry=1."""
    prof = _coach_load(person) or {
        "status": "intake",
        "profile": {"answers": {}, "notes": []},
    }
    conn = get_db()
    done = conn.execute(
        "SELECT 1 FROM coach_checkins WHERE person=? AND kind=? AND date=?",
        (person, kind, today),
    ).fetchone()
    conn.close()
    if done and not force:
        return None
    if prof["status"] == "intake":
        if kind != "evening" or prof["profile"]["answers"]:
            return None
        since = (
            datetime.date.fromisoformat(today) - datetime.timedelta(days=3)
        ).isoformat()
        conn = get_db()
        recent_invite = conn.execute(
            "SELECT 1 FROM coach_checkins WHERE person=? AND kind='evening' AND date>?",
            (person, since),
        ).fetchone()
        conn.close()
        if recent_invite and not force:
            return None
        title, text = (
            "Coach",
            "Your coach is ready when you are. Tap here to start your intake -- about 10 minutes, and then we get to work.",
        )
    elif kind == "evening":
        goals = _coach_goals(person)
        conn = get_db()
        t = conn.execute(
            "SELECT COUNT(*) n, COALESCE(SUM(calories),0) cal, COALESCE(SUM(protein),0) pro FROM diary_entries "
            "WHERE person=? AND date=?",
            (person, today),
        ).fetchone()
        conn.close()
        if t["n"] == 0:
            title, text = (
                "Coach",
                (
                    "Nothing logged today yet. Just tell me what you ate -- "
                    '"bagel with cream cheese, salad for lunch" is enough, I\'ll look it up.'
                ),
            )
        elif goals.get("protein") and t["pro"] < goals["protein"] * 0.5:
            title, text = (
                "Coach",
                (
                    f"You're at {t['cal']:.0f} kcal and {t['pro']:.0f}g protein today "
                    f"(target {goals['protein']:.0f}g). If you're still eating tonight, make it protein. "
                    "Anything not logged yet?"
                ),
            )
        else:
            return None
    elif kind == "weekly":
        try:
            text = _coach_weekly_review_text(person, prof, today)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            text = ""
        if not text:
            text = (
                "Weekly check-in: here are your real numbers for the week.\n"
                + _coach_progress_text(person, 7, today)
            )
        title = "Coach: your week"
    else:
        return None
    if not record:
        return {"title": title, "text": text}
    _coach_add_message(person, "assistant", text, "checkin", {"kind": kind})
    conn = get_db()
    conn.execute(
        "INSERT OR IGNORE INTO coach_checkins(person, kind, date) VALUES (?,?,?)",
        (person, kind, today),
    )
    conn.commit()
    conn.close()
    return {"title": title, "text": text}


class CoachHandlers:
    """Mixed into Handler -- kept together so the coach is one readable unit."""

    def _coach_person(self, src):
        v = src.get("person") or ""
        return safe_name(
            v[0] if isinstance(v, list) and v else v if isinstance(v, str) else ""
        )

    def h_get_coach(self, qs):
        person = self._coach_person(qs)
        if not person:
            return self._error("invalid person")
        prof = _coach_load(person)
        p = prof["profile"] if prof else {"answers": {}, "notes": []}
        mode = _coach_mode(person, prof)
        topic_keys = [k for k, _ in _coach_topics_for_mode(mode)]
        self._json(
            {
                "status": prof["status"] if prof else "new",
                "mode": mode,
                "ai_configured": bool(OLLAMA_URL or (GEMINI_API_KEY and GEMINI_MODEL) or (ANTHROPIC_API_KEY and COACH_MODEL)),
                "intake_done": [k for k in topic_keys if p["answers"].get(k)],
                "intake_total": len(topic_keys),
                "summary": p.get("client_summary"),
                "focus_areas": p.get("focus_areas") or [],
                "messages": _coach_messages(person),
            }
        )

    def h_post_coach_chat(self, body):
        person = self._coach_person(body)
        text = (body.get("text") or "").strip()[:2000]
        today = body.get("client_date") or datetime.date.today().isoformat()
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid payload")
        if not (OLLAMA_URL or (GEMINI_API_KEY and GEMINI_MODEL) or (ANTHROPIC_API_KEY and COACH_MODEL)):
            return self._error("AI isn't configured on this server yet — open Setup Wizard to connect Ollama, Gemini, or Claude.", 501)
        prof = _coach_load(person)
        if not prof:
            init_mode = _coach_mode(person, None)
            _coach_save(person, "intake", {"answers": {}, "notes": [], "mode": init_mode}, started=today)
            prof = _coach_load(person)
        elif prof["status"] == "new":
            _coach_save(person, "intake", prof["profile"], started=today)
            prof = _coach_load(person)
        try:
            hour = body.get("client_hour")
            _coach_run_turn(
                person,
                prof,
                today,
                text,
                int(hour) if isinstance(hour, (int, float)) else None,
            )
        except urllib.error.HTTPError as e:
            detail = ""
            if getattr(e, "fp", None) is not None:
                with contextlib.suppress(Exception):
                    detail = e.read().decode("utf-8", errors="replace")[:300]
            msg = detail or str(e)
            _log_error(f"coach_chat HTTPError ({person}): {msg}")
            return self._error(f"AI model error: {msg}", 502)
        except AI_NETWORK_ERRORS as e:
            _log_error(f"coach_chat AI error ({person})", e)
            return self._error(
                f"Couldn't get a reply from your AI (is Ollama running and the model loaded?): {e}",
                502,
            )
        self.h_get_coach({"person": [person]})

    def h_post_coach_mode(self, body):
        person = self._coach_person(body)
        mode = str(body.get("mode") or "").strip().lower()
        skip_intake = bool(body.get("skip_intake"))
        today = body.get("client_date") or datetime.date.today().isoformat()
        if not person or mode not in ("fitness", "nutrition"):
            return self._error("invalid payload")
        prof = _coach_load(person)
        p = prof["profile"] if prof else {"answers": {}, "notes": []}
        p["mode"] = mode
        status = prof["status"] if prof else "intake"
        if skip_intake:
            status = "active"
            _coach_save(person, status, p, completed=today)
        else:
            _coach_save(person, status, p, started=today)
        self.h_get_coach({"person": [person]})

    def h_post_coach_apply_workout_plan(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "workout_plan") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "applied":
            return self._error("already added")
        goals = _coach_goals(person)
        start_time = _workout_start_time(goals)
        replace_days = bool(body.get("replace_days"))
        include_days = body.get("include_days")
        added = 0
        conn = get_db()
        for idx, day in enumerate(card.get("days") or []):
            if include_days is not None and idx not in include_days:
                continue
            iso_d = day.get("date")
            if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(iso_d or "")):
                continue
            if replace_days:
                conn.execute(
                    "DELETE FROM planned_exercises WHERE person=? AND date=?",
                    (person, iso_d),
                )
            segs = _schedule_day_segments(day.get("exercises") or [], start_time)
            for seg in segs:
                conn.execute(
                    "INSERT INTO planned_exercises(person, date, time, activity, duration_min, notes) "
                    "VALUES (?,?,?,?,?,?)",
                    (person, iso_d, seg["time"], seg["activity"], seg["duration_min"], card.get("title")),
                )
                added += 1
        conn.commit()
        conn.close()
        card["status"] = "applied"
        self._coach_set_card(person, mid, card)
        self._json({"ok": True, "added": added})

    def _coach_card(self, person, message_id, kind):
        conn = get_db()
        row = conn.execute(
            "SELECT id, payload FROM coach_messages WHERE id=? AND person=? AND kind=?",
            (message_id, person, kind),
        ).fetchone()
        conn.close()
        return json.loads(row["payload"]) if row and row["payload"] else None

    def _coach_set_card(self, person, message_id, payload):
        conn = get_db()
        conn.execute(
            "UPDATE coach_messages SET payload=? WHERE id=? AND person=?",
            (json.dumps(payload), message_id, person),
        )
        conn.commit()
        conn.close()

    def h_post_coach_log(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "log_proposal") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "logged":
            return self._error("already logged")
        meal = body.get("meal") if body.get("meal") in MEALS else card["meal"]
        date = (
            body.get("date")
            if re.match(r"^\d{4}-\d{2}-\d{2}$", str(body.get("date") or ""))
            else card["date"]
        )
        include = body.get("include")
        idxs = [i for i in range(len(card["items"])) if include is None or i in include]
        conn = get_db()
        for i in idxs:
            it = card["items"][i]
            servings = (
                num(body.get("servings", {}).get(str(i)), it.get("servings_logged", 1))
                if isinstance(body.get("servings"), dict)
                else num(it.get("servings_logged"), 1)
            )
            it = dict(it, servings_logged=servings)
            tot = _coach_item_totals(it)
            conn.execute(
                "INSERT INTO diary_entries(person, date, meal, name, brand, serving_qty, serving_unit, servings_logged, "
                f"calories, protein, carbs, fat, {', '.join(NUTRIENT_COLS)}, source) "
                f"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))},?)",
                (
                    person,
                    date,
                    meal,
                    it["name"],
                    it.get("brand"),
                    num(it.get("serving_qty"), 1),
                    it.get("serving_unit") or "serving",
                    servings,
                    tot["calories"],
                    tot["protein"],
                    tot["carbs"],
                    tot["fat"],
                )
                + tuple(tot[c] for c in NUTRIENT_COLS)
                + (it.get("source") or "coach",),
            )
        conn.commit()
        conn.close()
        card.update(status="logged", meal=meal, date=date, logged_items=idxs)
        self._coach_set_card(person, mid, card)
        self._json({"ok": True, "logged": len(idxs)})

    def h_post_coach_log_exercise(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "exercise_proposal") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "logged":
            return self._error("already logged")
        date = (
            body.get("date")
            if re.match(r"^\d{4}-\d{2}-\d{2}$", str(body.get("date") or ""))
            else card["date"]
        )
        include = body.get("include")
        durations = body.get("durations") if isinstance(body.get("durations"), dict) else {}
        w_lb = float(card.get("weight_lb") or (_coach_latest_weight(person) or (220.0, None))[0] or 220.0)
        w_kg = w_lb * 0.453592
        idxs = [i for i in range(len(card["items"])) if include is None or i in include]
        conn = get_db()
        for i in idxs:
            it = card["items"][i]
            dur = num(durations.get(str(i)), it.get("duration_min", 0))
            if dur <= 0:
                continue
            met = float(it.get("met") or _estimate_met(it["activity"]))
            kcal = round((met * 3.5 * w_kg / 200.0) * dur, 2)
            conn.execute(
                "INSERT INTO exercise_entries(person, date, activity, duration_min, calories_burned) VALUES (?,?,?,?,?)",
                (person, date, it["activity"], dur, kcal),
            )
            it["duration_min"] = dur
            it["calories_burned"] = kcal
        conn.commit()
        conn.close()
        card["status"] = "logged"
        card["date"] = date
        self._coach_set_card(person, mid, card)
        self._json({"ok": True})

    def h_post_coach_apply_targets(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "targets") if person else None
        if not card:
            return self._error("card not found", 404)
        goals = _coach_goals(person)
        old_cal = goals.get("calories") or 0
        conn = get_db()
        conn.execute("INSERT OR IGNORE INTO goals(person) VALUES (?)", (person,))
        conn.execute(
            "UPDATE goals SET calories=?, protein=?, carbs=?, fat=?, sodium=? WHERE person=?",
            (
                card["calories"],
                card["protein"],
                card["carbs"],
                card["fat"],
                card["sodium"],
                person,
            ),
        )
        if card.get("water_oz") and num(card.get("water_oz"), 0) > 0:
            conn.execute(
                "UPDATE goals SET water_oz=? WHERE person=?",
                (num(card["water_oz"], 0), person),
            )
        # keep any per-meal calorie split proportional to the new total
        splits = {m: goals.get(f"{m}_cal") for m in MEALS if goals.get(f"{m}_cal")}
        if splits and old_cal:
            ratio = card["calories"] / old_cal
            for m, v in splits.items():
                conn.execute(
                    f"UPDATE goals SET {m}_cal=? WHERE person=?",
                    (round(v * ratio / 10) * 10, person),
                )
        conn.commit()
        conn.close()
        card["status"] = "applied"
        self._coach_set_card(person, mid, card)
        self._json({"ok": True})

    def h_post_coach_apply_meal_plan(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "meal_plan_proposal") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "applied":
            return self._error("already applied")
        items = card.get("items") or []
        removes = card.get("remove") or []
        standing_ops = card.get("standing") or []
        inc_items = body.get("include_items")
        inc_removes = body.get("include_removes")
        inc_standing = body.get("include_standing")
        item_idxs = [i for i in range(len(items)) if inc_items is None or i in inc_items]
        rem_idxs = [i for i in range(len(removes)) if inc_removes is None or i in inc_removes]
        st_idxs = [i for i in range(len(standing_ops)) if inc_standing is None or i in inc_standing]
        if not item_idxs and not rem_idxs and not st_idxs:
            return self._error("nothing selected")
        conn = get_db()
        applied = 0
        for i in rem_idxs:
            rm = removes[i]
            if rm.get("name"):
                conn.execute(
                    "DELETE FROM planned_meals WHERE person=? AND date=? AND meal=? AND lower(name)=?",
                    (person, rm["date"], rm["meal"], rm["name"].lower()),
                )
                for sm in conn.execute(
                    "SELECT id FROM standing_meals WHERE person=? AND meal=? AND lower(name)=?",
                    (person, rm["meal"], rm["name"].lower()),
                ).fetchall():
                    conn.execute(
                        "INSERT OR IGNORE INTO standing_meal_skips(person, standing_id, date) VALUES (?,?,?)",
                        (person, sm["id"], rm["date"]),
                    )
            else:
                conn.execute(
                    "DELETE FROM planned_meals WHERE person=? AND date=? AND meal=?",
                    (person, rm["date"], rm["meal"]),
                )
            applied += 1
        cleared_slots = set()
        for i in item_idxs:
            it = items[i]
            slot = (it["date"], it["meal"])
            if it.get("replace", True) and slot not in cleared_slots:
                conn.execute(
                    "DELETE FROM planned_meals WHERE person=? AND date=? AND meal=?",
                    (person, it["date"], it["meal"]),
                )
                cleared_slots.add(slot)
            ing_json = json.dumps(it.get("ingredients") or []) if it.get("ingredients") else None
            inst_json = json.dumps(it.get("instructions") or []) if it.get("instructions") else None
            conn.execute(
                "INSERT INTO planned_meals(person, date, meal, name, brand, serving_qty, serving_unit, "
                "servings_planned, calories, protein, carbs, fat, sodium, fiber, sugar, source, ingredients, instructions) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    person,
                    it["date"],
                    it["meal"],
                    it["name"],
                    it.get("brand"),
                    num(it.get("serving_qty"), 1),
                    it.get("serving_unit") or "serving",
                    1.0,
                    num(it.get("calories"), 0),
                    num(it.get("protein"), 0),
                    num(it.get("carbs"), 0),
                    num(it.get("fat"), 0),
                    num(it.get("sodium"), 0),
                    num(it.get("fiber"), 0),
                    num(it.get("sugar"), 0),
                    "coach",
                    ing_json,
                    inst_json,
                ),
            )
            applied += 1
        for i in st_idxs:
            op = standing_ops[i]
            if op["action"] == "add":
                ing_json = json.dumps(op.get("ingredients") or []) if op.get("ingredients") else None
                inst_json = json.dumps(op.get("instructions") or []) if op.get("instructions") else None
                conn.execute(
                    "INSERT INTO standing_meals(person, meal, weekdays, name, brand, serving_qty, serving_unit, "
                    "servings_planned, calories, protein, carbs, fat, sodium, fiber, sugar, source, ingredients, instructions, start_date) "
                    "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        person,
                        op["meal"],
                        op.get("weekdays") or "0,1,2,3,4,5,6",
                        op["name"],
                        None,
                        1.0,
                        "serving",
                        1.0,
                        num(op.get("calories"), 0),
                        num(op.get("protein"), 0),
                        num(op.get("carbs"), 0),
                        num(op.get("fat"), 0),
                        num(op.get("sodium"), 0),
                        num(op.get("fiber"), 0),
                        num(op.get("sugar"), 0),
                        "coach",
                        ing_json,
                        inst_json,
                        op.get("start_date"),
                    ),
                )
            elif op["action"] == "skip":
                conn.execute(
                    "INSERT OR IGNORE INTO standing_meal_skips(person, standing_id, date) VALUES (?,?,?)",
                    (person, op["standing_id"], op["date"]),
                )
            elif op["action"] == "remove":
                conn.execute(
                    "DELETE FROM standing_meals WHERE id=? AND person=?",
                    (op["standing_id"], person),
                )
            applied += 1
        conn.commit()
        conn.close()
        card["status"] = "applied"
        card["applied_count"] = applied
        self._coach_set_card(person, mid, card)
        self._json({"ok": True, "applied": applied})

    def h_post_coach_apply_shopping_list(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "shopping_list_proposal") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "applied":
            return self._error("already sent")
        if not HA_URL or not HA_TOKEN:
            return self._error("shopping list isn't configured on this server", 501)
        items = card.get("items") or []
        include = body.get("include")
        idxs = [i for i in range(len(items)) if include is None or i in include]
        if not idxs:
            return self._error("nothing selected")
        try:
            existing = {_normalize_shopping_label(s) for s in _ha_get_active_shopping_items()}
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"could not reach Home Assistant: {e}", 502)
        added = 0
        skipped = 0
        errors = []
        for i in idxs:
            label = (items[i].get("label") or "").strip()
            if not label:
                continue
            norm = _normalize_shopping_label(label)
            if norm in existing:
                skipped += 1
                continue
            try:
                _ha_add_shopping_item(label)
                added += 1
                existing.add(norm)
            except (urllib.error.URLError, TimeoutError) as e:
                errors.append(str(e))
        if errors and added == 0 and skipped == 0:
            return self._error(f"could not reach Home Assistant: {errors[0]}", 502)
        card["status"] = "applied"
        card["added"] = added
        card["skipped"] = skipped
        self._coach_set_card(person, mid, card)
        self._json({"ok": True, "added": added, "skipped": skipped, "errors": errors})

    def h_post_coach_apply_workout_calendar(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "workout_plan_proposal") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "applied":
            return self._error("already applied")
        days = card.get("days") or []
        removes = card.get("remove") or []
        inc_days = body.get("include_days")
        inc_removes = body.get("include_removes")
        day_idxs = [i for i in range(len(days)) if inc_days is None or i in inc_days]
        rem_idxs = [i for i in range(len(removes)) if inc_removes is None or i in inc_removes]
        if not day_idxs and not rem_idxs:
            return self._error("nothing selected")
        conn = get_db()
        applied = 0
        for i in rem_idxs:
            rm = removes[i]
            if rm.get("id"):
                conn.execute(
                    "DELETE FROM planned_exercises WHERE id=? AND person=?",
                    (rm["id"], person),
                )
            elif rm.get("date") and rm.get("activity") == "*":
                conn.execute(
                    "DELETE FROM planned_exercises WHERE person=? AND date=?",
                    (person, rm["date"]),
                )
            elif rm.get("date") and rm.get("activity"):
                conn.execute(
                    "DELETE FROM planned_exercises WHERE person=? AND date=? AND lower(activity) LIKE ?",
                    (person, rm["date"], f"%{rm['activity'].lower()}%"),
                )
            applied += 1
        for i in day_idxs:
            day = days[i]
            if day.get("replace_day"):
                conn.execute(
                    "DELETE FROM planned_exercises WHERE person=? AND date=?",
                    (person, day["date"]),
                )
            for it in day.get("items") or []:
                conn.execute(
                    "INSERT INTO planned_exercises(person, date, time, activity, duration_min, notes) "
                    "VALUES (?,?,?,?,?,?)",
                    (
                        person,
                        day["date"],
                        it.get("time") or None,
                        it["activity"],
                        num(it.get("duration_min"), 0),
                        it.get("notes") or None,
                    ),
                )
                applied += 1
        conn.commit()
        conn.close()
        card["status"] = "applied"
        card["applied_count"] = applied
        self._coach_set_card(person, mid, card)
        self._json({"ok": True, "applied": applied})

    def h_post_coach_apply_health_log(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        card = self._coach_card(person, mid, "health_log_proposal") if person else None
        if not card:
            return self._error("card not found", 404)
        if card.get("status") == "logged":
            return self._error("already logged")
        entries = card.get("entries") or []
        include = body.get("include")
        idxs = [i for i in range(len(entries)) if include is None or i in include]
        if not idxs:
            return self._error("nothing selected")
        conn = get_db()
        saved = 0
        for i in idxs:
            e = entries[i]
            k = e.get("kind")
            if k == "water":
                if e.get("mode") == "set":
                    conn.execute(
                        "INSERT INTO water_entries(person, date, oz) VALUES (?,?,?) "
                        "ON CONFLICT(person, date) DO UPDATE SET oz = excluded.oz",
                        (person, e["date"], num(e["oz"], 0)),
                    )
                else:
                    conn.execute(
                        "INSERT INTO water_entries(person, date, oz) VALUES (?,?,?) "
                        "ON CONFLICT(person, date) DO UPDATE SET oz = oz + excluded.oz",
                        (person, e["date"], num(e["oz"], 0)),
                    )
                saved += 1
            elif k == "weight":
                conn.execute(
                    "INSERT INTO weight_entries(person, date, lb) VALUES (?,?,?) "
                    "ON CONFLICT(person, date) DO UPDATE SET lb = excluded.lb",
                    (person, e["date"], num(e["lb"], 0)),
                )
                saved += 1
            elif k == "bp":
                conn.execute(
                    "INSERT INTO bp_readings(person, date, time, systolic, diastolic, pulse, notes) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (
                        person,
                        e["date"],
                        e.get("time"),
                        int(e["systolic"]),
                        int(e["diastolic"]),
                        e.get("pulse"),
                        e.get("notes"),
                    ),
                )
                saved += 1
            elif k == "glucose":
                conn.execute(
                    "INSERT INTO glucose_entries(person, date, time, reading_mgdl, a1c_pct, context, notes) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (
                        person,
                        e["date"],
                        e.get("time"),
                        e.get("reading_mgdl"),
                        e.get("a1c_pct"),
                        e.get("context"),
                        e.get("notes"),
                    ),
                )
                saved += 1
            elif k == "sleep":
                conn.execute(
                    "INSERT INTO sleep_entries(person, date, bedtime, wake_time, duration_hours, quality, notes) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (
                        person,
                        e["date"],
                        e.get("bedtime"),
                        e.get("wake_time"),
                        num(e["duration_hours"], 0),
                        e.get("quality"),
                        e.get("notes"),
                    ),
                )
                saved += 1
            elif k == "medication":
                conn.execute(
                    "INSERT INTO medication_log(person, medication_id, name, dosage, date, time, notes) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (
                        person,
                        e.get("medication_id"),
                        e["name"],
                        e.get("dosage"),
                        e["date"],
                        e.get("time") or "08:00",
                        e.get("notes"),
                    ),
                )
                saved += 1
        conn.commit()
        conn.close()
        card["status"] = "logged"
        card["logged_count"] = saved
        self._coach_set_card(person, mid, card)
        self._json({"ok": True, "saved": saved})

    def h_post_coach_dismiss(self, body):
        person = self._coach_person(body)
        mid = int(num(body.get("message_id"), 0))
        conn = get_db()
        row = conn.execute(
            "SELECT kind, payload FROM coach_messages WHERE id=? AND person=?",
            (mid, person),
        ).fetchone()
        conn.close()
        if (
            not row
            or not row["payload"]
            or row["kind"] not in COACH_CARD_KINDS
        ):
            return self._error("card not found", 404)
        card = json.loads(row["payload"])
        if card.get("status") == "pending":
            card["status"] = "dismissed"
            self._coach_set_card(person, mid, card)
        self._json({"ok": True})

    def h_post_coach_reset(self, body):
        person = self._coach_person(body)
        if not person:
            return self._error("invalid person")
        prof = _coach_load(person)
        notes = prof["profile"]["notes"] if prof else []
        mode = _coach_mode(person, prof)
        _coach_save(person, "intake", {"answers": {}, "notes": notes, "mode": mode})
        _coach_add_message(
            person, "user", "(I'd like to redo my intake from the start.)"
        )
        self._json({"ok": True})

    def h_post_coach_checkin(self, body):
        person = self._coach_person(body)
        kind = body.get("kind")
        today = body.get("client_date") or datetime.date.today().isoformat()
        if (
            not person
            or kind not in ("evening", "weekly")
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", today)
        ):
            return self._error("invalid payload")
        res = _coach_checkin(
            person,
            kind,
            today,
            force=bool(body.get("force")),
            record=not body.get("dry"),
        )
        self._json(res or {"skip": True})


# ---- nutrition-label photos (added 2026-11-10) ----
# The vision model only TRANSCRIBES the printed panel; the app does every
# comparison (per-meal budget, servings-per-container math, a calories-vs-
# macros sanity check that catches misreads), and the person confirms the
# numbers on a card before anything is logged.
LABEL_FIELDS = {
    "product_name": "string",
    "serving_size": "string",
    "servings_per_container": "number",
    "calories": "number",
    "total_fat_g": "number",
    "saturated_fat_g": "number",
    "trans_fat_g": "number",
    "cholesterol_mg": "number",
    "sodium_mg": "number",
    "total_carbs_g": "number",
    "fiber_g": "number",
    "total_sugars_g": "number",
    "added_sugars_g": "number",
    "protein_g": "number",
    "calories_per_container": "number",
}
# Nutrient fields that get rescaled if the model copied the per-container column.
LABEL_NUTRIENTS = [
    k
    for k, t in LABEL_FIELDS.items()
    if t == "number" and k not in ("servings_per_container", "calories_per_container")
]
LABEL_FILE_RE = re.compile(r"^coachlabel_[A-Za-z0-9_-]{1,40}_[0-9a-f]{12}\.jpg$")


def _coach_read_label(image_b64, timeout=240):
    schema = {
        "type": "object",
        "properties": {k: {"type": [t, "null"]} for k, t in LABEL_FIELDS.items()},
        "required": list(LABEL_FIELDS),
    }
    prompt = (
        "This photo should show a food package's Nutrition Facts label. Transcribe it exactly as printed, "
        "PER SERVING, as JSON with these keys: " + ", ".join(LABEL_FIELDS) + ". "
        "product_name: the product name if visible on the package, else null. serving_size: as printed, "
        "e.g. '1 sandwich (198g)'. Many labels print TWO columns, 'Per serving' and 'Per container' "
        "(or 'Per package'): every nutrient value MUST come from the Per serving column, never the "
        "per-container one. calories_per_container: the calories number in the Per container column if the "
        "label has one, else null. Numbers only, no units. Use null for anything you cannot clearly read -- "
        "never guess. If there is no nutrition label in the photo, return all nulls."
    )
    raw = None
    if GEMINI_API_KEY and GEMINI_MODEL:
        try:
            use_model = GEMINI_MODEL.removeprefix("models/")
            gbody = {
                "contents": [
                    {
                        "role": "user",
                        "parts": [
                            {"text": prompt},
                            {"inlineData": {"mimeType": "image/jpeg", "data": image_b64}},
                        ],
                    }
                ],
                "generationConfig": {
                    "temperature": 0,
                    "responseMimeType": "application/json",
                },
            }
            greq = urllib.request.Request(
                f"{GEMINI_BASE_URL}/v1beta/models/{use_model}:generateContent",
                data=json.dumps(gbody).encode(),
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": GEMINI_API_KEY,
                },
            )
            with urllib.request.urlopen(greq, timeout=min(timeout, 120)) as resp:
                gdata = json.loads(resp.read())
            parts = ((gdata.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
            raw = "".join(
                p.get("text", "") for p in parts if not p.get("thought")
            ).strip() or None
            print(f"label-gemini {use_model} ok", flush=True)
        except AI_NETWORK_ERRORS as e:
            detail = (
                e.read().decode()[:300]
                if isinstance(e, urllib.error.HTTPError) and e.fp is not None
                else e
            )
            if not OLLAMA_URL:
                raise
            _log_error(f"label-gemini failed, falling back to Ollama: {detail}")
    if raw is None:
        body = {
            "model": OLLAMA_VISION_MODEL,
            "stream": False,
            "think": False,
            "format": schema,
            "options": {"temperature": 0},
            "messages": [{"role": "user", "content": prompt, "images": [image_b64]}],
        }
        req = urllib.request.Request(
            f"{OLLAMA_URL}/api/chat",
            data=json.dumps(body).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        raw = (data.get("message") or {}).get("content") or "{}"
    try:
        out = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", raw, re.S)
        out = json.loads(m.group()) if m else {}
    label = {}
    for k, t in LABEL_FIELDS.items():
        v = out.get(k)
        if t == "number":
            v = num(v, None) if v is not None else None
            if v is not None and (v < 0 or v > 5000):
                v = None
        else:
            v = (str(v).strip()[:120] or None) if v else None
        label[k] = v
    # Guard: on dual-column labels the model sometimes copies the per-container
    # column as "per serving" (2026-11-11: a 3-serving wrap logged at 3x 1140 kcal).
    # If per-serving calories equal the container total, rescale everything.
    spc, cal, cpc = (
        label.get("servings_per_container"),
        label.get("calories"),
        label.get("calories_per_container"),
    )
    label["rescaled_from_container"] = False
    if spc and spc > 1.05 and cal and cpc and abs(cal - cpc) <= max(5, 0.03 * cpc):
        for k in LABEL_NUTRIENTS:
            if label.get(k) is not None:
                label[k] = round(label[k] / spc, 1)
        label["rescaled_from_container"] = True
    return label


def _coach_label_checks(label, servings, goals):
    """App-side verdict lines, as (level, text) with level ok|warn|info."""
    checks = []
    mb = _coach_meal_budget(goals) or {}
    s = servings

    def tot(k):
        v = label.get(k)
        return None if v is None else v * s

    if label.get("rescaled_from_container"):
        checks.append(
            (
                "warn",
                "The photo read the per-container column, so I divided by the servings per "
                "container. Check these against the label's Per serving column.",
            )
        )
    spc = label.get("servings_per_container")
    if spc and spc > 1.05:
        whole = (
            f"{label['calories'] * spc:.0f} kcal"
            if label.get("calories") is not None
            else "more than one serving"
        )
        checks.append(
            (
                "warn" if s < spc - 0.05 else "info",
                f"The package is {spc:g} servings. The whole thing is {whole}."
                + (
                    " The card below counts the whole package."
                    if abs(s - spc) < 0.05
                    else ""
                ),
            )
        )
    cal = tot("calories")
    if cal is not None and mb.get("calories"):
        checks.append(
            (
                "ok" if cal <= mb["calories"] * 1.1 else "warn",
                f"{cal:.0f} kcal against your ~{mb['calories']} kcal meal budget.",
            )
        )
    p = tot("protein_g")
    if p is not None and mb.get("protein"):
        checks.append(
            (
                "ok" if p >= mb["protein"] * 0.7 else "warn",
                f"{p:.0f}g protein (aim for {mb['protein']}g+ per meal).",
            )
        )
    c = tot("total_carbs_g")
    if c is not None and mb.get("carbs"):
        fiber = tot("fiber_g")
        checks.append(
            (
                "ok" if c <= mb["carbs"] * 1.1 else "warn",
                f"{c:.0f}g carbs (meal budget about {mb['carbs']}g)"
                + (f", {fiber:.0f}g fiber." if fiber is not None else "."),
            )
        )
    na = tot("sodium_mg")
    if na is not None:
        limit = min(goals.get("sodium") or 2300, 2300)
        checks.append(
            (
                "ok" if na <= mb.get("sodium", 760) * 1.1 else "warn",
                f"{na:.0f}mg sodium, {100 * na / limit:.0f}% of your daily {limit:.0f}mg.",
            )
        )
    added = tot("added_sugars_g")
    if added is not None and added >= 10:
        checks.append(("warn", f"{added:.0f}g added sugar."))
    # misread guard: printed calories should be close to 4P + 4C + 9F
    if (
        all(
            label.get(k) is not None
            for k in ("calories", "protein_g", "total_carbs_g", "total_fat_g")
        )
        and label["calories"] > 20
    ):
        est = (
            4 * label["protein_g"]
            + 4 * label["total_carbs_g"]
            + 9 * label["total_fat_g"]
        )
        if abs(est - label["calories"]) / label["calories"] > 0.25:
            checks.append(
                (
                    "warn",
                    "These numbers don't quite add up, so the photo may have been misread. "
                    "Check them against the label before logging.",
                )
            )
    return checks


def _coach_label_summary(p):
    lb = p.get("label") or {}
    parts = [
        f"{lb.get('product_name') or 'unnamed product'}, serving {lb.get('serving_size') or '?'}, "
        f"{lb.get('servings_per_container') or '?'} servings per container; per serving:"
    ]
    for k, unit in (
        ("calories", " kcal"),
        ("protein_g", "g protein"),
        ("total_carbs_g", "g carbs"),
        ("fiber_g", "g fiber"),
        ("total_fat_g", "g fat"),
        ("sodium_mg", "mg sodium"),
        ("added_sugars_g", "g added sugar"),
    ):
        if lb.get(k) is not None:
            parts.append(f"{lb[k]:g}{unit}")
    checks = "; ".join(t for _, t in p.get("checks", []))
    return " ".join(parts) + (f". App checks: {checks}" if checks else ".")


def _coach_label_comment(person, prof, today, card, note):
    who = displayname(person)
    system = (
        f"You are {COACH_NAME}, {who}'s nutrition coach. They just snapped a nutrition label "
        "and the app read it and checked it. In 2-3 short plain-text sentences: say whether it's a "
        "good pick for them right now and why, using ONLY the numbers given, and if it isn't, name "
        "a better kind of thing to grab instead or what to pair it with. No markdown.\n\n"
        f"CLIENT FILE:\n{_coach_file_text(person, prof)}\n\n{COACH_RULES}"
    )
    msg = f"Label: {_coach_label_summary(card)}" + (
        f"\nThey said: {note}" if note else ""
    )
    resp = _coach_chat(
        [{"role": "user", "content": [{"type": "text", "text": msg}]}],
        system=system,
        timeout=180,
    )
    text = "\n".join(
        b["text"] for b in resp.get("content", []) if b.get("type") == "text"
    )
    return re.sub(r"<think>.*?</think>|\*\*", "", text, flags=re.S).strip()


class CoachLabelHandlers:
    def h_post_coach_label(self, body):
        person = safe_name(body.get("person", ""))
        today = body.get("client_date") or datetime.date.today().isoformat()
        note = (body.get("note") or "").strip()[:500]
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid payload")
        if not GEMINI_API_KEY and not OLLAMA_URL:
            return self._error("no vision AI is configured on this server", 501)
        try:
            raw = base64.b64decode(body.get("image_base64", ""), validate=True)
        except (binascii.Error, ValueError):
            return self._error("invalid image data")
        if not raw or len(raw) > MAX_PHOTO_BYTES:
            return self._error("image too large")
        filename = f"coachlabel_{person}_{uuid.uuid4().hex[:12]}.jpg"
        with open(os.path.join(PHOTOS_DIR, filename), "wb") as f:
            f.write(raw)
        prof = _coach_load(person) or {
            "status": "intake",
            "profile": {"answers": {}, "notes": []},
        }
        try:
            label = _coach_read_label(base64.b64encode(raw).decode())
        except urllib.error.HTTPError as e:
            return self._error(f"local AI error: {e.read().decode()[:300]}", 502)
        except (urllib.error.URLError, TimeoutError) as e:
            return self._error(f"Couldn't reach the local AI (is Ollama running?): {e}", 502)

        _coach_add_message(
            person,
            "user",
            note or "Can you check this label?",
            "chat",
            {"image": filename},
        )
        if label.get("calories") is None:
            _coach_add_message(
                person,
                "assistant",
                "I couldn't read a Nutrition Facts panel in that photo. Try again with the label "
                "flat, filling most of the frame, in good light and without glare.",
            )
            return self.h_get_coach({"person": [person]})

        goals = _coach_goals(person)
        spc = label.get("servings_per_container")
        servings = (
            spc if spc and 1.05 < spc <= 3 else 1
        )  # a 2-serving deli sandwich gets eaten whole
        item = {k: 0 for k in ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS}
        item.update(
            name=label.get("product_name") or "Food from label photo",
            brand=None,
            serving_qty=1,
            serving_unit=(label.get("serving_size") or "serving")[:60],
            servings_logged=servings,
            source="label",
            calories=label["calories"],
            protein=label.get("protein_g") or 0,
            carbs=label.get("total_carbs_g") or 0,
            fat=label.get("total_fat_g") or 0,
            sodium=label.get("sodium_mg") or 0,
            sugar=label.get("total_sugars_g") or 0,
            fiber=label.get("fiber_g") or 0,
            cholesterol=label.get("cholesterol_mg") or 0,
            saturated_fat=label.get("saturated_fat_g") or 0,
            trans_fat=label.get("trans_fat_g") or 0,
            portion_note="from your label photo"
            + (f", whole package ({servings:g} servings)" if servings > 1 else ""),
        )
        hour = body.get("client_hour")
        card = {
            "meal": _coach_guess_meal(
                note, int(hour) if isinstance(hour, (int, float)) else None
            ),
            "date": today,
            "items": [item],
            "unresolved": [],
            "status": "pending",
            "label": label,
            "image": filename,
            "checks": _coach_label_checks(label, servings, goals),
            "description": "label photo",
        }
        try:
            comment = _coach_label_comment(person, prof, today, card, note)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            comment = ""
        _coach_add_message(person, "assistant", comment, "log_proposal", card)
        self.h_get_coach({"person": [person]})

    def h_get_coach_photo(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        name = (qs.get("file") or [""])[0]
        if (
            not person
            or not LABEL_FILE_RE.match(name)
            or not name.startswith(f"coachlabel_{person}_")
        ):
            self.send_response(404)
            self.end_headers()
            return
        self._file(os.path.join(PHOTOS_DIR, name), "image/jpeg")


class Handler(CoachHandlers, CoachLabelHandlers, BaseHTTPRequestHandler):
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

    def _safe_error(self, msg, status=500):
        with contextlib.suppress(Exception):
            self._error(msg, status)

    def _file(self, path, content_type, cache_control=None):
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
        if cache_control:
            self.send_header("Cache-Control", cache_control)
        self.end_headers()
        self.wfile.write(body)

    def _body_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw)

    # ---------- routing ----------
    def do_GET(self):
        try:
            self._dispatch_GET()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            _log_error(f"GET {self.path}", exc)
            self._safe_error(f"Server error: {type(exc).__name__}: {exc}", 500)

    def _dispatch_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        path = parsed.path

        if path in ("/", "/index.html"):
            self._file(
                os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8"
            )
        elif path == "/zxing.min.js":
            self._file(
                os.path.join(STATIC_DIR, "zxing.min.js"), "application/javascript"
            )
        elif path == "/workout-guide.css":
            self._file(
                os.path.join(STATIC_DIR, "workout-guide.css"), "text/css; charset=utf-8"
            )
        elif path == "/workout-guide.js":
            self._file(
                os.path.join(STATIC_DIR, "workout-guide.js"), "application/javascript; charset=utf-8"
            )
        elif path.startswith("/exercises/") and path.endswith(".webp"):
            slug = path[len("/exercises/"):-len(".webp")]
            if re.match(r"^[a-z0-9_]+$", slug):
                self._file(
                    os.path.join(STATIC_DIR, "exercises", f"{slug}.webp"),
                    "image/webp",
                    cache_control="public, max-age=86400",
                )
            else:
                self._error("not found", 404)
        elif path == "/api/ping":
            self._json({
                "lifeline": True,
                "version": 2,
                "app_version": _read_local_version().get("version", "0.0.0"),
                "boot_id": _BOOT_ID,
            })
        elif path == "/api/update/check":
            self.h_get_update_check()
        elif path == "/api/setup/status":
            self.h_get_setup_status()
        elif path == "/api/person-prefs":
            self.h_get_person_prefs(qs)
        elif path == "/api/people":
            self.h_get_people()
        elif path == "/api/theme":
            self.h_get_theme(qs)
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
        elif path == "/api/diary-week":
            self.h_get_diary_week(qs)
        elif path == "/api/recent-foods":
            self.h_get_recent_foods(qs)
        elif path == "/api/plan":
            self.h_get_plan(qs)
        elif path == "/api/standing-meals":
            self.h_get_standing_meals(qs)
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
        elif path == "/api/workout-guide/week":
            self.h_get_workout_guide_week(qs)
        elif path == "/api/coach":
            self.h_get_coach(qs)
        elif path == "/api/coach/photo":
            self.h_get_coach_photo(qs)
        elif path == "/api/badges":
            self.h_get_badges(qs)
        elif path == "/api/records":
            self.h_get_records(qs)
        elif path == "/api/meal-combos":
            self.h_get_meal_combos(qs)
        elif path == "/api/glucose":
            self.h_get_glucose(qs)
        elif path == "/api/doctor-summary":
            self.h_get_doctor_summary(qs)
        elif path == "/api/food-search":
            self.h_food_search(qs)
        elif path.startswith("/api/barcode/"):
            self.h_barcode(path.rsplit("/", 1)[-1])
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        try:
            self._dispatch_POST()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            _log_error(f"POST {self.path}", exc)
            self._safe_error(f"Server error: {type(exc).__name__}: {exc}", 500)

    def _dispatch_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._body_json()
        except json.JSONDecodeError:
            self._error("bad json")
            return

        if path == "/api/people":
            self.h_post_person(body)
        elif path == "/api/theme":
            self.h_post_theme(body)
        elif path == "/api/update/apply":
            self.h_post_update_apply(body)
        elif path == "/api/person-prefs":
            self.h_post_person_prefs(body)
        elif path == "/api/setup/test-integration":
            self.h_post_setup_test(body)
        elif path == "/api/setup/integrations":
            self.h_post_setup_integrations(body)
        elif path == "/api/setup/complete":
            self.h_post_setup_complete(body)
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
        elif path == "/api/standing-meals":
            self.h_post_standing_meal(body)
        elif path == "/api/standing-meals/skip":
            self.h_post_standing_meal_skip(body)
        elif path == "/api/plan/shopping-list":
            self.h_post_plan_shopping_list(body)
        elif path == "/api/plan/generate-recipe":
            self.h_post_plan_generate_recipe(body)
        elif path == "/api/shopping-list/add-item":
            self.h_post_shopping_list_add_item(body)
        elif path == "/api/wizard-ai-ideas":
            self.h_post_wizard_ai_ideas(body)
        elif path == "/api/coach/chat":
            self.h_post_coach_chat(body)
        elif path == "/api/coach/label":
            self.h_post_coach_label(body)
        elif path == "/api/coach/log":
            self.h_post_coach_log(body)
        elif path == "/api/coach/log-exercise":
            self.h_post_coach_log_exercise(body)
        elif path == "/api/coach/apply-targets":
            self.h_post_coach_apply_targets(body)
        elif path == "/api/coach/apply-workout-plan":
            self.h_post_coach_apply_workout_plan(body)
        elif path == "/api/coach/apply-meal-plan":
            self.h_post_coach_apply_meal_plan(body)
        elif path == "/api/coach/apply-shopping-list":
            self.h_post_coach_apply_shopping_list(body)
        elif path == "/api/coach/apply-workout-calendar":
            self.h_post_coach_apply_workout_calendar(body)
        elif path == "/api/coach/apply-health-log":
            self.h_post_coach_apply_health_log(body)
        elif path == "/api/coach/mode":
            self.h_post_coach_mode(body)
        elif path == "/api/coach/dismiss":
            self.h_post_coach_dismiss(body)
        elif path == "/api/coach/reset":
            self.h_post_coach_reset(body)
        elif path == "/api/coach/checkin":
            self.h_post_coach_checkin(body)
        elif path == "/api/reminder/test":
            self.h_post_reminder_test(body)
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
        elif path == "/api/exercise/repeat":
            self.h_post_exercise_repeat(body)
        elif path == "/api/meal-combos":
            self.h_post_meal_combo(body)
        elif path == "/api/meal-combos/log":
            self.h_post_meal_combo_log(body)
        elif path == "/api/glucose":
            self.h_post_glucose(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_PUT(self):
        try:
            self._dispatch_PUT()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            _log_error(f"PUT {self.path}", exc)
            self._safe_error(f"Server error: {type(exc).__name__}: {exc}", 500)

    def _dispatch_PUT(self):
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._body_json()
        except json.JSONDecodeError:
            self._error("bad json")
            return
        if path == "/api/diary":
            self.h_put_diary(body)
        elif path == "/api/exercise":
            self.h_put_exercise(body)
        elif path == "/api/bp":
            self.h_put_bp(body)
        elif path == "/api/sleep":
            self.h_put_sleep(body)
        elif path == "/api/glucose":
            self.h_put_glucose(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_DELETE(self):
        try:
            self._dispatch_DELETE()
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception as exc:
            _log_error(f"DELETE {self.path}", exc)
            self._safe_error(f"Server error: {type(exc).__name__}: {exc}", 500)

    def _dispatch_DELETE(self):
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
        elif path == "/api/standing-meals":
            self.h_delete_standing_meal(qs)
        elif path == "/api/standing-meals/skip":
            self.h_delete_standing_meal_skip(qs)
        elif path == "/api/bp":
            self.h_delete_bp(qs)
        elif path == "/api/medications":
            self.h_delete_medications(qs)
        elif path == "/api/medication-log":
            self.h_delete_medication_log(qs)
        elif path == "/api/sleep":
            self.h_delete_sleep(qs)
        elif path == "/api/meal-combos":
            self.h_delete_meal_combo(qs)
        elif path == "/api/glucose":
            self.h_delete_glucose(qs)
        else:
            self.send_response(404)
            self.end_headers()

    # ---------- setup wizard & preferences ----------
    def h_get_setup_status(self):
        conn = get_db()
        people = [r["name"] for r in conn.execute("SELECT name FROM people ORDER BY name").fetchall()]
        conn.close()
        self._json(
            {
                "hasPeople": bool(people),
                "people": people,
                "integrations": _public_integrations_status(),
            }
        )

    def h_get_person_prefs(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        row = conn.execute(
            "SELECT prefs_json FROM person_prefs WHERE person=?", (person,)
        ).fetchone()
        conn.close()
        prefs = {}
        if row and row["prefs_json"]:
            with contextlib.suppress(json.JSONDecodeError):
                prefs = json.loads(row["prefs_json"])
        self._json(prefs)

    def h_post_person_prefs(self, body):
        person = safe_name(body.get("person", ""))
        prefs = body.get("prefs")
        if not person or not isinstance(prefs, dict):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO person_prefs(person, prefs_json) VALUES (?,?) "
            "ON CONFLICT(person) DO UPDATE SET prefs_json=excluded.prefs_json",
            (person, json.dumps(prefs)),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_post_setup_test(self, body):
        kind = (body.get("kind") or "").strip().lower()
        if kind == "usda":
            key = (body.get("apiKey") or "").strip() or USDA_API_KEY
            if not key:
                return self._json({"ok": False, "error": "Enter a USDA API key first."})
            url = (
                "https://api.nal.usda.gov/fdc/v1/foods/search?query=apple&pageSize=1&api_key="
                + quote(key)
            )
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Lifeline/2.0"})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = json.loads(resp.read().decode())
                hits = len(data.get("foods") or [])
                return self._json(
                    {
                        "ok": True,
                        "message": f"USDA FoodData Central connected! (Search returned {hits} item.)",
                    }
                )
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    return self._json({"ok": False, "error": "USDA rejected that API key. Double-check that you copied the full key."})
                if e.code == 429:
                    return self._json({"ok": False, "error": "USDA rate limit reached for that key right now."})
                return self._json({"ok": False, "error": f"USDA returned HTTP {e.code}."})
            except Exception as e:
                return self._json({"ok": False, "error": f"Could not reach USDA: {e}"})

        if kind == "ollama":
            base = (body.get("url") or "").strip().rstrip("/") or OLLAMA_URL
            if not base or not base.startswith(("http://", "https://")):
                return self._json({"ok": False, "error": "Enter an Ollama URL starting with http:// or https:// (for example http://localhost:11434)."})
            try:
                req = urllib.request.Request(
                    f"{base}/api/tags", headers={"User-Agent": "Lifeline/2.0"}
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    data = json.loads(resp.read().decode())
                models = [m.get("name") for m in (data.get("models") or []) if m.get("name")]
                msg = (
                    f"Connected to Ollama! Found {len(models)} installed model(s)."
                    if models
                    else "Connected to Ollama, but no models are downloaded yet (run e.g. ollama pull llama3.2:3b)."
                )
                return self._json({"ok": True, "models": models, "message": msg})
            except Exception as e:
                return self._json({"ok": False, "error": f"Could not reach Ollama at {base}: {e}"})

        if kind == "ha":
            base = (body.get("url") or "").strip().rstrip("/") or HA_URL
            tok = (body.get("token") or "").strip() or HA_TOKEN
            if not base or not base.startswith(("http://", "https://")):
                return self._json({"ok": False, "error": "Enter your Home Assistant URL (for example http://homeassistant.local:8123)."})
            if not tok:
                return self._json({"ok": False, "error": "Paste a Long-Lived Access Token from Home Assistant."})
            try:
                req = urllib.request.Request(
                    f"{base}/api/states/todo.shopping_list",
                    headers={
                        "Authorization": f"Bearer {tok}",
                        "User-Agent": "Lifeline/2.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=8) as resp:
                    resp.read()
                return self._json(
                    {
                        "ok": True,
                        "message": "Connected to Home Assistant and found your shopping list!",
                    }
                )
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    return self._json({"ok": False, "error": "Home Assistant rejected that token."})
                if e.code == 404:
                    return self._json(
                        {
                            "ok": True,
                            "message": "Connected to Home Assistant! (Enable the built-in Shopping List integration in HA so Lifeline can push groceries.)",
                        }
                    )
                return self._json({"ok": False, "error": f"Home Assistant returned HTTP {e.code}."})
            except Exception as e:
                return self._json({"ok": False, "error": f"Could not reach Home Assistant at {base}: {e}"})

        if kind == "claude":
            key = (body.get("apiKey") or "").strip() or ANTHROPIC_API_KEY
            if not key:
                return self._json({"ok": False, "error": "Paste an Anthropic API key first."})
            try:
                req = urllib.request.Request(
                    f"{ANTHROPIC_BASE_URL}/v1/models",
                    headers={
                        "x-api-key": key,
                        "anthropic-version": "2023-06-01",
                        "User-Agent": "Lifeline/2.0",
                    },
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    resp.read()
                return self._json({"ok": True, "message": "Anthropic API key verified!"})
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    return self._json({"ok": False, "error": "Anthropic rejected that API key."})
                return self._json({"ok": False, "error": f"Anthropic returned HTTP {e.code}."})
            except Exception as e:
                return self._json({"ok": False, "error": f"Could not reach Anthropic: {e}"})

        return self._error("unknown integration kind")

    def h_post_setup_integrations(self, body):
        updates = {}
        if body.get("clearUsdaKey"):
            updates["USDA_API_KEY"] = "DEMO_KEY"
        elif "usdaApiKey" in body and str(body["usdaApiKey"]).strip():
            updates["USDA_API_KEY"] = str(body["usdaApiKey"]).strip()

        if "ollamaUrl" in body:
            updates["OLLAMA_URL"] = str(body["ollamaUrl"] or "").strip().rstrip("/")
        if "ollamaModel" in body and str(body["ollamaModel"] or "").strip():
            updates["OLLAMA_MODEL"] = str(body["ollamaModel"]).strip()
        if "ollamaVisionModel" in body:
            updates["OLLAMA_VISION_MODEL"] = str(body["ollamaVisionModel"] or "").strip()

        if body.get("clearHa"):
            updates["HA_URL"] = ""
            updates["HA_TOKEN"] = ""
        else:
            if "haUrl" in body:
                updates["HA_URL"] = str(body["haUrl"] or "").strip().rstrip("/")
            if "haToken" in body and str(body["haToken"]).strip():
                updates["HA_TOKEN"] = str(body["haToken"]).strip()

        if body.get("clearAnthropicKey"):
            updates["ANTHROPIC_API_KEY"] = ""
        elif "anthropicApiKey" in body and str(body["anthropicApiKey"]).strip():
            updates["ANTHROPIC_API_KEY"] = str(body["anthropicApiKey"]).strip()
        if "coachModel" in body:
            updates["COACH_MODEL"] = str(body["coachModel"] or "").strip()

        _write_settings_file(updates)
        self._json({"ok": True, "integrations": _public_integrations_status()})

    def h_post_setup_complete(self, body):
        raw_name = (body.get("person") or "").strip()
        person = safe_name(re.sub(r"[^A-Za-z0-9_-]", "", raw_name))
        if not person:
            return self._error("Please enter a valid name (letters, numbers, - or _).")

        today = body.get("client_date") or datetime.date.today().isoformat()
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            today = datetime.date.today().isoformat()

        conn = get_db()
        conn.execute("INSERT OR IGNORE INTO people(name) VALUES (?)", (person,))

        # Starting weight (optional)
        start_lb = num(body.get("current_weight_lb"), None)
        if start_lb and 0 < start_lb < 1000:
            conn.execute(
                "INSERT INTO weight_entries(person, date, lb) VALUES (?,?,?) "
                "ON CONFLICT(person, date) DO UPDATE SET lb=excluded.lb",
                (person, today, round(start_lb, 1)),
            )

        # Merge goals so re-running never wipes existing micronutrients/meal splits
        existing_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?",
            (person,),
        ).fetchone()
        merged = dict(existing_row) if existing_row else {}
        incoming_goals = body.get("goals") or {}
        for c in self.GOAL_COLS:
            if c in incoming_goals and incoming_goals[c] is not None:
                merged[c] = num(incoming_goals[c])
            else:
                merged.setdefault(c, 0)
        for c in self.GOAL_TEXT_COLS:
            if c in incoming_goals and incoming_goals[c] is not None:
                merged[c] = str(incoming_goals[c]).strip()[:500]
            else:
                merged.setdefault(c, "")

        cols = self.GOAL_COLS + self.GOAL_TEXT_COLS
        vals = tuple(merged[c] for c in cols)
        placeholders = ",".join("?" * len(cols))
        update_clause = ", ".join(f"{c}=excluded.{c}" for c in cols)
        conn.execute(
            f"INSERT INTO goals(person, {', '.join(cols)}) VALUES (?,{placeholders}) "
            f"ON CONFLICT(person) DO UPDATE SET {update_clause}",
            (person,) + vals,
        )

        # Save per-person tracking prefs & wizard answers
        prefs = body.get("prefs") if isinstance(body.get("prefs"), dict) else {}
        prefs["setup_complete"] = True
        conn.execute(
            "INSERT INTO person_prefs(person, prefs_json) VALUES (?,?) "
            "ON CONFLICT(person) DO UPDATE SET prefs_json=excluded.prefs_json",
            (person, json.dumps(prefs)),
        )
        conn.commit()
        conn.close()

        # Pre-populate AI Coach profile with wizard answers (only filling blanks
        # so an already-completed Coach intake is never overwritten)
        prof_row = _coach_load(person)
        status = prof_row["status"] if prof_row else "new"
        profile = prof_row["profile"] if prof_row else {"answers": {}, "notes": []}
        profile.setdefault("answers", {})
        profile.setdefault("notes", [])

        sex = (prefs.get("sex") or "").lower()
        if sex in ("male", "female"):
            profile["sex"] = sex
        goal_wt = num(prefs.get("goal_weight_lb"), None)
        if goal_wt and 0 < goal_wt < 1000:
            profile["goal_weight_lb"] = round(goal_wt, 1)
        act = (prefs.get("activity_level") or "").lower()
        if act in ACTIVITY_FACTORS:
            profile["activity_level"] = act

        age = int(merged.get("age") or 0)
        h_in = float(merged.get("height_in") or 0)
        basics_parts = []
        if sex in ("male", "female"):
            basics_parts.append(f"Sex: {sex}")
        if age > 0:
            basics_parts.append(f"age {age}")
        if h_in > 0:
            ft, rem = divmod(round(h_in), 12)
            basics_parts.append(f"height {ft}'{rem}\" ({round(h_in, 1)} in)")
        if start_lb and start_lb > 0:
            basics_parts.append(f"starting weight {round(start_lb, 1)} lb")
        if basics_parts and not profile["answers"].get("basics"):
            profile["answers"]["basics"] = ", ".join(basics_parts) + "."

        goal_mode = prefs.get("goal_mode") or "maintain"
        tr = prefs.get("track") if isinstance(prefs.get("track"), dict) else {}
        if tr.get("food") is False:
            profile["mode"] = "fitness"
        wfocus = str(prefs.get("workout_focus") or "").strip()
        if wfocus and not profile["answers"].get("fitness_goal"):
            profile["answers"]["fitness_goal"] = f"Primary focus: {wfocus}."
        if merged.get("equipment") and not profile["answers"].get("equipment"):
            profile["answers"]["equipment"] = f"Equipment: {merged['equipment']}."

        goal_parts = []
        if goal_mode == "lose":
            goal_parts.append("Main goal: lose weight steadily")
        elif goal_mode == "gain":
            goal_parts.append("Main goal: build strength / gain weight")
        elif goal_mode == "fitness":
            goal_parts.append("Main goal: workout consistency and core/strength fitness")
        else:
            goal_parts.append("Main goal: maintain weight and eat better")
        if goal_wt and goal_wt > 0:
            goal_parts.append(f"target weight {round(goal_wt, 1)} lb")
        if goal_parts and not profile["answers"].get("goal"):
            profile["answers"]["goal"] = "; ".join(goal_parts) + "."

        _coach_save(person, status, profile)
        self._json({"ok": True, "person": person})

    def h_post_reminder_test(self, body):
        person = safe_name(body.get("person", "")) or "there"
        title = "Lifeline Workout Reminder"
        msg = f"Hey {displayname(person)} — reminders are working! Open http://localhost:{PORT} when it's time to train."
        ok, detail = _send_desktop_notification(title, msg)
        self._json({"ok": ok, "detail": detail})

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

    # ---------- theme ----------
    ALLOWED_THEMES = {"midnight", "gta6", "emerald", "amber", "crimson", "daylight"}

    def h_get_theme(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        row = conn.execute(
            "SELECT theme FROM people WHERE name=?", (person,)
        ).fetchone()
        conn.close()
        theme = (row["theme"] if row and row["theme"] else "midnight")
        if theme not in self.ALLOWED_THEMES:
            theme = "midnight"
        self._json({"theme": theme})

    def h_post_theme(self, body):
        person = safe_name(body.get("person", ""))
        theme = (body.get("theme") or "").strip().lower()
        if not person or theme not in self.ALLOWED_THEMES:
            return self._error("invalid theme")
        conn = get_db()
        conn.execute("INSERT OR IGNORE INTO people(name) VALUES (?)", (person,))
        conn.execute("UPDATE people SET theme=? WHERE name=?", (theme, person))
        conn.commit()
        conn.close()
        self._json({"ok": True, "theme": theme})

    # ---------- self-updater ----------
    def h_get_update_check(self):
        local = _read_local_version()
        cur_ver = str(local.get("version") or "0.0.0")
        in_docker = _is_in_docker()
        can_update = (not in_docker) and _can_self_update()
        ver_url = (
            f"{UPDATE_BASE_URL}/version.json"
            if UPDATE_BASE_URL
            else f"https://raw.githubusercontent.com/{UPDATE_REPO}/{UPDATE_BRANCH}/version.json"
        )
        req = urllib.request.Request(
            ver_url,
            headers={"User-Agent": "Lifeline-Updater/1.0", "Cache-Control": "no-cache"},
        )
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                remote = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            return self._json({
                "ok": False,
                "error": f"Could not reach GitHub to check for updates ({exc})",
                "current_version": cur_ver,
                "in_docker": in_docker,
                "can_self_update": can_update,
                "repo_url": f"https://github.com/{UPDATE_REPO}",
            })
        latest_ver = str(remote.get("version") or "0.0.0")
        avail = _parse_version_tuple(latest_ver) > _parse_version_tuple(cur_ver)
        self._json({
            "ok": True,
            "current_version": cur_ver,
            "latest_version": latest_ver,
            "update_available": avail,
            "released": str(remote.get("released") or ""),
            "summary": str(remote.get("summary") or ""),
            "in_docker": in_docker,
            "can_self_update": can_update,
            "repo_url": f"https://github.com/{UPDATE_REPO}",
        })

    def h_post_update_apply(self, body):
        if _is_in_docker():
            return self._error(
                "Lifeline is running in Docker. Update with: git pull && docker compose up -d --build",
                400,
            )
        if not _can_self_update():
            return self._error(
                "App folder is not writable — run the Lifeline installer/updater script instead.",
                403,
            )
        if not _UPDATE_LOCK.acquire(blocking=False):
            return self._error("An update is already in progress.", 409)

        staging = None
        try:
            zip_url = (
                f"{UPDATE_BASE_URL}/archive.zip"
                if UPDATE_BASE_URL
                else f"https://github.com/{UPDATE_REPO}/archive/refs/heads/{UPDATE_BRANCH}.zip"
            )
            staging = tempfile.mkdtemp(prefix="lifeline-update-")
            zip_path = os.path.join(staging, "lifeline.zip")
            req = urllib.request.Request(
                zip_url,
                headers={"User-Agent": "Lifeline-Updater/1.0"},
            )
            with urllib.request.urlopen(req, timeout=45) as resp, open(zip_path, "wb") as out:
                shutil.copyfileobj(resp, out)

            extract_dir = os.path.join(staging, "extract")
            os.makedirs(extract_dir, exist_ok=True)
            extract_real = os.path.realpath(extract_dir)
            with zipfile.ZipFile(zip_path, "r") as zf:
                for member in zf.infolist():
                    target = os.path.realpath(os.path.join(extract_real, member.filename))
                    if target != extract_real and not target.startswith(extract_real + os.sep):
                        raise ValueError("Unsafe path in update archive")
                    zf.extract(member, extract_real)

            roots = [
                os.path.join(extract_real, d)
                for d in os.listdir(extract_real)
                if os.path.isdir(os.path.join(extract_real, d))
            ]
            if len(roots) == 1 and os.path.isfile(os.path.join(roots[0], "server.py")):
                src_root = roots[0]
            elif os.path.isfile(os.path.join(extract_real, "server.py")):
                src_root = extract_real
            else:
                raise ValueError("Update archive did not contain Lifeline files")

            staged_server = os.path.join(src_root, "server.py")
            staged_wg = os.path.join(src_root, "workout_guide.py")
            staged_index = os.path.join(src_root, "static", "index.html")
            if not (os.path.isfile(staged_server) and os.path.isfile(staged_index)):
                raise ValueError("Update archive is missing required files")

            # Verify Python syntax before touching live files
            py_compile.compile(staged_server, doraise=True)
            if os.path.isfile(staged_wg):
                py_compile.compile(staged_wg, doraise=True)

            # Keep one rolling backup of server.py, then apply updated app files
            # (DATA_DIR is never touched)
            live_server = os.path.join(_SCRIPT_DIR, "server.py")
            if os.path.isfile(live_server):
                shutil.copy2(live_server, os.path.join(_SCRIPT_DIR, "server.py.prev"))

            for fname in ("server.py", "workout_guide.py", "version.json"):
                src_f = os.path.join(src_root, fname)
                if os.path.isfile(src_f):
                    shutil.copy2(src_f, os.path.join(_SCRIPT_DIR, fname))

            src_static = os.path.join(src_root, "static")
            if os.path.isdir(src_static):
                os.makedirs(STATIC_DIR, exist_ok=True)
                shutil.copytree(src_static, STATIC_DIR, dirs_exist_ok=True)

            new_ver = _read_local_version().get("version", "")
            self._json({
                "ok": True,
                "restarting": True,
                "new_version": new_ver,
                "boot_id": _BOOT_ID,
            })
            try:
                self.wfile.flush()
            except Exception:
                pass
            _schedule_restart()
        except Exception as exc:
            _UPDATE_LOCK.release()
            return self._error(f"Update failed: {exc}", 500)
        finally:
            if staging and os.path.isdir(staging):
                shutil.rmtree(staging, ignore_errors=True)

    # ---------- weight ----------
    def h_get_weight(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT date, lb, photo_filename FROM weight_entries WHERE person=? ORDER BY date",
            (person,),
        ).fetchall()
        conn.close()
        self._json(
            [
                {
                    "date": r["date"],
                    "lb": r["lb"],
                    "has_photo": bool(r["photo_filename"]),
                }
                for r in rows
            ]
        )

    def h_post_weight(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        lb = num(body.get("lb"), None)
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or lb is None or not 0 < lb < 1000:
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
            "SELECT photo_filename FROM weight_entries WHERE person=? AND date=?",
            (person, date),
        ).fetchone()
        conn.execute(
            "DELETE FROM weight_entries WHERE person=? AND date=?", (person, date)
        )
        conn.commit()
        conn.close()
        if row and row["photo_filename"]:
            with contextlib.suppress(OSError):
                os.remove(os.path.join(PHOTOS_DIR, row["photo_filename"]))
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
            "UPDATE weight_entries SET photo_filename=NULL WHERE person=? AND date=?",
            (person, date),
        )
        conn.commit()
        conn.close()
        with contextlib.suppress(OSError):
            os.remove(os.path.join(PHOTOS_DIR, f"{person}_{date}.jpg"))
        self._json({"ok": True})

    # ---------- goals ----------
    GOAL_COLS = (
        [
            "calories",
            "protein",
            "carbs",
            "fat",
            "sodium",
            "water_oz",
            "height_in",
            "age",
            "eat_back_exercise",
        ]
        + EXTRA_NUTRIENTS
        + [f"{m}_cal" for m in MEALS]
    )
    GOAL_TEXT_COLS = ["equipment", "workout_time", "conditions"]

    def h_get_goals(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?",
            (person,),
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
            (
                person,
                name,
                body.get("brand"),
                num(body.get("serving_qty"), 1),
                body.get("serving_unit") or "serving",
                num(body.get("calories")),
                num(body.get("protein")),
                num(body.get("carbs")),
                num(body.get("fat")),
            )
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
        conn.execute(
            "DELETE FROM custom_foods WHERE id=? AND person=?", (food_id, person)
        )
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
            "WHERE person=? AND date=? ORDER BY id",
            (person, date),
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
            (
                person,
                date,
                meal,
                name,
                body.get("brand"),
                num(body.get("serving_qty"), 1),
                body.get("serving_unit") or "serving",
                num(body.get("servings_logged"), 1),
                num(body.get("calories")),
                num(body.get("protein")),
                num(body.get("carbs")),
                num(body.get("fat")),
            )
            + nutrient_vals
            + (body.get("source"),),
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
        conn.execute(
            "DELETE FROM diary_entries WHERE id=? AND person=?", (entry_id, person)
        )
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
        nutrient_select = ", ".join(
            f"{c}/servings_logged AS {c}" for c in NUTRIENT_COLS
        )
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
        self._json(
            [
                {
                    "date": r["date"],
                    "calories": r["c"],
                    "protein": r["p"],
                    "carbs": r["cb"],
                    "fat": r["f"],
                    "sodium": r["na"],
                    "sugar": r["sg"],
                    "fiber": r["fb"],
                }
                for r in rows
            ]
        )

    def h_get_diary_week(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        start = (qs.get("start") or [""])[0]
        end = (qs.get("end") or [""])[0]
        if not person or not start or not end:
            return self._error("invalid params")
        try:
            start_d = datetime.date.fromisoformat(start)
            end_d = datetime.date.fromisoformat(end)
        except ValueError:
            return self._error("invalid date")
        span = (end_d - start_d).days
        if span < 0 or span > 31:
            return self._error("invalid date range")

        food_cols = ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS
        sum_sql = ", ".join(f"SUM(COALESCE({c}, 0)) AS {c}" for c in food_cols)

        conn = get_db()
        diary_rows = conn.execute(
            f"SELECT date, COUNT(*) AS entry_count, COUNT(DISTINCT meal) AS meal_count, {sum_sql} "
            "FROM diary_entries WHERE person=? AND date >= ? AND date <= ? "
            "GROUP BY date",
            (person, start, end),
        ).fetchall()
        water_rows = conn.execute(
            "SELECT date, COALESCE(oz, 0) AS oz FROM water_entries "
            "WHERE person=? AND date >= ? AND date <= ?",
            (person, start, end),
        ).fetchall()
        ex_rows = conn.execute(
            "SELECT date, COUNT(*) AS sessions, "
            "SUM(COALESCE(duration_min, 0)) AS duration_min, "
            "SUM(COALESCE(calories_burned, 0)) AS calories_burned "
            "FROM exercise_entries WHERE person=? AND date >= ? AND date <= ? "
            "GROUP BY date",
            (person, start, end),
        ).fetchall()
        conn.close()

        diary_map = {r["date"]: dict(r) for r in diary_rows}
        water_map = {r["date"]: float(r["oz"] or 0) for r in water_rows}
        ex_map = {r["date"]: dict(r) for r in ex_rows}

        days = []
        totals = {k: 0.0 for k in food_cols + ["net_carbs", "water_oz", "exercise_kcal", "exercise_min"]}
        totals["entry_count"] = 0
        totals["exercise_sessions"] = 0
        logged_days = 0
        water_days = 0
        exercise_days = 0

        for offset in range(span + 1):
            d_str = (start_d + datetime.timedelta(days=offset)).isoformat()
            dr = diary_map.get(d_str)
            er = ex_map.get(d_str)
            w_oz = water_map.get(d_str, 0.0)
            entry_count = int(dr["entry_count"]) if dr else 0
            meal_count = int(dr["meal_count"]) if dr else 0
            ex_sessions = int(er["sessions"]) if er else 0
            ex_min = float(er["duration_min"] or 0.0) if er else 0.0
            ex_kcal = float(er["calories_burned"] or 0.0) if er else 0.0

            day_obj = {
                "date": d_str,
                "entry_count": entry_count,
                "meal_count": meal_count,
                "water_oz": w_oz,
                "exercise_sessions": ex_sessions,
                "exercise_min": ex_min,
                "exercise_kcal": ex_kcal,
            }
            for c in food_cols:
                val = float(dr[c] or 0.0) if dr else 0.0
                day_obj[c] = val
                totals[c] += val
            net_carbs = day_obj["carbs"] - day_obj["fiber"]
            day_obj["net_carbs"] = net_carbs
            totals["net_carbs"] += net_carbs
            totals["water_oz"] += w_oz
            totals["exercise_kcal"] += ex_kcal
            totals["exercise_min"] += ex_min
            totals["entry_count"] += entry_count
            totals["exercise_sessions"] += ex_sessions

            if entry_count > 0:
                logged_days += 1
            if w_oz > 0:
                water_days += 1
            if ex_sessions > 0:
                exercise_days += 1
            days.append(day_obj)

        averages = {}
        for c in food_cols + ["net_carbs"]:
            averages[c] = (totals[c] / logged_days) if logged_days > 0 else 0.0
        averages["water_oz"] = (totals["water_oz"] / water_days) if water_days > 0 else 0.0
        averages["exercise_kcal"] = (totals["exercise_kcal"] / exercise_days) if exercise_days > 0 else 0.0
        averages["exercise_min"] = (totals["exercise_min"] / exercise_days) if exercise_days > 0 else 0.0

        self._json(
            {
                "start": start,
                "end": end,
                "days": days,
                "totals": totals,
                "averages": averages,
                "logged_days": logged_days,
                "water_days": water_days,
                "exercise_days": exercise_days,
            }
        )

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
        standing_rows = _expand_standing_meals(conn, person, start, end)
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            d["standing"] = False
            d["standing_id"] = None
            d["ingredients"] = _parse_json_str_list(d.get("ingredients"))
            d["instructions"] = _parse_json_str_list(d.get("instructions"))
            out.append(d)
        out.extend(standing_rows)
        meal_order = {m: i for i, m in enumerate(MEALS)}
        out.sort(
            key=lambda x: (
                x["date"],
                meal_order.get(x["meal"], 9),
                0 if x.get("standing") else 1,
                x.get("standing_id") or x.get("id") or 0,
            )
        )
        self._json(out)

    def h_get_standing_meals(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, meal, weekdays, name, brand, serving_qty, serving_unit, servings_planned, "
            f"calories, protein, carbs, fat, ingredients, instructions, start_date, {', '.join(NUTRIENT_COLS)} "
            "FROM standing_meals WHERE person=? ORDER BY id",
            (person,),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            d = dict(r)
            d["weekdays_list"] = _parse_weekdays_csv(d.get("weekdays"))
            d["ingredients"] = _parse_json_str_list(d.get("ingredients"))
            d["instructions"] = _parse_json_str_list(d.get("instructions"))
            out.append(d)
        self._json(out)

    def h_post_standing_meal(self, body):
        person = safe_name(body.get("person", ""))
        meal = body.get("meal", "")
        name = (body.get("name") or "").strip()
        if not person or not name:
            return self._error("invalid payload")
        if meal not in MEALS:
            return self._error("invalid meal")
        weekdays_list = _parse_weekdays_csv(body.get("weekdays"))
        weekdays_csv = ",".join(str(d) for d in weekdays_list)
        start_date = (body.get("start_date") or "").strip() or None
        if start_date and not re.match(r"^\d{4}-\d{2}-\d{2}$", start_date):
            return self._error("invalid start_date")
        nutrient_vals = tuple(num(body.get(c)) for c in NUTRIENT_COLS)
        ingredients = body.get("ingredients")
        ingredients_json = (
            json.dumps([i.strip() for i in ingredients if isinstance(i, str) and i.strip()])
            if isinstance(ingredients, list)
            else None
        )
        instructions = body.get("instructions")
        instructions_json = (
            json.dumps([i.strip() for i in instructions if isinstance(i, str) and i.strip()])
            if isinstance(instructions, list)
            else None
        )
        conn = get_db()
        cur = conn.execute(
            "INSERT INTO standing_meals(person, meal, weekdays, name, brand, serving_qty, "
            f"serving_unit, servings_planned, calories, protein, carbs, fat, ingredients, instructions, start_date, "
            f"{', '.join(NUTRIENT_COLS)}, source) "
            f"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))},?)",
            (
                person,
                meal,
                weekdays_csv,
                name,
                body.get("brand"),
                num(body.get("serving_qty"), 1),
                body.get("serving_unit") or "serving",
                num(body.get("servings_planned"), 1),
                num(body.get("calories")),
                num(body.get("protein")),
                num(body.get("carbs")),
                num(body.get("fat")),
                ingredients_json,
                instructions_json,
                start_date,
            )
            + nutrient_vals
            + (body.get("source"),),
        )
        new_id = cur.lastrowid
        conn.commit()
        conn.close()
        self._json({"ok": True, "id": new_id})

    def h_delete_standing_meal(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute(
            "DELETE FROM standing_meal_skips WHERE person=? AND standing_id=?",
            (person, int(entry_id)),
        )
        conn.execute(
            "DELETE FROM standing_meals WHERE id=? AND person=?",
            (int(entry_id), person),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_post_standing_meal_skip(self, body):
        person = safe_name(body.get("person", ""))
        standing_id = body.get("standing_id")
        date = body.get("date", "")
        if not person or not str(standing_id).isdigit() or not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT OR IGNORE INTO standing_meal_skips(person, standing_id, date) VALUES (?,?,?)",
            (person, int(standing_id), date),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_delete_standing_meal_skip(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        standing_id = (qs.get("standing_id") or [""])[0]
        date = (qs.get("date") or [""])[0]
        if not person or not standing_id.isdigit() or not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
            return self._error("invalid params")
        conn = get_db()
        conn.execute(
            "DELETE FROM standing_meal_skips WHERE person=? AND standing_id=? AND date=?",
            (person, int(standing_id), date),
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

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
            json.dumps([i.strip() for i in ingredients if isinstance(i, str) and i.strip()])
            if isinstance(ingredients, list)
            else None
        )
        instructions = body.get("instructions")
        instructions_json = (
            json.dumps([i.strip() for i in instructions if isinstance(i, str) and i.strip()])
            if isinstance(instructions, list)
            else None
        )
        conn = get_db()
        conn.execute(
            "INSERT INTO planned_meals(person, date, meal, name, brand, serving_qty, "
            f"serving_unit, servings_planned, calories, protein, carbs, fat, ingredients, instructions, "
            f"{', '.join(NUTRIENT_COLS)}, source) "
            f"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))},?)",
            (
                person,
                date,
                meal,
                name,
                body.get("brand"),
                num(body.get("serving_qty"), 1),
                body.get("serving_unit") or "serving",
                num(body.get("servings_planned"), 1),
                num(body.get("calories")),
                num(body.get("protein")),
                num(body.get("carbs")),
                num(body.get("fat")),
                ingredients_json,
                instructions_json,
            )
            + nutrient_vals
            + (body.get("source"),),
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
        conn.execute(
            "DELETE FROM planned_meals WHERE id=? AND person=?", (entry_id, person)
        )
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
        rows = [
            dict(r)
            for r in conn.execute(
                "SELECT name, brand, ingredients FROM planned_meals "
                "WHERE person=? AND date >= ? AND date <= ?",
                (person, start, end),
            ).fetchall()
        ]
        rows.extend(_expand_standing_meals(conn, person, start, end))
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
            items = _parse_json_str_list(r.get("ingredients"))
            keys = (
                [(i.strip(), None) for i in items]
                if items
                else [(r["name"], r["brand"])]
            )
            for name, brand in keys:
                simplified = _simplify_shopping_line(name)
                if simplified:
                    name, brand = simplified, None
                    bare_names.add(name)
                k = (name, brand)
                counts[k] = counts.get(k, 0) + 1

        try:
            existing = {
                _normalize_shopping_label(s) for s in _ha_get_active_shopping_items()
            }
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
        self._json(
            {"ok": True, "added": added, "skipped": len(skipped), "errors": errors}
        )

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
            existing = {
                _normalize_shopping_label(s) for s in _ha_get_active_shopping_items()
            }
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
        standing_id = body.get("standing_id")
        entry_id = body.get("id")
        if not person:
            return self._error("invalid params")
        if isinstance(standing_id, int):
            table, row_id = "standing_meals", standing_id
        elif isinstance(entry_id, int):
            table, row_id = "planned_meals", entry_id
        else:
            return self._error("invalid params")
        conn = get_db()
        row = conn.execute(
            f"SELECT id, name, brand, ingredients, instructions FROM {table} WHERE id=? AND person=?",
            (row_id, person),
        ).fetchone()
        if not row:
            conn.close()
            return self._error("not found", 404)

        existing_ingredients = _parse_json_str_list(row["ingredients"])
        existing_instructions = _parse_json_str_list(row["instructions"])
        if existing_ingredients and existing_instructions:
            conn.close()
            return self._json(
                {
                    "ingredients": existing_ingredients,
                    "instructions": existing_instructions,
                }
            )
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
            params.append(row_id)
            conn.execute(
                f"UPDATE {table} SET {', '.join(updates)} WHERE id=?", params
            )
            conn.commit()
        conn.close()
        self._json({"ingredients": ingredients, "instructions": instructions})

    def h_post_wizard_ai_ideas(self, body):
        meal = body.get("meal") or "dinner"
        protein = body.get("protein") or ""
        if not GEMINI_API_KEY and not OLLAMA_URL:
            return self._error("no vision AI is configured on this server", 501)
        protein_label = {
            "chicken": "chicken",
            "beef": "beef",
            "pork": "pork",
            "fish": "fish or seafood",
            "vegetarian": "vegetarian",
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
        if not GEMINI_API_KEY and not OLLAMA_URL:
            return self._error("no vision AI is configured on this server", 501)

        conn = get_db()
        goals_row = conn.execute(
            "SELECT calories, protein, carbs, fat, sodium FROM goals WHERE person=?",
            (person,),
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

        # Use the client's local date, not the server's -- the container clock is
        # UTC, which would silently point "today" at tomorrow every evening MDT, same
        # bug already fixed client-side for the rest of this app (see localDateStr()).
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
                (
                    b
                    for b in content
                    if b.get("type") == "tool_use"
                    and b.get("name") == "propose_meal_plan"
                ),
                None,
            )
            read_tool_uses = [
                b
                for b in content
                if b.get("type") == "tool_use"
                and b.get("name") in ("get_planned_meals", "get_shopping_list")
            ]
            reply_text = "\n".join(
                b["text"] for b in content if b.get("type") == "text"
            ).strip()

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
                            i.strip()
                            for i in (d.get("ingredients") or [])
                            if isinstance(i, str) and i.strip()
                        ]
                        resolved_days.append(
                            {
                                "day_offset": int(num(d.get("day_offset"), 0)),
                                "meal": d.get("meal")
                                if d.get("meal") in MEALS
                                else "dinner",
                                "dish": dish,
                                "ingredients": ingredients,
                                "food": results[0],
                            }
                        )
                    else:
                        unresolved.append(dish)
                messages.append({"role": "assistant", "content": content})
                messages.append(
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": plan_tool_use.get("id"),
                                "content": "Plan shown to the user for review.",
                            }
                        ],
                    }
                )
                return self._json(
                    {
                        "type": "plan_proposal",
                        "reply_text": reply_text,
                        "summary": plan_input.get("summary", ""),
                        "days": resolved_days,
                        "unresolved": unresolved,
                        "messages": messages,
                    }
                )

            if read_tool_uses:
                messages.append({"role": "assistant", "content": content})
                tool_results = []
                for tu in read_tool_uses:
                    if tu["name"] == "get_planned_meals":
                        inp = tu.get("input", {})
                        rows = _get_planned_meals_for_range(
                            person,
                            inp.get("start_date", today),
                            inp.get("end_date", today),
                        )
                        result_text = (
                            json.dumps(rows)
                            if rows
                            else "Nothing planned in that range."
                        )
                    else:  # get_shopping_list
                        if not HA_URL or not HA_TOKEN:
                            result_text = "Shopping list isn't connected right now."
                        else:
                            try:
                                items = _ha_get_active_shopping_items()
                                result_text = (
                                    json.dumps(items)
                                    if items
                                    else "Shopping list is empty."
                                )
                            except (urllib.error.URLError, TimeoutError):
                                result_text = (
                                    "Couldn't reach the shopping list right now."
                                )
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": tu["id"],
                            "content": result_text,
                        }
                    )
                messages.append({"role": "user", "content": tool_results})
                continue  # loop again with the tool results in context

            # plain text, no tool use -- conversation continues, hand back to the user
            messages.append({"role": "assistant", "content": content})
            return self._json(
                {"type": "message", "reply_text": reply_text, "messages": messages}
            )

        return self._error(
            "The meal planner is taking too many steps -- try rephrasing your request.",
            502,
        )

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
                "WHERE person=? AND date=? ORDER BY id",
                (person, date),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, date, activity, duration_min, calories_burned FROM exercise_entries "
                "WHERE person=? AND date>=? AND date<=? ORDER BY date, id",
                (person, start, end),
            ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_exercise(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        activity = (body.get("activity") or "").strip()
        calories_burned = num(body.get("calories_burned"), None)
        if (
            not person
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", date)
            or not activity
            or calories_burned is None
        ):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO exercise_entries(person, date, activity, duration_min, "
            "calories_burned) VALUES (?,?,?,?,?)",
            (
                person,
                date,
                activity,
                num(body.get("duration_min"), None),
                calories_burned,
            ),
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
        conn.execute(
            "DELETE FROM exercise_entries WHERE id=? AND person=?", (entry_id, person)
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_get_workout_guide_week(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        start = (qs.get("start") or [None])[0]
        client_date = (qs.get("client_date") or [None])[0]
        if not person:
            return self._error("invalid params")
        conn = get_db()
        try:
            payload = workout_guide.build_week_payload(conn, person, start, client_date)
        finally:
            conn.close()
        self._json(payload)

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
            "WHERE person=? AND date>=? AND date<=? ORDER BY date, time, id",
            (person, start, end),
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
            (
                person,
                date,
                time_ or None,
                activity,
                num(body.get("duration_min"), None),
                body.get("notes"),
            ),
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
        conn.execute(
            "DELETE FROM planned_exercises WHERE id=? AND person=?", (entry_id, person)
        )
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
        client_date = body.get("client_date")
        replace = bool(body.get("replace"))
        if (
            not person
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", start)
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", end)
        ):
            return self._error("invalid payload")
        if not GEMINI_API_KEY and not ANTHROPIC_API_KEY and not OLLAMA_URL:
            return self._error("the workout coach isn't configured on this server", 501)

        conn = get_db()
        planned_dates = {
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM planned_exercises WHERE person=? AND date>=? AND date<=?",
                (person, start, end),
            ).fetchall()
        }
        logged_dates = {
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM exercise_entries WHERE person=? AND date>=? AND date<=?",
                (person, start, end),
            ).fetchall()
        }
        goals_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?",
            (person,),
        ).fetchone()
        goals = dict(goals_row) if goals_row else {}
        conn.close()

        stats_text = _build_coach_profile_text(person, goals, today_str=client_date)
        try:
            suggested = _claude_generate_workout_plan(stats_text)
        except urllib.error.HTTPError as e:
            detail = ""
            if getattr(e, "fp", None) is not None:
                with contextlib.suppress(Exception):
                    detail = e.read().decode("utf-8", errors="replace")[:300]
            _log_error(f"generate_week HTTPError ({person}): {detail or e}")
            return self._error(f"workout coach API error: {detail or e}", 502)
        except AI_NETWORK_ERRORS as e:
            _log_error(f"generate_week AI error ({person})", e)
            return self._error(f"could not reach the workout coach: {e}", 502)

        start_time = _workout_start_time(goals)
        start_d = datetime.date.fromisoformat(start)
        end_d = datetime.date.fromisoformat(end)
        span = min(max((end_d - start_d).days + 1, 1), 7)
        week_dates = [
            (start_d + datetime.timedelta(days=i)).isoformat()
            for i in range(span)
        ]
        by_day = {d["day"].upper(): d for d in suggested}
        created = []
        conn = get_db()
        if replace:
            for date in week_dates:
                if date not in logged_dates:
                    conn.execute(
                        "DELETE FROM planned_exercises WHERE person=? AND date=?",
                        (person, date),
                    )
            planned_dates = set()
        for date in week_dates:
            day_name = datetime.date.fromisoformat(date).strftime("%A").upper()
            day = by_day.get(day_name)
            if not day or date in planned_dates or date in logged_dates or not day["segments"]:
                continue
            for seg in _schedule_day_segments(day["segments"], start_time):
                conn.execute(
                    "INSERT INTO planned_exercises(person, date, time, activity, duration_min, notes) VALUES (?,?,?,?,?,?)",
                    (
                        person,
                        date,
                        seg["time"],
                        seg["activity"],
                        seg["duration_min"],
                        None,
                    ),
                )
                created.append(
                    {
                        "date": date,
                        "time": seg["time"],
                        "activity": seg["activity"],
                        "duration_min": seg["duration_min"],
                    }
                )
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
        if (
            not person
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", date)
            or systolic is None
            or diastolic is None
            or systolic <= 0
            or diastolic <= 0
        ):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO bp_readings(person, date, time, systolic, diastolic, pulse, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                person,
                date,
                body.get("time") or None,
                int(systolic),
                int(diastolic),
                int(num(body.get("pulse")))
                if body.get("pulse") not in (None, "")
                else None,
                body.get("notes") or None,
            ),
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
        conn.execute(
            "DELETE FROM bp_readings WHERE id=? AND person=?", (entry_id, person)
        )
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
            (
                person,
                name,
                (body.get("dosage") or "").strip() or None,
                (body.get("schedule") or "").strip() or None,
            ),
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
        conn.execute(
            "DELETE FROM medications WHERE id=? AND person=?", (entry_id, person)
        )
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
        if (
            not person
            or not name
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", date)
            or not time_
        ):
            return self._error("invalid payload")
        medication_id = body.get("medication_id")
        conn = get_db()
        conn.execute(
            "INSERT INTO medication_log(person, medication_id, name, dosage, date, time, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                person,
                medication_id if isinstance(medication_id, int) else None,
                name,
                (body.get("dosage") or "").strip() or None,
                date,
                time_,
                (body.get("notes") or "").strip() or None,
            ),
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
        conn.execute(
            "DELETE FROM medication_log WHERE id=? AND person=?", (entry_id, person)
        )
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
        if (
            not person
            or not re.match(r"^\d{4}-\d{2}-\d{2}$", date)
            or duration is None
            or duration <= 0
        ):
            return self._error("invalid payload")
        conn = get_db()
        conn.execute(
            "INSERT INTO sleep_entries(person, date, bedtime, wake_time, duration_hours, quality, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                person,
                date,
                body.get("bedtime") or None,
                body.get("wake_time") or None,
                duration,
                body.get("quality") or None,
                (body.get("notes") or "").strip() or None,
            ),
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
        conn.execute(
            "DELETE FROM sleep_entries WHERE id=? AND person=?", (entry_id, person)
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})
    # ---------- inline edit (PUT) + workout repeat + meal combos ----------
    def h_put_diary(self, body):
        person = safe_name(body.get("person", ""))
        entry_id = body.get("id")
        if not person or not str(entry_id).isdigit():
            return self._error("invalid payload")
        conn = get_db()
        row = conn.execute(
            f"SELECT meal, servings_logged, calories, protein, carbs, fat, {', '.join(NUTRIENT_COLS)} "
            "FROM diary_entries WHERE id=? AND person=?",
            (int(entry_id), person),
        ).fetchone()
        if not row:
            conn.close()
            return self._error("entry not found", 404)
        new_meal = body.get("meal") or row["meal"]
        if new_meal not in MEALS:
            conn.close()
            return self._error("invalid meal")
        old_s = float(row["servings_logged"] or 1) or 1.0
        new_s = num(body.get("servings_logged"), old_s)
        if new_s <= 0:
            conn.close()
            return self._error("servings must be positive")
        ratio = new_s / old_s
        scale_cols = ["calories", "protein", "carbs", "fat"] + NUTRIENT_COLS
        scaled = [float(row[c] or 0) * ratio for c in scale_cols]
        set_clause = ", ".join(f"{c}=?" for c in scale_cols)
        conn.execute(
            f"UPDATE diary_entries SET meal=?, servings_logged=?, {set_clause} WHERE id=? AND person=?",
            [new_meal, new_s] + scaled + [int(entry_id), person],
        )
        conn.commit()
        conn.close()
        self._json({"ok": True})

    def h_put_exercise(self, body):
        person = safe_name(body.get("person", ""))
        entry_id = body.get("id")
        activity = (body.get("activity") or "").strip()
        calories_burned = num(body.get("calories_burned"), None)
        if not person or not str(entry_id).isdigit() or not activity or calories_burned is None or calories_burned < 0:
            return self._error("invalid payload")
        dur = body.get("duration_min")
        duration_min = num(dur, None) if dur not in (None, "") else None
        conn = get_db()
        cur = conn.execute(
            "UPDATE exercise_entries SET activity=?, duration_min=?, calories_burned=? WHERE id=? AND person=?",
            (activity, duration_min, calories_burned, int(entry_id), person),
        )
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            return self._error("entry not found", 404)
        self._json({"ok": True})

    def h_post_exercise_repeat(self, body):
        person = safe_name(body.get("person", ""))
        to_date = body.get("to_date", "")
        from_date = body.get("from_date", "")
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", to_date):
            return self._error("invalid payload")
        conn = get_db()
        src_date = None
        if from_date and re.match(r"^\d{4}-\d{2}-\d{2}$", from_date):
            rows = conn.execute(
                "SELECT activity, duration_min, calories_burned FROM exercise_entries WHERE person=? AND date=? ORDER BY id",
                (person, from_date),
            ).fetchall()
            if rows:
                src_date = from_date
        else:
            rows = []
        if not rows:
            last = conn.execute(
                "SELECT date FROM exercise_entries WHERE person=? AND date<? ORDER BY date DESC LIMIT 1",
                (person, to_date),
            ).fetchone()
            if last:
                src_date = last["date"]
                rows = conn.execute(
                    "SELECT activity, duration_min, calories_burned FROM exercise_entries WHERE person=? AND date=? ORDER BY id",
                    (person, src_date),
                ).fetchall()
        if not rows:
            conn.close()
            return self._error("no previous workout found to repeat", 404)
        for r in rows:
            conn.execute(
                "INSERT INTO exercise_entries(person, date, activity, duration_min, calories_burned) VALUES (?,?,?,?,?)",
                (person, to_date, r["activity"], r["duration_min"], r["calories_burned"]),
            )
        conn.commit()
        conn.close()
        self._json({"ok": True, "copied": len(rows), "from_date": src_date})

    def h_put_bp(self, body):
        person = safe_name(body.get("person", ""))
        entry_id = body.get("id")
        date = body.get("date", "")
        systolic = num(body.get("systolic"), None)
        diastolic = num(body.get("diastolic"), None)
        if not person or not str(entry_id).isdigit() or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or not systolic or not diastolic:
            return self._error("invalid payload")
        pulse = num(body.get("pulse"), None) if body.get("pulse") not in (None, "") else None
        conn = get_db()
        cur = conn.execute(
            "UPDATE bp_readings SET date=?, time=?, systolic=?, diastolic=?, pulse=?, notes=? WHERE id=? AND person=?",
            (
                date,
                (body.get("time") or "").strip() or None,
                int(round(systolic)),
                int(round(diastolic)),
                int(round(pulse)) if pulse is not None else None,
                (body.get("notes") or "").strip() or None,
                int(entry_id),
                person,
            ),
        )
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            return self._error("entry not found", 404)
        self._json({"ok": True})

    def h_put_sleep(self, body):
        person = safe_name(body.get("person", ""))
        entry_id = body.get("id")
        date = body.get("date", "")
        dur = num(body.get("duration_hours"), None)
        if not person or not str(entry_id).isdigit() or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or dur is None or dur <= 0:
            return self._error("invalid payload")
        conn = get_db()
        cur = conn.execute(
            "UPDATE sleep_entries SET date=?, bedtime=?, wake_time=?, duration_hours=?, quality=?, notes=? WHERE id=? AND person=?",
            (
                date,
                (body.get("bedtime") or "").strip() or None,
                (body.get("wake_time") or "").strip() or None,
                dur,
                (body.get("quality") or "").strip() or None,
                (body.get("notes") or "").strip() or None,
                int(entry_id),
                person,
            ),
        )
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            return self._error("entry not found", 404)
        self._json({"ok": True})

    def h_get_meal_combos(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, name, items_json, created_at FROM meal_combos WHERE person=? ORDER BY name COLLATE NOCASE, id DESC",
            (person,),
        ).fetchall()
        conn.close()
        out = []
        for r in rows:
            items = json.loads(r["items_json"] or "[]")
            out.append({
                "id": r["id"],
                "name": r["name"],
                "items": items,
                "calories": sum(float(i.get("calories") or 0) for i in items),
                "protein": sum(float(i.get("protein") or 0) for i in items),
                "carbs": sum(float(i.get("carbs") or 0) for i in items),
                "fat": sum(float(i.get("fat") or 0) for i in items),
                "created_at": r["created_at"],
            })
        self._json(out)

    def h_post_meal_combo(self, body):
        person = safe_name(body.get("person", ""))
        name = (body.get("name") or "").strip()
        items = body.get("items") or []
        if not person or not name or not isinstance(items, list) or len(items) == 0:
            return self._error("invalid payload")
        clean_items = []
        for it in items:
            if not isinstance(it, dict) or not (it.get("name") or "").strip():
                continue
            item = {
                "name": (it.get("name") or "").strip(),
                "brand": it.get("brand"),
                "serving_qty": num(it.get("serving_qty"), 1),
                "serving_unit": it.get("serving_unit") or "serving",
                "servings_logged": num(it.get("servings_logged"), 1),
                "calories": num(it.get("calories")),
                "protein": num(it.get("protein")),
                "carbs": num(it.get("carbs")),
                "fat": num(it.get("fat")),
            }
            for c in NUTRIENT_COLS:
                item[c] = num(it.get(c))
            clean_items.append(item)
        if not clean_items:
            return self._error("no valid items")
        conn = get_db()
        cur = conn.execute(
            "INSERT INTO meal_combos(person, name, items_json, created_at) VALUES (?,?,?,?)",
            (person, name[:120], json.dumps(clean_items), datetime.datetime.now(datetime.timezone.utc).isoformat()),
        )
        combo_id = cur.lastrowid
        conn.commit()
        conn.close()
        self._json({"ok": True, "id": combo_id})

    def h_post_meal_combo_log(self, body):
        person = safe_name(body.get("person", ""))
        combo_id = body.get("id")
        date = body.get("date", "")
        meal = body.get("meal", "")
        if not person or not str(combo_id).isdigit() or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or meal not in MEALS:
            return self._error("invalid payload")
        conn = get_db()
        row = conn.execute(
            "SELECT name, items_json FROM meal_combos WHERE id=? AND person=?",
            (int(combo_id), person),
        ).fetchone()
        if not row:
            conn.close()
            return self._error("combo not found", 404)
        items = json.loads(row["items_json"] or "[]")
        for it in items:
            nutrient_vals = tuple(num(it.get(c)) for c in NUTRIENT_COLS)
            conn.execute(
                "INSERT INTO diary_entries(person, date, meal, name, brand, serving_qty, "
                f"serving_unit, servings_logged, calories, protein, carbs, fat, "
                f"{', '.join(NUTRIENT_COLS)}, source) "
                f"VALUES (?,?,?,?,?,?,?,?,?,?,?,?,{','.join('?' * len(NUTRIENT_COLS))},?)",
                (
                    person,
                    date,
                    meal,
                    it["name"],
                    it.get("brand"),
                    num(it.get("serving_qty"), 1),
                    it.get("serving_unit") or "serving",
                    num(it.get("servings_logged"), 1),
                    num(it.get("calories")),
                    num(it.get("protein")),
                    num(it.get("carbs")),
                    num(it.get("fat")),
                )
                + nutrient_vals
                + ("combo",),
            )
        conn.commit()
        conn.close()
        self._json({"ok": True, "logged": len(items), "name": row["name"]})

    def h_delete_meal_combo(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        combo_id = (qs.get("id") or [""])[0]
        if not person or not combo_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM meal_combos WHERE id=? AND person=?", (combo_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})
    # ---------- blood sugar / A1C ----------
    def h_get_glucose(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        if not person:
            return self._error("invalid person")
        conn = get_db()
        rows = conn.execute(
            "SELECT id, date, time, reading_mgdl, a1c_pct, context, notes "
            "FROM glucose_entries WHERE person=? ORDER BY date ASC, COALESCE(time,'') ASC, id ASC",
            (person,),
        ).fetchall()
        conn.close()
        self._json([dict(r) for r in rows])

    def h_post_glucose(self, body):
        person = safe_name(body.get("person", ""))
        date = body.get("date", "")
        context = (body.get("context") or "fasting").strip()[:40]
        reading = num(body.get("reading_mgdl"), None) if body.get("reading_mgdl") not in (None, "") else None
        a1c = num(body.get("a1c_pct"), None) if body.get("a1c_pct") not in (None, "") else None
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or (reading is None and a1c is None):
            return self._error("invalid payload")
        if reading is not None and (reading <= 0 or reading > 900):
            return self._error("invalid reading")
        if a1c is not None and (a1c <= 0 or a1c > 25):
            return self._error("invalid A1C")
        conn = get_db()
        cur = conn.execute(
            "INSERT INTO glucose_entries(person, date, time, reading_mgdl, a1c_pct, context, notes) "
            "VALUES (?,?,?,?,?,?,?)",
            (
                person,
                date,
                (body.get("time") or "").strip() or None,
                reading,
                a1c,
                context,
                (body.get("notes") or "").strip()[:300] or None,
            ),
        )
        gid = cur.lastrowid
        conn.commit()
        conn.close()
        self._json({"ok": True, "id": gid})

    def h_put_glucose(self, body):
        person = safe_name(body.get("person", ""))
        entry_id = body.get("id")
        date = body.get("date", "")
        context = (body.get("context") or "fasting").strip()[:40]
        reading = num(body.get("reading_mgdl"), None) if body.get("reading_mgdl") not in (None, "") else None
        a1c = num(body.get("a1c_pct"), None) if body.get("a1c_pct") not in (None, "") else None
        if not person or not str(entry_id).isdigit() or not re.match(r"^\d{4}-\d{2}-\d{2}$", date) or (reading is None and a1c is None):
            return self._error("invalid payload")
        conn = get_db()
        cur = conn.execute(
            "UPDATE glucose_entries SET date=?, time=?, reading_mgdl=?, a1c_pct=?, context=?, notes=? WHERE id=? AND person=?",
            (
                date,
                (body.get("time") or "").strip() or None,
                reading,
                a1c,
                context,
                (body.get("notes") or "").strip()[:300] or None,
                int(entry_id),
                person,
            ),
        )
        conn.commit()
        conn.close()
        if cur.rowcount == 0:
            return self._error("entry not found", 404)
        self._json({"ok": True})

    def h_delete_glucose(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        entry_id = (qs.get("id") or [""])[0]
        if not person or not entry_id.isdigit():
            return self._error("invalid params")
        conn = get_db()
        conn.execute("DELETE FROM glucose_entries WHERE id=? AND person=?", (entry_id, person))
        conn.commit()
        conn.close()
        self._json({"ok": True})

    # ---------- doctor visit summary ----------
    def h_get_doctor_summary(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        raw_days = (qs.get("days") or ["90"])[0]
        if raw_days == "all":
            days = 3650
        else:
            days = max(7, min(3650, int(num(raw_days, 90))))
        today_str = (qs.get("client_date") or [""])[0]
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", today_str):
            today_str = datetime.date.today().isoformat()
        if not person:
            return self._error("invalid person")
        end_d = datetime.date.fromisoformat(today_str)
        start_str = (end_d - datetime.timedelta(days=days - 1)).isoformat()

        conn = get_db()
        g_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?",
            (person,),
        ).fetchone()
        goals = dict(g_row) if g_row else {}

        weights = conn.execute(
            "SELECT date, lb FROM weight_entries WHERE person=? AND date>=? AND date<=? ORDER BY date ASC",
            (person, start_str, today_str),
        ).fetchall()
        all_latest_w = conn.execute(
            "SELECT date, lb FROM weight_entries WHERE person=? ORDER BY date DESC LIMIT 1",
            (person,),
        ).fetchone()

        bps = conn.execute(
            "SELECT date, time, systolic, diastolic, pulse, notes FROM bp_readings "
            "WHERE person=? AND date>=? AND date<=? ORDER BY date ASC, COALESCE(time,'') ASC",
            (person, start_str, today_str),
        ).fetchall()

        gluc = conn.execute(
            "SELECT date, time, reading_mgdl, a1c_pct, context, notes FROM glucose_entries "
            "WHERE person=? AND date>=? AND date<=? ORDER BY date ASC, COALESCE(time,'') ASC",
            (person, start_str, today_str),
        ).fetchall()

        meds = conn.execute(
            "SELECT name, dosage, schedule FROM medications WHERE person=? ORDER BY name COLLATE NOCASE",
            (person,),
        ).fetchall()
        med_logs = conn.execute(
            "SELECT date, name FROM medication_log WHERE person=? AND date>=? AND date<=?",
            (person, start_str, today_str),
        ).fetchall()

        sleeps = conn.execute(
            "SELECT date, duration_hours, quality FROM sleep_entries WHERE person=? AND date>=? AND date<=?",
            (person, start_str, today_str),
        ).fetchall()

        exercises = conn.execute(
            "SELECT date, activity, duration_min, calories_burned FROM exercise_entries "
            "WHERE person=? AND date>=? AND date<=? ORDER BY date ASC",
            (person, start_str, today_str),
        ).fetchall()

        diary_days = conn.execute(
            "SELECT date, SUM(calories) cal, SUM(protein) pro, SUM(carbs) carb, SUM(fat) fat, SUM(sodium) na "
            "FROM diary_entries WHERE person=? AND date>=? AND date<=? GROUP BY date",
            (person, start_str, today_str),
        ).fetchall()
        conn.close()

        h_in = goals.get("height_in") or 0
        latest_lb = float(weights[-1]["lb"]) if weights else (float(all_latest_w["lb"]) if all_latest_w else None)
        bmi = round(703.0 * latest_lb / (h_in * h_in), 1) if (latest_lb and h_in > 0) else None

        w_summary = None
        if weights:
            lbs = [float(r["lb"]) for r in weights]
            w_summary = {
                "count": len(lbs),
                "start_date": weights[0]["date"],
                "start_lb": round(lbs[0], 1),
                "latest_date": weights[-1]["date"],
                "latest_lb": round(lbs[-1], 1),
                "delta_lb": round(lbs[-1] - lbs[0], 1),
                "min_lb": round(min(lbs), 1),
                "max_lb": round(max(lbs), 1),
                "bmi": bmi,
            }

        bp_summary = None
        if bps:
            syss = [int(r["systolic"]) for r in bps]
            dias = [int(r["diastolic"]) for r in bps]
            pulses = [int(r["pulse"]) for r in bps if r["pulse"]]
            stages = {}
            for r in bps:
                st = _classify_bp(int(r["systolic"]), int(r["diastolic"]))
                stages[st] = stages.get(st, 0) + 1
            bp_summary = {
                "count": len(bps),
                "avg_sys": round(sum(syss) / len(syss)),
                "avg_dia": round(sum(dias) / len(dias)),
                "avg_pulse": round(sum(pulses) / len(pulses)) if pulses else None,
                "min_sys": min(syss),
                "max_sys": max(syss),
                "min_dia": min(dias),
                "max_dia": max(dias),
                "latest": dict(bps[-1]),
                "latest_stage": _classify_bp(int(bps[-1]["systolic"]), int(bps[-1]["diastolic"])),
                "stages": stages,
                "recent": [dict(r) for r in bps[-10:]][::-1],
            }

        bg_vals = [float(r["reading_mgdl"]) for r in gluc if r["reading_mgdl"] is not None]
        fasting_vals = [float(r["reading_mgdl"]) for r in gluc if r["reading_mgdl"] is not None and r["context"] == "fasting"]
        after_vals = [float(r["reading_mgdl"]) for r in gluc if r["reading_mgdl"] is not None and r["context"] == "after_meal"]
        a1c_rows = [dict(r) for r in gluc if r["a1c_pct"] is not None]
        glucose_summary = None
        if bg_vals or a1c_rows:
            glucose_summary = {
                "count": len(bg_vals),
                "avg_mgdl": round(sum(bg_vals) / len(bg_vals)) if bg_vals else None,
                "min_mgdl": round(min(bg_vals)) if bg_vals else None,
                "max_mgdl": round(max(bg_vals)) if bg_vals else None,
                "fasting_avg": round(sum(fasting_vals) / len(fasting_vals)) if fasting_vals else None,
                "after_meal_avg": round(sum(after_vals) / len(after_vals)) if after_vals else None,
                "latest_a1c": a1c_rows[-1] if a1c_rows else None,
                "recent": [dict(r) for r in gluc[-10:]][::-1],
            }

        sleep_summary = None
        if sleeps:
            durs = [float(r["duration_hours"]) for r in sleeps]
            sleep_summary = {
                "count": len(durs),
                "avg_hours": round(sum(durs) / len(durs), 1),
                "min_hours": round(min(durs), 1),
                "max_hours": round(max(durs), 1),
            }

        ex_summary = None
        if exercises:
            ex_summary = {
                "entries": len(exercises),
                "active_days": len({r["date"] for r in exercises}),
                "total_min": round(sum(float(r["duration_min"] or 0) for r in exercises)),
                "total_kcal": round(sum(float(r["calories_burned"] or 0) for r in exercises)),
            }

        nut_summary = None
        if diary_days:
            n = len(diary_days)
            nut_summary = {
                "days_logged": n,
                "avg_cal": round(sum(float(r["cal"] or 0) for r in diary_days) / n),
                "avg_pro": round(sum(float(r["pro"] or 0) for r in diary_days) / n),
                "avg_carb": round(sum(float(r["carb"] or 0) for r in diary_days) / n),
                "avg_fat": round(sum(float(r["fat"] or 0) for r in diary_days) / n),
                "avg_sodium": round(sum(float(r["na"] or 0) for r in diary_days) / n),
            }

        self._json({
            "person": person,
            "days": days,
            "start_date": start_str,
            "end_date": today_str,
            "profile": {
                "age": goals.get("age"),
                "height_in": h_in,
                "conditions": goals.get("conditions") or "",
                "calorie_goal": goals.get("calories") or 0,
                "sodium_goal": goals.get("sodium") or 0,
            },
            "weight": w_summary,
            "bp": bp_summary,
            "glucose": glucose_summary,
            "medications": [dict(m) for m in meds],
            "medication_adherence": {
                "doses_logged": len(med_logs),
                "days_logged": len({r["date"] for r in med_logs}),
            },
            "sleep": sleep_summary,
            "exercise": ex_summary,
            "nutrition": nut_summary,
        })



    # ---------- health synopsis (Home page) ----------
    def h_get_health_synopsis(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        today = (qs.get("client_date") or [""])[0]
        force = (qs.get("force") or [""])[0] == "1"
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid params")
        conn = get_db()
        cached = conn.execute(
            "SELECT * FROM health_synopsis WHERE person=?", (person,)
        ).fetchone()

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

        start = (
            datetime.date.fromisoformat(today) - datetime.timedelta(days=6)
        ).isoformat()
        goals_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS)} FROM goals WHERE person=?", (person,)
        ).fetchone()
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
            (
                person,
                today,
                start,
                today,
                json.dumps(going_well),
                json.dumps(needs_attention),
            ),
        )
        conn.commit()
        conn.close()
        self._json(
            {
                "generated_date": today,
                "going_well": going_well,
                "needs_attention": needs_attention,
            }
        )

    def h_get_workout_suggestion(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        today = (qs.get("client_date") or [""])[0]
        force = (qs.get("force") or [""])[0] == "1"
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid params")
        week_start = _sunday_week_start(datetime.date.fromisoformat(today)).isoformat()

        conn = get_db()
        cached = conn.execute(
            "SELECT * FROM workout_suggestion WHERE person=?", (person,)
        ).fetchone()

        def cached_response(stale=False):
            out = {
                "generated_date": cached["generated_date"],
                "week_start": cached["week_start"],
                "days": json.loads(cached["days"] or "[]"),
            }
            if stale:
                out["stale"] = True
            self._json(out)

        if cached and not force and cached["week_start"] == week_start:
            conn.close()
            cached_response()
            return

        if not GEMINI_API_KEY and not ANTHROPIC_API_KEY and not OLLAMA_URL:
            conn.close()
            if cached:
                cached_response(stale=True)
            else:
                self._error("the workout coach isn't configured on this server", 501)
            return

        goals_row = conn.execute(
            f"SELECT {', '.join(self.GOAL_COLS + self.GOAL_TEXT_COLS)} FROM goals WHERE person=?",
            (person,),
        ).fetchone()
        goals = dict(goals_row) if goals_row else {}
        conn.close()
        stats_text = _build_coach_profile_text(person, goals, today_str=today)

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
        days = [
            {
                "day": d["day"],
                "schedule": _schedule_day_segments(d["segments"], start_time),
            }
            for d in raw_days
        ]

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
        food_dates = {
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM diary_entries WHERE person=?", (person,)
            ).fetchall()
        }
        exercise_dates = {
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM exercise_entries WHERE person=?", (person,)
            ).fetchall()
        }
        weigh_in_count = conn.execute(
            "SELECT COUNT(*) c FROM weight_entries WHERE person=?", (person,)
        ).fetchone()["c"]
        last7 = [
            (
                datetime.date.fromisoformat(today) - datetime.timedelta(days=i)
            ).isoformat()
            for i in range(7)
        ]
        workouts_this_week = len([d for d in last7 if d in exercise_dates])

        cal_goal_row = conn.execute(
            "SELECT calories FROM goals WHERE person=?", (person,)
        ).fetchone()
        cal_goal = (cal_goal_row["calories"] if cal_goal_row else 0) or 0
        goal_streak = 0
        if cal_goal:
            by_day = {}
            for r in conn.execute(
                "SELECT date, calories FROM diary_entries WHERE person=?", (person,)
            ).fetchall():
                by_day[r["date"]] = by_day.get(r["date"], 0) + (r["calories"] or 0)

            def hit(date_str):
                return (
                    abs(by_day.get(date_str, 0) - cal_goal) <= cal_goal * 0.15
                    and by_day.get(date_str, 0) > 0
                )

            today_date = datetime.date.fromisoformat(today)
            d = today_date if hit(today) else today_date - datetime.timedelta(days=1)
            while hit(d.isoformat()):
                goal_streak += 1
                d -= datetime.timedelta(days=1)

        food_streak = _current_streak(food_dates, today)
        exercise_streak = _current_streak(exercise_dates, today)

        earned_rows = {
            r["badge_id"]: r["earned_date"]
            for r in conn.execute(
                "SELECT badge_id, earned_date FROM earned_badges WHERE person=?",
                (person,),
            ).fetchall()
        }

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

        out = [
            {
                "id": b["id"],
                "label": b["label"],
                "desc": b["desc"],
                "earned": b["id"] in earned_rows,
                "earned_date": earned_rows.get(b["id"]),
                "new": b["id"] in newly_earned,
            }
            for b in BADGES
        ]
        conn.close()
        self._json(
            {
                "badges": out,
                "food_streak": food_streak,
                "exercise_streak": exercise_streak,
            }
        )

    def h_get_records(self, qs):
        person = safe_name((qs.get("person") or [""])[0])
        today = (qs.get("client_date") or [""])[0]
        if not person or not re.match(r"^\d{4}-\d{2}-\d{2}$", today):
            return self._error("invalid params")
        conn = get_db()

        # Weight records
        w_rows = conn.execute(
            "SELECT date, lb FROM weight_entries WHERE person=? ORDER BY date ASC",
            (person,),
        ).fetchall()
        lowest_weight = None
        total_lost = None
        if w_rows:
            low_row = w_rows[0]
            peak_row = w_rows[0]
            for r in w_rows[1:]:
                if r["lb"] <= low_row["lb"]:
                    low_row = r
                if r["lb"] >= peak_row["lb"]:
                    peak_row = r
            latest_row = w_rows[-1]
            lowest_weight = {
                "lb": round(low_row["lb"], 1),
                "date": low_row["date"],
                "is_today": low_row["date"] == today,
                "is_latest": latest_row["lb"] <= low_row["lb"],
            }
            if len(w_rows) >= 2 and peak_row["lb"] > low_row["lb"]:
                cur_drop = max(0.0, round(peak_row["lb"] - latest_row["lb"], 1))
                best_drop = round(peak_row["lb"] - low_row["lb"], 1)
                total_lost = {
                    "lb": cur_drop,
                    "best_lb": best_drop,
                    "peak_lb": round(peak_row["lb"], 1),
                    "peak_date": peak_row["date"],
                    "latest_lb": round(latest_row["lb"], 1),
                    "is_new_today": low_row["date"] == today and latest_row["lb"] <= low_row["lb"],
                }

        # Food & workout streaks
        food_dates = {
            r["date"]
            for r in conn.execute(
                "SELECT DISTINCT date FROM diary_entries WHERE person=?", (person,)
            ).fetchall()
        }
        ex_rows = conn.execute(
            "SELECT date, duration_min, calories_burned FROM exercise_entries WHERE person=?",
            (person,),
        ).fetchall()
        exercise_dates = {r["date"] for r in ex_rows}

        food_cur = _current_streak(food_dates, today)
        food_best, food_start, food_end = _longest_streak(food_dates)
        ex_cur = _current_streak(exercise_dates, today)
        ex_best, ex_start, ex_end = _longest_streak(exercise_dates)

        # Best on-target calorie run (full logged days >= max(800, 35% of goal) and <= daily target)
        goal_row = conn.execute(
            "SELECT calories, eat_back_exercise FROM goals WHERE person=?", (person,)
        ).fetchone()
        cal_goal = (goal_row["calories"] if goal_row else 0) or 0
        eat_back = bool(goal_row["eat_back_exercise"]) if goal_row else False
        target_run = None
        if cal_goal:
            ex_kcal_by_day = {}
            for r in ex_rows:
                ex_kcal_by_day[r["date"]] = ex_kcal_by_day.get(r["date"], 0.0) + (
                    r["calories_burned"] or 0.0
                )
            min_full_day = max(800.0, cal_goal * 0.35)
            hit_dates = set()
            today_over = False
            for r in conn.execute(
                "SELECT date, SUM(calories) AS total_cal FROM diary_entries WHERE person=? GROUP BY date",
                (person,),
            ).fetchall():
                total_cal = r["total_cal"] or 0.0
                day_limit = cal_goal + (ex_kcal_by_day.get(r["date"], 0.0) if eat_back else 0.0)
                if r["date"] == today and total_cal > day_limit:
                    today_over = True
                if min_full_day <= total_cal <= day_limit:
                    hit_dates.add(r["date"])
            tr_cur = 0 if today_over else _current_streak(hit_dates, today)
            tr_best, tr_start, tr_end = _longest_streak(hit_dates)
            target_run = {
                "best": tr_best,
                "current": tr_cur,
                "start": tr_start,
                "end": tr_end,
                "cal_goal": round(cal_goal),
                "active_record": tr_cur > 0 and tr_cur >= tr_best,
            }

        # Biggest workout week (Sun-Sat)
        today_d = datetime.date.fromisoformat(today)
        this_wk_start = _sunday_week_start(today_d).isoformat()
        weeks = {}
        for r in ex_rows:
            d = datetime.date.fromisoformat(r["date"])
            wk = _sunday_week_start(d).isoformat()
            w = weeks.setdefault(wk, {"days": set(), "mins": 0.0, "kcal": 0.0})
            w["days"].add(r["date"])
            w["mins"] += r["duration_min"] or 0.0
            w["kcal"] += r["calories_burned"] or 0.0

        best_week = None
        if weeks:
            best_wk_key, best_wk_val = max(
                weeks.items(),
                key=lambda kv: (round(kv[1]["mins"], 1), round(kv[1]["kcal"], 1), kv[0]),
            )
            this_wk = weeks.get(this_wk_start, {"days": set(), "mins": 0.0, "kcal": 0.0})
            best_mins = round(best_wk_val["mins"])
            this_mins = round(this_wk["mins"])
            is_this_wk = best_wk_key == this_wk_start
            best_week = {
                "week_start": best_wk_key,
                "mins": best_mins,
                "kcal": round(best_wk_val["kcal"]),
                "days": len(best_wk_val["days"]),
                "this_week_mins": this_mins,
                "this_week_kcal": round(this_wk["kcal"]),
                "this_week_days": len(this_wk["days"]),
                "is_this_week": is_this_wk,
                "mins_to_beat": 0 if is_this_wk else max(1, best_mins - this_mins + 1),
            }

        conn.close()
        self._json(
            {
                "food_streak": food_cur,
                "exercise_streak": ex_cur,
                "lowest_weight": lowest_weight,
                "total_lost": total_lost,
                "workout_streak": {
                    "best": ex_best,
                    "current": ex_cur,
                    "start": ex_start,
                    "end": ex_end,
                    "active_record": ex_cur > 0 and ex_cur >= ex_best,
                },
                "food_streak_record": {
                    "best": food_best,
                    "current": food_cur,
                    "start": food_start,
                    "end": food_end,
                    "active_record": food_cur > 0 and food_cur >= food_best,
                },
                "target_run": target_run,
                "best_workout_week": best_week,
            }
        )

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
            return self._error("local AI unreachable -- is Ollama running?", 502)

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
            grams, basis = _resolve_portion_grams(
                food.get("source_ref"), food_name, unit, quantity
            )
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
        row = conn.execute(
            "SELECT * FROM food_cache WHERE barcode=?", (barcode,)
        ).fetchone()
        if row:
            conn.close()
            return self._json(dict(row))

        try:
            url = f"https://world.openfoodfacts.org/api/v2/product/{barcode}.json"
            req = urllib.request.Request(
                url, headers={"User-Agent": "WeightTracker/1.0"}
            )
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
            (
                barcode,
                food["name"],
                food["brand"],
                food["serving_qty"],
                food["serving_unit"],
                food["calories"],
                food["protein"],
                food["carbs"],
                food["fat"],
            )
            + nutrient_vals,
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
        "sugar": _nutrient(
            nutrients, ["Sugars, total including NLEA", "Sugars, total"]
        ),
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
        "calories": cal,
        "protein": pro,
        "carbs": carb,
        "fat": fat,
        "sodium": sodium_g * 1000,
        "sugar": sugar,
        "fiber": fiber,
        "cholesterol": cholesterol_g * 1000,
        "potassium": potassium_g * 1000,
        "calcium": calcium_g * 1000,
        "iron": iron_g * 1000,
        "vitamin_a": vitamin_a,
        "vitamin_c": vitamin_c,
        "saturated_fat": saturated_fat,
        "trans_fat": trans_fat,
        "source": "off",
        "source_ref": barcode,
    }


def _send_desktop_notification(title, body):
    """Best-effort local desktop notification (Windows toast or Linux notify-send).
    Never raises; returns (ok, detail)."""
    title_s = str(title or "Lifeline")[:120]
    body_s = str(body or "")[:300]
    if os.name == "nt":
        t_esc = title_s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "''")
        b_esc = body_s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "''")
        ps = (
            "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
            "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null;"
            f"$xml = New-Object Windows.Data.Xml.Dom.XmlDocument;"
            f"$xml.LoadXml('<toast><visual><binding template=\"ToastText02\"><text id=\"1\">{t_esc}</text><text id=\"2\">{b_esc}</text></binding></visual></toast>');"
            "$toast = [Windows.UI.Notifications.ToastNotification]::new($xml);"
            "$notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe');"
            "$notifier.Show($toast);"
        )
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(
                ["powershell.exe", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                timeout=10,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            return True, "Windows notification sent."
        except Exception as exc:
            _log_error("desktop notification failed (Windows)", exc)
            return False, f"Windows toast unavailable ({exc}); browser reminders still work."
    if shutil.which("notify-send"):
        try:
            subprocess.run(
                ["notify-send", title_s, body_s],
                timeout=5,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True, "Desktop notification sent."
        except Exception as exc:
            _log_error("desktop notification failed (notify-send)", exc)
            return False, str(exc)
    return False, "Desktop notification helper not found on this host (browser reminders still work)."


_REMINDER_SENT: dict[tuple[str, str], bool] = {}


def _reminder_loop():
    """Background daemon that sends optional local desktop workout reminders
    once per day at each person's chosen time when they haven't logged a workout."""
    while True:
        time.sleep(60)
        try:
            now = datetime.datetime.now()
            today_iso = now.date().isoformat()
            cur_min = now.hour * 60 + now.minute
            wd = now.weekday()  # 0=Mon..6=Sun
            conn = get_db()
            rows = conn.execute("SELECT person, prefs_json FROM person_prefs").fetchall()
            for r in rows:
                person = r["person"]
                if _REMINDER_SENT.get((person, today_iso)):
                    continue
                try:
                    prefs = json.loads(r["prefs_json"] or "{}")
                except (json.JSONDecodeError, TypeError):
                    continue
                rem = prefs.get("reminder") if isinstance(prefs, dict) else None
                if not isinstance(rem, dict) or not rem.get("enabled") or not rem.get("native_desktop", True):
                    continue
                days = rem.get("days")
                if isinstance(days, list) and days and wd not in days:
                    continue
                tstr = str(rem.get("time") or "18:00")
                m = re.match(r"^(\d{1,2}):(\d{2})$", tstr)
                if not m:
                    continue
                target_min = int(m.group(1)) * 60 + int(m.group(2))
                if not (target_min <= cur_min <= target_min + 3):
                    continue
                done = conn.execute(
                    "SELECT 1 FROM exercise_entries WHERE person=? AND date=? LIMIT 1",
                    (person, today_iso),
                ).fetchone()
                if done:
                    _REMINDER_SENT[(person, today_iso)] = True
                    continue
                planned = conn.execute(
                    "SELECT activity FROM planned_exercises WHERE person=? AND date=? ORDER BY time, id LIMIT 3",
                    (person, today_iso),
                ).fetchall()
                preview = ", ".join(p["activity"] for p in planned) if planned else "Your workout is ready"
                _send_desktop_notification(
                    f"Time for your workout, {displayname(person)}!",
                    f"{preview} — open http://localhost:{PORT}",
                )
                _REMINDER_SENT[(person, today_iso)] = True
            conn.close()
        except Exception as exc:
            _log_error("reminder_loop error", exc)


if __name__ == "__main__":
    os.makedirs(DATA_DIR, exist_ok=True)
    _apply_runtime_settings()
    init_db()
    threading.Thread(target=_reminder_loop, daemon=True).start()
    class _LifelineHTTPServer(ThreadingHTTPServer):
        request_queue_size = 64

    httpd = _LifelineHTTPServer((HOST, PORT), Handler)
    if os.path.exists(TLS_CERT) and os.path.exists(TLS_KEY):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(TLS_CERT, TLS_KEY)
        httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        print(f"Lifeline serving HTTPS on https://{HOST}:{PORT}, db={DB_PATH}")
    else:
        print(f"Lifeline serving HTTP on http://{HOST}:{PORT}, db={DB_PATH}")
    httpd.serve_forever()
