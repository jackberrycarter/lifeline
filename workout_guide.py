"""
Workout Visual Guide builder for Lifeline (weight-tracker).
Pure stdlib module imported by server.py to turn planned_exercises +
exercise_entries rows into rich illustrated cards with set trackers and timers.
"""

from __future__ import annotations

import datetime as dt
import re


# Default balanced 7-day bodyweight & core starter split used as a
# fallback on future days that don't have planned or logged entries yet.
STANDARD_SPLIT: dict[int, dict] = {
    0: {  # Monday
        "theme": "Core & Upper Body",
        "short": "Core & Push",
        "equipment": "Exercise Mat (Bodyweight)",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "09:05", "activity": "Pushups (3x12)", "duration_min": 4},
            {"time": "09:09", "activity": "Bird dogs (3x8/side)", "duration_min": 4},
            {"time": "09:13", "activity": "Forearm plank (3x45s)", "duration_min": 4},
            {"time": "09:17", "activity": "Bicycle crunches (3x15)", "duration_min": 4},
            {"time": "09:21", "activity": "Cooldown stretch", "duration_min": 5},
        ],
    },
    1: {  # Tuesday
        "theme": "Mobility & Active Recovery",
        "short": "9-Pose Yoga",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "09:00", "activity": "Strength & Mobility Yoga (9-pose poster)", "duration_min": 18},
        ],
    },
    2: {  # Wednesday
        "theme": "Core Stability & Legs",
        "short": "Core & Legs",
        "equipment": "Exercise Mat (Bodyweight)",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "09:05", "activity": "Bodyweight squats (3x15)", "duration_min": 4},
            {"time": "09:09", "activity": "Dead bugs (3x10/side)", "duration_min": 4},
            {"time": "09:13", "activity": "Side plank (3x30s/side)", "duration_min": 4},
            {"time": "09:17", "activity": "Glute bridges (3x15)", "duration_min": 4},
            {"time": "09:21", "activity": "Cooldown stretch", "duration_min": 5},
        ],
    },
    3: {  # Thursday
        "theme": "Cardio & Dynamic Core",
        "short": "Cardio & Core",
        "equipment": "Exercise Mat (Bodyweight)",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "09:05", "activity": "Mountain climbers (3x30s)", "duration_min": 4},
            {"time": "09:09", "activity": "Russian twists (3x20)", "duration_min": 4},
            {"time": "09:13", "activity": "Leg raises (3x12)", "duration_min": 4},
            {"time": "09:17", "activity": "Superman holds (3x12)", "duration_min": 4},
            {"time": "09:21", "activity": "Cooldown stretch", "duration_min": 5},
        ],
    },
    4: {  # Friday
        "theme": "Full-Body Stretching",
        "short": "Stretching",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "09:00", "activity": "Full-Body Stretching (12-stretch poster)", "duration_min": 12},
        ],
    },
    5: {  # Saturday
        "theme": "Full-Body Strength & Core",
        "short": "Strength & Core",
        "equipment": "Exercise Mat (Bodyweight)",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "09:05", "activity": "Lunges (3x10/leg)", "duration_min": 5},
            {"time": "09:10", "activity": "Pushups (3x12)", "duration_min": 4},
            {"time": "09:14", "activity": "Forearm plank (3x45s)", "duration_min": 4},
            {"time": "09:18", "activity": "Situps (3x15)", "duration_min": 4},
            {"time": "09:22", "activity": "Cooldown stretch", "duration_min": 5},
        ],
    },
    6: {  # Sunday
        "theme": "Recovery Yoga & Mobility",
        "short": "9-Pose Yoga",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "09:00", "activity": "Strength & Mobility Yoga (9-pose poster)", "duration_min": 18},
        ],
    },
}

