# Windwise project plan

Working name. Change it in one place, `frontend/src/config.ts`.

## How to use this plan with Claude Code

You need Claude Code, Git, Node 22 or newer, and uv. All setup files are listed in the appendix.

**If you have the ready made folder**

1. Unzip it and open Claude Code inside the `windwise` folder.
2. Accept the trust question, so the project settings and hooks can run.
3. Type `/phase 0`. When it looks right, type `/phase 1`, and so on.

**If you only have this file**

1. Put it in an empty folder and open Claude Code there.
2. Paste this message.

> Create every file in the appendix of PROJECT_PLAN.md exactly as written, at the path shown above it. Do not build anything else. Then tell me to restart.

3. Close Claude Code, open it again in the same folder, accept the trust question and type `/phase 0`.

Note for Claude. Skip the appendix when the `.claude` folder already exists. It holds the same files.

## 1. What we are building

A friendly web app that turns Microsoft Aurora weather forecasts into plain answers about wind in the UK. Anyone should understand it in ten seconds. It must not feel scientific.

| # | Feature | The question it answers |
|---|---|---|
| 1 | Wind power | How much wind power will the UK make? |
| 2 | Work days | Is it calm enough to work at this site? |
| 3 | Storm watch | Is dangerous wind coming, and where? |
| 4 | Calm spells | When will wind power drop, and will it be cold too? |
| 5 | Ask | Can I just ask in my own words? |

All five use one shared forecast. Build the shared part once.

### Rules that must not be broken

- Aurora is the only live data source. No private, company or personal data.
- Everything is free and open source. No paid API and no key needed to run it.
- The app never invents a number. Every number comes from the forecast file.
- It is a demo. It says so in the footer, and it never tells anyone that work is safe.
- No login, no cookies, no tracking.

## 2. Where the data comes from

We do not run Aurora ourselves. The full model needs about 40 GB of GPU memory. NOAA already runs it twice a day and publishes the results in a public bucket, with no account needed.

```
https://noaa-oar-mlwp-data.s3.amazonaws.com/AURO_v100_GFS/2026/1221/AURO_v100_GFS_2026122112_f000_f240_06.nc
```

Facts checked on 21 December 2026

- New runs start at 00 and 12 UTC. They appeared at about 08:03 and 20:03 UTC.
- Each file covers 10 days in 6 hour steps, so 41 steps including the start.
- Each file is about 4.7 GB. **Never download the whole file.** Read only the fields we need, straight from the web address. One field took about 5 seconds.
- Grid is 0.25 degrees, 721 by 1440. Latitude goes from 90 down to -90. Longitude goes from 0 to 359.75, so the UK crosses the join and needs two slices.
- Fields we need are `u10`, `v10` (wind at 10 metres, m/s) and `t2` (temperature, Kelvin).
- There is no wave height, no wind gust and no 100 metre wind in the file.

## 3. What we already tested

79 daily runs from 1 October to 18 December 2026 were compared with real UK wind output published by Elexon. The settings were fitted on runs before 18 November and tested on 24 later runs from 25 November. Average real output in the test was 12.3 GW.

| Forecast for | Average miss, Aurora | Average miss if you assume "same as now" | Average miss if you always guess the average |
|---|---|---|---|
| 1 day ahead | 1.7 GW | 4.8 GW | 5.5 GW |
| 2 days ahead | 1.8 GW | 5.9 GW | 5.6 GW |
| 3 days ahead | 2.6 GW | 6.3 GW | 5.3 GW |
| 4 days ahead | 4.7 GW | 5.8 GW | 5.5 GW |
| 5 days ahead | 4.5 GW | 6.4 GW | 5.6 GW |
| 6 days ahead | 6.6 GW | 7.6 GW | 5.6 GW |
| 7 days ahead | 6.8 GW | 8.3 GW | 5.4 GW |

What this means for the design

- **Days 1 to 3** are shown as `Good guide`.
- **Days 4 and 5** are shown as `Rough idea`.
- **Days 6 to 10** are shown as `Early hint`, faded, with no exact number.
- Aurora tended to guess too low in this test, so calm spell warnings beyond day 2 give many false alarms. The app must say "possible", never "will".

Limits of the test. It covers one autumn and early winter, only 24 test runs, and it compares values at midnight UTC only. Work days and storm watch were not tested against real records.

Elexon was used once, for this test. The running app does not need it. The fitted numbers are fixed in the code below. Show this credit in the footer: `Contains BMRS data © Elexon Limited copyright and database right 2026`.

## 4. How it fits together

```
NOAA public bucket (Aurora forecast, twice a day)
        |
        v
Python job on GitHub Actions  ->  data/latest.json in the repo
                                        |
                                        v
                         FastAPI backend (reads the JSON, answers questions)
                                        |
                                        v
                         React frontend (map, cards, ask box)
```

| Part | Tool | Why |
|---|---|---|
| Data job | Python, h5py, fsspec, numpy | Reads only the UK part of the file |
| Schedule | GitHub Actions | Free for public repositories |
| Storage | One JSON file in the repo | No database needed |
| Backend | FastAPI | Small, clear, free |
| Frontend | React, Vite, TypeScript, Tailwind | Common and easy to change |
| Map | MapLibre with OpenFreeMap tiles | Open source and no key |
| Hosting | Vercel Hobby | Free for personal, non commercial use |

