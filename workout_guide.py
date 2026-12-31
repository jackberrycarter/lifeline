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

WARMUP_STRETCH_STEPS = [
    {
        "title": "Neck Rotations",
        "hold": "30 SEC • 15s EACH WAY",
        "icon": "warmup_neck_rotations",
        "checks": ["Clockwise 15s", "Counter-clockwise 15s"],
        "cues": [
            "Stand tall with hands on hips, shoulders dropped away from your ears.",
            "Trace slow, gentle circles with your chin — no rushing or crunching your neck back.",
            "Do 15 seconds clockwise, then 15 seconds counter-clockwise.",
        ],
        "timers": [
            {"label": "15s / Way", "sec": 15, "sub": "Neck rotations — smooth slow circles"},
        ],
    },
    {
        "title": "Shoulder Rolls",
        "hold": "30 SEC • 15s EACH WAY",
        "icon": "warmup_shoulder_rolls",
        "checks": ["Backward 15s", "Forward 15s"],
        "cues": [
            "Arms relaxed heavy at your sides, stand tall with chest open.",
            "Shrug shoulders high, roll them all the way back and down for 15 seconds.",
            "Reverse and roll big circles forward for 15 seconds.",
        ],
        "timers": [
            {"label": "15s / Way", "sec": 15, "sub": "Shoulder rolls — big smooth circles"},
        ],
    },
    {
        "title": "Arm Circles (Forward & Back)",
        "hold": "40 SEC • 20s EACH WAY",
        "icon": "warmup_arm_circles",
        "checks": ["Forward 20s", "Backward 20s"],
        "cues": [
            "Extend both arms straight out to your sides at shoulder height.",
            "Start with small crisp forward circles and gradually widen for 20 seconds.",
            "Reverse into big backward circles for 20 seconds.",
        ],
        "timers": [
            {"label": "20s / Way", "sec": 20, "sub": "Arm circles — 20s forward, 20s back"},
        ],
    },
    {
        "title": "Standing Torso Twists",
        "hold": "40 SEC • CONTINUOUS",
        "icon": "warmup_torso_twists",
        "checks": ["Done 40s"],
        "cues": [
            "Feet shoulder-width apart, knees soft, elbows bent up at chest height.",
            "Rotate your upper body smoothly side to side while letting your eyes follow.",
            "Keep the motion loose and rhythmic — exhale gently as you twist.",
        ],
        "timers": [
            {"label": "40s Twist", "sec": 40, "sub": "Smooth side-to-side trunk rotations"},
        ],
    },
    {
        "title": "Hip Circles",
        "hold": "40 SEC • 20s EACH WAY",
        "icon": "warmup_hip_circles",
        "checks": ["Clockwise 20s", "Counter-clockwise 20s"],
        "cues": [
            "Feet wider than shoulder-width, hands planted firmly on your hips.",
            "Draw big, smooth circles with your hips — forward, side, back, side.",
            "20 seconds clockwise, then 20 seconds counter-clockwise.",
        ],
        "timers": [
            {"label": "20s / Way", "sec": 20, "sub": "Hip circles — wide smooth circles"},
        ],
    },
    {
        "title": "Knee Circles",
        "hold": "30 SEC • 15s EACH WAY",
        "icon": "warmup_knee_circles",
        "checks": ["Clockwise 15s", "Counter-clockwise 15s"],
        "cues": [
            "Feet close together, knees slightly bent, hands resting lightly on kneecaps.",
            "Draw gentle small circles with both knees together — no pressure, just oil the joints.",
            "15 seconds one direction, then 15 seconds the other.",
        ],
        "timers": [
            {"label": "15s / Way", "sec": 15, "sub": "Knee circles — gentle joint warm-up"},
        ],
    },
    {
        "title": "Ankle Rotations",
        "hold": "40 SEC • 20s / FOOT",
        "icon": "warmup_ankle_rotations",
        "checks": ["Right 20s", "Left 20s"],
        "cues": [
            "Hands on hips, shift weight onto one leg and touch the opposite toe lightly to the floor.",
            "Roll the ankle in full circles — 10s clockwise, 10s counter-clockwise.",
            "Switch feet and repeat.",
        ],
        "timers": [
            {"label": "20s / Foot", "sec": 20, "sub": "Ankle rotations — both directions per foot"},
        ],
    },
]

