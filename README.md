# Lifeline

> **Part of [Ownline Labs](https://github.com/ownlinelabs)** — *Local-first apps you actually own.*

**[View Full-Screen Screenshot Gallery](https://jackberrycarter.github.io/lifeline/)** · **[What's New & AI Handoff Notes (`WHATS-NEW.md`)](WHATS-NEW.md)**

A self-hosted nutrition, fitness, and health tracker — the kind of thing a
$20/mo app sells you, except it's yours, it runs on hardware you already own,
and it can use a local LLM instead of a paid API.

> **Using an AI assistant to manage or update Lifeline?** Point it at
> **[`WHATS-NEW.md`](WHATS-NEW.md)** — it has a plain-English summary for you
> plus a structured technical changelog for your AI so it can brief you on
> every new feature and update cleanly.

## Easy Install (Windows 11, Linux, or Docker)

Lifeline is pure Python with zero third-party packages — no Docker required on
Windows or Linux, and a built-in **5-Step First-Run Setup Wizard** walks you
through your profile (name, height, weight, goal), calculates your daily
calorie/macro/water targets, lets you toggle which health tabs you want, and
lets you live-test optional extras (Ollama local AI, USDA key, Claude Coach,
or Home Assistant) right in your browser without editing config files.

### Windows 11 (Recommended — no Docker, no browser cert warnings)

**Option A — One-line PowerShell install:** Press `Win + X`, pick **Terminal**,
paste this, and hit Enter:

```powershell
irm https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install-windows.ps1 | iex
```

**Option B — Download & double-click:** Click **Code → Download ZIP** above,
extract it, and double-click **`Install-Lifeline.bat`**.

The installer installs Python automatically if you don't have it yet, sets
Lifeline to run quietly in the background on login (with Start Menu shortcuts
and an Uninstaller), and opens the Setup Wizard straight in your browser at
`http://localhost:8420`. By default it stays on **this PC only** (zero
firewall popups), with an optional yes/no prompt during install if you also
want phones on your home Wi-Fi to connect.

### Linux / macOS

```bash
curl -fsSL https://raw.githubusercontent.com/jackberrycarter/lifeline/main/install.sh | bash
```

Sets up a background service (`systemd --user`, no `sudo` needed), leaves any
existing health database untouched, and prints the link to open the Setup Wizard.

### Docker Compose (optional — great for NAS/servers or LAN HTTPS)

```bash
git clone https://github.com/jackberrycarter/lifeline.git
cd lifeline
docker compose up -d --build
```

Then visit `http://<host>:8420` (or run `./generate-cert.sh <your-hostname-or-IP>`
first if you want HTTPS for phone camera barcode scanning over your LAN).

## Updating Lifeline

Your health database, progress photos, and settings live in a separate data
folder and are **never overwritten** during an update.

- **Inside the app (easiest):** Click **↻ Updates** in the top bar → **Update
  now**. Lifeline downloads the latest release from GitHub, verifies the files,
  restarts itself, and reloads your browser. *(It only checks GitHub when you
  click the button — never in the background.)*
- **Windows Start Menu:** Click **Start → Lifeline → Update Lifeline**.
- **Linux / macOS:** Run `~/.local/share/lifeline/update.sh`, or re-run the
  one-line install command above.
- **Upgrading from an older install (before the Updates button existed):** Just
  re-run the one-line Windows PowerShell or Linux install command once. It
  detects your existing install, preserves your network setting without asking
  again, and adds the new in-app **Updates** button and Start Menu updater.
- **Docker Compose:** `git pull && docker compose up -d --build`
- **With an AI coding assistant:** Just ask it to update Lifeline from
  `https://github.com/jackberrycarter/lifeline` and read `WHATS-NEW.md` to
  explain what changed — re-running the installer on an existing install is
  completely non-interactive.

---

## Why this exists

I wanted a MyFitnessPal-style tracker without the subscription, the ads, or
sending my food and health data to someone else's servers. So I built one.
I'm not a professional programmer — this was built by directing AI coding
assistants through a long series of conversations: I described what I wanted,
reviewed what came back, tested it against my own real data, and iterated.
I'm being upfront about that because I think it's an interesting story on its
own, not something to hide.

## What's New (Dec 31, 2026)

- **Big Screen / TV Mode & Hands-Free Guided Workouts:** New **TV Mode** button in the Visual Workout Guide opens a full-screen, across-the-room layout with huge timers, **Start Guided Sets** auto-run (prep → left/right sides → rest → auto-check sets → optional auto-advance to the next exercise), local spoken voice cues, and optional mic voice commands (*"pause"*, *"go"*, *"skip"*, *"next"*, *"back"*, *"done"*).
- **Box Breathing (4-4-4-4):** Upgraded the post-workout meditation pacer to **Box Breathing** with a glowing animated square pacer, cycle counter, and spoken cues (`Inhale` → `Hold` → `Exhale` → `Hold`).
- **5 Body-Only Resistance Band Exercises + HD Art:** Added custom illustrations and matchers for **Band Pull-Aparts**, **Band Oblique Side Bends**, **Band Shoulder Pass-Throughs**, **Standing Band Chest Press**, and **Band Bent-Over Rows** — zero doorway or metal-post anchors needed.
- **Head-to-Toe Warm-Up & Cooldown Overhaul:** Replaced the old partial warm-up/cooldown with a complete **7-joint basic-training warm-up** (Neck → Shoulders → Arms → Torso → Hips → Knees → Ankles, all with new custom motion-arrow art) and an **8-stretch head-to-toe cooldown**.

See **[`WHATS-NEW.md`](WHATS-NEW.md)** for the full release history.

## What it does

- **First-run Setup Wizard & household profiles:** Fresh installs walk new
  users through name, height, weight, goal, auto-calculated daily targets,
  which health tabs to show, and live-tested optional integrations — plus
  pre-filling the AI Coach profile so it doesn't re-ask your basics and letting
  you add partners or family members in one click. Re-openable anytime from the
  **Setup Wizard** button
- **Food logging & full Week view:** Log against USDA FoodData Central and
  Open Food Facts (with barcode lookup), "Describe a meal" plain-language
  parsing, saved custom foods, and one-tap **Saved meal combos** — plus a
  dedicated **Week** tab (and "View full week →" button on Today) showing all
  7 days side-by-side with weekly totals, daily averages, and a full
  macro/micronutrient breakdown table
- **Full macro + micronutrient tracking**, water, and **exercise** (with
  built-in MET estimates for bodyweight/calisthenics, stretching, kettlebell,
  treadmill, lifting, cardio, custom activities, and one-tap "Repeat last
  workout")
- **Steady calorie targets by default** with an optional toggle if you want
  burned exercise calories added back into your daily food budget
- **Weight & BMI** tracking with a 7-day moving average trend line and optional
  progress photos
- **Medical info**: blood pressure (with AHA staging), **blood sugar & A1C**
  (with ADA reference ranges), medications and dose logging, plus a one-click
  printable / PDF **Doctor Visit Summary** (30 / 90 / 180 days or all data)
- **Sleep** logging with overnight duration calculation and quality trends
- **Inline editing** across diary entries (auto-scales macros/nutrients when
  servings change), workouts, weight, blood pressure, blood sugar, and sleep
- **Weekly meal-planning calendar** with daily calorie/macro/sodium totals
  against your goals, recurring **standing meals** (skip any single day without
  deleting the rule), Home Assistant `todo.shopping_list` push, and recipe
  generation
- **Weekly workout calendar & Visual Workout Guide** — tracked vs. planned
  synced to Home, progressive-overload AI "fill my week" generator (including
  kettlebells, flat treadmill, and VR cardio), plus a dedicated **Visual Guide**
  tab with illustrated form cards, step-by-step guided **Warm-Up (6 moves)** and
  **Cooldown (5 stretches)** routines with dedicated graphics, exact hold times,
  how-to cues, and per-stretch timers, a **full-screen workout viewer** (click
  any illustration to zoom in and step through the whole session with Left/Right
  arrow keys and Spacebar timer control), expanded 9-pose Yoga & 12-stretch flows,
  set checkoffs, audible countdown timers (3-2-1 ticks + finish chime), a
  4-in/6-out breathing pacer, and one-tap logging straight into Lifeline
- **Coach tab** — a nutritionist/coaching persona that runs an intake
  interview, sets targets, pops up confirmable one-tap cards to log meals or
  workouts from chat, reads nutrition-label photos, and runs weekly reviews
  (runs on local Ollama, or optionally Claude with automatic Ollama fallback)
- **6 built-in color themes & clean grouped navigation** — switch per-person
  between GTA VI (Vice), Midnight, Emerald, Sunset, Redline, and Daylight, with
  a streamlined top bar (`Home`, `Diary`, `Workout`, `Health`, `Trends`,
  `Coach`) and one-click in-app updates
- **Desktop 16:9 widescreen layout & Personal Records board** — adapts cleanly
  to smaller windows, with a live **Personal Records** board at the top of Home
  tracking lowest weight, total lost, best workout & food streaks, longest
  on-target calorie run, and biggest workout week (deliberately *not* tied to
  food as a reward)

## The one rule that matters

**The model is never allowed to invent a number.** Every calorie, gram,
milligram, and workout burn you see comes from a real USDA/Open Food Facts
lookup or is computed server-side from data you actually logged. The AI's job
is to suggest, narrate, and converse — dish ideas, workout activities,
coaching language — never to do arithmetic you're supposed to trust. That
split is what makes an AI-assisted health app usable for something like a
diabetic diet instead of being a toy that occasionally lies to you.

## Running with Docker & TLS (advanced)

Needs Docker and Docker Compose. Everything else is optional — and you can
now configure Ollama, Claude, Home Assistant, and USDA keys directly inside the
browser **Setup Wizard** (saved to `data/settings.json`), or via `.env`:

```bash
cp .env.example .env        # optional — or configure inside the Setup Wizard
./generate-cert.sh <your-hostname-or-IP> [more SANs...]
docker compose up -d --build
```

Then visit `https://<host>:8420`. It uses a self-signed TLS cert when `tls/`
is populated so phone cameras can scan barcodes over LAN (your browser will
show a one-time warning per device — or put it behind your own reverse proxy
or Tailscale cert). Without `tls/`, Lifeline serves plain HTTP cleanly.

### Optional pieces

- **Local LLM**: point `OLLAMA_URL` in `.env` at any reachable
  [Ollama](https://ollama.com) instance to enable the AI features. Without
  it, everything else still works — logging, tracking, both calendars,
  medical logs, and Doctor Visit Summaries. Set `OLLAMA_VISION_MODEL` to a
  vision-capable model for nutrition-label photo reading.
- **Claude for Coach / Workout generator**: set `ANTHROPIC_API_KEY` to run
  Coach (`COACH_MODEL`) or workout generation (`ANTHROPIC_MODEL`) on Claude,
  with automatic fallback to local Ollama. Leave blank to keep everything
  100% local.
- **Home Assistant**: set `HA_URL` + `HA_TOKEN` to enable pushing planned
  meals to a `todo.shopping_list` entity. Leave blank to skip.
- **USDA API key**: works out of the box on the public `DEMO_KEY` (rate
  limited); get a free instant key at
  [api.data.gov/signup](https://api.data.gov/signup) if you hit the limit.

## Under the hood

The backend is pure Python stdlib (`server.py` + `workout_guide.py` using `http.server` +
`sqlite3` in WAL mode + `ssl`), no framework, no ORM, no pip dependencies to
install. Data lives in a single SQLite file. The frontend is one HTML file
with vanilla JS and no build step. Multi-person support (no login, just a
name picker) is built in for households.

## The Ownline Labs Suite

Local-first, self-hosted apps built to run on hardware you own — no subscriptions, no cloud lock-in.

| App | Domain | What it does |
|---|---|---|
| **[Cashline](https://github.com/jackberrycarter/cashline)** | Money | Household cash-flow register, envelope budget, bank sync & AI Coach |
| **Lifeline** *(this app)* | Health | Nutrition, weight & workout tracker with label scanning & AI Coach |
| **[Homeline](https://github.com/jackberrycarter/homeline)** | Home | Home Assistant live-wallpaper dashboard & local private voice stack |
| **[Streamline](https://github.com/jackberrycarter/streamline)** | Media | Self-managing Plex media autopilot, curation & safe space reclaimer |
| **[Playline](https://github.com/jackberrycarter/playline)** | Gaming | PlayStation playtime tracker, trophy face-offs & squad leaderboard |

## License

MIT — see `LICENSE`. Take it, fork it, run it, do whatever you want with it.