CORE_SPLIT: dict[int, dict] = {
    0: {  # Monday
        "theme": "Deep Core & Anti-Rotation",
        "short": "Deep Core",
        "equipment": "Exercise Mat",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 4},
            {"time": "09:04", "activity": "Bird dogs (3x8/side)", "duration_min": 4},
            {"time": "09:08", "activity": "Dead bugs (3x10/side)", "duration_min": 4},
            {"time": "09:12", "activity": "Forearm plank (3x45s)", "duration_min": 4},
            {"time": "09:16", "activity": "Glute bridges (3x15)", "duration_min": 4},
            {"time": "09:20", "activity": "Cooldown stretch", "duration_min": 4},
        ],
    },
    1: {  # Tuesday
        "theme": "Obliques & Rotational Core",
        "short": "Obliques",
        "equipment": "Exercise Mat",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 4},
            {"time": "09:04", "activity": "Side plank (3x30s/side)", "duration_min": 4},
            {"time": "09:08", "activity": "Bicycle crunches (3x16)", "duration_min": 4},
            {"time": "09:12", "activity": "Russian twists (3x20)", "duration_min": 4},
            {"time": "09:16", "activity": "Superman holds (3x12)", "duration_min": 4},
            {"time": "09:20", "activity": "Cooldown stretch", "duration_min": 4},
        ],
    },
    2: {  # Wednesday
        "theme": "Mobility & Spine Recovery",
        "short": "Stretching",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "09:00", "activity": "Full-Body Stretching (12-stretch poster)", "duration_min": 12},
        ],
    },
    3: {  # Thursday
        "theme": "Lower Abs & Dynamic Core",
        "short": "Lower Abs",
        "equipment": "Exercise Mat",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 4},
            {"time": "09:04", "activity": "Leg raises (3x12)", "duration_min": 4},
            {"time": "09:08", "activity": "Mountain climbers (3x30s)", "duration_min": 4},
            {"time": "09:12", "activity": "Bird dogs (3x10/side)", "duration_min": 4},
            {"time": "09:16", "activity": "Forearm plank (3x45s)", "duration_min": 4},
            {"time": "09:20", "activity": "Cooldown stretch", "duration_min": 4},
        ],
    },
    4: {  # Friday
        "theme": "Core Endurance Circuit",
        "short": "Core Circuit",
        "equipment": "Exercise Mat",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 4},
            {"time": "09:04", "activity": "Dead bugs (3x10/side)", "duration_min": 4},
            {"time": "09:08", "activity": "Side plank (3x30s/side)", "duration_min": 4},
            {"time": "09:12", "activity": "Situps (3x15)", "duration_min": 4},
            {"time": "09:16", "activity": "Superman holds (3x12)", "duration_min": 4},
            {"time": "09:20", "activity": "Cooldown stretch", "duration_min": 4},
        ],
    },
    5: {  # Saturday
        "theme": "Core & Full-Body Conditioning",
        "short": "Core + Strength",
        "equipment": "Exercise Mat",
        "items": [
            {"time": "09:00", "activity": "Warm-up stretch", "duration_min": 4},
            {"time": "09:04", "activity": "Pushups (3x12)", "duration_min": 4},
            {"time": "09:08", "activity": "Bodyweight squats (3x15)", "duration_min": 4},
            {"time": "09:12", "activity": "Bicycle crunches (3x16)", "duration_min": 4},
            {"time": "09:16", "activity": "Forearm plank (3x45s)", "duration_min": 4},
            {"time": "09:20", "activity": "Cooldown stretch", "duration_min": 4},
        ],
    },
    6: {  # Sunday
        "theme": "Recovery Yoga & Mobility",
        "short": "9-Pose Yoga",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "09:00", "activity": "Strength & Mobility Yoga (9-pose poster)", "duration_min": 18},
        ],
    },
}

YOGA_9_POSES = [
    {
        "title": "Mountain Breath",
        "badge": "45 SEC • CENTERING",
        "badge_tone": "calm",
        "icon": "yoga_mountain",
        "cues": [
            "Stand tall, feet hip-width, drop shoulders away from ears",
            "Take 5 slow belly breaths — steady in, long slow exhale",
        ],
        "timers": [{"label": "45s Hold", "sec": 45, "sub": "Stand tall — 5 slow belly breaths"}],
    },
    {
        "title": "Warrior I",
        "badge": "35 SEC / SIDE",
        "badge_tone": "calm",
        "icon": "yoga_warrior1",
        "cues": [
            "Front knee stacked over ankle, back heel grounded",
            "Chest tall, arms strong overhead, breathe smooth",
        ],
        "sets": ["Left Side", "Right Side"],
        "timers": [{"label": "35s / Side", "sec": 35, "sub": "Front knee over ankle — steady breath"}],
    },
    {
        "title": "Warrior II",
        "badge": "35 SEC / SIDE",
        "badge_tone": "calm",
        "icon": "yoga_warrior2",
        "cues": [
            "Arms level front to back, sink hips gently",
            "Keep torso upright — look smoothly over front hand",
        ],
        "sets": ["Left Side", "Right Side"],
        "timers": [{"label": "35s / Side", "sec": 35, "sub": "Arms level, hips open, shoulders relaxed"}],
    },
    {
        "title": "Low Lunge",
        "badge": "35 SEC / SIDE",
        "badge_tone": "calm",
        "icon": "yoga_low_lunge",
        "cues": [
            "Pad back knee on folded mat or towel, torso tall",
            "Shift hips gently forward to open the front of the hip",
        ],
        "sets": ["Left Side", "Right Side"],
        "timers": [{"label": "35s / Side", "sec": 35, "sub": "Pad back knee — gentle stretch only"}],
    },
    {
        "title": "Downward Dog",
        "badge": "40 SEC",
        "badge_tone": "calm",
        "icon": "yoga_downdog",
        "cues": [
            "Keep knees slightly soft, press palms firmly into mat",
            "Long flat back, hips high — let head hang relaxed",
        ],
        "timers": [{"label": "40s Hold", "sec": 40, "sub": "Soft knees, long flat back, breathe easy"}],
    },
    {
        "title": "Sphinx Pose",
        "badge": "50 SEC",
        "badge_tone": "calm",
        "icon": "yoga_sphinx",
        "cues": [
            "Lie on belly, elbows directly under shoulders",
            "Lift chest gently forward, keep hips and legs relaxed",
        ],
        "timers": [{"label": "50s Hold", "sec": 50, "sub": "Elbows under shoulders — gentle chest lift"}],
    },
    {
        "title": "Glute Bridge",
        "badge": "35 SEC × 2",
        "badge_tone": "work",
        "icon": "yoga_bridge",
        "cues": [
            "Lie on back, drive through heels and squeeze glutes up",
            "Keep neck completely relaxed — breathe steady at the top",
        ],
        "sets": ["Hold 1", "Hold 2"],
        "timers": [{"label": "35s Hold", "sec": 35, "sub": "Drive through heels — breathe steady"}],
    },
    {
        "title": "Supine Spinal Twist",
        "badge": "45 SEC / SIDE",
        "badge_tone": "calm",
        "icon": "yoga_twist",
        "cues": [
            "Keep both shoulders flat on the mat",
            "Let top knee drop gently across — never force it",
        ],
        "sets": ["Left Side", "Right Side"],
        "timers": [{"label": "45s / Side", "sec": 45, "sub": "Both shoulders flat — slow exhales"}],
    },
    {
        "title": "Child's Pose Finish",
        "badge": "60 SEC • RISE SLOWLY",
        "badge_tone": "calm",
        "icon": "yoga_child",
        "cues": [
            "Knees wide, hips back toward heels, arms long",
            "Slow deep exhales — sit up 10 seconds before standing",
        ],
        "timers": [{"label": "60s Finish", "sec": 60, "sub": "Deep slow breaths — rise slowly at the end"}],
    },
]