COOLDOWN_STRETCH_STEPS = [
    {
        "title": "Neck Side Tilt",
        "hold": "25 SEC / SIDE",
        "icon": "stretch_neck_tilt",
        "checks": ["Left 25s", "Right 25s"],
        "cues": [
            "Stand tall, shoulders dropped away from ears.",
            "Tilt one ear gently toward your shoulder — no pulling or yanking.",
            "Breathe slow for 25 seconds, switch sides.",
        ],
        "timers": [
            {"label": "25s / Side", "sec": 25, "sub": "Neck side tilt — gentle weight only"},
        ],
    },
    {
        "title": "Cross-Body Shoulder Stretch",
        "hold": "30 SEC / SIDE",
        "icon": "stretch_shoulder",
        "checks": ["Left 30s", "Right 30s"],
        "cues": [
            "Bring one straight arm across your chest at shoulder height.",
            "Hook opposite forearm just above or below the elbow and draw in gently.",
            "Keep the shoulder dropped down, breathe 30 seconds, switch sides.",
        ],
        "timers": [
            {"label": "30s / Side", "sec": 30, "sub": "Cross-body shoulder — breathe easy"},
        ],
    },
    {
        "title": "Chest & Front-Shoulder Opener",
        "hold": "30 SEC HOLD",
        "icon": "stretch_doorway_chest",
        "checks": ["Done 30s"],
        "cues": [
            "Use a doorway or clasp hands behind your lower back and open your chest.",
            "Lean gently forward until you feel a mild stretch across your pecs.",
            "Hold steady for 30 seconds with slow exhales.",
        ],
        "timers": [
            {"label": "30s Hold", "sec": 30, "sub": "Open chest, keep ribs softly down"},
        ],
    },
    {
        "title": "Standing Side Reach",
        "hold": "25 SEC / SIDE",
        "icon": "stretch_side_reach",
        "checks": ["Left 25s", "Right 25s"],
        "cues": [
            "Reach one arm overhead and arc cleanly to the opposite side.",
            "Keep hips level and breathe into your open ribcage.",
            "Hold 25 seconds per side.",
        ],
        "timers": [
            {"label": "25s / Side", "sec": 25, "sub": "Side reach — lengthen lats & obliques"},
        ],
    },
    {
        "title": "Standing Quad Stretch",
        "hold": "30 SEC / SIDE",
        "icon": "stretch_quad",
        "checks": ["Left 30s", "Right 30s"],
        "cues": [
            "Hand on wall or chair for balance, grab one ankle behind you.",
            "Keep knees close together and gently tuck your pelvis.",
            "Hold 30 seconds per leg.",
        ],
        "timers": [
            {"label": "30s / Side", "sec": 30, "sub": "Quad stretch — knees together, stand tall"},
        ],
    },
    {
        "title": "Standing Hamstring Stretch",
        "hold": "30 SEC / SIDE",
        "icon": "stretch_hamstring",
        "checks": ["Left 30s", "Right 30s"],
        "cues": [
            "Extend one heel forward with toes pulled up, slight bend in standing knee.",
            "Hinge flat-backed from the hips until you feel mild hamstring tension.",
            "Hold 30 seconds per side.",
        ],
        "timers": [
            {"label": "30s / Side", "sec": 30, "sub": "Hamstring — flat back hinge"},
        ],
    },
    {
        "title": "Standing Calf & Achilles Stretch",
        "hold": "30 SEC / SIDE",
        "icon": "stretch_calf",
        "checks": ["Left 30s", "Right 30s"],
        "cues": [
            "Step one foot back with heel planted flat on the floor, toes pointing straight ahead.",
            "Lean forward slightly until you feel a comfortable calf stretch.",
            "Hold 30 seconds per side.",
        ],
        "timers": [
            {"label": "30s / Side", "sec": 30, "sub": "Calf stretch — keep back heel flat"},
        ],
    },
    {
        "title": "Child's Pose Decompression",
        "hold": "45 SEC HOLD",
        "icon": "stretch_childs_pose",
        "checks": ["Done 45s"],
        "cues": [
            "Kneel on the mat, sit hips back toward heels, reach arms long overhead.",
            "Let your forehead rest easy and breathe deeply into your lower back.",
            "Stand up slowly when done.",
        ],
        "timers": [
            {"label": "45s Hold", "sec": 45, "sub": "Full spine & hip release — stand up slowly"},
        ],
    },
]

