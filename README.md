# Nutrient Tracker

A self-hosted nutrition, fitness, and health tracker — the kind of thing a
$20/mo app sells you, except it's yours, it runs on hardware you already own,
and it can use a local LLM instead of a paid API.

## Why this exists

I wanted a MyFitnessPal-style tracker without the subscription, the ads, or
sending my food and health data to someone else's servers. So I built one.
I'm not a professional programmer — this was built by directing Claude
(Anthropic's AI) through a long series of conversations: I described what I
wanted, reviewed what came back, tested it against my own real data, and
iterated. I'm being upfront about that because I think it's an interesting
story on its own, not something to hide.

## What it does

- Food logging against USDA FoodData Central and Open Food Facts, with
  barcode scanning (client-side, no cloud vision API)
- Full macro + micronutrient tracking, custom foods/recipes, water, exercise
- Weight, BMI, blood pressure (with AHA staging), medications, sleep
- A weekly meal-planning calendar with shopping-list push to Home Assistant
- A weekly **workout** calendar — tracked vs. planned, real clock-time
  scheduling (warm-up / main / cooldown), an AI "fill my week" generator
- An AI meal-planning chat and a 7-day health checkup, both narrating over
  your real logged data
- A **Coach** tab — a nutritionist persona that runs an intake interview,
  sets your targets, logs meals from chat ("had a turkey wrap for lunch"),
  and does a weekly review. Runs on your local Ollama, or on Claude if you
  give it an API key (falls back to Ollama if the API fails)
- Nutrition-label photo reading with a vision-capable local model
- Streaks and unlockable badges for consistency (deliberately *not* tied to
  food as a reward)

## The one rule that matters

**The model is never allowed to invent a number.** Every calorie, gram, and
milligram you see comes from a real USDA/Open Food Facts lookup or is
computed server-side from data you actually logged. The AI's job is to
suggest, narrate, and converse — dish ideas, workout activities, coaching
language — never to do arithmetic you're supposed to trust. That split is
what makes an AI-assisted health app usable for something like a diabetic
diet instead of being a toy that occasionally lies to you.

## Running it

Needs Docker and Docker Compose. Everything else is optional.

```bash
cp .env.example .env        # fill in whatever you want (see comments inside)
./generate-cert.sh <your-hostname-or-IP> [more SANs...]
docker compose up -d --build
```

Then visit `https://<host>:8420`. It's a self-signed cert (required — the
barcode scanner needs camera access, which browsers block on plain HTTP for
anything but localhost), so your browser will show a one-time warning per
device. That's expected.

### Optional pieces

- **Local LLM**: point `OLLAMA_URL` in `.env` at any reachable
  [Ollama](https://ollama.com) instance to enable the AI features. Without
  it, everything else still works — logging, tracking, both calendars.
  Set `OLLAMA_VISION_MODEL` to a vision model for label-photo reading.
- **Claude for the Coach**: set `ANTHROPIC_API_KEY` to run the Coach tab on
  Claude (`COACH_MODEL`, default Haiku). Leave blank to keep it all local.
- **Home Assistant**: set `HA_URL` + `HA_TOKEN` to enable pushing planned
  meals to a `todo.shopping_list` entity. Leave blank to skip.
- **USDA API key**: works out of the box on the public `DEMO_KEY` (rate
  limited); get a free instant key at
  [api.data.gov/signup](https://api.data.gov/signup) if you hit the limit.

## Under the hood

The whole backend is one Python file — stdlib only (`http.server` +
`sqlite3` + `ssl`), no framework, no ORM, no dependencies to install. Data
lives in a single SQLite file. The frontend is one HTML file with vanilla
JS, no build step. Multi-person support (no login, just a name picker) is
built in for households.

## License

MIT — see `LICENSE`. Take it, fork it, run it, do whatever you want with it.
