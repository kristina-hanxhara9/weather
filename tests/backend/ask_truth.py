"""What an answer should say, worked out again from the raw steps.

Nothing here uses backend/rules.py or backend/ask.py. The numbers below come from
data/api-examples/README.md. For the kind of answer we got, `expected` writes the
whole sentence from the forecast file, so every number, name and word has to be
right and in its own place.
"""

import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from backend.places import TOWNS  # only the coordinates

EXAMPLES = Path(__file__).resolve().parents[2] / "data" / "api-examples"
# Fixed answers about the app and about what it does not cover
ABOUT_US = [
    json.loads((EXAMPLES / f"ask-{name}.json").read_text(encoding="utf-8"))
    for name in "help about how-sure not-covered wind-part other-power power-map".split()
]

ORDER = ("good", "rough", "hint")
STORMS = ((24.5, "Storm"), (20.8, "Strong gale"), (17.2, "Gale"))
SPEEDS = {"mph": (2.236936, "mph"), "kmh": (3.6, "km/h")}
WORK_NOTE = "Waves, gusts and lightning are not included. Follow your own site rules."
STORM_NOTE = "These are averages over a large area. Real gusts will be higher."
PROMISE = "We cannot promise that. "
WARNING = "We do not show official warnings. "
FAR = "That day is too far ahead for an exact number."
OLD = "This forecast is old, so we have no exact number."
SPELL = "A calm spell is a full day or more of low wind power."


def moment(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)


def least_sure(steps):
    return max((s["confidence"] for s in steps), key=ORDER.index)


def mean(values):
    return round(sum(values) / len(values), 1)


def number(wind, unit):
    """Rounded like the screen."""
    if unit == "ms":
        return f"{wind:.1f}".removesuffix(".0")
    return str(math.floor(wind * SPEEDS[unit][0] + 0.5))


def speed(wind, unit):
    return f"{number(wind, unit)} {'m/s' if unit == 'ms' else SPEEDS[unit][1]}"


def level_of(wind):
    return next((name for start, name in STORMS if wind >= start), None)


def power_word(gw):
    return "low" if gw < 5 else "high" if gw > 11 else "medium"


def distance(a, b):
    """Kilometres over the globe."""
    (lat1, lon1), (lat2, lon2) = (map(math.radians, p) for p in (a, b))
    x = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 12742 * math.asin(math.sqrt(x))


class Truth:
    """One forecast, read by hand, at one moment."""

    def __init__(self, data, now):
        self.data, self.sites = data, data["sites"]
        self.now = moment(now)
        self.today = self.now.date().isoformat()
        self.uk = self.by_day(data["uk"])
        self.steps = {s["name"]: self.by_day(s["steps"]) for s in self.sites}
        self.dates = [d for d, s in self.uk.items() if len(s) > 1 and d >= self.today]
        self.dates = self.dates[:10]
        self.work_dates = [
            d
            for d in self.dates
            if self.work_steps(self.sites[0]["name"], d)
            and not (d == self.today and self.now.hour >= 18)
        ]
        # Steps whose 6 hours have not passed
        self.ahead = {
            t
            for t in (s["time"] for s in data["uk"])
            if moment(t) + timedelta(hours=6) > self.now
        }

    @staticmethod
    def by_day(steps):
        days = {}
        for step in steps:
            days.setdefault(step["time"][:10], []).append(step)
        return days

    def work_steps(self, name, date):
        return [s for s in self.steps[name][date] if s["time"][11:13] in ("06", "12")]

    def work_wind(self, name, date):
        return max(s["wind"] for s in self.work_steps(name, date))

    def gw(self, date):
        return mean([s["gw"] for s in self.uk[date]])

    def gales(self, names, date=None):
        """(step, site name) for each step still to come, in the order of the file."""
        return [
            (s, name)
            for name in names
            for day, steps in self.steps[name].items()
            for s in steps
            if s["time"] in self.ahead and date in (None, day)
        ]

    def spells(self):
        """Every calm spell as a list of steps."""
        spells, run = [], []
        for step in [*self.data["uk"], {"gw": 99}]:
            if step["gw"] < 5:
                run.append(step)
                continue
            if len(run) >= 4 and run[-1]["time"] in self.ahead:
                spells.append(run)
            run = []
        return spells

    def day(self, date, full=False):
        day = datetime.fromisoformat(date)
        away = (day.date() - self.now.date()).days
        if not full and away < 2:
            return ("today", "tomorrow")[away]
        if full or away >= 7:
            return f"{day:%A} {day.day} {day:%B}"
        return f"{day:%A}"

    def on(self, date, full=False):
        name = self.day(date, full)
        return name if name in ("today", "tomorrow") else f"on {name}"

    def far(self, date):
        return OLD if self.day(date) in ("today", "tomorrow") else FAR


