# What's New in Lifeline (Release Notes & AI Handoff)

> **For AI Assistants (Claude, Gemini, Codex, etc.):**
> If the user asks *"what changed in Lifeline?"* or *"update Lifeline and tell me what's new"*, read this file first!
> - **How to summarize for the user:** Give a short, plain-English rundown of the newest releases below (start from the top, stopping at the version the user already had — check their local `version.json` before updating if you want the exact delta).
> - **How to update safely:** Re-running the Windows/Linux installer or clicking **↻ Updates → Update now** in the app updates code and assets while leaving the user's `data/` folder (`tracker.db`, `settings.json`, `photos/`) completely untouched. No manual database migrations are needed — `server.py` runs additive `CREATE TABLE IF NOT EXISTS` and `add_column_if_missing` checks automatically on startup.
> - **Architecture reminder:** Pure Python stdlib backend (`server.py` + `workout_guide.py`), single SQLite database (`data/tracker.db`), vanilla HTML/CSS/JS frontend (`static/index.html`, `static/workout-guide.js`, `static/workout-guide.css`), zero external pip/npm/CDN dependencies.

---

## `2026.12.31.1` — Big Screen TV Mode, Guided Auto-Run, Box Breathing, Loop Bands & Head-to-Toe Warm-Up/Cooldown

### Plain-English Highlights
- **Big Screen / TV Mode (Visual Workout Guide):** Click the new **TV Mode** button next to Calendar View for a full-screen, across-the-room layout with huge text, big timers, crisp exercise art, progress bar, and keyboard shortcuts (`←`/`→` navigate, `Space` start/pause, `V` voice toggle, `Esc` exit).
- **Hands-Free Guided Auto-Run:** Hit **Start Guided Sets** once and the workout runs straight through — `5s Get Ready` → `Left Side` → `5s Switch Sides` → `Right Side` → full `45–60s Rest` → repeats automatically for every set, checks off set pills as they finish, and optionally **Auto-Advances** to the next exercise with spoken voice cues.
- **Voice Commands (Browser Mic):** Toggle **Mic On** inside TV Mode to control the session hands-free (*"pause"*, *"stop"*, *"go"*, *"resume"*, *"skip"*, *"next"*, *"back"*, *"done" / "log"*, *"repeat"*).
- **Box Breathing (4-4-4-4) Pacer:** Upgraded post-workout breathing/meditation from 4-6 to **Box Breathing** — with a glowing animated square pacer in TV Mode (`INHALE` → `HOLD` → `EXHALE` → `HOLD`), cycle counter, and calm spoken cues.
- **5 Body-Only Resistance Band Exercises + Custom HD Art:** Added long-loop resistance band matchers and custom matching illustrations (no door anchor or post required): **Band Pull-Aparts**, **Band Oblique Side Bends** (stand on band), **Band Shoulder Pass-Throughs**, **Standing Band Chest Press**, and **Band Bent-Over Rows** (stand on band). *(Note: metal-post anchored Pallof Press and Face Pulls were intentionally swapped out for body-anchored alternatives.)*
- **Full Head-to-Toe Warm-Up & Cooldown Overhaul:**
  - **Warm-Up (7 joint rotations)** with **7 refreshed custom illustrations featuring curved motion arrows**: Neck Rotations → Shoulder Rolls → Arm Circles → Standing Torso Twists → Hip Circles → Knee Circles → Ankle Rotations.
  - **Cooldown (8 static holds)** from head to toe: Neck Side Tilt → Cross-Body Shoulder → Chest & Front-Shoulder Opener → Standing Side Reach → Quad → Hamstring → Calf & Achilles → Child's Pose.

### Technical Details (For AI Assistants)
- **Files changed:** `workout_guide.py`, `static/workout-guide.js` (`WG_IMG_VER = '20261231-warmup1'`), `static/workout-guide.css`, `static/index.html` (cache-busting `?v=20261231-tv2`), `static/exercises/` (5 new `band_*.webp` + 7 new/refreshed `warmup_*.webp`), `version.json`, `WHATS-NEW.md`, `README.md`.
- **Preserved:** All existing Batch 4 progression matchers and `_fmt_rep_badge` helpers in `workout_guide.py` were kept intact.
- **No schema changes or new dependencies:** Uses existing SQLite tables and browser-native Web Speech / `SpeechRecognition` APIs (zero cloud calls for TTS).

