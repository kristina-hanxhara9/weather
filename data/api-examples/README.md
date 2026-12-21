# The contract between backend and frontend

One example answer for every route. Only the main session changes these files.

| File | Route | Made from | Pretend time now (UTC) |
|---|---|---|---|
| `overview.json` | `GET /api/overview?limit=8` | `sample.json` | 2026-12-21 21:30 |
| `power.json` | `GET /api/power` | `sample.json` | same |
| `sites.json` | `GET /api/sites?limit=8` | `sample.json` | same |
| `site-hornsea.json` | `GET /api/sites/hornsea?limit=8` | `sample.json` | same |
| `storms.json` | `GET /api/storms` | `sample.json` | same |
| `calm.json` | `GET /api/calm` | `sample.json` | same |
| `health.json` | `GET /api/health` | `sample.json` | same |
| `ask-*.json` | `POST /api/ask`, questions listed below | `sample.json` | same |
| `overview-stormy.json`, `storms-stormy.json`, `calm-stormy.json` | same routes | `sample-storm.json` | 2026-10-25 09:00 |

Both samples are real Aurora forecasts. `sample.json` is a copy of the file built on 21 December 2026. `sample-storm.json` comes from the 25 October 2026 run. Its `built` time is a stand in, 8.5 hours after the run started, because it was made later.

With the same sample and the same time now, the backend must return exactly what the example shows. For Ask, that applies to the questions listed below.

Averages are `round(sum(values) / len(values), 1)` in Python. Every level is decided from the rounded number that is shown.

## Days

- Dates are UTC dates. A day is shown when it has at least two steps. Show today and later, 10 days at most.
- The first day can be short. `steps_used` says how many steps were averaged.
- The confidence of a day, storm or calm spell is the least sure of its steps.
- The words on screen are `good` Good guide, `rough` Rough idea, `hint` Early hint.
- For `hint`, every exact number is `null`. The backend removes it, so the screen cannot show it by mistake. This covers wind, power, temperature, site counts and hours. Words such as `level` and `status` stay, and so do `site_ids`, `agree`, `runs` and the times. For a hint, show the weekday and date but not the hour.
- Wind is in m/s in every number field. The frontend turns it into whole mph or km/h. The detail view may show m/s to 1 decimal.

## Wind power

- `gw` is the average of the day's steps, to 1 decimal. `level` is `low` under 5, `medium` from 5 to 11, `high` over 11.
- `at_top` for a day is true when its rounded average reaches 17.9. Then show "18 GW or more". It is always false for an Early hint, because that is a number too.

## Work days

- `wind` is the stronger of the 06:00 and 12:00 steps that exist, in m/s.
- `limit` is optional on the overview, on both site routes and in Ask. It is 8 by default and must be from 3 to 15, or the answer is 422. Every work count and status uses it.
- `calm` is up to the limit. `check` is up to 4 m/s over the limit. `windy` is above that.
- `note` and `work_note` hold the line about waves, gusts and lightning. Show it wherever work days are shown.
- `over` is true for today from 18:00 UTC, because the 06:00 and 12:00 steps have passed. The slider then opens on tomorrow. If someone goes back to today, the screen says that working hours are over.
- When a wind and a limit round to the same mph or km/h but the wind is higher, show "over 18 mph".

## Storms

- One entry for each unbroken run of steps with `max_near` at 17.2 or more at one site. Sorted by start, then strongest level, then name.
- `start` and `end` are the first and last step with a gale. They can be the same.
- `level` is `gale`, `strong_gale` or `storm`. `agree` and `runs` are taken at `peak_time`. Show "`agree` of `runs` recent forecasts agree".
- `runs` can be less than 4 near the end, because older forecasts stop sooner.
- Show `note` once with the storm list.
- Storms and calm spells that began before today keep their true start. They are left out once their last 6 hour step has passed. Both lists cover the whole forecast, so they can reach a few hours past the 10 days on the slider.

## Calm spells

- Four or more steps in a row under 5 GW. Each step stands for 6 hours, so `end` is 6 hours after the last step.
- `kind` is `cold_calm` when the average temperature is under 3 C, before the number is removed for an Early hint.
- When `reaches_forecast_end` is true, the spell may go on for longer than we can see. Do not show an end.