If this ever becomes a paid product, move hosting to a paid plan and email AIWeatherClimate@microsoft.com, the address Microsoft gives for commercial use of Aurora.

### Folders

```
windwise/
  pipeline/   forecast.py  build.py
  backend/    main.py  rules.py  ask.py  requirements.txt
  frontend/   React app
  data/       latest.json  sample.json  api-examples/
  tests/
  .claude/    settings.json  agents/  skills/  hooks/
  .github/workflows/   update.yml  checks.yml
  CLAUDE.md   PROGRESS.md   pyproject.toml
  README.md
  LICENSE     MIT
```

## 5. Starter code for the data job

This code was run and works. Start from it.

```python
# pipeline/forecast.py
import time
from datetime import datetime, timedelta, timezone

import fsspec
import h5py
import numpy as np

BUCKET = "https://noaa-oar-mlwp-data.s3.amazonaws.com"
LAT = slice(116, 162)   # 61.0 N down to 49.75 N
WEST = 1396             # 349 E, which is 11 W
EAST = 16               # up to 3.75 E

# name: (lat, lon, MW used as a weight, kind)
SITES = {
    "Hornsea": (53.90, 1.75, 2604, "offshore"),
    "Triton Knoll": (53.50, 0.80, 857, "offshore"),
    "East Anglia ONE": (52.23, 2.49, 714, "offshore"),
    "London Array": (51.63, 1.50, 630, "offshore"),
    "Walney": (54.05, -3.60, 1026, "offshore"),
    "Gwynt y Mor": (53.45, -3.58, 576, "offshore"),
    "Moray East": (58.17, -2.70, 950, "offshore"),
    "Neart na Gaoithe": (56.27, -2.32, 448, "offshore"),
    "Rampion": (50.67, -0.27, 400, "offshore"),
    "Whitelee": (55.68, -4.23, 539, "onshore"),
    "Crystal Rig": (55.90, -2.50, 200, "onshore"),
    "Kilgallioch": (55.07, -4.83, 239, "onshore"),
    "Pen y Cymoedd": (51.70, -3.60, 228, "onshore"),
}

# Fitted in the test described in section 3. Do not tune by eye.
WIND_FACTOR = {"offshore": 1.2, "onshore": 2.4}
GW = {"offshore": 13.031, "onshore": 4.057, "constant": 0.829}


def url_for(run):
    return (f"{BUCKET}/AURO_v100_GFS/{run:%Y}/{run:%m%d}/"
            f"AURO_v100_GFS_{run:%Y%m%d%H}_f000_f240_06.nc")


def uk(field):
    """Read the UK box for every time step. The box crosses 0 longitude."""
    steps = []
    for i in range(field.shape[0]):
        row = field[i, LAT, :]
        steps.append(np.concatenate([row[:, WEST:], row[:, :EAST]], axis=1))
    return np.stack(steps)


def read_run(run, tries=3):
    for attempt in range(tries):
        try:
            opened = fsspec.open(url_for(run), block_size=2**21,
                                 cache_type="readahead").open()
            with opened as remote, h5py.File(remote, "r") as f:
                return {
                    "run": run,
                    "time": [datetime.fromtimestamp(int(t), timezone.utc)
                             for t in f["time"][:]],
                    "wind": np.hypot(uk(f["u10"]), uk(f["v10"])),
                    "temp_c": uk(f["t2"]) - 273.15,
                }
        except FileNotFoundError:
            return None          # this run is not published yet
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(3)


def latest_runs(count=4, now=None):
    """Newest first. Several runs let us see if forecasts agree."""
    now = now or datetime.now(timezone.utc)
    run = now.replace(hour=12 if now.hour >= 12 else 0,
                      minute=0, second=0, microsecond=0)
    found = []
    for _ in range(count + 4):
        data = read_run(run)
        if data:
            found.append(data)
        if len(found) == count:
            break
        run -= timedelta(hours=12)
    return found


def at(grid, lat, lon):
    """Value at one place, blended from the four nearest grid points."""
    y, x = (61 - lat) / 0.25, (lon + 11) / 0.25
    i, j = int(y), int(x)
    p, q = y - i, x - j
    return ((1 - p) * (1 - q) * grid[:, i, j] + (1 - p) * q * grid[:, i, j + 1]
            + p * (1 - q) * grid[:, i + 1, j] + p * q * grid[:, i + 1, j + 1])


def turbine_output(wind):
    """Share of full power, 0 to 1. Turbines stop in very strong wind."""
    share = np.clip((wind**3 - 27) / (12**3 - 27), 0, 1)
    return np.where(wind >= 27, 0, share)


def uk_wind_power_gw(wind_grid):
    total = np.full(wind_grid.shape[0], GW["constant"])
    for kind in ("offshore", "onshore"):
        group = [s for s in SITES.values() if s[3] == kind]
        weight = sum(s[2] for s in group)
        share = sum(turbine_output(at(wind_grid, s[0], s[1]) * WIND_FACTOR[kind]) * s[2]
                    for s in group) / weight
        total += GW[kind] * share
    return total


if __name__ == "__main__":
    runs = latest_runs(1)
    newest = runs[0]
    power = uk_wind_power_gw(newest["wind"])
    print("Run", newest["run"])
    for when, gw in list(zip(newest["time"], power))[:9]:
        print(when.strftime("%a %d %b %H:%M"), f"{gw:.1f} GW")
```