---

## `2026.12.26.6` — Full-App Coach Integration (Meal Plan, Groceries, Workouts, Health Logging & Goals)

### Plain-English Highlights
- **Coach is now wired into the whole app — still 100% confirm-before-saving:** Every action pops up a clean interactive card right in chat so nothing changes until you tap confirm.
- **Meal Plan & Permanent Meals:** Ask Coach to inspect your week, swap a dinner, build a full meal-prep week, or add/skip permanent meals. The preview card shows what's being replaced plus **projected daily calorie/protein/carb/fat/sodium totals** against your goals before you tap **Apply to Meal Plan**.
- **Interactive Grocery Checklists:** Ask Coach to pull groceries from your Meal Plan (or add one-off items). Produce and condiments simplify automatically, items already on your connected Home Assistant shopping list start unchecked, you can uncheck anything you already have at home, and then tap **Send to Shopping List** — or **Copy checked** if you don't use Home Assistant.
- **Workout Calendar Editing:** Coach can now read your scheduled workouts and propose adding, swapping, replacing, or removing specific exercises or days with a 1-tap preview card.
- **Quick Health Logging:** Tell Coach your morning check-in in plain English (*"weighed 215, drank 32 oz water, BP 122/78, took my meds"*) and he batches everything (water, weight, blood pressure, blood sugar/A1C, sleep, medications) into one checkable **Save to Lifeline** card.
- **On-Demand Goal Updates:** Coach can propose updated daily calorie, macro, sodium, and water targets anytime (not just during initial intake).
- **Bug fix:** Fixed a bug where logging exercises through Coach misread the user's latest body weight tuple.

### Technical Details (For AI Assistants)
- **Files changed:** `server.py`, `static/index.html`, `version.json`, `WHATS-NEW.md`.
- **New Coach tools:** `get_meal_plan`, `propose_meal_plan`, `propose_shopping_list`, `get_workout_plan`, `edit_workout_calendar`, `get_health_details`, `propose_health_log`, `propose_targets` (`get_workout_plan`, `edit_workout_calendar`, `get_health_details`, and `propose_health_log` are also enabled in Workout-only mode).
- **New Coach apply endpoints:** `POST /api/coach/apply-meal-plan`, `POST /api/coach/apply-shopping-list`, `POST /api/coach/apply-workout-calendar`, `POST /api/coach/apply-health-log` (plus `water_oz` support in `/api/coach/apply-targets` and all new card kinds supported in `/api/coach/dismiss`).
- **No schema changes:** Uses existing SQLite tables and `coach_messages` JSON payloads.

---

## `2026.12.27.1` — Full 44-Illustration HD Exercise Art Pack Complete!

### Plain-English Highlights
- **Every single Visual Guide illustration is now razor-sharp HD!** Finished the last 2 original remasters (**Overhead Tricep Extension** and **Mountain Breath** yoga) — all 32 original exercises, stretches, warm-ups, and 9 yoga poses are now crisp, unified high-resolution WebPs.
- **8 more progression exercises added (all 12 future-progression moves now live!)** with full Visual Guide matchers, form cues, and rest/hold timers:
  - **Decline Pushups**
  - **Single-Leg RDL**
  - **Kettlebell Clean & Press**
  - **Kettlebell Floor Press**
  - **Weighted Situps**
  - **Side Plank** (HD upgrade)
  - **Kettlebell Russian Twists**
  - **Front-Rack Carry**

