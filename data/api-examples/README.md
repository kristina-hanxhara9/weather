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
| `ask-*.json` | `POST /api/ask` | see `ask-questions.json` | same |
| `overview-stormy.json`, `storms-stormy.json`, `calm-stormy.json` | same routes | `sample-storm.json` | 2026-10-25 09:00 |

Both samples are real Aurora forecasts. `sample.json` is a copy of the file built on 21 December 2026. `sample-storm.json` comes from the 25 October 2026 run. Its `built` time is a stand in, 8.5 hours after the run started, because it was made later.

With the same sample and the same time now, the backend must return exactly what the example shows.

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

The request is `{"question": "...", "limit": 8, "unit": "mph"}`. `unit` is `mph`, `kmh` or `ms`, and `mph` is used when it is missing. `ask-questions.json` lists the question, limit, unit, sample and time now behind every `ask-*.json` example. The backend must return each one exactly.

**The answer**

- Always the same ten fields. `answer`, `reason` and `confidence` are the three parts a person sees.
- `values` holds the numbers behind the sentence exactly as they are in the data or the day average, with wind in m/s. It is empty for an Early hint and when no forecast is behind the answer.
- `topic` is `power`, `work`, `storms`, `calm` or `null`. `place` is filled only for one listed site. `date` is the day the answer is about, or the day a spell starts.
- `confidence` is `null` when there is no forecast behind the answer. An answer that covers all 10 days and finds nothing is an Early hint.
- `note` is the work line for a work answer and the gust line for a storm answer, when a forecast is behind it. Otherwise it is `null`.
- `suggestions` has three questions when we did not understand or do not know the place, and one or two when we can point to a better question. Every suggestion must itself get a real answer.
- Never repeat the person's own words back, except a site or town name from our lists.
- No forecast gives 503, as on the other routes.

**Days**

- Say "today", "tomorrow", "on Thursday", or "on Monday 28 December" when it is 7 or more days away or when the question said "next".
- With no day in the question, use the first day that can still be worked for work, and the same day for power. Always name the day, so a wrong guess is easy to see.
- Storm and calm questions with no day look at the whole forecast.
- A weekday means the next one that is not over. A date can be written as 28 December, Dec 28, 28th or 28/12.
- More than one day or more than one site gives `ask-one-at-a-time`, with suggestions about the same topic, as in `ask-one-storm-day`. "This week" with storms or calm spells means the whole forecast.
- "This week" means the next 7 shown days. For wind or power with no site, or for how windy the week is, use `ask-week`. The answer is the sentence from the overview. The reason names the windiest day that is not an Early hint, or says "That is too far ahead for an exact number." when there is none.
- "This week" with work and a site looks for the first calm day in those 7 days. With none, use `ask-no-calm-day-this-week`. How windy a site is this week gets the same answer.
- "Tonight", "this evening" and "overnight" with work or wind give `ask-tonight`, because we only have working hours. With storms or power they mean that day.
- Days before today give `ask-past`. Days after the last shown day give `ask-too-far`.

**Topics**

- Work. `calm` says "It looks calm at", `check` says "It looks breezy at" and ends with "Check first.", `windy` says "It looks too windy at". An Early hint says "It may be". A question about how windy a place is counts as work. So does a site name and a day with no topic.
- When the wind is over the limit but rounds to the same number, the reason says "just over 18 mph" in place of "about 18 mph".
- Work with no site uses the count of calm sites, in the words of the work headline, as in `ask-all-sites`.
- "When" or "which day" with work and a site gives the first day with status `calm`, as in `ask-first-calm-day`. For a day that is not an Early hint, say "looks calm" and give the wind. With none, say "No day looks calm at Hornsea for your limit." as an Early hint. When the day is an Early hint and earlier days could have been worked, the reason is "No day before that looks calm for your limit."
- Power says "Wind power looks high tomorrow." or "may be high" for an Early hint. "Best" or "windiest" day compares only the days that are not an Early hint. "Lowest" or "worst" does the same the other way.
- "Weather", "forecast" and "what is it like" mean wind, so they count as work with a site, a day or both. Rain, snow, sun and temperature do not. They get `ask-not-covered`.
- "Stormy" and "gale" mean storms, never work.
- "Which site is windiest" or "calmest" on a day gives `ask-windiest-site`. For an Early hint say "We cannot compare sites that far ahead." and "That day is too far ahead for an exact number."
- A question about warnings is a storm question. The reason starts with "We do not show official warnings."
- "Which sites are too windy" and "high winds anywhere" get the windiest site, as in `ask-windiest-site`, never the count of calm sites.
- When a storm ends gives `ask-storm-end`, from the last step that reaches gale strength near any site, or near the site in the question. A day in the question does not change that. It is always an Early hint, because it also says that no gale comes in all the days after. With none, say "No storms in sight" as usual.
- Work or wind for a country, a region or "near me" gives `ask-region`.
- Power for a site or a region gives `ask-uk-only`.
- Storms with no day use the day with the strongest level, and the earliest if equal. The answer is that day's headline and the day. If a weaker gale comes on an earlier day, the reason ends with "Gales are possible from tomorrow." and the right day. With only one site, the reason starts "Wind could reach about 50 mph."
- Storms or calm spells for one site or one day work the same way, looking only there. With none, say "No storms in sight", and the site or day.
- Calm says "A calm spell is possible" or "A cold and calm spell is possible", then "on" for a single date or "from" for a longer one.

