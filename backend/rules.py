"""The simple rules behind every answer.

Plain Python over the forecast JSON. Nothing here reads a file, the web or the
clock. The time now is always passed in. The exact wording and every edge are
described in data/api-examples/README.md.
"""

from datetime import datetime, timedelta, timezone
from functools import lru_cache

# Every threshold lives here.

STEP_HOURS = 6
MIN_STEPS_IN_DAY = 2
MAX_DAYS = 10

# UK wind power, in GW
LOW_POWER_BELOW = 5
HIGH_POWER_ABOVE = 11
TOP_POWER_FROM = 17.9

# Wind for work, in m/s at 10 metres
DEFAULT_LIMIT = 8
MIN_LIMIT = 3
MAX_LIMIT = 15
CHECK_MARGIN = 4
WORK_HOURS = (6, 12)
WORK_OVER_HOUR = 18

# Storms, in m/s at 10 metres, strongest first. These are Beaufort scale limits.
STORM_LEVELS = (("storm", 24.5), ("strong_gale", 20.8), ("gale", 17.2))

# Calm spells
CALM_BELOW = 5
CALM_MIN_HOURS = 24
COLD_BELOW = 3

# Old forecasts
STALE_AFTER_HOURS = 18

# The sentence looks at this many days after today.
SENTENCE_DAYS = 6

CONFIDENCE_ORDER = ("good", "rough", "hint")  # most sure first

WORK_NOTE = "Waves, gusts and lightning are not included. Follow your own site rules."
STORM_NOTE = "These are averages over a large area. Real gusts will be higher."

POWER_ORDER = ("low", "medium", "high")
POWER_WORDS = {"low": "calm", "medium": "breezy", "high": "windy"}
STORM_WORDS = {"gale": "Gale", "strong_gale": "Strong gale", "storm": "Storm"}


# Times