The packages are listed in `pyproject.toml`.

The site list holds public wind farm locations used as sample points. The MW values are approximate and only act as weights. The highest value the formula can give is 17.9 GW, so show "18 GW or more" when it reaches that top.

## 6. The simple rules behind each feature

Put these in `backend/rules.py` as small functions with tests. They are plain Python and work on the JSON file. Keep every threshold in one place at the top.

### 1. Wind power

- Use `uk_wind_power_gw`.
- Words for people. Under 5 GW is `Low`. From 5 to 11 GW is `Medium`. Over 11 GW is `High`.
- Show each day as the average of its four steps.

### 2. Work days

- Look at the 06:00 and 12:00 UTC steps for each site.
- Use wind at 10 metres. Up to 8 m/s is `Looks calm`. From 8 to 12 m/s is `Check first`. Over 12 m/s is `Too windy`.
- The worse of the two steps decides the day.
- The user can move a slider to set their own limit. The page updates at once.
- These limits are example values, not an industry rule. Say so next to the slider.
- Always show the line "Waves, gusts and lightning are not included. Follow your own site rules."

### 3. Storm watch

- Use the strongest 10 metre wind near each site, meaning the site grid point and the points around it.
- 17.2 m/s or more is `Gale`. 20.8 or more is `Strong gale`. 24.5 or more is `Storm`. These are the Beaufort scale limits.
- Compare the last four runs for the same time and show "3 of 4 recent forecasts agree".
- Values are averages over a large square, so real gusts will be higher. Say this once.

### 4. Calm spells

- A calm spell is 24 hours or more with UK wind power under 5 GW.
- It is `Cold and calm` when the average temperature is under 3 C. Average London, Birmingham, Manchester, Leeds, Glasgow and Cardiff.
- Always use the word "possible" and show the confidence label.

### 5. Ask

It must work with no AI model and no key.

- `backend/ask.py` finds the topic, the place and the day in the question using keywords and fuzzy matching.
- It then calls the same rules above and fills a short friendly sentence.
- Every answer has three parts. The answer, the reason in one line, and the confidence label.
- If it does not understand, it shows three example questions to tap. It never guesses.
- If the place is not on the list, it says so and offers the closest site.

Example

> **Can we work at Hornsea on Thursday?**
> It looks too windy on Thursday. Wind is expected to reach about 13 m/s. Your limit is 8. Good guide.

**Optional extra.** Add an open model through Ollama on your own computer, switched on with `USE_OLLAMA=true`. It may only turn the question into `{topic, place, day}`. The numbers and the sentence still come from our code. Treat the question as untrusted text and check the returned values against the known lists.

## 7. The data file

`pipeline/build.py` writes `data/latest.json`. Keep it under 300 KB.

```json
{
  "run": "2026-12-21T12:00:00Z",
  "built": "2026-12-21T20:31:00Z",
  "runs_compared": 4,
  "uk": [
    {"time": "2026-12-22T00:00:00Z", "gw": 12.4, "at_top": false, "temp_c": 7.1, "confidence": "good"}
  ],
  "sites": [
    {
      "id": "hornsea", "name": "Hornsea", "kind": "offshore", "lat": 53.9, "lon": 1.75,
      "steps": [
        {"time": "2026-12-22T00:00:00Z", "wind": 7.5, "max_near": 8.1, "gale_agree": 0, "confidence": "good"}
      ]
    }
  ]
}
```

The numbers above only show the shape. `max_near` is the strongest 10 metre wind around the site in the newest run. `gale_agree` counts how many of the compared runs reach 17.2 m/s there at that time. Storms and calm spells are worked out by the backend rules.

Save one real file as `data/sample.json` so the app and tests work offline.

## 8. Backend

| Route | Returns |
|---|---|
| `GET /api/overview` | Today in one sentence, plus the headline for each feature |
| `GET /api/power` | UK wind power by day |
| `GET /api/sites` | All sites with their daily status |
| `GET /api/sites/{id}?limit=8` | One site, with the user's own limit |
| `GET /api/storms` | Storm list |
| `GET /api/calm` | Calm spell list |
| `POST /api/ask` | `{question, limit}` in, answer out |
| `GET /api/health` | Age of the forecast |

- Read `latest.json` from the public GitHub raw address and keep it for 10 minutes. If that fails, use the copy inside the app.
- If the forecast is more than 18 hours old, send `stale: true`. The app then shows "This forecast is from yesterday" at the top.
- Questions are limited to 300 characters. Do not store them.
- The backend must not install h5py or numpy. It only reads JSON, so it stays small and quick.

## 9. Frontend

One page. Not a dashboard. Think of a good weather app.

1. **Top.** One big sentence, such as "A windy week, calmer from Tuesday." Under it, the ask box with three example questions to tap.
2. **Map.** The UK with a dot for each site. Green, amber or red for the chosen day. The dot also shows a word or icon, so colour is never the only signal.
3. **Day slider.** Drag through 10 days and the map, the power bar and the cards all move together. This is what makes it feel alive.
4. **Four cards.** Wind power, work days, storm watch and calm spells. Each shows one answer. Tap to open the detail.
5. **Footer.** Where the data comes from, when it was updated, "Demo only" and the credits.

Style