def capital(text):
    return text[0].upper() + text[1:]


class Expected:
    """The right answer of the same kind as the one we got.

    `asked` is the date in the question or "all" when it had none. It is "first" for
    a question that looks for the first calm day, and None when the test does not say. Each method gives (answers, reason, values, confidence).
    There is more than one answer only when the day can be written in two ways.
    """

    def __init__(self, truth, answer, limit, unit, asked):
        self.truth, self.limit, self.unit, self.asked = truth, limit, unit, asked
        self.date = answer["date"]
        self.site = answer["place"] and answer["place"]["name"]
        self.text = answer["answer"].removeprefix(PROMISE)

    def ways(self, pattern):
        """The sentence with the day written short, or in full after "next"."""
        t = self.truth
        return [
            pattern.format(on=t.on(self.date, full), day=t.day(self.date, full))
            for full in (False, True)
        ]

    def wind_line(self, wind):
        limit = self.limit
        same = number(wind, self.unit) == number(limit, self.unit)
        return (
            f"{'just over' if wind > limit and same else 'about'} "
            f"{speed(wind, self.unit)}. Your limit is {speed(limit, self.unit)}."
        )

    def a_work_day(self):
        """The day in the question, or the first one that can still be worked."""
        t = self.truth
        assert self.date in t.work_dates, "not a day we can work"
        if self.asked == "all":
            assert self.date == t.work_dates[0], "not the first day"

    # Work

    def one_site(self):
        t = self.truth
        self.a_work_day()
        wind = t.work_wind(self.site, self.date)
        sure = least_sure(t.steps[self.site][self.date])
        look = "calm" if wind <= self.limit else "too windy"
        if self.limit < wind <= round(self.limit + 4, 6):
            look = "breezy"
        start = "It may be" if sure == "hint" else "It looks"
        check = " Check first." if look == "breezy" else ""
        return (
            self.ways(f"{start} {look} at {self.site} {{on}}.{check}"),
            f"Wind is expected to reach {self.wind_line(wind)}",
            {"wind": wind, "limit": self.limit},
            sure,
        )

    def first_day(self):
        t = self.truth
        winds = {d: t.work_wind(self.site, d) for d in t.work_dates}
        first = next(d for d, wind in winds.items() if wind <= self.limit)
        assert self.date == first, "not the first calm day"
        sure = least_sure(t.steps[self.site][first])
        verb = "may be" if sure == "hint" else "looks"
        reason = f"Wind is expected to reach {self.wind_line(winds[first])}"
        if sure == "hint" and first != t.work_dates[0]:
            reason = "No day before that looks calm for your limit."
        return (
            [f"The first day that {verb} calm at {self.site} is {t.day(first)}."],
            reason,
            {"wind": winds[first], "limit": self.limit},
            sure,
        )

    def no_calm_day(self):
        t = self.truth
        week = "this week" in self.text
        dates = t.dates[:7] if week else t.dates
        names = [self.site] if self.site else list(t.steps)
        calm = [
            d
            for d in t.work_dates
            for name in names
            if d in dates and t.work_wind(name, d) <= self.limit
        ]
        assert not calm, f"calm on {calm}"
        where = f"at {self.site or 'any site'}"
        if not week:
            answer = f"No day looks calm {where} for your limit."
            return [answer], "We looked at every day in our forecast.", {}, "hint"
        reason = f"We looked at the next {len(dates)} days for your limit."
        if len(dates) == 1:
            reason = "Our forecast only covers today."
        return [f"No day looks calm {where} this week."], reason, {}, "hint"

    def everywhere(self):
        t = self.truth
        self.a_work_day()
        if self.asked == "first":
            calm_days = [
                d
                for d in t.work_dates
                if any(t.work_wind(name, d) <= self.limit for name in t.steps)
            ]
            assert self.date == calm_days[0], f"it is {calm_days[0]}"
        winds = {name: t.work_wind(name, self.date) for name in t.steps}
        calm = sum(wind <= self.limit for wind in winds.values())
        days = [t.uk[self.date], *(t.steps[name][self.date] for name in winds)]
        sure = least_sure([s for day in days for s in day])
        if sure == "hint":
            count = "A few sites may be calm"
            if not calm:
                count = "Calm sites look unlikely"
            elif calm > len(winds) / 2:
                count = "Many sites may be calm"
        elif calm:
            verb = "looks" if calm == 1 else "look"
            count = f"{calm} of {len(winds)} sites {verb} calm"
        else:
            count = "No site looks calm"
        calmest = min(winds, key=winds.get)
        return (
            self.ways(f"{count} {{on}}."),
            f"The calmest is {calmest} at {self.wind_line(winds[calmest])}",
            {"calm": calm, "wind": winds[calmest], "limit": self.limit},
            sure,
        )

    def ranked_sites(self):
        t = self.truth
        self.a_work_day()
        winds = {name: t.work_wind(name, self.date) for name in t.steps}
        sure = least_sure([s for name in winds for s in t.steps[name][self.date]])
        if "cannot compare" in self.text:
            assert sure == "hint", "these sites can be compared"
            return ["We cannot compare sites that far ahead."], "", {}, sure
        assert sure != "hint", "too far ahead to compare"
        windiest = "windiest" in self.text
        best = (max if windiest else min)(winds, key=winds.get)
        assert self.site == best, f"it is {best}"
        word = "windiest" if windiest else "calmest"
        return (
            self.ways(f"{best} looks like the {word} site {{on}}."),
            f"Wind is expected to reach {self.wind_line(winds[best])}",
            {"wind": winds[best], "limit": self.limit},
            sure,
        )

    # Wind power

    def power_line(self, gw):
        about = "18 GW or more" if gw >= 17.9 else f"about {gw} GW"
        return f"The UK could make {about} on average."

    def power_day(self):
        t = self.truth
        assert self.date in t.dates
        if self.asked == "all":
            assert self.date == (t.work_dates or t.dates)[0], "not the first day"
        gw, sure = t.gw(self.date), least_sure(t.uk[self.date])
        verb = "may be" if sure == "hint" else "looks"
        return (
            self.ways(f"Wind power {verb} {power_word(gw)} {{on}}."),
            self.power_line(gw),
            {"gw": gw},
            sure,
        )

    def known_days(self):
        t = self.truth
        return {d: t.gw(d) for d in t.dates if least_sure(t.uk[d]) != "hint"}

    def best_day(self):
        days = self.known_days()
        if self.text.startswith("We cannot say"):
            assert not days
            answer = "We cannot say which day is best for wind power."
            return (
                [answer],
                "Every day in our forecast is only an early hint.",
                {},
                "hint",
            )
        best = "looks best" in self.text
        date = (max if best else min)(days, key=days.get)
        assert self.date == date, f"it is {date}"
        compared = f"We compared the next {len(days)} days."
        if len(days) == 1:
            compared = "We could only look at one day."
        name = capital(self.truth.day(date))
        return (
            [f"{name} looks {'best' if best else 'lowest'} for wind power."],
            f"{self.power_line(days[date])} {compared}",
            {"gw": days[date]},
            least_sure(self.truth.uk[date]),
        )

    def week(self):
        t = self.truth
        order = ("low", "medium", "high")
        levels = [order.index(power_word(t.gw(d))) for d in t.dates]
        word = ("calm", "breezy", "windy")[levels[0]]
        long = len(levels)
        span = "week" if long > 4 else "few days" if long > 1 else "day"
        sentence = f"A {word} {span} ahead."
        for i in range(1, 7):
            if i + 1 >= long:
                break
            up = levels[i] > levels[0] and levels[i + 1] > levels[0]
            down = levels[i] < levels[0] and levels[i + 1] < levels[0]
            if up or down:
                maybe = "possibly " * (least_sure(t.uk[t.dates[i]]) == "hint")
                change = "windier" if up else "calmer"
                name = f"{datetime.fromisoformat(t.dates[i]):%A}"
                sentence = f"A {word} start, {maybe}{change} from {name}."
                break
        days = self.known_days()
        reason = "That is too far ahead for an exact number."
        if days:
            windiest = capital(t.day(max(days, key=days.get)))
            reason = f"{windiest} looks like the windiest of the next {len(days)} days."
            if len(days) == 1:
                reason = f"{windiest} is the only day we can give a number for."
        sure = least_sure([s for d in t.dates[:7] for s in t.uk[d]])
        return [sentence], reason, {}, sure

    # Storms

    def storm(self):
        t = self.truth
        names = [self.site] if self.site else list(t.steps)
        gales = [(s, name) for s, name in t.gales(names) if level_of(s["max_near"])]
        today = [(s, name) for s, name in gales if s["time"][:10] == self.date]
        assert today, "no gale that day"
        strongest = max(today, key=lambda g: g[0]["max_near"])
        step, where = strongest
        wind, level = step["max_near"], level_of(step["max_near"])
        sure = least_sure([s for name in names for s in t.steps[name][self.date]])
        near = {name for s, name in today if level_of(s["max_near"]) == level}
        place = where
        if not self.site and sure == "hint":
            place = "some sites"
        elif len(near) > 1:
            place = f"{len(near)} sites"
        reason = f"Wind could reach about {speed(wind, self.unit)}."
        if len(near) > 1:
            reason = f"The strongest is near {where} at about {speed(wind, self.unit)}."
        reason += (
            f" {step['gale_agree']} of {step['gale_runs']} recent forecasts agree."
        )
        if sure == "hint":
            reason = t.far(self.date)
        # With no day in the question, this is the worst day of them all.
        ranks = {}
        for s, _ in gales:
            rank = [name for _, name in STORMS].index(level_of(s["max_near"]))
            ranks[s["time"][:10]] = min(rank, ranks.get(s["time"][:10], 9))
        worst = min(sorted(ranks), key=ranks.get)
        tail = f" Gales are possible from {t.day(min(ranks))}."
        reasons = [reason]
        if self.asked == "all":
            assert self.date == worst, f"the worst day is {worst}"
        if self.asked in ("all", None) and self.date == worst != min(ranks):
            reasons = [reason + tail] + [reason] * (self.asked is None)
        values = {"wind": wind, "agree": step["gale_agree"], "runs": step["gale_runs"]}
        return (
            self.ways(f"{level} possible near {place} {{on}}."),
            reasons,
            values,
            sure,
        )

    def no_storm(self):
        t = self.truth
        names = [self.site] if self.site else list(t.steps)
        gales = [
            (s["time"], name)
            for s, name in t.gales(names, self.date)
            if level_of(s["max_near"])
        ]
        assert not gales, f"there is a gale {gales[:1]}"
        near = f" near {self.site}" if self.site else ""
        who = f"{self.site} does not reach" if self.site else "No site reaches"
        if not self.date:
            assert self.asked in ("all", None), "it does not name the day"
            span = f"in the next {len(t.dates)} days"
            if len(t.dates) == 1:
                span = "in the rest of today"
            reason = f"{who} gale strength {span}."
            return [f"No storms in sight{near}."], reason, {}, "hint"
        span = "in the rest of today" if self.date == t.today else "that day"
        sure = least_sure([s for name in names for s in t.steps[name][self.date]])
        answers = self.ways(f"No storms in sight{near} {{on}}.")
        return answers, f"{who} gale strength {span}.", {}, sure

    def last_gale(self):
        t = self.truth
        names = [self.site] if self.site else list(t.steps)
        gales = [
            (s["time"], name) for s, name in t.gales(names) if level_of(s["max_near"])
        ]
        last = max(time for time, _ in gales)
        assert self.date == last[:10], f"the last gale is {last}"
        places = [name for time, name in gales if time == last]
        place = places[0] if len(places) == 1 else f"{len(places)} sites"
        who = f"{self.site} does not reach" if self.site else "no site reaches"
        reason = f"After that, {who} gale strength."
        if last == t.data["uk"][-1]["time"]:
            reason = "Our forecast ends there, so it may go on for longer."
        near = f" near {self.site}" if self.site else ""
        if not self.site:
            reason = f"It is near {place}. {reason}"
        return (
            [f"The last gale we see{near} is {t.day(self.date)}."],
            reason,
            {},
            "hint",
        )

    # Calm spells

    def spell_steps(self, date):
        """The first spell on that date, and its steps still to come."""
        for run in self.truth.spells():
            steps = [
                s
                for s in run
                if s["time"] in self.truth.ahead and date in (None, s["time"][:10])
            ]
            if steps:
                return run, steps
        return None, []

    def spell(self):
        t = self.truth
        whole_run, whole_steps = self.spell_steps(None)
        run, steps = self.spell_steps(self.date)
        assert run, "no calm spell then"
        kind = "calm"
        if mean([s["temp_c"] for s in run]) < 3:
            kind = "cold and calm"
        one_day = self.asked not in ("all", None)
        if self.asked is None:
            one_day = " from " not in self.text
        if not one_day:
            run, steps = whole_run, whole_steps
            assert self.date == steps[0]["time"][:10], "not the start of the spell"
        ends_here = (
            steps[-1]["time"][:10] == self.date and run[-1] is not t.data["uk"][-1]
        )
        sure = least_sure([*run, *(t.uk[self.date] if one_day else [])])
        lowest = min(s["gw"] for s in steps)
        word = "{on}" if one_day or ends_here else "from {day}"
        return (
            self.ways(f"A {kind} spell is possible {word}."),
            f"UK wind power could drop to about {lowest} GW.",
            {"gw": lowest},
            sure,
        )

    def no_spell(self):
        t = self.truth
        assert not self.spell_steps(self.date)[0], "there is a calm spell"
        if self.date:
            sure = least_sure(t.uk[self.date])
            return self.ways("No calm spell in sight {on}."), SPELL, {}, sure
        assert self.asked in ("all", None), "it does not name the day"
        span = f"in the next {len(t.dates)} days"
        if len(t.dates) == 1:
            span = "in the rest of today"
        return ["No calm spell in sight."], f"{SPELL} We see none {span}.", {}, "hint"

    # No forecast behind the answer

    def fixed(self):
        """Answers that say why we cannot help."""
        t = self.truth
        total = len(t.sites)
        name, words, _ = self.text.partition(" is not on our list")
        town = f"We cover {total} wind farm sites."
        if words and name in TOWNS:
            closest = min(
                t.sites, key=lambda s: distance(TOWNS[name], (s["lat"], s["lon"]))
            )
            town += f" The closest one is {closest['name']}."
        last = t.day(t.dates[-1], full=True)
        ahead = f"We look {len(t.dates)} days ahead, up to {last}."
        if len(t.dates) == 1:
            ahead = f"Our forecast ends on {last}."
        around = f"We cover {total} wind farm sites around the UK."
        ask_again = "Ask about tomorrow to see what comes next."
        if not t.work_dates:
            ask_again = "Please try again when a new forecast is out."
        reasons = {
            f"{name} is not on our list.": town,
            "Sorry, we did not understand that.": (
                "We only answer questions about wind in the UK. Try one of these."
            ),
            "Please ask about one site and one day at a time.": (
                "Then we can give you a clear answer."
            ),
            "We only have wind power for the whole UK.": (
                "We cannot split it by site or region."
            ),
            "That place is not on our list.": around,
            "We only answer for single sites.": around,
            "We only look at working hours.": (
                "That means the morning and the middle of the day."
            ),
            "We only look ahead.": "Our forecast starts today.",
            "We have no forecast for that day yet.": ahead,
            "We have no forecast for the rest of today.": (
                "Please try again when a new forecast is out."
            ),
            "Working hours are over for today.": ask_again,
        }
        fixed = [a["reason"] for a in ABOUT_US if a["answer"] == self.text]
        if fixed:
            return [self.text], fixed, {}, None
        reason = reasons[self.text]
        if self.text.startswith("Working hours are over"):
            assert t.now.hour >= 18 or not t.work_dates, "there is still time to work"
        elif self.text.startswith("We have no forecast for the rest"):
            assert not [d for d in t.dates if d > t.today], "there are more days"
        elif self.text.startswith("We have no forecast for that day"):
            hours = "Our forecast does not cover working hours that day."
            reason = [reason, hours]
            in_reach = self.asked in t.work_dates
            assert not in_reach, "we do have that day"
        elif self.text.startswith("We only look ahead") and self.asked not in (
            "all",
            "first",
            None,
        ):
            assert self.asked < t.today, "that day is not in the past"
        return [self.text], reason, {}, None


