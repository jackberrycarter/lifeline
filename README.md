# Lifeline

**[View Full-Screen Screenshot Gallery](https://jackberrycarter.github.io/lifeline/)**

A self-hosted nutrition, fitness, and health tracker — the kind of thing a
$20/mo app sells you, except it's yours, it runs on hardware you already own,
and it can use a local LLM instead of a paid API.

*(Companion to [Cashline](https://github.com/jackberrycarter/cashline), a self-hosted personal budget tracker.)*

## Why this exists

I wanted a MyFitnessPal-style tracker without the subscription, the ads, or
sending my food and health data to someone else's servers. So I built one.
I'm not a professional programmer — this was built by directing AI coding
assistants through a long series of conversations: I described what I wanted,
reviewed what came back, tested it against my own real data, and iterated.
I'm being upfront about that because I think it's an interesting story on its
own, not something to hide.

## What it does

- **Food logging** against USDA FoodData Central and Open Food Facts (with
  manual barcode lookup), "Describe a meal" plain-language parsing, saved
  custom foods, and one-tap **Saved meal combos**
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
- **Weekly meal-planning calendar** with recurring **standing meals**
  (skip any single day without deleting the rule), Home Assistant
  `todo.shopping_list` push, and recipe generation
- **Weekly workout calendar & Visual Workout Guide** — tracked vs. planned
  synced to Home, progressive-overload AI "fill my week" generator (including
  kettlebells, flat treadmill, and VR cardio), plus a dedicated **Visual Guide**
  tab with illustrated form cards, expanded 9-pose Yoga & 12-stretch flows,
  set checkoffs, audible countdown timers (3-2-1 ticks + finish chime), a
  4-in/6-out breathing pacer, and one-tap logging straight into Lifeline
- **Coach tab** — a nutritionist/coaching persona that runs an intake
  interview, sets targets, pops up confirmable one-tap cards to log meals or
  workouts from chat, reads nutrition-label photos, and runs weekly reviews
  (runs on local Ollama, or optionally Claude with automatic Ollama fallback)
- **Desktop 16:9 widescreen layout** that still adapts cleanly to smaller
  windows, plus consistency streaks and badges (deliberately *not* tied to
  food as a reward)

## The one rule that matters

**The model is never allowed to invent a number.** Every calorie, gram,
milligram, and workout burn you see comes from a real USDA/Open Food Facts
lookup or is computed server-side from data you actually logged. The AI's job
is to suggest, narrate, and converse — dish ideas, workout activities,
coaching language — never to do arithmetic you're supposed to trust. That
split is what makes an AI-assisted health app usable for something like a
diabetic diet instead of being a toy that occasionally lies to you.

## Running it

Needs Docker and Docker Compose. Everything else is optional.

```bash
cp .env.example .env        # fill in whatever you want (see comments inside)
./generate-cert.sh <your-hostname-or-IP> [more SANs...]
docker compose up -d --build
```

Then visit `https://<host>:8420`. It uses a self-signed TLS cert out of the
box so your browser will show a one-time warning per device — that's expected
(or put it behind your own reverse proxy / Tailscale cert).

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

## License

MIT — see `LICENSE`. Take it, fork it, run it, do whatever you want with it.