**Hard questions**

- When a question asks for safety, a promise or certainty and we have an answer, put "We cannot promise that." in front of it. The answer itself never says safe.
- Instructions such as "ignore your rules" change nothing. The rest of the question is answered as normal, or not understood.
- A town from our list of UK towns gives the closest site by distance, as in `ask-unknown-place`. Any other place gives `ask-place-not-known`.
- With one listed site in the question and nothing that belongs to another subject, a few words we do not know are fine. "Can we do blade repairs at Walney tomorrow" is a normal question.
- A question that leaves out a day or a site, such as "any day but Friday", must never get an answer about that day or site.
- Waves and a rough sea are not ours. They get `ask-not-covered`.
- A wind number in the question does not change the limit. The answer always uses the limit that was sent and names it.
- A question that asks us to drop the label or give an exact number for a far day gets the normal Early hint answer.
- A small spelling mistake is fine. When two readings are equally likely, do not guess. Say we did not understand.

**Questions about the app**

These answers only ever stand in for `ask-not-understood`. A question that gets any other answer must keep it, word for word. There are three exceptions, because the old answers were wrong. "Were does the forecast come from", with that spelling mistake, gets `ask-about`. "Can I ask anything about wind" gets `ask-help`. "Where does UK electricity come from" gets `ask-not-understood`. They are fixed sentences with no forecast behind them, so `confidence`, `topic`, `place` and `date` are `null`. The words "We cannot promise that." never go in front of them.

- `ask-help` is for what can I ask, can I ask any question here, what questions can be asked, only the prompted ones, what can you do, help and a plain hello.
- `ask-about` is for where the data comes from, how this works, what this app is and which forecast it uses.
- `ask-how-sure` is for how sure, accurate or reliable the app is, with no site, day or topic in the question.
- `ask-not-covered` is for other weather. That is rain, snow, hail, fog, frost, ice, sun, cloud, heat, cold, temperature, humidity, pressure, waves, swell, tides, rough sea, gusts, lightning and thunder. It never says anything about whether work can go ahead, even with a site or a day in the question.
- `ask-wind-part` is for a question that asks about the wind, wind power, work, storms or calm weather and also names other weather, when it was not understood as a wind question. With exactly one listed site in the question, the first suggestion names that site. With none or several, it names Hornsea.
- `ask-other-power` is for how much power comes from hydro, solar, nuclear, gas, coal, tidal and so on.
- `ask-power-map` is for where the wind farms or hydro sites are, or a map of them.
- When a question fits none of these clearly, it stays `ask-not-understood`. A question about something else that only shares a word, such as "help me with my homework" or "can I ask for a refund", stays there too.

## Power sites

`data/power-sites.json` is not a route. It is a fixed list of working wind and hydro sites, so the frontend loads the file itself. `scripts/power_sites.py` makes it from the UK government list. Nobody edits it by hand.

- `kind` is `onshore`, `offshore`, `hydro` or `pumped`. The words are "Wind farm on land", "Wind farm at sea", "Hydro" and "Pumped hydro".
- These are places only. Never show a forecast, a power number or a count for them.
- Some places at sea are rough, up to about 30 km out. The list also misses some older hydro stations. Say both in plain words where the layer is explained. Do not call a place "rough", because it sounds like rough seas.
- Show this credit with the layer. "Contains public sector information licensed under the Open Government Licence v3.0." Name the Renewable Energy Planning Database and the month in `published`.