KINDS = (
    (r"It (looks|may be) ", "one_site"),
    (r"The first day that ", "first_day"),
    (r"No day looks calm ", "no_calm_day"),
    (
        r"\d+ of \d+ sites |No site looks |Calm sites |Many sites |A few sites ",
        "everywhere",
    ),
    (r".* looks like the (windiest|calmest) site |We cannot compare ", "ranked_sites"),
    (r"Wind power (looks|may be) ", "power_day"),
    (r".* looks (best|lowest) for wind power|We cannot say which day ", "best_day"),
    (r"A \w+ ((week|few days|day) ahead|start, )", "week"),
    (r"(Storm|Strong gale|Gale) possible ", "storm"),
    (r"No storms in sight", "no_storm"),
    (r"The last gale ", "last_gale"),
    (r"A (cold and )?calm spell ", "spell"),
    (r"No calm spell ", "no_spell"),
)
TOPICS = {
    "one_site": "work",
    "first_day": "work",
    "no_calm_day": "work",
    "everywhere": "work",
    "ranked_sites": "work",
    "power_day": "power",
    "best_day": "power",
    "week": "power",
    "storm": "storms",
    "no_storm": "storms",
    "last_gale": "storms",
    "spell": "calm",
    "no_spell": "calm",
}
NOTES = {"work": WORK_NOTE, "storms": STORM_NOTE}