@lru_cache(maxsize=256)  # a forecast has the same few times over and over
def from_iso(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def iso(when):
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day_of(step):
    return step["time"][:10]


def hour_of(step):
    return int(step["time"][11:13])


def today(now):
    return now.astimezone(timezone.utc).date().isoformat()


def weekday(date):
    return datetime.fromisoformat(date).strftime("%A")


# Small helpers


def average(values):
    """One decimal. Adding 0 turns -0.0 into 0.0."""
    return round(sum(values) / len(values), 1) + 0.0


def least_sure(steps):
    return max((s["confidence"] for s in steps), key=CONFIDENCE_ORDER.index)


def unless_hint(confidence, number):
    """An Early hint never carries an exact number."""
    return None if confidence == "hint" else number


def tidy_limit(limit):
    """Show 8 and not 8.0."""
    return int(limit) if limit == int(limit) else limit


def unbroken_runs(steps, matches):
    """Every group of neighbouring steps that all match."""
    runs, current = [], []
    for step in steps:
        if matches(step):
            current.append(step)
        elif current:
            runs.append(current)
            current = []
    return runs + [current] if current else runs


# Days


def shown_dates(forecast, now):
    """Today and later, 10 days at most, each with at least two steps."""
    counts = {}
    for step in forecast["uk"]:
        counts[day_of(step)] = counts.get(day_of(step), 0) + 1
    dates = [d for d, n in counts.items() if n >= MIN_STEPS_IN_DAY and d >= today(now)]
    return dates[:MAX_DAYS]


def step_end(step):
    """Each step stands for 6 hours."""
    return from_iso(step["time"]) + timedelta(hours=STEP_HOURS)


def steps_on(steps, date):
    return [s for s in steps if day_of(s) == date]


# Wind power


def power_level(gw):
    if gw < LOW_POWER_BELOW:
        return "low"
    return "high" if gw > HIGH_POWER_ABOVE else "medium"


def power_day(uk, date):
    steps = steps_on(uk, date)
    gw = average([s["gw"] for s in steps])
    confidence = least_sure(steps)
    return {
        "date": date,
        "weekday": weekday(date),
        "level": power_level(gw),
        "gw": unless_hint(confidence, gw),
        # The screen turns this into "18 GW or more", which is a number too.
        "at_top": confidence != "hint" and gw >= TOP_POWER_FROM,
        "steps_used": len(steps),
        "confidence": confidence,
    }


def power_days(forecast, now):
    return [power_day(forecast["uk"], date) for date in shown_dates(forecast, now)]


def power(forecast, now):
    return {"run": forecast["run"], "days": power_days(forecast, now)}


# Work days


def work_status(wind, limit):
    if wind <= limit:
        return "calm"
    # Rounding keeps a limit such as 8.1 from missing 12.1 by a hair.
    return "check" if wind <= round(limit + CHECK_MARGIN, 6) else "windy"


def work_over(date, now):
    """True once today's working steps have passed."""
    return date == today(now) and now.astimezone(timezone.utc).hour >= WORK_OVER_HOUR


def site_day(site, date, limit):
    steps = steps_on(site["steps"], date)
    # A day with a gap may have neither step. Then the strongest wind we do have
    # decides, which can only make the day look windier.
    working = [s for s in steps if hour_of(s) in WORK_HOURS] or steps
    wind = max(s["wind"] for s in working)
    confidence = least_sure(steps)
    return {
        "date": date,
        "weekday": weekday(date),
        "status": work_status(wind, limit),
        "wind": unless_hint(confidence, wind),
        "confidence": confidence,
    }


def site_steps(site, date):
    """Every step of a day. One Early hint step hides the numbers of the whole day."""
    steps = steps_on(site["steps"], date)
    confidence = least_sure(steps)
    return [
        {"time": s["time"], "wind": unless_hint(confidence, s["wind"])} for s in steps
    ]


def about(site):
    return {key: site[key] for key in ("id", "name", "kind", "lat", "lon")}


def sites(forecast, now, limit=DEFAULT_LIMIT):
    dates = shown_dates(forecast, now)
    return {
        "run": forecast["run"],
        "limit": tidy_limit(limit),
        "note": WORK_NOTE,
        "sites": [
            {**about(site), "days": [site_day(site, date, limit) for date in dates]}
            for site in forecast["sites"]
        ],
    }


def one_site(forecast, now, site_id, limit=DEFAULT_LIMIT):
    """One site with every step of each day, or None for a site we do not know."""
    site = next((s for s in forecast["sites"] if s["id"] == site_id), None)
    if site is None:
        return None
    return {
        "run": forecast["run"],
        "limit": tidy_limit(limit),
        "note": WORK_NOTE,
        **about(site),
        "days": [
            {**site_day(site, date, limit), "steps": site_steps(site, date)}
            for date in shown_dates(forecast, now)
        ],
    }


# Storms


def storm_level(wind):
    return next((name for name, start in STORM_LEVELS if wind >= start), None)


def storm_rank(level):
    """0 is the strongest."""
    return [name for name, _ in STORM_LEVELS].index(level)


def storm_list(forecast, now):
    """Every gale that is not over yet, with its true start."""
    found = []
    for site in forecast["sites"]:
        for run in unbroken_runs(site["steps"], lambda s: storm_level(s["max_near"])):
            if step_end(run[-1]) <= now:
                continue
            peak = max(run, key=lambda s: s["max_near"])  # the first one if equal
            confidence = least_sure(run)
            found.append(
                {
                    "site_id": site["id"],
                    "site_name": site["name"],
                    "level": storm_level(peak["max_near"]),
                    "start": run[0]["time"],
                    "end": run[-1]["time"],
                    "peak_time": peak["time"],
                    "peak_wind": unless_hint(confidence, peak["max_near"]),
                    "agree": peak["gale_agree"],
                    "runs": peak["gale_runs"],
                    "confidence": confidence,
                }
            )
    return sorted(
        found, key=lambda s: (s["start"], storm_rank(s["level"]), s["site_name"])
    )


def storms(forecast, now):
    return {
        "run": forecast["run"],
        "note": STORM_NOTE,
        "storms": storm_list(forecast, now),
    }


# Calm spells


def calm_spells(forecast, now):
    """Every calm spell that is not over yet, with its true start."""
    uk = forecast["uk"]
    spells = []
    for run in unbroken_runs(uk, lambda s: s["gw"] < CALM_BELOW):
        hours = len(run) * STEP_HOURS
        end = step_end(run[-1])
        if hours < CALM_MIN_HOURS or end <= now:
            continue
        temp = average([s["temp_c"] for s in run])
        confidence = least_sure(run)
        spells.append(
            {
                "kind": "cold_calm" if temp < COLD_BELOW else "calm",
                "start": run[0]["time"],
                "end": iso(end),
                "hours": unless_hint(confidence, hours),
                "reaches_forecast_end": run[-1] is uk[-1],
                "lowest_gw": unless_hint(confidence, min(s["gw"] for s in run)),
                "avg_temp_c": unless_hint(confidence, temp),
                "confidence": confidence,
            }
        )
    return spells


def calm(forecast, now):
    return {"run": forecast["run"], "spells": calm_spells(forecast, now)}


# Overview


def sentence(days):
    """The week in one line, from the power days."""
    levels = [POWER_ORDER.index(d["level"]) for d in days]
    word = POWER_WORDS[days[0]["level"]]
    for i in range(1, min(SENTENCE_DAYS + 1, len(days) - 1)):
        pair = levels[i : i + 2]
        if min(pair) > levels[0]:
            change = "windier"
        elif max(pair) < levels[0]:
            change = "calmer"
        else:
            continue
        possibly = "possibly " if days[i]["confidence"] == "hint" else ""
        return f"A {word} start, {possibly}{change} from {days[i]['weekday']}."
    # An old forecast can have only a few days left.
    span = "week" if len(days) >= 5 else "few days" if len(days) > 1 else "day"
    return f"A {word} {span} ahead."


def work_headline(calm_sites, total, over, hint):
    if over:
        return "Working hours are over for today"
    if hint:
        if calm_sites == 0:
            return "Calm sites look unlikely"
        if calm_sites * 2 > total:
            return "Many sites may be calm"
        return "A few sites may be calm"
    if calm_sites == 0:
        return "No site looks calm"
    if calm_sites == 1:
        return f"1 of {total} sites looks calm"
    return f"{calm_sites} of {total} sites look calm"


def work_card(forecast, date, now, limit, confidence):
    statuses = [site_day(s, date, limit)["status"] for s in forecast["sites"]]
    over = work_over(date, now)
    counts = {name: statuses.count(name) for name in ("calm", "check", "windy")}
    return {
        "headline": work_headline(
            counts["calm"], len(statuses), over, confidence == "hint"
        ),
        "over": over,
        **{name: unless_hint(confidence, n) for name, n in counts.items()},
    }


def storm_card(forecast, date, now, confidence):
    """Only this day's own steps count, and today only those that are not over."""
    strongest = {
        site["id"]: max(
            (s["max_near"] for s in steps_on(site["steps"], date) if step_end(s) > now),
            default=0,
        )
        for site in forecast["sites"]
    }
    level = storm_level(max(strongest.values()))
    ids = [site_id for site_id, wind in strongest.items() if storm_level(wind)]
    if level is None:
        headline = "No storms in sight"
    else:
        # The headline names the strongest level, so it counts only those sites.
        top = [i for i in ids if storm_level(strongest[i]) == level]
        if confidence == "hint":
            where = "some sites"
        elif len(top) > 1:
            where = f"{len(top)} sites"
        else:
            where = next(s["name"] for s in forecast["sites"] if s["id"] == top[0])
        headline = f"{STORM_WORDS[level]} possible near {where}"
    return {"headline": headline, "level": level, "site_ids": ids}


def calm_card(spells, date):
    """A spell belongs to every date it touches. Ending at 00:00 does not touch."""
    start = date + "T00:00:00Z"
    kinds = {s["kind"] for s in spells if s["start"][:10] <= date and s["end"] > start}
    if "cold_calm" in kinds:
        return {"headline": "Possible cold and calm spell", "kind": "cold_calm"}
    if kinds:
        return {"headline": "Possible calm spell", "kind": "calm"}
    return {"headline": "No calm spell in sight", "kind": None}


def overview(forecast, now, limit=DEFAULT_LIMIT):
    days = power_days(forecast, now)
    spells = calm_spells(forecast, now)
    return {
        "run": forecast["run"],
        "built": forecast["built"],
        "stale": is_stale(forecast, now),
        "sentence": sentence(days),
        "limit": tidy_limit(limit),
        "work_note": WORK_NOTE,
        "days": [
            {
                "date": day["date"],
                "weekday": day["weekday"],
                "confidence": day["confidence"],
                "power": {
                    "headline": f"{day['level'].capitalize()} wind power",
                    "level": day["level"],
                    "gw": day["gw"],
                    "at_top": day["at_top"],
                },
                "work": work_card(forecast, day["date"], now, limit, day["confidence"]),
                "storms": storm_card(forecast, day["date"], now, day["confidence"]),
                "calm": calm_card(spells, day["date"]),
            }
            for day in days
        ],
    }


# Age


def age(forecast, now):
    return max(now - from_iso(forecast["built"]), timedelta(0))


def is_stale(forecast, now):
    return age(forecast, now) > timedelta(hours=STALE_AFTER_HOURS)


def health(forecast, now):
    return {
        "status": "ok",
        "run": forecast["run"],
        "built": forecast["built"],
        "age_hours": round(age(forecast, now) / timedelta(hours=1), 1),
        "stale": is_stale(forecast, now),
    }