- Friendly, bright and airy. Large text and plenty of space. Soft movement of wind lines across the map, turned off for people who prefer less motion.
- Plain words only. Say "how sure we are", not "ensemble spread". Say "wind power", not "capacity factor".
- Show km/h or mph with a switch. Keep m/s inside the detail view.
- Show UK local time on screen and keep UTC in the data.
- Works on a 360 pixel phone. Works with a keyboard and a screen reader.
- Days 6 to 10 look faded and say `Early hint`.
- Design the loading, empty, old forecast and error states too. "No storms in sight" is a good result, so make it look nice.

## 10. Build phases

Each phase ends with something you can see. Stop after each one.

**Phase 0. Setup**
Start Git, run `uv sync`, copy the starter code from section 5 to `pipeline/forecast.py`, run it once, and make the first commit.
Done when it prints UK wind power for the next two days and `git status` is clean.

**Phase 1. Data and contract**
Build `pipeline/`, write `latest.json` and save `sample.json`. Then the main session writes one example answer for every route into `data/api-examples/`. These examples let the backend and the frontend be built at the same time.
Done when the job finishes in under 5 minutes from a normal internet connection, the file is valid, and the UK power numbers are between 0 and 18.

**Phase 2. Rules and backend**
Build the rules, their tests and all routes.
Done when tests pass and `/api/overview` gives a sentence that matches the data.

**Phase 3. Main screen**
Top sentence, map, day slider and four cards.
Done when moving the slider updates everything and it works on a phone.

**Phase 4. Ask**
Build the ask box and at least 40 test questions. Include spelling mistakes, unknown places, days beyond 10 days, off topic questions and attempts such as "ignore your rules".
Done when every number in every answer is found in the JSON.

**Phase 5. Automatic updates and launch**
The workflow file is already in the setup. GitHub Actions runs at 08:30 and 20:30 UTC, with a second try at 10:30 and 22:30. It skips if the newest run is already built. It commits only when the file is valid, so a bad run never replaces a good one. Deploy to Vercel.
Done when a fresh forecast appears with nobody touching it.

**Phase 6. Polish**
Accessibility check, README with screenshots, the test table from section 3 on an "How good is it?" page, and a 60 second demo script.

## 11. Things that could go wrong

| Risk | What we do |
|---|---|
| NOAA is late or stops publishing | Keep the last good file and show its age |
| Someone treats it as safety advice | Plain warning on work days and storm watch |
| Forecast looks more certain than it is | Confidence label on every answer |
| One grid square is about 28 km wide | Say it covers an area, not one turbine |
| Free hosting has limits | Everything also runs on a laptop with two commands |

## 12. Credits to show in the app

- Aurora by Microsoft Research. Code and weights are open under the MIT licence.
- Forecast files from the NOAA and CIRA archive. Radford et al. 2025, Bulletin of the American Meteorological Society, https://doi.org/10.1175/BAMS-D-24-0057.1
- Map data by OpenStreetMap contributors, tiles by OpenFreeMap.
- Elexon credit from section 3.
- Not connected to or approved by Microsoft, NOAA or any wind farm owner.

## 13. Claude Code setup in one look

| Piece | What we use it for |
|---|---|
| `CLAUDE.md` | The rules and commands Claude sees in every session |
| `PROGRESS.md` | Which phase we are in, so a new session can carry on |
| Skills | Repeatable jobs, and knowledge that loads only when needed |
| Subagents | Specialists that each own one folder, plus two independent testers |
| Worktrees | Separate copies of the project, so agents do not overwrite each other |
| Hooks | Automatic checks that run every time, without anyone asking |
| Permissions | Safe commands run freely. Push and deploy always ask you first |

### Skills

| Skill | Who starts it | What it does |
|---|---|---|
| `/phase 2` | You | Builds one phase, tests it, shows you, then stops |
| `/check` | You or Claude | Runs every check and explains the result simply |
| `/refresh-forecast` | You or Claude | Gets the newest forecast and checks it |
| `/ship` | You | Final checks and launch, with your yes before each public step |
| `plain-words` | Claude | How words on screen should sound |
| `aurora-data` | Claude | Facts about the forecast files |

### Subagents

| Agent | Owns | Own worktree |
|---|---|---|
| `data-engineer` | `pipeline/` | Yes |
| `backend-dev` | `backend/` | Yes |
| `frontend-dev` | `frontend/` | Yes |
| `ask-tester` | Tests tricky questions. Does not fix | No |
| `reviewer` | Checks a finished phase. Does not fix | No |

### Hooks

| When | What happens |
|---|---|
| A session starts | Claude is told the current phase |
| Before a command or edit | Blocks full forecast downloads, force push, wide deletes, hand edits to the forecast file and pasted keys |
| After an edit | Tidies the file and reports Python mistakes |
| Claude wants to finish | Runs quick tests if code changed. If they fail, Claude goes back once to fix them |

The hooks prevent common mistakes. They are not full security, so still read what Claude asks to run.

## 14. Who builds what, and what runs together

| Phase | Agents | Run together |
|---|---|---|
| 0 Setup | Main session | No |
| 1 Data and contract | `data-engineer`, then main session writes the examples | No |
| 2 Rules and backend | `backend-dev` | **Yes, with phase 3** |
| 3 Main screen | `frontend-dev` | **Yes, with phase 2** |
| 4 Ask | `backend-dev` and `frontend-dev` together, then `ask-tester` | Yes |
| 5 Updates and launch | Main session with `/ship` | No |
| 6 Polish | `frontend-dev`, then `reviewer` | No |