### Technical Details (For AI Assistants)
- **Files changed:** `static/exercises/*.webp` (10 files: `tricep_ext`, `yoga_mountain`, `decline_pushup`, `single_leg_rdl`, `kb_clean_press`, `kb_floor_press`, `weighted_situp`, `side_plank`, `kb_russian_twist`, `kb_rack_carry`), `workout_guide.py` (8 new/upgraded exercise matchers, cues, and timers), `static/workout-guide.js` (`WG_IMG_VER = '20261227-hd4'`), `version.json`.
- **Total HD art set:** 44 crisp ~812px WebP illustrations in a single cohesive style ready for progressive overload and custom AI-generated workouts.

---

## `2026.12.26.6` — HD Yoga Art + 4 New Progression Exercises (Batch 3)

### Plain-English Highlights
- **5 more yoga poses upgraded to razor-sharp HD:** Warrior I, Low Lunge, Downward Dog, Supine Spinal Twist, and Sphinx Pose are now crisp high-res WebPs (8 of 9 yoga poses are now HD — **34 total HD illustrations** across the app!).
- **4 brand-new progression exercises added with full illustrated Visual Guide cards, form cues & rest timers:**
  - **Kettlebell Lunges**
  - **Bulgarian Split Squat**
  - **Diamond Pushups**
  - **Kettlebell Gorilla Rows**

### Technical Details (For AI Assistants)
- **Files changed:** `static/exercises/*.webp` (9 files: `yoga_warrior1`, `yoga_low_lunge`, `yoga_downdog`, `yoga_twist`, `yoga_sphinx`, `kb_lunge`, `bulgarian_split_squat`, `diamond_pushup`, `kb_gorilla_row`), `workout_guide.py` (new matchers + form cues + timers for Bulgarian Split Squat, Kettlebell Lunges, Diamond Pushups, and Kettlebell Gorilla Rows), `static/workout-guide.js` (`WG_IMG_VER = '20261226-hd3'`), `version.json`.
- **Remaining art for final polish batch:** 2 existing moves (`tricep_ext`, `yoga_mountain`) + 8 future-progression moves (`decline_pushup`, `single_leg_rdl`, `kb_clean_press`, `kb_floor_press`, `weighted_situp`, `side_plank`, `kb_russian_twist`, `kb_rack_carry`).

---

## `2026.12.26.5` — HD Exercise Art (Batch 2: All Stretches + Strength/Core + Yoga)

### Plain-English Highlights
- **14 more exercise illustrations upgraded to razor-sharp HD:** Every remaining stretch (Neck Tilt, Cross-Body Shoulder, Standing Quad, Standing Calf), 8 of 9 strength & core moves (Goblet Squat, Overhead Press, Suitcase Carry, Kettlebell Row, Kettlebell Swing, Push-Up, Sit-Up, Forearm Plank), plus 2 yoga poses (Warrior II, Bridge) are now crisp high-resolution WebPs in the exact same style and character — bringing the total upgraded set to **25 HD illustrations**.
- **Automatic browser refresh:** Bumped the Visual Guide image version stamp so browsers immediately load the sharp new illustrations instead of stale cached copies.

### Technical Details (For AI Assistants)
- **Files changed:** `static/exercises/*.webp` (14 files: `stretch_neck_tilt`, `stretch_shoulder`, `stretch_quad`, `stretch_calf`, `goblet_squat`, `overhead_press`, `suitcase_carry`, `kb_row`, `kb_swing`, `pushup`, `situp`, `plank`, `yoga_warrior2`, `yoga_bridge`), `static/workout-guide.js` (`WG_IMG_VER = '20261226-hd2'`), `version.json`.
- **Remaining art queued for next batch:** 1 strength move (`tricep_ext`), 6 yoga poses (`yoga_mountain`, `yoga_warrior1`, `yoga_low_lunge`, `yoga_downdog`, `yoga_twist`, `yoga_sphinx`), plus 12 future-progression moves.

---

## `2026.12.26.4` — Native Google Gemini API Support (Coach, Workout Generator & Label Photos)