STRETCH_12_BLOCKS = [
    {
        "title": "Standing Upper Body Stretches",
        "badge": "3 MOVES • ~3 MIN",
        "badge_tone": "calm",
        "icon": "stretch_standing",
        "cues": [
            "1. Neck Side Tilt (25s/side) — tilt ear to shoulder, drop other arm",
            "2. Cross-Body Shoulder (30s/side) — pull arm across chest, shoulder down",
            "3. Doorway Chest (30s) — forearms on frame, lean gently forward",
        ],
        "timers": [
            {"label": "25s", "sec": 25, "sub": "Neck side tilt — gentle tension only"},
            {"label": "30s", "sec": 30, "sub": "Shoulder or doorway chest — exhale into it"},
        ],
    },
    {
        "title": "Standing Lower Body Stretches",
        "badge": "3 MOVES • ~3 MIN",
        "badge_tone": "calm",
        "icon": "warmup",
        "cues": [
            "4. Overhead Side Reach (25s/side) — reach up and over, hips steady",
            "5. Standing Quad (30s/side) — hold wall for balance, pull heel back",
            "6. Wall Calf Stretch (35s/side) — back leg straight, press heel flat",
        ],
        "timers": [
            {"label": "30s", "sec": 30, "sub": "Hold steady — no bouncing"},
            {"label": "35s", "sec": 35, "sub": "Wall calf stretch — back heel flat"},
        ],
    },
    {
        "title": "Floor / Mat Spine & Hips",
        "badge": "3 MOVES • ~3 MIN",
        "badge_tone": "calm",
        "icon": "yoga_low_lunge",
        "cues": [
            "7. Cat-Cow Back (60s slow) — arch and round smoothly with breath",
            "8. Child's Pose (45s) — knees wide, hips back, arms long",
            "9. Kneeling Hip Flexor (30s/side) — pad back knee, shift gently forward",
        ],
        "timers": [
            {"label": "30s", "sec": 30, "sub": "Kneeling hip flexor — torso tall"},
            {"label": "45s", "sec": 45, "sub": "Child's Pose — relax shoulders"},
            {"label": "60s", "sec": 60, "sub": "Slow Cat-Cow with your breath"},
        ],
    },
    {
        "title": "Floor / Mat Hamstrings & Finish",
        "badge": "3 MOVES • ~3 MIN",
        "badge_tone": "calm",
        "icon": "yoga_child",
        "cues": [
            "10. Seated Hamstring (30s/side) — flat back, hinge gently toward shin",
            "11. Double Knee-to-Chest (40s) — lie back, hug both knees gently",
            "12. Seated Butterfly (40s) — soles together, sit tall, rise slowly",
        ],
        "timers": [
            {"label": "30s", "sec": 30, "sub": "Seated hamstring — flat back"},
            {"label": "40s", "sec": 40, "sub": "Knee-to-chest or Butterfly — rise slowly"},
        ],
    },
]


def _extract_sets_count(text: str, default: int = 3) -> int:
    m = re.search(r"(\d+)\s*[x×]\s*\d+", text, re.IGNORECASE)
    if m:
        val = int(m.group(1))
        if 1 <= val <= 8:
            return val
    return default


def _extract_reps_or_hold(text: str) -> tuple[int | None, int | None, bool, str]:
    """Parse patterns like '2x5/side', '3x45s', '4x12/arm', '3x15'.
    Returns (sets, count, is_seconds, suffix)."""
    m = re.search(
        r"(\d+)\s*[x×]\s*(\d+)\s*(s|sec|secs|seconds)?\s*(/\s*(?:side|arm|leg|each))?",
        text,
        re.IGNORECASE,
    )
    if not m:
        return None, None, False, ""
    sets = int(m.group(1))
    val = int(m.group(2))
    is_sec = bool(m.group(3))
    suf = (m.group(4) or "").replace(" ", "").upper()
    if not (1 <= sets <= 10):
        sets = 3
    return sets, val, is_sec, suf