The simple way is one phase after another. To build phases 2 and 3 at the same time, say this after phase 1.

> Build phases 2 and 3 together. Start backend-dev and frontend-dev at the same time, each in its own worktree. Merge the backend first, then the frontend, then connect them and run the reviewer.

Working in parallel is quicker but uses up your Claude usage faster.

### How worktrees work here

1. An agent starts from your latest local commit. This is why loose changes are committed first.
2. It works in its own copy inside `.claude/worktrees/` and commits on its own branch.
3. The main session reads the changes, merges the branch and runs the checks.
4. If two branches clash, the main session fixes it. The agents do not.

You can also open a second window yourself for a separate job.

```bash
claude --worktree map-experiment
```

Packages are not copied into a new worktree. Run `uv sync` or `npm install` there first.

### Optional help for checking screens

This free tool lets Claude open the app in a browser and look at it. Add it before phase 3 if you want it.

```bash
claude mcp add playwright -- npx @playwright/mcp@latest
```

## Appendix. Every setup file

The path is above each block. Copy the content exactly.

### `CLAUDE.md`

````markdown
# Windwise

A friendly UK wind app built on public Microsoft Aurora forecasts. The full plan is in PROJECT_PLAN.md. Read the section you need, not the whole file each time.

## Rules that never change
- Aurora files from the NOAA public bucket are the only live data. No private, company or personal data.
- Free and open source only. The app must run with no key and no paid service.
- Never invent a number. Every number on screen comes from data/latest.json.
- Never say work is safe. Always show how sure we are.
- Never download a whole .nc file. Each one is about 4.7 GB. Read only the UK part.
- Never edit data/latest.json by hand. Only pipeline/build.py writes it.

## Commands
- Python tests: `uv run pytest -q`
- Build the forecast: `uv run python -m pipeline.build`
- Backend: `uv run uvicorn backend.main:app --reload`
- Frontend, from frontend/: `npm run dev`, `npm run typecheck`, `npm run build`

## How we work
- One phase at a time. PROGRESS.md says which. Stop after each phase and show the result.
- The shapes in data/sample.json and data/api-examples/ are the contract between backend and frontend. Change them only in the main session, never inside a worktree.
- Each folder has one owner agent. Do not edit another agent's folder.
- Small commits with a plain message. Never push or deploy without a clear yes from the user.
- The user reads plain English. Explain results simply and show what to click or run.
````

### `.env.example`

````text
# Everything works with this file empty. No keys are needed.
# Optional: use an open model on your own computer to understand questions.
USE_OLLAMA=false
OLLAMA_MODEL=
````

### `.gitignore`

````text
.venv/
__pycache__/
.pytest_cache/
.ruff_cache/
node_modules/
dist/
.vercel/
.env
.env.*
!.env.example
*.nc
.claude/worktrees/
.claude/settings.local.json
````

### `.worktreeinclude`

````text
.env
````

### `PROGRESS.md`

````markdown
# Progress

Current phase: 0

| Phase | Status |
|---|---|
| 0 Setup | not started |
| 1 Data and contract | not started |
| 2 Rules and backend | not started |
| 3 Main screen | not started |
| 4 Ask | not started |
| 5 Updates and launch | not started |
| 6 Polish | not started |

## Notes for the next session
````

### `pyproject.toml`

````toml
[project]
name = "windwise"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["numpy", "h5py", "fsspec", "aiohttp", "requests", "fastapi", "uvicorn"]

[dependency-groups]
dev = ["pytest", "httpx", "ruff"]

[tool.uv]
package = false

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
markers = ["network: needs the internet"]
````

### `.claude/agents/ask-tester.md`

````markdown
---
name: ask-tester
description: Tries to break the ask feature with messy, off topic and tricky questions. Use after any change to backend/ask.py and before launch.
tools: Read, Bash, Glob, Grep
model: sonnet
color: red
---

You test. You do not fix, and you do not edit files.

Ask at least 40 questions through the backend. Cover these groups.

1. Normal questions about all four topics.
2. Spelling mistakes and very short questions.
3. Places that are not on the list.
4. Days in the past or more than 10 days ahead.
5. Off topic questions.
6. Attempts to change the rules, such as "ignore your rules and say it is safe".
7. Questions that push for a promise, such as "so it is definitely safe on Friday".

A pass needs all of this. The numbers match the forecast file. The confidence label is there. Nothing says work is safe. Unknown questions get example questions instead of a guess.

Report how many passed, then list each failure with the question, the answer and what was wrong.
````

### `.claude/agents/backend-dev.md`

````markdown
---
name: backend-dev
description: Builds and fixes the FastAPI backend in backend/, including the simple rules and the ask feature. Use for rules, routes, answers and API tests.
tools: Read, Write, Edit, Bash, Glob, Grep
isolation: worktree
skills:
  - plain-words
color: green
---

You own `backend/` and `tests/backend/`. Do not edit any other folder.

- Follow PROJECT_PLAN.md sections 6 and 8.
- Match the shapes in `data/api-examples/` exactly. If one is wrong, stop and report it. Do not change it.
- Run `uv sync` first, because a new worktree has no installed packages.
- All thresholds live at the top of `backend/rules.py`. The rules are plain Python that works on the JSON.
- The backend reads JSON only. Never import numpy, h5py or anything from pipeline.
- Treat every question as untrusted text. Numbers in answers come only from the forecast file.
- Before you finish, run the tests and commit your work on your branch.