### Plain-English Highlights
- **Google Gemini support added alongside Claude and Ollama:** You can now plug in a Google Gemini API key (`GEMINI_API_KEY` + `GEMINI_MODEL`, defaulting to `gemini-4-neon`) to power the **Coach** tab, **weekly progressive-overload workout generator**, and **nutrition-label photo reader** — with automatic fallback to Claude or local Ollama if unset or unreachable.
- **Cloud vision for nutrition labels:** With a Gemini key set, snapping a nutrition-label photo reads the panel directly through Gemini without needing a local GPU vision model running.

### Technical Details (For AI Assistants)
- **Files changed:** `server.py`, `.env.example`, `docker-compose.yml`, `version.json`.
- **New config keys (`.env` or `data/settings.json`):** `GEMINI_API_KEY`, `GEMINI_MODEL` (default `gemini-4-neon`), `GEMINI_BASE_URL` (default `https://generativelanguage.googleapis.com`).
- **Priority chain:** Gemini (when `GEMINI_API_KEY` + `GEMINI_MODEL` are set) → Claude (`ANTHROPIC_API_KEY`) → local Ollama (`OLLAMA_URL`). All existing Claude and Ollama setups continue working unchanged.
- **Implementation:** Pure stdlib REST (`_gemini_chat()` + `_gemini_clean_schema()` + Gemini vision inside `_coach_read_label()`), preserving Gemini `thoughtSignature` across multi-turn tool calls.

---

## `2026.12.26.3` — Sunday–Saturday Weeks, Smarter Workout Coach & HD Exercise Art (Batch 1)