def _extract_weight_label(text: str) -> str:
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(lb|lbs|kg)\b", text, re.IGNORECASE)
    if m:
        unit = "kg" if m.group(2).lower() == "kg" else "lb"
        return f"{m.group(1)} {unit}"
    return ""


def _extract_hold_seconds(text: str) -> int | None:
    m = re.search(r"[x×]\s*(\d+)\s*s(?:ec)?\b", text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def _fmt_rep_badge(raw: str, default_sets: int, default_reps: int, default_suf: str = "", rest: str = "60s REST") -> tuple[int, str]:
    sets, val, is_sec, suf = _extract_reps_or_hold(raw)
    n_sets = sets or default_sets
    n_val = val or default_reps
    use_suf = suf or default_suf
    if is_sec:
        lbl = f"{n_sets} × {n_val} SEC{(' ' + use_suf) if use_suf else ''}"
    else:
        lbl = f"{n_sets} × {n_val} REPS{(' ' + use_suf) if use_suf else ''}"
    return n_sets, f"{lbl} • {rest}" if rest else lbl


def _attach_meta(card: dict, row: dict, *, group_action: bool = False) -> dict:
    c = dict(card)
    c["time"] = row.get("time") or ""
    c["logged"] = bool(row.get("logged", False))
    c["planned_id"] = row.get("planned_id")
    c["raw_activity"] = (row.get("activity") or "").strip()
    c["duration_min"] = float(row.get("duration_min") or 5)
    c["group_member"] = group_action
    return c


def _build_cards_for_activity(row: dict) -> tuple[list[dict], dict | None]:
    """Return (cards, optional group_log_action) for one Lifeline row."""
    raw = (row.get("activity") or "").strip()
    low = raw.lower()
    dur = int(round(float(row.get("duration_min") or 5)))
    logged = bool(row.get("logged", False))

    if "yoga" in low and ("9-pose" in low or "strength" in low or "mobility" in low):
        cards = [_attach_meta(p, row, group_action=True) for p in YOGA_9_POSES]
        grp = {
            "label": f"Strength & Mobility Yoga ({dur} min)",
            "raw_activity": raw,
            "duration_min": float(row.get("duration_min") or 18),
            "planned_id": row.get("planned_id"),
            "logged": logged,
        }
        return cards, grp

    if "full-body stretching" in low or "12-stretch" in low:
        cards = [_attach_meta(b, row, group_action=True) for b in STRETCH_12_BLOCKS]
        grp = {
            "label": f"Full-Body Stretching ({dur} min)",
            "raw_activity": raw,
            "duration_min": float(row.get("duration_min") or 12),
            "planned_id": row.get("planned_id"),
            "logged": logged,
        }
        return cards, grp

    if "warm-up" in low or "warm up" in low or "warmup" in low:
        card = {
            "title": "Warm-Up Stretch",
            "badge": f"{dur} MIN • MOBILITY",
            "badge_tone": "calm",
            "icon": "warmup",
            "cues": [
                "Arm circles (forward & back), shoulder rolls, gentle neck tilts",
                "Easy torso twists & bodyweight squats to wake up hips and shoulders",
            ],
            "timers": [{"label": f"{dur}:00 Warm-Up", "sec": max(30, dur * 60), "sub": "Easy pace — wake up shoulders, chest & hips"}],
        }
    elif low == "stretching" or ("stretch" in low and "cooldown" not in low and "cool-down" not in low and "cool down" not in low):
        card = {
            "title": raw if raw.lower() != "stretching" else "Stretching",
            "badge": f"{dur} MIN • FLEXIBILITY",
            "badge_tone": "calm",
            "icon": "stretch_standing",
            "cues": [
                "Hold each stretch 25–30 seconds per side — gentle tension, never bounce",
                "Slow exhales into every hold: neck, shoulders, chest, hips, and hamstrings",
            ],
            "timers": [
                {"label": "30s / Side", "sec": 30, "sub": "Hold steady — relax into the stretch", "primary": True},
                {"label": f"{dur}:00 Stretch", "sec": max(30, dur * 60), "sub": "Full stretching block"},
            ],
        }
    elif "bird dog" in low or "birddog" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 8, "/SIDE", "45s REST")
        card = {
            "title": "Bird Dogs",
            "badge": badge,
            "badge_tone": "work",
            "icon": "bird_dog",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hands under shoulders, knees under hips — brace abs and keep back flat",
                "Extend opposite arm & leg slowly without rotating hips; pause 2s and switch",
            ],
            "timers": [{"label": "45s Rest", "sec": 45, "sub": "Reset spine and breathe steady"}],
        }
    elif "dead bug" in low or "deadbug" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/SIDE", "45s REST")
        card = {
            "title": "Dead Bugs",
            "badge": badge,
            "badge_tone": "work",
            "icon": "dead_bug",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Press lower back firmly into the mat — zero gap under your spine",
                "Lower opposite arm & leg slowly on an exhale, return with control",
            ],
            "timers": [{"label": "45s Rest", "sec": 45, "sub": "Relax hip flexors and breathe deep"}],
        }
    elif "side plank" in low:
        n_sets = _extract_sets_count(raw, 3)
        hold_s = _extract_hold_seconds(raw) or 30
        card = {
            "title": "Side Plank",
            "badge": f"{n_sets} × {hold_s} SEC / SIDE • 45s REST",
            "badge_tone": "work",
            "icon": "side_plank",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Elbow directly under shoulder, lift hips into a straight line head to heels",
                "Squeeze obliques and glutes — stack or stagger feet and breathe steady",
            ],
            "timers": [
                {"label": f"{hold_s}s / Side", "sec": hold_s, "sub": "Hips high — straight body line", "primary": True},
                {"label": "45s Rest", "sec": 45, "sub": "Switch sides fresh"},
            ],
        }
    elif "bicycle" in low or "crunch" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 15, "", "45s REST")
        card = {
            "title": "Bicycle Crunches" if "bicycle" in low else "Ab Crunches",
            "badge": badge,
            "badge_tone": "work",
            "icon": "bicycle_crunch",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Fingertips light behind ears — never pull on your neck",
                "Rotate shoulder toward opposite knee smoothly and keep lower back anchored",
            ],
            "timers": [{"label": "45s Rest", "sec": 45, "sub": "Relax abs and breathe deep"}],
        }
    elif "russian twist" in low or "torso twist" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 20, "", "45s REST")
        card = {
            "title": "Russian Twists",
            "badge": badge,
            "badge_tone": "work",
            "icon": "russian_twist",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Lean torso back ~45° with a tall spine (heels down or hovered)",
                "Rotate ribcage cleanly side to side — follow hands with your eyes",
            ],
            "timers": [{"label": "45s Rest", "sec": 45, "sub": "Sit tall and shake out core"}],
        }
    elif "leg raise" in low or "leg lift" in low or "flutter kick" in low or "hollow" in low or "v-up" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "45s REST")
        title = "Hollow Hold" if "hollow" in low else ("Flutter Kicks" if "flutter" in low else "Lying Leg Raises")
        hold_s = _extract_hold_seconds(raw)
        timers = [{"label": "45s Rest", "sec": 45, "sub": "Relax lower abs and breathe"}]
        if hold_s:
            timers.insert(0, {"label": f"{hold_s}s Hold", "sec": hold_s, "sub": "Press lower back into mat", "primary": True})
        card = {
            "title": title,
            "badge": badge,
            "badge_tone": "work",
            "icon": "leg_raise",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Keep lower back pressed flat into the mat — bend knees slightly if it arches",
                "Lower legs slowly under control on an inhale, exhale as you lift",
            ],
            "timers": timers,
        }
    elif "mountain climber" in low:
        n_sets = _extract_sets_count(raw, 3)
        hold_s = _extract_hold_seconds(raw) or 30
        card = {
            "title": "Mountain Climbers",
            "badge": f"{n_sets} × {hold_s} SEC • 45s REST",
            "badge_tone": "work",
            "icon": "mountain_climber",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hands stacked under shoulders in a firm high plank, hips level",
                "Drive knees toward chest briskly without bouncing your hips up",
            ],
            "timers": [
                {"label": f"{hold_s}s Work", "sec": hold_s, "sub": "Steady rhythm — brace your core", "primary": True},
                {"label": "45s Rest", "sec": 45, "sub": "Catch your breath"},
            ],
        }
    elif "superman" in low or "back extension" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "45s REST")
        card = {
            "title": "Superman Holds",
            "badge": badge,
            "badge_tone": "work",
            "icon": "superman",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Lie face down, eyes on the mat so your neck stays neutral",
                "Lift arms and legs smoothly a few inches, squeeze glutes & lower back, lower slow",
            ],
            "timers": [{"label": "45s Rest", "sec": 45, "sub": "Relax lower back into the mat"}],
        }
    elif "bridge" in low or "hip thrust" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 15, "", "45s REST")
        card = {
            "title": "Glute Bridges",
            "badge": badge,
            "badge_tone": "work",
            "icon": "yoga_bridge",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Lie on back with heels near glutes, drive through heels and squeeze glutes at top",
                "Brace abs so ribs stay down (don't hyperextend lower back) — exhale on lift",
            ],
            "timers": [{"label": "45s Rest", "sec": 45, "sub": "Relax hips and breathe steady"}],
        }
    elif "lunge" in low or "split squat" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/LEG", "60s REST")
        card = {
            "title": "Split Squats" if "split" in low else "Lunges",
            "badge": badge,
            "badge_tone": "work",
            "icon": "lunges",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Torso tall, front knee stacked over ankle, lower back knee with control",
                "Drive through front heel on an exhale to stand strong",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out legs and breathe steady"}],
        }
    elif "psvr2" in low or "vr cardio" in low or "beat saber" in low or "pistol whip" in low:
        card = {
            "title": "PSVR2 Cardio",
            "badge": f"{dur} MIN • CARDIO",
            "badge_tone": "work",
            "icon": "psvr2",
            "chips": ["Pistol Whip", "Beat Saber", "Synth Riders (Force)", "OhShape"],
            "cues": [
                "Pick your game — steady pace, clear play area before starting",
                "Sip water between tracks and keep breathing smooth",
            ],
            "timers": [
                {"label": f"{dur}:00 VR", "sec": max(60, dur * 60), "sub": "Steady effort — hydrate between songs", "primary": True},
                {"label": "30:00 VR", "sec": 1800, "sub": "Extended 30-min VR cardio session"},
            ],
        }
    elif "treadmill" in low or "brisk walk" in low or "walking" in low or low == "walk":
        card = {
            "title": "Treadmill Brisk Walk" if "treadmill" in low else "Brisk Walk",
            "badge": f"{dur} MIN • CARDIO",
            "badge_tone": "work",
            "icon": "treadmill",
            "cues": [
                "Tall posture, swing arms naturally, steady brisk pace or 2m fast / 1m easy",
                "Keep breathing smooth and water within reach",
            ],
            "timers": [
                {"label": f"{dur}:00 Walk", "sec": max(60, dur * 60), "sub": "Steady brisk pace", "primary": True},
                {"label": "2m Fast", "sec": 120, "sub": "Fast-walk interval — swing arms, breathe steady"},
                {"label": "1m Easy", "sec": 60, "sub": "Recovery pace — catch your breath"},
            ],
        }
    elif "halo" in low:
        n_sets = _extract_sets_count(raw, 3)
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Kettlebell Halos ({w_lbl})" if w_lbl else "Kettlebell Halos",
            "badge": f"{n_sets} × 8 EACH WAY • 60s REST",
            "badge_tone": "work",
            "icon": "kb_halo",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold bell upside-down by the horns at upper chest",
                "Circle tight around your head (8 left + 8 right) — ribs locked, head still",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out shoulders, breathe steady"}],
        }
    elif "plank" in low:
        n_sets = _extract_sets_count(raw, 3)
        hold_s = _extract_hold_seconds(raw) or 45
        card = {
            "title": "Forearm Plank",
            "badge": f"{n_sets} × {hold_s} SEC • 60s REST",
            "badge_tone": "work",
            "icon": "plank",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Elbows under shoulders, straight line head to heels, squeeze abs & glutes",
                f"Breathe steady for the full {hold_s}s — never hold your breath",
            ],
            "timers": [
                {"label": f"{hold_s}s Hold", "sec": hold_s, "sub": "Straight body line — breathe slow and steady", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Relax shoulders and catch your breath"},
            ],
        }
    elif "pushup" in low or "push-up" in low or "push up" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "60s REST")
        card = {
            "title": "Pushups",
            "badge": badge,
            "badge_tone": "work",
            "icon": "pushup",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Straight body line, elbows ~45° from ribs, chest low",
                "Exhale on every push (drop to knees on final set if form slips)",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out arms & chest"}],
        }
    elif "goblet" in low or ("squat" in low and "split" not in low):
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "60–90s REST")
        w_lbl = _extract_weight_label(raw)
        is_kb = "goblet" in low or "kettlebell" in low or bool(w_lbl)
        title = (f"Goblet Squat ({w_lbl})" if w_lbl else "Goblet Squat") if is_kb else "Bodyweight Squats"
        card = {
            "title": title,
            "badge": badge,
            "badge_tone": "work",
            "icon": "goblet_squat",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold weight tight to chest (or arms forward), flat back, heels planted" if is_kb else "Chest tall, flat back, heels planted, sit hips back and down",
                "Drive knees over toes and exhale as you stand up",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Walk it off and breathe steady"},
                {"label": "90s Rest", "sec": 90, "sub": "Full leg recovery before next set"},
            ],
        }
    elif "overhead press" in low or "shoulder press" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 8, "/ARM" if "kb" in low or "kettlebell" in low else "", "60–90s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Overhead Press ({w_lbl})" if w_lbl else "Overhead Press",
            "badge": badge,
            "badge_tone": "work",
            "icon": "overhead_press",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Brace abs, straight wrist, press straight up with bicep by ear",
                "Exhale on every press — keep ribs down and avoid leaning back",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Relax shoulders, switch sides fresh"},
                {"label": "90s Rest", "sec": 90, "sub": "Full recovery between heavy press sets"},
            ],
        }
    elif "tricep" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Overhead Tricep Ext ({w_lbl})" if w_lbl else "Overhead Tricep Ext",
            "badge": badge,
            "badge_tone": "work",
            "icon": "tricep_ext",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold weight overhead, keep elbows tucked near ears",
                "Lower slowly behind head and extend straight up on an exhale",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out triceps"}],
        }
    elif "situp" in low or "sit-up" in low or "sit up" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 15, "", "60s REST")
        card = {
            "title": "Situps",
            "badge": badge,
            "badge_tone": "work",
            "icon": "situp",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Knees bent on mat, hands across chest, controlled tempo",
                "Exhale smoothly as you curl up — no jerking your neck",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Relax core and breathe deep"}],
        }
    elif "row" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "/ARM", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Single-Arm Row ({w_lbl})" if w_lbl else "Single-Arm Row",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_row",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Brace free forearm on front thigh, flat back from head to hips",
                "Pull weight back toward your hip (not chest) and squeeze lats",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Stand tall and shake out grip"}],
        }
    elif "swing" in low:
        n_sets, badge = _fmt_rep_badge(raw, 4, 15, "", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Two-Hand KB Swings ({w_lbl})" if w_lbl else "Two-Hand KB Swings",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_swing",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hinge hips back (not a squat!), then snap glutes hard to float bell to chest",
                "Exhale sharp on every hip snap — set bell down with a flat spine",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Catch your breath between swing sets"}],
        }
    elif "curl" in low or "bicep" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "/ARM", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Bicep Curls ({w_lbl})" if w_lbl else "Bicep Curls",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_curl",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Stand tall, elbows pinned to your sides, no swinging torso",
                "Curl smoothly up on an exhale, lower under control",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Relax forearms and grip"}],
        }
    elif "suitcase" in low or "carry" in low:
        n_sets = _extract_sets_count(raw, 3)
        hold_s = _extract_hold_seconds(raw) or 40
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Suitcase Carry ({w_lbl})" if w_lbl else "Suitcase Carry",
            "badge": f"{n_sets} × {hold_s}s / SIDE • 60s REST",
            "badge_tone": "work",
            "icon": "suitcase_carry",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold weight in one hand, walk tall with shoulders dead level",
                "Brace obliques so you don't lean away from the weight — breathe steady",
            ],
            "timers": [
                {"label": f"{hold_s}s Carry", "sec": hold_s, "sub": "Walk tall — keep shoulders level", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Set weight down with flat back, shake out grip"},
            ],
        }
    elif "weight" in low or "dumbbell" in low or "barbell" in low or "lift" in low or "strength" in low:
        sets, val, is_sec, suf = _extract_reps_or_hold(raw)
        badge = _fmt_rep_badge(raw, sets, val, suf, "60s REST")[1] if sets and val else f"{dur} MIN • STRENGTH"
        card = {
            "title": raw or "Weight Lifting",
            "badge": badge,
            "badge_tone": "work",
            "icon": "weight_lifting",
            "sets": [f"Set {i}" for i in range(1, (sets or 3) + 1)] if sets else [],
            "cues": [
                "Brace your core, keep wrists stacked, control both the lift and lowering phase",
                "Exhale on effort and rest 60–90 seconds between working sets",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Recover between sets", "primary": True},
                {"label": f"{dur}:00 Block", "sec": max(30, dur * 60), "sub": raw},
            ],
        }
    elif "cooldown" in low or "cool-down" in low or "cool down" in low:
        card = {
            "title": "Cooldown Stretch",
            "badge": f"{dur} MIN TOTAL • RECOVERY",
            "badge_tone": "calm",
            "icon": "cooldown",
            "cues": [
                "Cross-Body Shoulder (30s/side) & Standing Quad or Calf (30s/side)",
                "Child's Pose on mat (45s) — slow deep exhales, rise slowly at the end",
            ],
            "timers": [
                {"label": "30s", "sec": 30, "sub": "Hold steady — gentle stretch only"},
                {"label": "45s", "sec": 45, "sub": "Child's Pose — breathe deep and unwind"},
                {"label": f"{dur}:00 Total", "sec": max(30, dur * 60), "sub": "Full cooldown stretch"},
            ],
        }
    elif "yoga" in low:
        card = {
            "title": raw or "Yoga Session",
            "badge": f"{dur} MIN • MOBILITY",
            "badge_tone": "calm",
            "icon": "yoga_downdog",
            "cues": [
                "Move slowly with your breath — steady inhale, long slow exhale",
                "Keep joints comfortable and never force a stretch past mild tension",
            ],
            "timers": [{"label": f"{dur}:00 Yoga", "sec": max(60, dur * 60), "sub": "Steady breath and smooth transitions", "primary": True}],
        }
    elif "meditation" in low or "stoic" in low or "zen" in low:
        card = {
            "title": "Zen / Stoic Meditation",
            "badge": f"{dur} MIN • BREATH & INTENTION",
            "badge_tone": "calm",
            "icon": "meditation",
            "is_meditation": True,
            "cues": [
                "Sit upright on mat or chair, shoulders dropped, eyes soft or closed",
                "Count slow breaths (4 sec in, 6 sec out) + set one calm intention",
            ],
            "timers": [
                {"label": f"{dur}:00 Meditate", "sec": max(60, dur * 60), "sub": "4s inhale, 6s exhale — steady calm focus", "primary": True},
                {"label": "8:00", "sec": 480, "sub": "Extended 8-minute meditation"},
            ],
        }
    else:
        # Unknown exercise: NEVER display a mismatched illustration!
        sets, val, is_sec, suf = _extract_reps_or_hold(raw)
        if sets and val:
            _, badge = _fmt_rep_badge(raw, sets, val, suf, "60s REST")
        else:
            badge = f"{dur} MIN"
        timers = []
        if is_sec and val:
            timers.append({"label": f"{val}s Hold", "sec": val, "sub": raw, "primary": True})
        timers.append({"label": f"{dur}:00 Timer", "sec": max(30, dur * 60), "sub": raw})
        timers.append({"label": "60s Rest", "sec": 60, "sub": "Rest between sets"})
        card = {
            "title": raw or "Workout Block",
            "badge": badge,
            "badge_tone": "work",
            "icon": None,
            "sets": [f"Set {i}" for i in range(1, sets + 1)] if sets else [],
            "cues": [
                "Controlled form throughout the full range of motion — exhale on effort",
                "Keep your core braced, pace yourself steadily, and stay hydrated",
            ],
            "timers": timers,
        }

    return [_attach_meta(card, row)], None