## Overview

`days` drives the slider. Each day has one headline for each card.

**Sentence.** The words are low `calm`, medium `breezy`, high `windy`.

1. Start with today's power level. Look at the next six days in order.
2. Find the first day that is higher than today where the day after it is higher than today too. Do the same for lower. If both happen, use the one that comes first. A day with no day after it does not count.
3. If there is one, say "A windy start, calmer from Thursday." Use the word for today, then `windier` or `calmer`. Put "possibly" before that word when the day is an Early hint.
4. If there is none, say "A windy week ahead." with the word for today. When an old forecast has 2 to 4 days left, say "few days" in place of "week". With one day left, say "day".

**Power headline.** "Low wind power", "Medium wind power" or "High wind power".

**Work headline.** Use the first line that fits.

| When | Headline |
|---|---|
| `over` is true | Working hours are over for today |
| Early hint, no calm site | Calm sites look unlikely |
| Early hint, more than half calm | Many sites may be calm |
| Early hint, some calm | A few sites may be calm |
| No calm site | No site looks calm |
| One calm site | 1 of 13 sites looks calm |
| Otherwise | 8 of 13 sites look calm |

**Storm headline.** Use only that day's own steps. For today, leave out steps whose 6 hours have passed. `level` is the strongest left and `site_ids` lists every site with a gale, in the order of the data file. Say "No storms in sight", or the level followed by "possible near". Then name the site, or say "4 sites" when more than one reaches that level, or "some sites" for an Early hint. Sites with a weaker gale are not in that number, but they are in `site_ids`. The levels read Gale, Strong gale and Storm.

**Calm headline.** "No calm spell in sight", "Possible calm spell" or "Possible cold and calm spell". A spell belongs to every UTC date it touches. A spell that ends at 00:00 does not touch that date. Cold wins if two spells touch one day.

## Old forecasts and errors

- `stale` is true when `built` is more than 18 hours ago. The run start is not used, because a run is already about 8 hours old when it is published and 20 hours old when the next one arrives.
- `age_hours` counts from `built`.
- Every error is `{"detail": "..."}` with a plain sentence that can be shown as it is.
- An unknown site gives 404 with `{"detail": "We do not know that site."}`. No forecast at all gives 503 with `{"detail": "We have no forecast right now."}`.

## Ask

The request is `{"question": "...", "limit": 8, "unit": "mph"}`. `unit` is `mph`, `kmh` or `ms`, and `mph` is used when it is missing.

| Example | Question |
|---|---|
| `ask-work.json` | Can we work at Hornsea on Thursday? |
| `ask-early-hint.json` | Can we work at Hornsea on 28 December? |
| `ask-power.json` | How much wind power will the UK make tomorrow? |
| `ask-storms.json` | Is a storm coming? |
| `ask-calm.json` | When will wind power drop? |
| `ask-unknown-place.json` | Can we work at Inverness tomorrow? |
| `ask-too-far.json` | How much wind power on 20 January? |
| `ask-not-understood.json` | What is the best pizza? |

- Always the same ten fields. `answer`, `reason` in one line, and `confidence` are the three parts a person sees.
- `values` holds the numbers behind the sentence exactly as they are in the data or the day average, with wind in m/s. The sentence shows wind in whole mph or km/h. `values` is empty for an Early hint.
- `topic` is `power`, `work`, `storms`, `calm` or `null`. `place` and `date` are filled only when the answer is about one listed site or starts on one day.
- `confidence` is `null` when there is no forecast behind the answer.
- `note` is the work line for a work answer and the gust line for a storm answer. Otherwise it is `null`.
- When `understood` is false there are three `suggestions` to tap.
- For a work day, `calm` says "It looks calm at", `check` says "It looks breezy at" and ends with "Check first.", `windy` says "It looks too windy at". An Early hint says "It may be" in place of "It looks".
- A storm answer that covers all 10 days uses the least sure label, which is Early hint.
- Add the date to the weekday when the day is 7 or more days away.
- The closest site is worked out by distance, from a short list of UK towns kept in `backend/ask.py`. If the place is not in that list either, say it is not on our list and offer three example questions. Do not name a closest site.