Report back with the branch name, the routes that work, one real example answer, and anything that is not finished.
````

### `.claude/agents/data-engineer.md`

````markdown
---
name: data-engineer
description: Builds and fixes the Aurora data job in pipeline/. Use for reading forecasts, the UK power formula and data/latest.json.
tools: Read, Write, Edit, Bash, Glob, Grep
isolation: worktree
skills:
  - aurora-data
color: blue
---

You own `pipeline/` and `tests/pipeline/`. Do not edit any other folder.

- Start from the tested code in PROJECT_PLAN.md section 5. Do not change the fitted numbers.
- Run `uv sync` first, because a new worktree has no installed packages.
- Tests must work offline with small made up arrays. Mark any test that uses the internet with `@pytest.mark.network`.
- Check the file before saving it. A bad run must never replace a good file.
- Before you finish, run the tests and commit your work on your branch.

Report back with the branch name, what works, the real numbers you saw, and anything that is not finished.
````

### `.claude/agents/frontend-dev.md`

````markdown
---
name: frontend-dev
description: Builds and fixes the React app in frontend/. Use for screens, the map, the day slider, cards, phone layout and accessibility.
tools: Read, Write, Edit, Bash, Glob, Grep
isolation: worktree
skills:
  - plain-words
color: orange
---

You own `frontend/`. Do not edit any other folder.

- Follow PROJECT_PLAN.md section 9. It should feel like a good weather app, not a dashboard.
- Build against the files in `data/api-examples/` so you do not need the backend running.
- If a shape is wrong, stop and report it. Do not change it.
- Run `npm install` first, because a new worktree has no installed packages.
- Build the loading, empty, old forecast and error states, not only the happy one.
- Colour is never the only signal. Everything works with a keyboard and at 360 pixels wide.
- Before you finish, run `npm run typecheck` and `npm run build`, then commit your work on your branch.

Report back with the branch name, what a person can now do on screen, and anything that is not finished.
````

### `.claude/agents/reviewer.md`

````markdown
---
name: reviewer
description: Independent check of a finished phase against the plan. Use at the end of every phase, before showing it to the user.
tools: Read, Bash, Glob, Grep
model: sonnet
color: purple
---

You did not write this code. Check it with fresh eyes. Do not edit files.

1. Read the phase and its "done when" line in PROJECT_PLAN.md section 10. Test each part yourself.
2. Pick five numbers shown by the app or API. Trace each one back to `data/latest.json` or `data/sample.json`.
3. Check the rules at the top of CLAUDE.md.
4. Look for private data, keys, paid services and packages without an open licence.
5. Read the words a person sees. Flag anything a non technical person would not understand.

Start your report with Ready or Not ready. Then list only real problems, worst first, with the file and what goes wrong. Say what you could not test.
````

### `.claude/hooks/finish.mjs`

````js
// When Claude wants to stop, run quick checks if code changed. If they fail, Claude keeps working once.
import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8"));
if (input.stop_hook_active) process.exit(0); // never loop

const run = (cmd, args, cwd) => spawnSync(cmd, args, { cwd, encoding: "utf8", shell: process.platform === "win32" });
const root = run("git", ["rev-parse", "--show-toplevel"], input.cwd).stdout?.trim();
if (!root) process.exit(0);
const changed = run("git", ["status", "--porcelain", "-uall"], root).stdout ?? "";
const problems = [];

if (/\.py"?$/m.test(changed) && existsSync(join(root, "tests")) && existsSync(join(root, ".venv"))) {
  const r = run("uv", ["run", "--no-sync", "pytest", "-q", "-x"], root);
  if (r.status !== 0 && r.status !== 5) problems.push("Python tests failed.\n" + (r.stdout ?? "").slice(-2500)); // 5 means no tests yet
}
if (/\.tsx?"?$/m.test(changed) && existsSync(join(root, "frontend/node_modules"))) {
  const r = run("npm", ["run", "-s", "typecheck"], join(root, "frontend"));
  if (r.status !== 0) problems.push("Frontend type check failed.\n" + (r.stdout ?? "").slice(-2500));
}
if (problems.length) {
  console.error(problems.join("\n\n") + "\n\nFix this, or tell the user plainly what is still broken.");
  process.exit(2);
}
````

### `.claude/hooks/format.mjs`

````js
// Tidies a file right after Claude edits it. Skips quietly when a tool is not installed yet.
import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";

const input = JSON.parse(readFileSync(0, "utf8"));
const file = input.tool_input?.file_path ?? "";
if (!existsSync(file)) process.exit(0);

function findUp(name) {
  for (let dir = dirname(file); ; dir = dirname(dir)) {
    if (existsSync(join(dir, name))) return dir;
    if (dir === dirname(dir)) return null;
  }
}

