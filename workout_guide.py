"""
Workout Visual Guide builder for Lifeline (weight-tracker).
Pure stdlib module imported by server.py to turn planned_exercises +
exercise_entries rows into rich illustrated cards with set trackers and timers.
"""

from __future__ import annotations

import datetime as dt
import re


# Default balanced 7-day home-workout split used as a
# fallback on future days that don't have planned or logged entries yet.
STANDARD_SPLIT: dict[int, dict] = {
    0: {  # Monday
        "theme": "Push, Legs & Triceps",
        "short": "Push & Legs",
        "equipment": "30 lb & 15 lb Kettlebells",
        "items": [
            {"time": "08:30", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "08:35", "activity": "Pushups (3x12)", "duration_min": 4},
            {"time": "08:39", "activity": "Kettlebell goblet squats 30 lb (3x12)", "duration_min": 5},
            {"time": "08:44", "activity": "Kettlebell overhead press 30 lb (3x8/arm)", "duration_min": 5},
            {"time": "08:49", "activity": "Kettlebell overhead tricep extension 15 lb (3x12)", "duration_min": 4},
            {"time": "08:53", "activity": "Situps (3x15)", "duration_min": 4},
            {"time": "08:57", "activity": "Cooldown stretch", "duration_min": 5},
            {"time": "09:02", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
        ],
    },
    1: {  # Tuesday
        "theme": "Recovery Yoga & Mindfulness",
        "short": "9-Pose Yoga",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "08:30", "activity": "Strength & Mobility Yoga (9-pose poster)", "duration_min": 18},
            {"time": "08:48", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
        ],
    },
    2: {  # Wednesday
        "theme": "Pull, Hinge & Biceps",
        "short": "Pull & Swings",
        "equipment": "30 lb & 15 lb Kettlebells",
        "items": [
            {"time": "08:30", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "08:35", "activity": "Kettlebell single-arm rows 30 lb (3x12/arm)", "duration_min": 5},
            {"time": "08:40", "activity": "Kettlebell swings 30 lb (4x15)", "duration_min": 5},
            {"time": "08:45", "activity": "Kettlebell bicep curls 15 lb (3x12/arm)", "duration_min": 4},
            {"time": "08:49", "activity": "Kettlebell halos 15 lb (3x8 each way)", "duration_min": 4},
            {"time": "08:53", "activity": "Plank (3x45s)", "duration_min": 4},
            {"time": "08:57", "activity": "Cooldown stretch", "duration_min": 5},
            {"time": "09:02", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
        ],
    },
    3: {  # Thursday
        "theme": "PSVR2 Cardio, Core & Mindfulness",
        "short": "PSVR2 + Core",
        "equipment": "PSVR2, 15 lb Kettlebell & Mat",
        "items": [
            {"time": "08:30", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "08:35", "activity": "PSVR2 Cardio (Pistol Whip, Beat Saber, Synth Riders Force Mode, or OhShape)", "duration_min": 25},
            {"time": "09:00", "activity": "Kettlebell halos 15 lb (3x8 each way)", "duration_min": 4},
            {"time": "09:04", "activity": "Plank (3x45s)", "duration_min": 4},
            {"time": "09:08", "activity": "Cooldown stretch", "duration_min": 5},
            {"time": "09:13", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
        ],
    },
    4: {  # Friday
        "theme": "Recovery Yoga & Mindfulness",
        "short": "9-Pose Yoga",
        "equipment": "Yoga Mat",
        "items": [
            {"time": "08:30", "activity": "Strength & Mobility Yoga (9-pose poster)", "duration_min": 18},
            {"time": "08:48", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
        ],
    },
    5: {  # Saturday
        "theme": "Push, Legs & Triceps",
        "short": "Push & Legs",
        "equipment": "30 lb & 15 lb Kettlebells",
        "items": [
            {"time": "08:30", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "08:35", "activity": "Pushups (3x12)", "duration_min": 4},
            {"time": "08:39", "activity": "Kettlebell goblet squats 30 lb (3x12)", "duration_min": 5},
            {"time": "08:44", "activity": "Kettlebell overhead press 30 lb (3x8/arm)", "duration_min": 5},
            {"time": "08:49", "activity": "Kettlebell overhead tricep extension 15 lb (3x12)", "duration_min": 4},
            {"time": "08:53", "activity": "Situps (3x15)", "duration_min": 4},
            {"time": "08:57", "activity": "Cooldown stretch", "duration_min": 5},
            {"time": "09:02", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
        ],
    },
    6: {  # Sunday
        "theme": "Treadmill Cardio & Core",
        "short": "Treadmill + Core",
        "equipment": "Flat Treadmill, 30 lb Kettlebell & Mat",
        "items": [
            {"time": "08:30", "activity": "Warm-up stretch", "duration_min": 5},
            {"time": "08:35", "activity": "Treadmill brisk walk (flat, steady or fast intervals)", "duration_min": 20},
            {"time": "08:55", "activity": "Kettlebell suitcase carry 30 lb (3x40s/side)", "duration_min": 4},
            {"time": "08:59", "activity": "Situps (3x15)", "duration_min": 4},
            {"time": "09:03", "activity": "Cooldown stretch", "duration_min": 5},
            {"time": "09:08", "activity": "Zen/Stoic Meditation (breath counting + Stoic intention)", "duration_min": 5},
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


def _extract_hold_seconds(text: str) -> int | None:
    m = re.search(r"[x×]\s*(\d+)\s*s\b", text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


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

    if "warm-up" in low or "warm up" in low or low == "stretching":
        card = {
            "title": "Warm-Up Stretch" if "warm" in low else "Stretching",
            "badge": f"{dur} MIN • MOBILITY",
            "badge_tone": "calm",
            "icon": "warmup",
            "cues": [
                "Arm circles (forward & back), shoulder rolls, gentle neck tilts",
                "Easy torso twists & bodyweight hip loosener before main work",
            ],
            "timers": [{"label": f"{dur}:00 Warm-Up", "sec": max(30, dur * 60), "sub": "Easy pace — wake up shoulders, chest & hips"}],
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
    elif "treadmill" in low:
        card = {
            "title": "Treadmill Brisk Walk (Flat)",
            "badge": f"{dur} MIN • NO INCLINE",
            "badge_tone": "work",
            "icon": "treadmill",
            "cues": [
                "Flat deck (no incline) — steady brisk pace or 2 min fast / 1 min easy intervals",
                "Tall posture, swing arms naturally, keep water within reach",
            ],
            "timers": [
                {"label": f"{dur}:00 Walk", "sec": max(60, dur * 60), "sub": "Flat treadmill — steady brisk pace", "primary": True},
                {"label": "2m Fast", "sec": 120, "sub": "Fast-walk interval — swing arms, breathe steady"},
                {"label": "1m Easy", "sec": 60, "sub": "Recovery pace — catch your breath"},
            ],
        }
    elif "halo" in low:
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "Kettlebell Halos (15 lb)",
            "badge": f"{n_sets} × 8 EACH WAY • 60s REST",
            "badge_tone": "work",
            "icon": "kb_halo",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold 15 lb bell upside-down by the horns at upper chest",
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
    elif "pushup" in low or "push-up" in low:
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "Pushups",
            "badge": f"{n_sets} × 12 REPS • 60s REST",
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
        n_sets = _extract_sets_count(raw, 3)
        weight_lbl = "30 lb" if "30" in low else ("15 lb" if "15" in low else "30 lb")
        title = f"Goblet Squat ({weight_lbl})" if "goblet" in low or "kettlebell" in low else "Bodyweight Squats"
        card = {
            "title": title,
            "badge": f"{n_sets} × 12 REPS • 60–90s REST",
            "badge_tone": "work",
            "icon": "goblet_squat",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                f"Hold {weight_lbl} bell tight to chest, flat back, heels planted",
                "Drive knees over toes and exhale as you stand up",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Walk it off and breathe steady"},
                {"label": "90s Rest", "sec": 90, "sub": "Full leg recovery before next set"},
            ],
        }
    elif "overhead press" in low:
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "Overhead Press (30 lb)",
            "badge": f"{n_sets} × 8 / ARM • 60–90s REST",
            "badge_tone": "work",
            "icon": "overhead_press",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Brace abs, straight wrist, press straight up with bicep by ear",
                "Exhale on every press — drop to 15 lb if shoulder feels tight",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Relax shoulders, switch sides fresh"},
                {"label": "90s Rest", "sec": 90, "sub": "Full recovery between heavy press sets"},
            ],
        }
    elif "tricep" in low:
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "Overhead Tricep Ext (15 lb)",
            "badge": f"{n_sets} × 12 REPS • 60s REST",
            "badge_tone": "work",
            "icon": "tricep_ext",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold 15 lb bell by the horns overhead, elbows tucked near ears",
                "Lower slowly behind head and extend straight up on an exhale",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out triceps"}],
        }
    elif "situp" in low or "sit-up" in low:
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "Situps",
            "badge": f"{n_sets} × 15 REPS • 60s REST",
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
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "Single-Arm KB Row (30 lb)",
            "badge": f"{n_sets} × 12 / ARM • 60s REST",
            "badge_tone": "work",
            "icon": "kb_row",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Brace free forearm on front thigh, flat back from head to hips",
                "Pull 30 lb bell back toward your hip (not chest) and squeeze lats",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Stand tall and shake out grip"}],
        }
    elif "swing" in low:
        n_sets = _extract_sets_count(raw, 4)
        card = {
            "title": "Two-Hand KB Swings (30 lb)",
            "badge": f"{n_sets} × 15 REPS • 60s REST",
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
        n_sets = _extract_sets_count(raw, 3)
        card = {
            "title": "KB Bicep Curls (15 lb)",
            "badge": f"{n_sets} × 12 / ARM • 60s REST",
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
        card = {
            "title": "KB Suitcase Carry (30 lb)",
            "badge": f"{n_sets} × {hold_s}s / SIDE • 60s REST",
            "badge_tone": "work",
            "icon": "suitcase_carry",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hold 30 lb bell in one hand, walk tall with shoulders dead level",
                "Brace obliques so you don't lean away from the weight — breathe steady",
            ],
            "timers": [
                {"label": f"{hold_s}s Carry", "sec": hold_s, "sub": "Walk tall — keep shoulders level", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Set bell down with flat back, shake out grip"},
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
    elif "meditation" in low or "stoic" in low or "zen" in low:
        card = {
            "title": "Zen / Stoic Meditation",
            "badge": f"{dur} MIN • BREATH & INTENTION",
            "badge_tone": "calm",
            "icon": "meditation",
            "is_meditation": True,
            "cues": [
                "Sit upright on mat or chair, shoulders dropped, eyes soft or closed",
                "Count slow breaths (4 sec in, 6 sec out) + set one Stoic intention",
            ],
            "timers": [
                {"label": f"{dur}:00 Meditate", "sec": max(60, dur * 60), "sub": "4s inhale, 6s exhale — steady calm focus", "primary": True},
                {"label": "8:00", "sec": 480, "sub": "Extended 8-minute meditation"},
            ],
        }
    else:
        card = {
            "title": raw or "Workout Block",
            "badge": f"{dur} MIN",
            "badge_tone": "work",
            "icon": "warmup",
            "cues": [
                "Controlled form, exhale on effort, never hold your breath",
                "Stay hydrated and pace yourself cleanly",
            ],
            "timers": [
                {"label": f"{dur}:00 Timer", "sec": max(30, dur * 60), "sub": raw},
                {"label": "60s Rest", "sec": 60, "sub": "Rest between sets"},
            ],
        }

    return [_attach_meta(card, row)], None


def _summarize_day_theme(rows: list[dict], weekday: int) -> tuple[str, str, str]:
    joined = " ".join((r.get("activity") or "").lower() for r in rows)
    if "psvr2" in joined:
        return ("PSVR2 Cardio, Core & Mindfulness", "PSVR2 + Core", "PSVR2, 15 lb Kettlebell & Mat")
    if "treadmill" in joined:
        return ("Treadmill Cardio & Core", "Treadmill + Core", "Flat Treadmill, 30 lb Kettlebell & Mat")
    if "yoga" in joined:
        return ("Recovery Yoga & Mindfulness", "9-Pose Yoga", "Yoga Mat")
    if "full-body stretching" in joined:
        return ("Full-Body Stretching", "Stretching", "Yoga Mat")
    if "swing" in joined or "row" in joined:
        return ("Pull, Hinge & Biceps", "Pull & Swings", "30 lb & 15 lb Kettlebells & Mat")
    if "goblet" in joined or "overhead press" in joined or "pushup" in joined:
        return ("Push, Legs & Triceps", "Push & Legs", "30 lb & 15 lb Kettlebells & Mat")
    spec = STANDARD_SPLIT[weekday]
    return (spec["theme"], spec["short"], spec["equipment"])


def build_week_payload(conn, person: str, start_param: str | None, client_date_param: str | None) -> dict:
    try:
        today = dt.date.fromisoformat(client_date_param) if client_date_param else dt.date.today()
    except ValueError:
        today = dt.date.today()

    try:
        ref = dt.date.fromisoformat(start_param) if start_param else today
    except ValueError:
        ref = today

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
            rows = [dict(x, planned_id=None, logged=False) for x in STANDARD_SPLIT[wd]["items"]]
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
        theme, short, equipment = _summarize_day_theme(rows, wd)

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