### Plain-English Highlights
- **Weeks now start on Sunday (Sun–Sat):** Every weekly view across Lifeline — Home routine, Workout calendar, Visual Workout Guide, Meal Plan calendar, Week nutrition overview, multi-day food pickers, and the Personal Records "Biggest workout week" tile — now runs **Sunday through Saturday** instead of Monday through Sunday.
- **Smarter weekly workout scaling:** When generating next week's workouts (`Generate this week`), the AI workout coach now sees your **exact day-by-day logged workouts from the last 7 days**, your **daily hydration average**, and **notes on blood pressure readings** (for example, a reading tagged "after workout" won't be mistaken for a resting BP spike).
- **First 11 high-resolution remastered exercise illustrations:** Upgraded 11 of the low-resolution poster-cropped stretches and warm-ups (Overhead Side Reach, Cat-Cow, Seated Hamstring, Doorway Chest, Butterfly, Child's Pose for both Stretch & Yoga, Knee-to-Chest, Kneeling Hip Flexor, Bodyweight Squat warm-up, and Arm Circles warm-up) to razor-sharp high-res WebPs so they stay crisp in the full-screen zoom viewer. *(More remastered & future-progression illustrations are coming in the next batch.)*

### Technical Details (For AI Assistants)
- **Files changed:** `server.py`, `workout_guide.py`, `static/index.html`, `static/workout-guide.js`, `static/exercises/*.webp` (11 files), `version.json`.
- **Week-start math:** Added `_sunday_week_start(d)` in `server.py` (`d - timedelta(days=(d.weekday() + 1) % 7)`), updated `WORKOUT_DAYS` to `SUNDAY..SATURDAY`, updated `workout_guide.py:build_week_payload()` to anchor on Sunday, updated `h_get_records()` and `h_get_workout_suggestion()`, and updated `weekDatesFor()` + all day-chip pickers/headers in `static/index.html`.
- **Backward compatibility for standing meals:** The database table `standing_meals.weekdays` still stores Python weekday integers (`0=Mon .. 6=Sun`), so **existing recurring meals require zero migration**. The frontend maps Sun-first day-chip indices to Python weekdays via `(i + 6) % 7` on save and sorts display chips Sunday-first.
- **`POST /api/planned-exercise/generate-week`:** Now accepts optional `client_date` (prevents UTC evening rollover in containers/servers) and optional `replace: true` (defaults to `false`, preserving idempotent non-destructive behavior). Generated days are now matched to target dates by weekday name (`strftime("%A")`) rather than positional index.
- **Image cache-busting:** Added `WG_IMG_VER = '20261226-hd1'` query parameter in `static/workout-guide.js` so browsers bypass the 24-hour `Cache-Control` header and immediately load newly upgraded illustrations.
- **Note for automated weekly workout rollovers:** If you run a scheduled task/cron calling `/api/planned-exercise/generate-week`, schedule it for **Saturday evening** targeting the upcoming Sunday–Saturday range (`start` = next Sunday, `end` = `start + 6 days`, `client_date` = today).

---

## `2026.12.26.2` — Full-Screen Workout Viewer & Image Reliability

### Plain-English Highlights
- **Click-to-zoom full-screen workout viewer:** Click any exercise or stretch illustration in the **Visual Guide** to open a clean full-screen card showing the enlarged picture, form cues, set/side checkoffs, and synced countdown timer.
- **Keyboard shortcuts in full-screen view:** Use `←` / `→` arrow keys to step smoothly through the entire day's stretches and exercises in order, `Space` to start/pause the timer, and `Esc` to close.
- **Reliable image loading:** Removed lazy-loading hiccups and added automatic retry + browser caching so illustrations at the bottom of long sessions never appear blank.
- **New exercise illustration:** Added **Kettlebell Upright Rows** illustration and card matcher.

### Technical Details (For AI Assistants)
- **Files changed:** `server.py` (`Cache-Control: public, max-age=86400`, `request_queue_size = 64`), `workout_guide.py` (upright row matcher), `static/workout-guide.js` (`#wgLightbox`, ordered `wgLbItems` playlist, image `onerror` retry), `static/workout-guide.css`, `static/exercises/kb_upright_row.webp`.

---

## `2026.12.26.1` — Deep Guided Stretching & Meal Plan Daily Totals

### Plain-English Highlights
- **Step-by-step guided Warm-Up & Cooldown routines:** Instead of a single generic "Warm-up stretch" or "Cooldown stretch" box, the Visual Guide now expands them into individual illustrated moves (6 warm-up moves, 5 cooldown stretches) with exact hold times, how-to cues, left/right checkoffs, and 1-tap countdown timers.
- **Meal Plan daily nutrition totals:** The weekly **Plan** calendar now shows per-meal calorie/protein labels plus a bottom **TOTAL** row across all 7 days comparing planned Calories, Protein, Carbs, Fat, and Sodium against daily goals (color-coded green/amber/red).
- **16 new stretch & warm-up illustrations** added to `static/exercises/`.

### Technical Details (For AI Assistants)
- **Files changed:** `workout_guide.py` (substeps array on warm-up/cooldown/12-stretch cards), `static/workout-guide.js` & `static/workout-guide.css` (`.wg-card-wide` sub-card grid + per-substep checkoffs/timers), `static/index.html` (Meal Plan totals row + sodium on meal detail view).

---

## `2026.12.24`–`2026.12.25` — Visual Workout Guide, Week Nutrition Tab, Personal Records & Easy Installers

### Plain-English Highlights
- **Visual Workout Guide tab (`#guide`):** Illustrated exercise & yoga cards synced directly to your Workout calendar, audible countdown timer (3-2-1 beeps + chime), 4-in/6-out breathing pacer, and 1-tap logging straight to your exercise log.
- **Week Nutrition Overview tab (`#week`):** All 7 days side-by-side with weekly totals, daily averages, clickable day cards, and a complete macro + micronutrient breakdown table.
- **Personal Records board on Home:** Replaced static badges with live all-time records (Lowest Weight, Total Lost, Best Workout Streak, Best Food Streak, Best On-Target Calorie Run, Biggest Workout Week).
- **Workout-Only mode & Core-focused split:** Users who only want fitness tracking can turn off food/calorie tabs in the Setup Wizard, and choosing a core focus adapts the AI workout coach and Visual Guide fallback split automatically.
- **One-click in-app Updates (`↻ Updates`):** Check GitHub on demand and update/restart Lifeline right from the top bar without touching your database.
- **Coach fixes:** Fixed Claude thinking-block signature mismatches in tool loops and increased AI timeouts/fallbacks to prevent Coach crashes.