def _summarize_day_theme(rows: list[dict], weekday: int, default_split: dict | None = None) -> tuple[str, str, str]:
    joined = " ".join((r.get("activity") or "").lower() for r in rows)
    if "psvr2" in joined:
        return ("PSVR2 Cardio & Core", "PSVR2 + Core", "PSVR2 & Mat")
    if "treadmill" in joined:
        return ("Treadmill Cardio & Core", "Treadmill", "Treadmill & Mat")
    if "bird dog" in joined or "dead bug" in joined or "side plank" in joined or "bicycle" in joined or "russian twist" in joined or "leg raise" in joined:
        return ("Core Strength & Stability", "Core Workout", "Exercise Mat")
    if "yoga" in joined:
        return ("Recovery Yoga & Mobility", "Yoga", "Yoga Mat")
    if "full-body stretching" in joined or (joined and all(w in joined for w in ("stretch",)) and len(rows) <= 2):
        return ("Full-Body Stretching", "Stretching", "Yoga Mat")
    if "swing" in joined or "row" in joined:
        return ("Pull, Hinge & Back", "Pull & Back", "Weights & Mat")
    if "weight" in joined or "dumbbell" in joined or "barbell" in joined:
        return ("Strength & Conditioning", "Strength", "Weights & Mat")
    if "goblet" in joined or "overhead press" in joined or "pushup" in joined or "lunge" in joined:
        return ("Strength & Core", "Strength", "Mat / Bodyweight")
    split = default_split or STANDARD_SPLIT
    spec = split[weekday]
    return (spec["theme"], spec["short"], spec["equipment"])