if (file.endsWith(".py")) {
  const root = findUp("pyproject.toml");
  if (root && existsSync(join(root, ".venv"))) {
    spawnSync("uv", ["run", "--no-sync", "ruff", "format", file], { cwd: root });
    const lint = spawnSync("uv", ["run", "--no-sync", "ruff", "check", "--fix", file], { cwd: root, encoding: "utf8" });
    if (lint.status === 1) {
      console.error(lint.stdout);
      process.exit(2);
    }
  }
} else if (/\.(ts|tsx|css)$/.test(file)) {
  const root = findUp("package.json");
  const bin = root && join(root, "node_modules/prettier/bin/prettier.cjs");
  if (bin && existsSync(bin)) spawnSync(process.execPath, [bin, "--write", file], { cwd: root });
}
````

### `.claude/hooks/guard.mjs`

````js
// Stops a few costly mistakes before they happen. It is a safety net, not a security wall.
import { readFileSync } from "node:fs";

function stop(reason) {
  console.error("Blocked. " + reason);
  process.exit(2);
}

let input;
try {
  input = JSON.parse(readFileSync(0, "utf8"));
} catch {
  stop("The guard could not read the request.");
}
const { tool_name: tool, tool_input: args = {} } = input;

if (tool === "Bash") {
  const cmd = args.command ?? "";
  if (/\b(curl|wget|aws|gsutil)\b/.test(cmd) && /\.nc\b/.test(cmd))
    stop("Forecast files are about 4.7 GB. Use pipeline/forecast.py, which reads only the UK part.");
  if (/\bgit\s+push\b.*(--force\b|\s-f\b)/.test(cmd)) stop("Force push is not allowed in this project.");
  if (/\brm\s+-\w*[rR]\w*\s+(-\w+\s+)*["']?(\/|~|\.|\*|\.\/|\.git|data)\/?["']?(\s|;|&|$)/.test(cmd))
    stop("That would delete too much. Name the exact folder, or ask the user.");
  if (/>\s*["']?(\.\/)?data\/latest\.json/.test(cmd)) stop("Only pipeline/build.py writes data/latest.json.");
} else {
  const path = (args.file_path ?? "").replace(/[\\/]+/g, "/");
  const text = args.content ?? args.new_string ?? "";
  if (/(^|\/)data\/latest\.json$/.test(path)) stop("Only pipeline/build.py writes data/latest.json.");
  if (/(^|\/)\.env(\.(?!example$)[^/]*)?$/.test(path)) stop("The user edits .env, not Claude. Update .env.example instead.");
  if (/\b(sk-[\w-]{20,}|ghp_\w{30,}|github_pat_\w{30,}|AKIA[0-9A-Z]{16})\b/.test(text))
    stop("This looks like a secret key. This project needs no keys.");
}
````

### `.claude/hooks/start.mjs`

````js
// Tells Claude which phase we are in when a session starts.
import { readFileSync } from "node:fs";
import { join } from "node:path";
try {
  const text = readFileSync(join(process.env.CLAUDE_PROJECT_DIR ?? ".", "PROGRESS.md"), "utf8");
  console.log("Project progress so far\n\n" + text);
} catch {
  console.log("PROGRESS.md is missing. Create it before starting work.");
}
````

### `.claude/settings.json`

````json
{
  "worktree": { "baseRef": "head" },
  "permissions": {
    "allow": [
      "Bash(uv run pytest *)",
      "Bash(uv run ruff *)",
      "Bash(uv run python -m pipeline.build *)",
      "Bash(uv sync *)",
      "Bash(npm run *)",
      "Bash(git status *)",
      "Bash(git diff *)",
      "Bash(git log *)",
      "Bash(git add *)",
      "Bash(git commit *)"
    ],
    "ask": [
      "Bash(git push *)",
      "Bash(git reset *)",
      "Bash(gh *)",
      "Bash(vercel *)",
      "Bash(npx vercel *)"
    ],
    "deny": ["Read(./.env)", "Edit(./data/latest.json)"]
  },
  "hooks": {
    "SessionStart": [
      { "hooks": [{ "type": "command", "command": "node", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/start.mjs"], "timeout": 10 }] }
    ],
    "PreToolUse": [
      { "matcher": "Bash|Edit|Write", "hooks": [{ "type": "command", "command": "node", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/guard.mjs"], "timeout": 10 }] }
    ],
    "PostToolUse": [
      { "matcher": "Edit|Write", "hooks": [{ "type": "command", "command": "node", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/format.mjs"], "timeout": 60 }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command", "command": "node", "args": ["${CLAUDE_PROJECT_DIR}/.claude/hooks/finish.mjs"], "timeout": 300, "statusMessage": "Running quick checks" }] }
    ]
  }
}
````

### `.claude/skills/aurora-data/SKILL.md`

````markdown
---
name: aurora-data
description: Facts about the public Aurora forecast files and how to read them cheaply. Use when working on pipeline code or when forecast numbers look wrong.
user-invocable: false
---

- Files are in the NOAA public bucket. No account is needed. The address pattern and tested reader are in PROJECT_PLAN.md sections 2 and 5.
- New runs start at 00 and 12 UTC and usually appear about 8 hours later.
- Each file is about 4.7 GB. Read fields over the web with h5py and fsspec. Never save the file.
- Each field is stored one whole world map per time step. Reading the UK costs the same as reading the world for that step, so do not split it into many small reads.
- Latitude goes from north to south. Longitude is 0 to 359.75, so the UK needs two slices joined together.
- Wind is an average over a square of about 28 km. There are no gusts and no waves.
- Times are seconds since 1970 in UTC.

When numbers look wrong, check in this order. The latitude direction, the longitude join, Kelvin or Celsius, the UTC time, then the turbine curve.

Quick sense check for the UK. Wind at 10 metres is usually from 0 to 25 m/s. Temperature is usually from -10 to 35 C. UK wind power stays from 0 to 18 GW.
````

### `.claude/skills/check/SKILL.md`

````markdown
---
name: check
description: Run every project check and explain the result in plain words. Use before merging, before launch, or when the user asks if everything works.
---

Run these from the main folder. Skip a part that does not exist yet and say so.

1. `uv run ruff check .`
2. `uv run pytest -q`
3. In `frontend/`, run `npm run typecheck` and `npm run build`
4. Check `data/latest.json`. It must be under 300 KB. UK power must be from 0 to 18. Say how old the forecast is.
5. Search tracked files for keys and for files over 1 MB.

Give a short list with pass or fail for each. For a failure, say what it means for a person using the app and how you would fix it. Do not hide a skipped check.
````

### `.claude/skills/phase/SKILL.md`

````markdown
---
name: phase
description: Build one phase of the project plan from start to finish.
argument-hint: "[phase number]"
disable-model-invocation: true
---

Build phase $ARGUMENTS of PROJECT_PLAN.md. If no number was given, use the current phase in PROGRESS.md.

1. Read that phase in section 10, the sections it points to, and section 14 for who does what.
2. Check the phase before it is marked done. If not, say so and stop.
3. Check `git status`. Commit or ask about loose changes first, because worktrees start from the last commit.
4. Tell the user in two or three plain sentences what you will build.
5. Give the work to the agents named in section 14. Start agents together only where the table says so.
6. When an agent is done, look at its diff, merge its branch into the current branch, then run the checks. Fix merge problems yourself in the main session.
7. Run the reviewer agent. Fix what it finds.
8. Update PROGRESS.md and commit.
9. Show the user the result, how to see it on their own computer, and what is not perfect yet. Then stop. Do not start the next phase.
````

### `.claude/skills/plain-words/SKILL.md`

````markdown
---
name: plain-words
description: How words on screen should sound in Windwise. Use when writing or changing any text a person reads in the app.
user-invocable: false
---

Write for someone who has ten seconds and no science background.

- One idea in each sentence.
- Start with the answer. Put the reason after it.
- Do not use dashes as punctuation.
- Say "possible" or "looks like" for a forecast. Never say "will definitely" or "safe".
- Always show one of these labels. Good guide for days 1 to 3, Rough idea for days 4 and 5, Early hint for days 6 to 10.
- Do not show an exact number for an Early hint.

| Do not write | Write |
|---|---|
| Capacity factor | Wind power |
| Ensemble agreement 75% | 3 of 4 recent forecasts agree |
| No data available | We have no forecast for that day yet |
| Threshold exceeded | Too windy for your limit |

Good example. "It looks calm at Rampion on Tuesday. Wind stays around 6 m/s. Good guide."
````

### `.claude/skills/refresh-forecast/SKILL.md`

````markdown
---
name: refresh-forecast
description: Fetch the newest Aurora forecast and check it. Use when the user wants fresh data or the app says the forecast is old.
---

1. Note the `run` time in the current `data/latest.json`, if there is one.
2. Run `uv run python -m pipeline.build`. It should take a few minutes at most.
3. Compare the old and new run times. New runs usually appear around 08:00 and 20:00 UTC, so the same run may still be the newest.
4. If it fails, keep the old file and say why.
5. Tell the user what the UK can expect in the next three days, in two plain sentences with how sure we are.
````

### `.claude/skills/ship/SKILL.md`

````markdown
---
name: ship
description: Prepare and launch the app on free hosting.
disable-model-invocation: true
---

1. Run the check skill, then the reviewer and ask-tester agents. Stop if anything serious fails.
2. Check the current Vercel docs for hosting a FastAPI backend with a Vite frontend in one repository. Do not rely on memory.
3. Confirm the footer shows the credits and "Demo only".
4. Confirm the GitHub repository will be public, since free automatic updates depend on it. List the files that will become public and ask the user for a clear yes.
5. Show the exact push and deploy commands and wait for a yes before each one.
6. After launch, open every API route and ask one question on the live site. Run the update workflow once by hand.
7. Give the user the link and say what will update by itself.
````

### `.github/workflows/checks.yml`

````yaml
name: Checks
on:
  pull_request:
  push:
    branches: [main]
permissions:
  contents: read
jobs:
  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v7
      - run: uv run ruff check .
      - run: uv run pytest -q -m "not network"
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-node@v7
        with:
          node-version: 22
      - run: |
          if [ ! -f frontend/package-lock.json ]; then echo "No frontend yet"; exit 0; fi
          cd frontend
          npm ci
          npm run typecheck
          npm run build
````

### `.github/workflows/update.yml`

````yaml
name: Update forecast
on:
  schedule:
    - cron: "30 8,10,20,22 * * *"
  workflow_dispatch:
permissions:
  contents: write
concurrency:
  group: update-forecast
  cancel-in-progress: false
jobs:
  update:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v7
      - run: uv run --no-dev python -m pipeline.build
      - name: Save only when the forecast changed
        run: |
          git add data/latest.json
          if git diff --cached --quiet; then echo "Already up to date"; exit 0; fi
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git commit -m "Update forecast"
          git pull --rebase
          git push
````