STRETCH_12_POSES = [
    {
        "title": "Neck Side Tilt",
        "badge": "25 SEC / SIDE • STANDING",
        "badge_tone": "calm",
        "icon": "stretch_neck_tilt",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Stand tall with feet hip-width apart and drop both shoulders away from your ears.",
            "Gently tilt one ear toward your shoulder and let the opposite arm hang heavy (light hand weight only — never pull).",
            "Hold 25 seconds breathing smooth, return slowly to center, and switch sides.",
        ],
        "timers": [{"label": "25s / Side", "sec": 25, "sub": "Neck side tilt — gentle tension only"}],
    },
    {
        "title": "Cross-Body Shoulder Stretch",
        "badge": "30 SEC / SIDE • STANDING",
        "badge_tone": "calm",
        "icon": "stretch_shoulder",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Stand tall and bring one straight arm across your chest at shoulder height.",
            "Hook your other forearm above or below the elbow (not on the joint) and gently pull it closer across your chest.",
            "Keep the stretching shoulder dropped down, breathe steady for 30 seconds, then switch arms.",
        ],
        "timers": [{"label": "30s / Side", "sec": 30, "sub": "Cross-body shoulder — keep shoulder down"}],
    },
    {
        "title": "Doorway Chest Stretch",
        "badge": "30 SEC HOLD • STANDING",
        "badge_tone": "calm",
        "icon": "stretch_doorway_chest",
        "cues": [
            "Stand in an open doorway with both forearms flat against the frame and elbows bent at 90 degrees.",
            "Step one foot slightly forward and lean your chest gently through the frame until you feel an open stretch across your chest.",
            "Keep your lower back neutral and exhale steadily for 30 seconds.",
        ],
        "timers": [{"label": "30s Hold", "sec": 30, "sub": "Doorway chest — lean gently forward"}],
    },
    {
        "title": "Overhead Side Reach",
        "badge": "25 SEC / SIDE • STANDING",
        "badge_tone": "calm",
        "icon": "stretch_side_reach",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Stand feet shoulder-width apart, reach one arm straight overhead, and rest your other hand on your hip.",
            "Keep hips centered and lean smoothly to the opposite side to lengthen your ribs and lat.",
            "Hold 25 seconds with calm breaths, stand tall, then switch sides.",
        ],
        "timers": [{"label": "25s / Side", "sec": 25, "sub": "Overhead side reach — keep hips steady"}],
    },
    {
        "title": "Standing Quad Stretch",
        "badge": "30 SEC / SIDE • STANDING",
        "badge_tone": "calm",
        "icon": "stretch_quad",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Stand next to a wall or counter and place one hand flat on it for steady balance.",
            "Bend your opposite knee, grab the top of your foot or ankle, and gently pull your heel toward your glute.",
            "Keep knees close together and chest tall without arching your lower back — 30 seconds per side.",
        ],
        "timers": [{"label": "30s / Side", "sec": 30, "sub": "Standing quad — hold wall for balance"}],
    },
    {
        "title": "Wall Calf Stretch",
        "badge": "35 SEC / SIDE • STANDING",
        "badge_tone": "calm",
        "icon": "stretch_calf",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Face a wall at arm's length with both palms flat at chest height and step one foot back.",
            "Keep the back leg straight, toes pointed forward, and press the back heel firmly flat into the floor.",
            "Bend your front knee gently toward the wall — hold 35 seconds with no bouncing, then switch legs.",
        ],
        "timers": [{"label": "35s / Side", "sec": 35, "sub": "Wall calf stretch — back heel flat"}],
    },
    {
        "title": "Cat-Cow Back Mobility",
        "badge": "60 SEC • SLOW MAT FLOW",
        "badge_tone": "calm",
        "icon": "stretch_cat_cow",
        "cues": [
            "Start on hands and knees on your mat with wrists under shoulders and knees under hips.",
            "Inhale as you gently drop your belly and lift your chest/tailbone (Cow); exhale as you round your spine up toward the ceiling and tuck your chin (Cat).",
            "Move smoothly back and forth with your breath for a full 60 seconds — never rush.",
        ],
        "timers": [{"label": "60s Slow Flow", "sec": 60, "sub": "Cat-Cow — move smoothly with your breath"}],
    },
    {
        "title": "Child's Pose",
        "badge": "45–60 SEC • MAT",
        "badge_tone": "calm",
        "icon": "stretch_childs_pose",
        "cues": [
            "Kneel on your mat with knees spread comfortably wide and big toes touching, then sink hips back toward your heels.",
            "Reach both arms straight out in front on the mat and let your forehead and shoulders relax down.",
            "Take slow, deep belly breaths for 45–60 seconds.",
        ],
        "timers": [
            {"label": "45s Hold", "sec": 45, "sub": "Child's Pose — relax shoulders & lower back"},
            {"label": "60s Hold", "sec": 60, "sub": "Extended Child's Pose — deep exhales"},
        ],
    },
    {
        "title": "Kneeling Hip Flexor Stretch",
        "badge": "30 SEC / SIDE • MAT",
        "badge_tone": "calm",
        "icon": "stretch_hip_flexor",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Kneel with your back knee padded on a folded mat or towel and plant your front foot flat with knee over ankle.",
            "Keep your torso tall, lightly brace your abs, and gently shift your hips forward until you feel a clean stretch at the front of your back hip.",
            "Hold 30 seconds breathing smooth, then slowly switch legs.",
        ],
        "timers": [{"label": "30s / Side", "sec": 30, "sub": "Kneeling hip flexor — pad back knee, torso tall"}],
    },
    {
        "title": "Seated Hamstring Stretch",
        "badge": "30 SEC / SIDE • MAT",
        "badge_tone": "calm",
        "icon": "stretch_hamstring",
        "sets": ["Left Side", "Right Side"],
        "cues": [
            "Sit upright on your mat with one leg extended straight out and the other foot tucked lightly against your inner thigh (or both legs straight with soft knees).",
            "Keep your back flat and hinge forward from your hips, sliding your hands toward your shin or ankle until you feel mild hamstring tension.",
            "Never round your back or bounce — hold 30 seconds breathing steadily, then switch legs.",
        ],
        "timers": [{"label": "30s / Side", "sec": 30, "sub": "Seated hamstring — flat back, hinge from hips"}],
    },
    {
        "title": "Double Knee-to-Chest",
        "badge": "40 SEC HOLD • MAT",
        "badge_tone": "calm",
        "icon": "stretch_knee_chest",
        "cues": [
            "Lie flat on your back on the mat and bring both knees slowly up toward your chest.",
            "Wrap your hands gently around your shins or behind your thighs and draw your knees in until your lower back melts into the mat.",
            "Keep your head and shoulders relaxed on the floor and take slow exhales for 40 seconds.",
        ],
        "timers": [{"label": "40s Hold", "sec": 40, "sub": "Double knee-to-chest — let lower back relax"}],
    },
    {
        "title": "Seated Butterfly Stretch",
        "badge": "40 SEC • RISE SLOWLY",
        "badge_tone": "calm",
        "icon": "stretch_butterfly",
        "cues": [
            "Sit tall on your mat, bring the soles of your feet together, and let your knees drop comfortably out to the sides.",
            "Hold your ankles or feet lightly, lengthen your spine upward, and hinge slightly forward only if you want a deeper inner-thigh stretch.",
            "Breathe slow for 40 seconds — pause sitting upright for 10 seconds before standing slowly off the mat.",
        ],
        "timers": [{"label": "40s Finish", "sec": 40, "sub": "Seated butterfly — sit tall, rise slowly at end"}],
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

    if "full-body stretching" in low or "12-stretch" in low or (low in ("stretching", "stretch") and dur >= 10):
        cards = [_attach_meta(b, row, group_action=True) for b in STRETCH_12_POSES]
        grp = {
            "label": f"Full-Body Stretching ({dur} min • 12 Stretches)",
            "raw_activity": raw,
            "duration_min": float(row.get("duration_min") or 12),
            "planned_id": row.get("planned_id"),
            "logged": logged,
        }
        return cards, grp

    if "warm-up" in low or "warm up" in low or "warmup" in low:
        card = {
            "title": "Warm-Up Stretch",
            "badge": f"{dur} MIN • 7 HEAD-TO-TOE JOINTS",
            "badge_tone": "calm",
            "icon": "warmup",
            "full_width": True,
            "subtitle": "Move smoothly through all 6 dynamic stretches in order to wake up your neck, shoulders, torso, hips, and knees — never bounce or force a joint.",
            "substeps": WARMUP_STRETCH_STEPS,
            "timers": [{"label": f"{dur}:00 Full Warm-Up", "sec": max(30, dur * 60), "sub": "Complete all 6 warm-up stretches at a smooth, easy pace"}],
        }
    elif low == "stretching" or ("stretch" in low and "cooldown" not in low and "cool-down" not in low and "cool down" not in low):
        card = {
            "title": raw if raw.lower() != "stretching" else "Guided Stretching",
            "badge": f"{dur} MIN • 8 HEAD-TO-TOE STRETCHES",
            "badge_tone": "calm",
            "icon": "stretch_standing",
            "full_width": True,
            "subtitle": "Hold each stretch steady at mild, comfortable tension — exhale slowly into every hold, never bounce, and stand up slowly after Child's Pose.",
            "substeps": COOLDOWN_STRETCH_STEPS,
            "timers": [
                {"label": f"{dur}:00 Full Stretch", "sec": max(30, dur * 60), "sub": "Complete all 5 guided stretches with slow exhales"},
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
        w_lbl = _extract_weight_label(raw)
        is_kb = "kb" in low or "kettlebell" in low or "weighted" in low or bool(w_lbl)
        card = {
            "title": (f"Kettlebell Russian Twists ({w_lbl})" if w_lbl else "Kettlebell Russian Twists") if is_kb else "Russian Twists",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_russian_twist" if is_kb else "russian_twist",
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
    elif "bulgarian" in low or "split squat" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/LEG", "60–90s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Bulgarian Split Squat ({w_lbl})" if w_lbl else "Bulgarian Split Squat",
            "badge": badge,
            "badge_tone": "work",
            "icon": "bulgarian_split_squat",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Rest rear laces on a low bench, torso tall, front knee tracking over ankle",
                "Lower back knee under control and drive through front heel on an exhale",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Shake out quads and switch legs fresh"},
                {"label": "90s Rest", "sec": 90, "sub": "Full leg recovery before next set"},
            ],
        }
    elif "lunge" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/LEG", "60s REST")
        w_lbl = _extract_weight_label(raw)
        is_kb = "kb" in low or "kettlebell" in low or "goblet" in low or bool(w_lbl)
        card = {
            "title": (f"Kettlebell Lunges ({w_lbl})" if w_lbl else "Kettlebell Lunges") if is_kb else "Lunges",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_lunge" if is_kb else "lunges",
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
    elif "side bend" in low and "band" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "/side", "45s REST")
        card = {
            "title": "Band Oblique Side Bends",
            "badge": badge,
            "badge_tone": "work",
            "icon": "band_side_bend",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Step on the loop band with one foot, hold the top end down by your thigh",
                "Keep hips square and lean slowly away from the band — squeeze back up tall",
            ],
            "timers": [
                {"label": "45s Rest", "sec": 45, "sub": "Switch sides cleanly between sets", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Full core recovery"},
            ],
        }
    elif "bent-over row" in low and "band" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 15, "", "45s REST")
        card = {
            "title": "Band Bent-Over Rows",
            "badge": badge,
            "badge_tone": "work",
            "icon": "band_row",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Stand on the middle of the loop band with both feet, flat back hinged ~45°",
                "Pull elbows back toward your hips, squeeze shoulder blades 1 sec, lower slow",
            ],
            "timers": [
                {"label": "45s Rest", "sec": 45, "sub": "Stand up and shake out your back", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Full recovery between sets"},
            ],
        }
    elif "pull-apart" in low or "pull apart" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 15, "", "45s REST")
        card = {
            "title": "Band Pull-Aparts",
            "badge": badge,
            "badge_tone": "work",
            "icon": "band_pull_apart",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Arms straight at shoulder height, pull band wide until it kisses your chest",
                "Squeeze shoulder blades together, pause 1 sec, control the return — no shrugging",
            ],
            "timers": [
                {"label": "45s Rest", "sec": 45, "sub": "Keep shoulders relaxed between sets", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Extra recovery if upper back burns"},
            ],
        }
    elif "pass-through" in low or "pass through" in low or "dislocate" in low:
        n_sets, badge = _fmt_rep_badge(raw, 2, 12, "", "30s REST")
        card = {
            "title": "Band Shoulder Pass-Throughs",
            "badge": badge,
            "badge_tone": "calm",
            "icon": "band_pass_through",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Wide grip on the long loop band, arms straight, ribs tucked down",
                "Arc smoothly up and over your head to gentle tension — never force through pain",
            ],
            "timers": [
                {"label": "30s Rest", "sec": 30, "sub": "Shake out shoulders between sets", "primary": True},
                {"label": "60s Flow", "sec": 60, "sub": "Slow, controlled mobility pace"},
            ],
        }
    elif "band" in low and "chest press" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 15, "", "60s REST")
        card = {
            "title": "Standing Band Chest Press",
            "badge": badge,
            "badge_tone": "work",
            "icon": "band_chest_press",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Loop band behind your upper back under your armpits in a split stance",
                "Press straight forward at chest height, squeeze pecs, control back under tension",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Shake out arms and chest", "primary": True},
                {"label": "90s Rest", "sec": 90, "sub": "Full recovery between sets"},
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
    elif "decline" in low and ("pushup" in low or "push-up" in low or "push up" in low):
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "", "60s REST")
        card = {
            "title": "Decline Pushups",
            "badge": badge,
            "badge_tone": "work",
            "icon": "decline_pushup",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Elevate feet on a sturdy low bench, hands stacked under shoulders, rigid core",
                "Lower chest under control with elbows ~45° and exhale strong on the press",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out upper chest & shoulders"}],
        }
    elif ("diamond" in low or "close-grip" in low or "close grip" in low) and ("pushup" in low or "push-up" in low or "push up" in low):
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "", "60s REST")
        card = {
            "title": "Diamond Pushups",
            "badge": badge,
            "badge_tone": "work",
            "icon": "diamond_pushup",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Thumbs and index fingers together under center of chest, rigid plank line",
                "Keep elbows tucked close to your ribs and exhale smoothly on the press",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out triceps and wrists"}],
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
    elif "single-leg rdl" in low or "single leg rdl" in low or "romanian deadlift" in low or re.search(r"\brdl\b", low):
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/LEG", "60–90s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Single-Leg RDL ({w_lbl})" if w_lbl else "Single-Leg RDL",
            "badge": badge,
            "badge_tone": "work",
            "icon": "single_leg_rdl",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Soften standing knee slightly, hinge hips straight back with flat neutral spine",
                "Keep hips square to the floor and drive through standing heel to stand tall",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Shake out hamstrings and switch legs fresh"},
                {"label": "90s Rest", "sec": 90, "sub": "Full posterior-chain recovery"},
            ],
        }
    elif "clean" in low and "press" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 8, "/ARM", "60–90s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Kettlebell Clean & Press ({w_lbl})" if w_lbl else "Kettlebell Clean & Press",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_clean_press",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Zip bell smoothly into a tight front rack (straight wrist, elbow tucked to ribs)",
                "Brace abs & glutes, press straight overhead to lockout, lower back to rack under control",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Catch breath and switch arms fresh"},
                {"label": "90s Rest", "sec": 90, "sub": "Full recovery between heavy sets"},
            ],
        }
    elif "floor press" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/ARM", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Kettlebell Floor Press ({w_lbl})" if w_lbl else "Kettlebell Floor Press",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_floor_press",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Lie on back with knees bent, upper arm angled ~45° from ribs, straight wrist",
                "Press smoothly to lockout over chest, tap triceps softly to floor — no bouncing",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Switch sides cleanly and breathe steady"}],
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
    elif ("weighted" in low or "kb" in low or "kettlebell" in low) and ("situp" in low or "sit-up" in low or "sit up" in low):
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Weighted Situps ({w_lbl})" if w_lbl else "Weighted Situps",
            "badge": badge,
            "badge_tone": "work",
            "icon": "weighted_situp",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Hug weight tight against upper chest, knees bent and feet anchored on mat",
                "Curl up smoothly on an exhale and lower vertebra by vertebra under control",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Set bell safely aside and relax core"}],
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
    elif "upright row" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 12, "", "60s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Kettlebell Upright Rows ({w_lbl})" if w_lbl else "Kettlebell Upright Rows",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_upright_row",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Stand tall holding the weight with both hands in front of your thighs, core braced",
                "Pull straight up close to your body to upper-chest height, leading with elbows out wide (keep elbows at or slightly below shoulder height)",
                "Exhale on the pull, lower slowly under control — no swinging your lower back",
            ],
            "timers": [{"label": "60s Rest", "sec": 60, "sub": "Shake out traps, shoulders & grip"}],
        }
    elif "gorilla row" in low:
        n_sets, badge = _fmt_rep_badge(raw, 3, 10, "/ARM", "60–90s REST")
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Kettlebell Gorilla Rows ({w_lbl})" if w_lbl else "Kettlebell Gorilla Rows",
            "badge": badge,
            "badge_tone": "work",
            "icon": "kb_gorilla_row",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Wide athletic stance, hips pushed back, flat strong spine over both bells",
                "Press one hand firmly into the grounded bell while rowing the other toward your hip",
            ],
            "timers": [
                {"label": "60s Rest", "sec": 60, "sub": "Stand tall and shake out grip & back"},
                {"label": "90s Rest", "sec": 90, "sub": "Full recovery between heavy sets"},
            ],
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
    elif "rack carry" in low:
        n_sets = _extract_sets_count(raw, 3)
        hold_s = _extract_hold_seconds(raw) or 40
        w_lbl = _extract_weight_label(raw)
        card = {
            "title": f"Front-Rack Carry ({w_lbl})" if w_lbl else "Front-Rack Carry",
            "badge": f"{n_sets} × {hold_s}s / SIDE • 60s REST",
            "badge_tone": "work",
            "icon": "kb_rack_carry",
            "sets": [f"Set {i}" for i in range(1, n_sets + 1)],
            "cues": [
                "Tuck bell snug in front rack (thumb by collarbone, vertical forearm, straight wrist)",
                "Walk tall with ribs locked down and shoulders dead level — breathe behind the brace",
            ],
            "timers": [
                {"label": f"{hold_s}s Carry", "sec": hold_s, "sub": "Tall posture — keep ribs stacked over hips", "primary": True},
                {"label": "60s Rest", "sec": 60, "sub": "Lower bell smoothly and switch sides"},
            ],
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
            "badge": f"{dur} MIN • 8 HEAD-TO-TOE STRETCHES",
            "badge_tone": "calm",
            "icon": "cooldown",
            "full_width": True,
            "subtitle": "Hold each stretch steady at mild, comfortable tension — exhale slowly into every hold, never bounce, and stand up slowly after Child's Pose.",
            "substeps": COOLDOWN_STRETCH_STEPS,
            "timers": [
                {"label": f"{dur}:00 Full Cooldown", "sec": max(30, dur * 60), "sub": "Complete all 5 recovery stretches with slow exhales"},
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
            "badge": f"{dur} MIN • BOX BREATHING (4-4-4-4)",
            "badge_tone": "calm",
            "icon": "meditation",
            "is_meditation": True,
            "cues": [
                "Sit upright on mat or chair, shoulders dropped, eyes soft or closed",
                "Count slow breaths (4 sec in, 6 sec out) + set one calm intention",
            ],
            "timers": [
                {"label": f"{dur}:00 Box Breath", "sec": max(60, dur * 60), "sub": "4s in • 4s hold • 4s out • 4s hold", "primary": True},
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

    sunday = ref - dt.timedelta(days=(ref.weekday() + 1) % 7)
    saturday = sunday + dt.timedelta(days=6)

    planned_map: dict[str, list[dict]] = {}
    logged_map: dict[str, list[dict]] = {}

    for r in conn.execute(
        "SELECT id, date, time, activity, duration_min, notes FROM planned_exercises "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, time, id",
        (person, sunday.isoformat(), saturday.isoformat()),
    ).fetchall():
        d = dict(r)
        d["planned_id"] = d.pop("id")
        planned_map.setdefault(d["date"], []).append(d)

    for r in conn.execute(
        "SELECT id, date, activity, duration_min, calories_burned FROM exercise_entries "
        "WHERE person=? AND date>=? AND date<=? ORDER BY date, id",
        (person, sunday.isoformat(), saturday.isoformat()),
    ).fetchall():
        d = dict(r)
        d["logged"] = True
        d["planned_id"] = None
        logged_map.setdefault(d["date"], []).append(d)

    days = []
    for offset in range(7):
        day_dt = sunday + dt.timedelta(days=offset)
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
        "week_start": sunday.isoformat(),
        "week_end": saturday.isoformat(),
        "prev_week": (sunday - dt.timedelta(days=7)).isoformat(),
        "next_week": (sunday + dt.timedelta(days=7)).isoformat(),
        "days": days,
    }