def build_week_payload(conn, person: str, start_param: str | None, client_date_param: str | None) -> dict:
    import json as _json
    try:
        today = dt.date.fromisoformat(client_date_param) if client_date_param else dt.date.today()
    except ValueError:
        today = dt.date.today()

    try:
        ref = dt.date.fromisoformat(start_param) if start_param else today
    except ValueError:
        ref = today

    # Pick core-focused fallback split if user selected core focus in Setup/Coach
    default_split = STANDARD_SPLIT
    try:
        pr = conn.execute("SELECT prefs_json FROM person_prefs WHERE person=?", (person,)).fetchone()
        if pr and pr["prefs_json"]:
            pobj = _json.loads(pr["prefs_json"])
            if "core" in str(pobj.get("workout_focus") or "").lower():
                default_split = CORE_SPLIT
    except Exception:
        pass

    monday = ref - dt.timedelta(days=ref.weekday())
    sunday = monday + dt.timedelta(days=6)

    planned_map: dict[str, list[dict]] = {}
    logged_map: dict[str, list[dict]] = {}

    for r in conn.execute(
        "SELECT id, date, time, activity, duration_min, notes FROM planned_exercises "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, time, id",
        (person, monday.isoformat(), sunday.isoformat()),
    ).fetchall():
        d = dict(r)
        d["planned_id"] = d.pop("id")
        planned_map.setdefault(d["date"], []).append(d)

    for r in conn.execute(
        "SELECT id, date, activity, duration_min, calories_burned FROM exercise_entries "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, id",
        (person, monday.isoformat(), sunday.isoformat()),
    ).fetchall():
        d = dict(r)
        d["logged"] = True
        d["planned_id"] = None
        logged_map.setdefault(d["date"], []).append(d)

    days = []
    for offset in range(7):
        day_dt = monday + dt.timedelta(days=offset)
        iso = day_dt.isoformat()
        wd = day_dt.weekday()

        p_rows = planned_map.get(iso, [])
        l_rows = logged_map.get(iso, [])

        if l_rows and p_rows:
            rows = l_rows + p_rows
            source = "mixed"
        elif p_rows:
            rows = p_rows
            source = "planned"
        elif l_rows:
            rows = l_rows
            source = "logged"
        else:
            rows = [dict(x, planned_id=None, logged=False) for x in default_split[wd]["items"]]
            source = "split"

        cards: list[dict] = []
        group_actions: list[dict] = []
        for r in rows:
            built, grp = _build_cards_for_activity(r)
            cards.extend(built)
            if grp:
                group_actions.append(grp)
        for idx, card in enumerate(cards, start=1):
            card["num"] = idx

        total_min = int(round(sum(float(r.get("duration_min") or 0) for r in rows)))
        theme, short, equipment = _summarize_day_theme(rows, wd, default_split)

        days.append({
            "date": iso,
            "weekday_name": day_dt.strftime("%A"),
            "weekday_short": day_dt.strftime("%a"),
            "day_num": day_dt.day,
            "month_short": day_dt.strftime("%b"),
            "is_today": iso == today.isoformat(),
            "source": source,
            "theme": theme,
            "short": short,
            "equipment": equipment,
            "total_min": total_min,
            "card_count": len(cards),
            "group_actions": group_actions,
            "cards": cards,
        })

    return {
        "person": person,
        "today": today.isoformat(),
        "week_start": monday.isoformat(),
        "week_end": sunday.isoformat(),
        "prev_week": (monday - dt.timedelta(days=7)).isoformat(),
        "next_week": (monday + dt.timedelta(days=7)).isoformat(),
        "days": days,
    }
