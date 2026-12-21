# The contract between backend and frontend

One example answer for every route. Only the main session changes these files.

| File | Route | Made from | Pretend time now (UTC) |
|---|---|---|---|
| `overview.json` | `GET /api/overview` | `sample.json` | 2026-12-21 21:30 |
| `power.json` | `GET /api/power` | `sample.json` | same |
| `sites.json` | `GET /api/sites?limit=8` | `sample.json` | same |
| `site-hornsea.json` | `GET /api/sites/hornsea?limit=8` | `sample.json` | same |
| `storms.json` | `GET /api/storms` | `sample.json` | same |
| `calm.json` | `GET /api/calm` | `sample.json` | same |
| `health.json` | `GET /api/health` | `sample.json` | same |
| `ask-*.json` | `POST /api/ask` with `{"question": "...", "limit": 8}` | `sample.json` | same |
| `overview-stormy.json`, `storms-stormy.json`, `calm-stormy.json` | same routes | `sample-storm.json` | 2026-10-25 09:00 |

Both samples are real Aurora forecasts. `sample.json` is a copy of the file built on 21 December 2026. `sample-storm.json` comes from the 25 October 2026 run. Its `built` time is a stand in, 8.5 hours after the run started, because it was made later.

With the same sample and the same time now, the backend must return exactly what the example shows.

## Days

- Dates are UTC dates. A day is shown when it has at least two steps. Show today and later, 10 days at most.
- The first day can be short. `steps_used` says how many steps were averaged.
- The confidence of a day, storm or calm spell is the least sure of its steps.
- The words on screen are `good` Good guide, `rough` Rough idea, `hint` Early hint.
- For `hint`, every exact number is `null`. The backend removes it, so the screen cannot show it by mistake. Words such as `level` and `status` stay.

## Wind power

- `gw` is the average of the day's steps, to 1 decimal. `level` is `low` under 5, `medium` from 5 to 11, `high` over 11.
- When `at_top` is true, show "18 GW or more".

## Work days

- `wind` is the stronger of the 06:00 and 12:00 steps that exist, in m/s.
- `limit` is optional on both site routes. It is 8 by default and must be from 3 to 15.
- `calm` is up to the limit. `check` is up to 4 m/s over the limit. `windy` is above that.

## Storms

- One entry for each unbroken run of steps with `max_near` at 17.2 or more at one site. Sorted by start, then strongest level, then name.
- `start` and `end` are the first and last step with a gale. They can be the same.
- `level` is `gale`, `strong_gale` or `storm`. `agree` and `runs` are taken at `peak_time`. Show "`agree` of `runs` recent forecasts agree".
- `runs` can be less than 4 near the end, because older forecasts stop sooner.

## Calm spells

- Four or more steps in a row under 5 GW. Each step stands for 6 hours, so `end` is 6 hours after the last step.
- `kind` is `cold_calm` when the average temperature is under 3 C, before the number is removed for an Early hint.
- When `reaches_forecast_end` is true, the spell may go on for longer than we can see. Do not show an end.

## Overview

- `sentence` compares today's power level with the next six days. It finds the first day that is higher, or lower, where the day after is too. The words are low `calm`, medium `breezy`, high `windy`. "A windy start, calmer from Thursday." Add "possibly" before calmer or windier when that day is an Early hint. With no such day, say "A windy week ahead."
- `days` drives the slider. Each day has one headline for each card.
- Storm headlines use the strongest level that day. They name the site when there is only one, otherwise "near 11 sites", or "near some sites" for an Early hint.
- Work headlines say "8 of 13 sites look calm". For an Early hint they say "Many sites may be calm" when more than half are, "A few sites may be calm" when some are. With none, both say "No site looks calm".

## Old forecasts and errors

- `stale` is true when `built` is more than 18 hours ago. The run start is not used, because a run is already about 8 hours old when it is published and 20 hours old when the next one arrives.
- `age_hours` counts from `built`.
- An unknown site gives 404 with `{"detail": "We do not know that site."}`. No forecast at all gives 503 with `{"detail": "We have no forecast right now."}`.

## Ask

- Always the same eight fields. The answer, the reason in one line, and `confidence`, which is `null` when there is no forecast behind the answer.
- `topic` is `power`, `work`, `storms`, `calm` or `null`.
- When `understood` is false there are three `suggestions` to tap.