def check_truth(truth, answer, limit, unit, asked=None):
    """Every fact in the answer against the raw steps. Gives the kind of answer."""
    text = answer["answer"].removeprefix(PROMISE)
    reason = answer["reason"].removeprefix(WARNING)
    said = f"{answer['answer']} {answer['reason']}"
    kind = next((name for words, name in KINDS if re.match(words, text)), "fixed")
    try:
        right = Expected(truth, answer, limit, unit, asked)
        answers, reasons, values, sure = getattr(right, kind)()
    except AssertionError as problem:
        raise AssertionError(f"{problem}. {said}") from None
    if sure == "hint":
        values = {}
        if kind in ("one_site", "everywhere", "ranked_sites", "power_day", "spell"):
            reasons = truth.far(answer["date"])
        elif kind == "first_day" and "reach" in reasons:
            reasons = truth.far(answer["date"])
    if isinstance(reasons, str):
        reasons = [reasons]
    assert text in answers, f"{said} Expected {answers}"
    assert reason in reasons, f"{said} Expected {reasons}"
    assert answer["values"] == values, f"{said} Expected {values}"
    assert answer["confidence"] == sure, f"{said} Expected {sure}"
    if kind != "fixed":
        topic = TOPICS[kind]
        assert (answer["topic"], answer["note"]) == (topic, NOTES.get(topic)), said
        assert asked != "first" or kind in ("first_day", "no_calm_day", "everywhere"), (
            said
        )
        if asked not in ("all", "first", None) and kind != "last_gale":
            assert answer["date"] == asked, f"{said} Asked about {asked}"
    else:
        assert answer["note"] is None, said
    return kind
