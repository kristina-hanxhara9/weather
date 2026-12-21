"""Answers to typed questions.

backend/question.py reads the question. This file looks up the answer with the
same rules as every other route and puts it in a short sentence. The question is
untrusted text. It is never logged, kept or repeated. Every number in an answer
comes from the forecast or from the person's own limit, and is also in `values`.
"""

from datetime import date as calendar_date
from datetime import timedelta
from math import floor
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from backend import rules
from backend.places import closest_site
from backend.question import read

MAX_QUESTION = 300

# The same sums as the screen uses
UNITS = {"mph": ("mph", 2.236936), "kmh": ("km/h", 3.6), "ms": ("m/s", 1)}

FAR_REASON = "That day is too far ahead for an exact number."
OLD_REASON = "This forecast is old, so we have no exact number."
CANNOT_PROMISE = "We cannot promise that."


class Question(BaseModel):
    question: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION),
    ]
    limit: float = Field(
        rules.DEFAULT_LIMIT,
        ge=rules.MIN_LIMIT,
        le=rules.MAX_LIMIT,
        strict=True,
        allow_inf_nan=False,
    )
    unit: Literal["mph", "kmh", "ms"] = "mph"


# Words for days and numbers


def day_name(date, today, full=False):
    """today, tomorrow, Thursday or Monday 28 December."""
    day = calendar_date.fromisoformat(date)
    ahead = (day - today).days
    if ahead in (0, 1) and not full:
        return ("today", "tomorrow")[ahead]
    if full or ahead >= 7:
        return f"{day:%A} {day.day} {day:%B}"
    return f"{day:%A}"


def on_day(date, today, full=False):
    name = day_name(date, today, full)
    return name if name in ("today", "tomorrow") else f"on {name}"


def capital(text):
    return text[0].upper() + text[1:]


def speed_number(wind, unit):
    """Whole mph or km/h, rounded like the screen does. One decimal for m/s."""
    if unit == "ms":
        return f"{wind:.1f}".removesuffix(".0")
    return str(floor(wind * UNITS[unit][1] + 0.5))


def speed(wind, unit):
    return f"{speed_number(wind, unit)} {UNITS[unit][0]}"


def about_speed(wind, limit, unit):
    """Never lets a wind over the limit look equal to it."""
    same = speed_number(wind, unit) == speed_number(limit, unit)
    return f"{'just over' if wind > limit and same else 'about'} {speed(wind, unit)}"


class Answers:
    """Everything one answer needs. Each method gives the ten fields."""

    def __init__(self, forecast, now, limit, unit):
        self.forecast = forecast
        self.now = now
        self.limit = rules.tidy_limit(limit)
        self.unit = unit
        self.today = calendar_date.fromisoformat(rules.today(now))
        self.dates = rules.shown_dates(forecast, now)
        # A day needs a morning or midday step for work.
        steps = forecast["sites"][0]["steps"]
        self.work_dates = [
            d
            for d in self.dates
            if not rules.work_over(d, now)
            and any(
                rules.hour_of(s) in rules.WORK_HOURS for s in rules.steps_on(steps, d)
            )
        ]

    # Small helpers

    def on(self, date, full=False):
        return on_day(date, self.today, full)

    def day(self, date, full=False):
        return day_name(date, self.today, full)

    def site(self, site_id):
        return next(s for s in self.forecast["sites"] if s["id"] == site_id)

    def far_reason(self, date):
        """Even today can be an Early hint when the forecast is old."""
        near = self.day(date) in ("today", "tomorrow")
        return OLD_REASON if near else FAR_REASON

    def still_ahead(self, steps):
        return [s for s in steps if rules.step_end(s) > self.now]

    def answer(self, topic, answer, reason, **more):
        site = more.pop("site", None)
        fields = {
            "understood": True,
            "topic": topic,
            "place": {"id": site["id"], "name": site["name"]} if site else None,
            "date": None,
            "answer": answer,
            "reason": reason,
            "values": {},
            "confidence": None,
            "note": None,
            "suggestions": [],
        } | more
        if fields["confidence"] == "hint":
            fields["values"] = {}
        return fields

    # Questions to tap

    def suggest(self, topic, date=None, site=None):
        """A question that gets a real answer. The next day is used without a date."""
        if topic == "storms":
            near = f" near {site['name']}" if site else ""
            return f"Is a storm coming{near}{f' {self.on(date)}' if date else ''}?"
        if topic == "calm":
            if date:
                return f"Is a calm spell coming {self.on(date)}?"
            return "When will wind power drop?"
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        dates = self.work_dates if topic == "work" else self.dates
        if date is None and dates:
            date = tomorrow if tomorrow in dates else dates[0]
        if topic == "work" and date:
            if site:
                return f"Can we work at {site['name']} {self.on(date)}?"
            return f"Where can we work {self.on(date)}?"
        date = date or self.dates[0]
        return f"How much wind power will the UK make {self.on(date)}?"

    def three_suggestions(self):
        first = self.forecast["sites"][0]
        work = self.suggest("work" if self.work_dates else "calm", site=first)
        return [work, self.suggest("power"), self.suggest("storms")]

    # When there is no forecast behind the answer

    def not_understood(self):
        return self.answer(
            None,
            "Sorry, we did not understand that.",
            "Try one of these questions.",
            understood=False,
            suggestions=self.three_suggestions(),
        )

    def one_at_a_time(self, topic, sites, dates):
        usable = self.work_dates if topic == "work" else self.dates
        dates = [d for d in dates if d in usable]
        if len(sites) > 1:
            pairs = [(site, dates[0] if dates else None) for site in sites]
        else:
            site = sites[0] if sites else None
            pairs = [(site, d) for d in dates or [None]]
        asks = [self.suggest(topic, date, site) for site, date in pairs]
        return self.answer(
            topic,
            "Please ask about one site and one day at a time.",
            "Then we can give you a clear answer.",
            suggestions=list(dict.fromkeys(asks))[:2],
        )

    def whole_uk_only(self, topic):
        return self.answer(
            topic,
            "We only have wind power for the whole UK.",
            "We cannot split it by site or region.",
            suggestions=[self.suggest(topic)],
        )

    def unknown_town(self, topic, town):
        closest = closest_site(town, self.forecast["sites"])
        total = len(self.forecast["sites"])
        return self.answer(
            topic,
            f"{town} is not on our list.",
            f"We cover {total} wind farm sites. The closest one is {closest['name']}.",
            suggestions=[self.suggest(topic, site=closest)],
        )

    def unknown_place(self, topic):
        total = len(self.forecast["sites"])
        return self.answer(
            topic,
            "That place is not on our list.",
            f"We cover {total} wind farm sites around the UK.",
            suggestions=self.three_suggestions(),
        )

    def past(self, topic, site):
        return self.answer(
            topic,
            "We only look ahead.",
            "Our forecast starts today.",
            site=site,
            suggestions=[self.suggest(topic, site=site)],
        )

    def no_forecast(self, topic, site):
        last = self.day(self.dates[-1], full=True)
        ahead = len(self.dates)
        reason = f"We look {ahead} days ahead, up to {last}."
        return self.answer(
            topic,
            "We have no forecast for that day yet.",
            reason if ahead > 1 else f"Our forecast ends on {last}.",
            site=site,
            suggestions=[self.suggest(topic, site=site)],
        )

    def nothing_left(self, topic, site=None):
        """The last steps of an old forecast have passed."""
        return self.answer(
            topic,
            "We have no forecast for the rest of today.",
            "Please try again when a new forecast is out.",
            site=site,
            suggestions=[self.suggest("power")],
        )

    # Work

    def work_day_over(self, site):
        today = self.today.isoformat()
        reason = "Ask about tomorrow to see what comes next."
        if not self.work_dates:
            reason = "Please try again when a new forecast is out."
        return self.answer(
            "work",
            f"{rules.work_headline(0, 0, True, False)}.",
            reason,
            site=site,
            date=today,
            suggestions=[self.suggest("work", site=site)],
        )

    def wind_reason(self, wind):
        about = about_speed(wind, self.limit, self.unit)
        return f"Wind is expected to reach {about}. {self.limit_line()}"

    def limit_line(self):
        return f"Your limit is {speed(self.limit, self.unit)}."

    def work_answer(self, answer, day, reason, values, site=None):
        """One work day, with its number taken away for an Early hint."""
        hint = day["confidence"] == "hint"
        return self.answer(
            "work",
            answer,
            self.far_reason(day["date"]) if hint else reason(),
            site=site,
            date=day["date"],
            values={**values, "limit": self.limit},
            confidence=day["confidence"],
            note=rules.WORK_NOTE,
        )

    def work_at(self, site, date, full):
        day = rules.site_day(site, date, self.limit)
        look = {"calm": "calm", "check": "breezy", "windy": "too windy"}[day["status"]]
        start = "It may be" if day["confidence"] == "hint" else "It looks"
        answer = f"{start} {look} at {site['name']} {self.on(date, full)}."
        if day["status"] == "check":
            answer += " Check first."
        wind = day["wind"]
        return self.work_answer(
            answer, day, lambda: self.wind_reason(wind), {"wind": wind}, site
        )

    def first_calm_day(self, site):
        for date in self.work_dates:
            day = rules.site_day(site, date, self.limit)
            if day["status"] == "calm":
                verb = "may be" if day["confidence"] == "hint" else "looks"
                name = self.day(date)
                wind = day["wind"]
                return self.work_answer(
                    f"The first day that {verb} calm at {site['name']} is {name}.",
                    day,
                    lambda: self.wind_reason(wind),
                    {"wind": wind},
                    site,
                )
        return self.no_calm_day(f"at {site['name']}", site)

    def no_calm_day(self, where, site=None):
        return self.answer(
            "work",
            f"No day looks calm {where} for your limit.",
            "We looked at every day in our forecast.",
            site=site,
            confidence="hint",
            note=rules.WORK_NOTE,
        )

    def work_everywhere(self, date, full=False):
        days = [
            {**rules.site_day(s, date, self.limit), "name": s["name"]}
            for s in self.forecast["sites"]
        ]
        power = rules.power_day(self.forecast["uk"], date)
        confidence = rules.least_sure([power, *days])
        card = rules.work_card(self.forecast, date, self.now, self.limit, confidence)
        calmest = None
        if confidence != "hint":
            calmest = min(days, key=lambda d: d["wind"])

        def reason():
            about = about_speed(calmest["wind"], self.limit, self.unit)
            return f"The calmest is {calmest['name']} at {about}. {self.limit_line()}"

        return self.work_answer(
            f"{card['headline']} {self.on(date, full)}.",
            {"date": date, "confidence": confidence},
            reason,
            {"calm": card["calm"], "wind": calmest and calmest["wind"]},
        )

    def first_calm_anywhere(self):
        for date in self.work_dates:
            for site in self.forecast["sites"]:
                if rules.site_day(site, date, self.limit)["status"] == "calm":
                    return self.work_everywhere(date)
        return self.no_calm_day("at any site")

    def work(self, site, date, when, full):
        if rules.work_over(date, self.now) or not (date or self.work_dates):
            return self.work_day_over(site)
        if date is None and when:
            return self.first_calm_day(site) if site else self.first_calm_anywhere()
        date = date or self.work_dates[0]
        if date not in self.work_dates:
            reason = "Our forecast does not cover working hours that day."
            return self.no_forecast("work", site) | {"reason": reason}
        if site:
            return self.work_at(site, date, full)
        return self.work_everywhere(date, full)

    # Wind power

    def power_reason(self, day):
        if day["at_top"]:
            gw = f"{round(rules.TOP_POWER_FROM)} GW or more"
        else:
            gw = f"about {day['gw']} GW"
        return f"The UK could make {gw} on average."

    def power(self, date, pick, full):
        if date is None and pick:
            return self.power_pick(pick)
        if date is None:
            date = (self.work_dates or self.dates)[0]
        day = rules.power_day(self.forecast["uk"], date)
        hint = day["confidence"] == "hint"
        verb = "may be" if hint else "looks"
        return self.answer(
            "power",
            f"Wind power {verb} {day['level']} {self.on(date, full)}.",
            self.far_reason(date) if hint else self.power_reason(day),
            date=date,
            values={"gw": day["gw"]},
            confidence=day["confidence"],
        )

    def power_pick(self, pick):
        """The best or lowest day. Only days with a number can be compared."""
        days = [
            d
            for d in rules.power_days(self.forecast, self.now)
            if d["confidence"] != "hint"
        ]
        if not days:
            return self.answer(
                "power",
                "We cannot say which day is best for wind power.",
                "Every day in our forecast is only an early hint.",
                confidence="hint",
                suggestions=[self.suggest("power")],
            )
        choose = max if pick == "best" else min
        day = choose(days, key=lambda d: d["gw"])  # the earliest when equal
        word = "best" if pick == "best" else "lowest"
        compared = f"We compared the next {len(days)} days."
        if len(days) == 1:
            compared = "We could only look at one day."
        return self.answer(
            "power",
            f"{capital(self.day(day['date']))} looks {word} for wind power.",
            f"{self.power_reason(day)} {compared}",
            date=day["date"],
            values={"gw": day["gw"]},
            confidence=day["confidence"],
        )

    # Storms

    def storm_day(self, forecast, date):
        """The storm card of one day, how sure we are, and its strongest step."""
        steps = [
            (s, site)
            for site in forecast["sites"]
            for s in self.still_ahead(rules.steps_on(site["steps"], date))
        ]
        if not steps:
            return None
        days = [rules.steps_on(site["steps"], date) for site in forecast["sites"]]
        confidence = rules.least_sure([s for day in days for s in day])
        card = rules.storm_card(forecast, date, self.now, confidence)
        step, site = max(steps, key=lambda found: found[0]["max_near"])
        return {
            "date": date,
            "confidence": confidence,
            "card": card,
            "step": step,
            "site": site,
        }

    def storms(self, site, date, full):
        forecast = self.forecast
        if site:
            forecast = {**forecast, "sites": [site]}
        if date:
            days = [self.storm_day(forecast, date)]
        else:
            # The whole forecast, also the last hours that are not on the slider
            known = dict.fromkeys(map(rules.day_of, self.forecast["uk"]))
            days = [self.storm_day(forecast, d) for d in known]
        days = [d for d in days if d]
        if not days:
            return self.nothing_left("storms", site)
        stormy = [d for d in days if d["card"]["level"]]
        if not stormy:
            return self.no_storm(site, date, days, full)

        worst = min(stormy, key=lambda d: rules.storm_rank(d["card"]["level"]))
        level, step = worst["card"]["level"], worst["step"]
        hint = worst["confidence"] == "hint"
        headline = worst["card"]["headline"]
        if site:
            headline = f"{rules.STORM_WORDS[level]} possible near {site['name']}"
        # The headline says "4 sites" when more than one is that strong.
        one_site = site or headline.endswith(f" near {worst['site']['name']}")
        about = f"about {speed(step['max_near'], self.unit)}."
        if hint:
            reason = self.far_reason(worst["date"])
        else:
            reason = (
                f"Wind could reach {about}"
                if one_site
                else f"The strongest is near {worst['site']['name']} at {about}"
            )
            agree = f"{step['gale_agree']} of {step['gale_runs']}"
            reason += f" {agree} recent forecasts agree."
        if stormy[0] is not worst:
            reason += f" Gales are possible from {self.day(stormy[0]['date'])}."
        return self.answer(
            "storms",
            f"{headline} {self.on(worst['date'], full)}.",
            reason,
            site=site,
            date=worst["date"],
            values={
                "wind": step["max_near"],
                "agree": step["gale_agree"],
                "runs": step["gale_runs"],
            },
            confidence=worst["confidence"],
            note=rules.STORM_NOTE,
        )

    def ahead_words(self):
        if len(self.dates) == 1:
            return "in the rest of today"
        return f"in the next {len(self.dates)} days"

    def no_storm(self, site, date, days, full):
        near = f" near {site['name']}" if site else ""
        when = f" {self.on(date, full)}" if date else ""
        who = f"{site['name']} does not reach" if site else "No site reaches"
        span = self.ahead_words()
        if date:
            is_today = date == self.today.isoformat()
            span = "in the rest of today" if is_today else "that day"
        return self.answer(
            "storms",
            f"No storms in sight{near}{when}.",
            f"{who} gale strength {span}.",
            site=site,
            date=date,
            confidence=days[0]["confidence"] if date else "hint",
            note=rules.STORM_NOTE,
        )

    # Calm spells

    def calm(self, date, full):
        uk = self.forecast["uk"]
        ahead = self.still_ahead(uk)
        if date:
            ahead = rules.steps_on(ahead, date)
        if not ahead:
            return self.nothing_left("calm")
        for spell in rules.calm_spells(self.forecast, self.now):
            # Only the part of the spell that we were asked about and is not over
            steps = [s for s in ahead if spell["start"] <= s["time"] < spell["end"]]
            if steps:
                return self.calm_answer(spell, steps, date, full)
        lasts = "A calm spell is a full day or more of low wind power."
        if date:
            return self.answer(
                "calm",
                f"No calm spell in sight {self.on(date, full)}.",
                lasts,
                date=date,
                confidence=rules.power_day(uk, date)["confidence"],
            )
        return self.answer(
            "calm",
            "No calm spell in sight.",
            f"{lasts} We see none {self.ahead_words()}.",
            confidence="hint",
        )

    def calm_answer(self, spell, steps, date, full):
        first = rules.day_of(steps[0])
        one_day = rules.day_of(steps[-1]) == first and not spell["reaches_forecast_end"]
        if date or one_day:
            when = self.on(first, full)
        else:
            when = f"from {self.day(first)}"
        confidence = spell["confidence"]
        if date:
            confidence = rules.least_sure(
                [spell, rules.power_day(self.forecast["uk"], date)]
            )
        kind = "cold and calm" if spell["kind"] == "cold_calm" else "calm"
        lowest = min(s["gw"] for s in steps)
        hint = confidence == "hint"
        return self.answer(
            "calm",
            f"A {kind} spell is possible {when}.",
            self.far_reason(first)
            if hint
            else f"UK wind power could drop to about {lowest} GW.",
            date=first,
            values={"gw": lowest},
            confidence=confidence,
        )

    # Choosing the answer

    def reply(self, text):
        question = read(text, self.forecast["sites"], self.today)
        if question is None:
            return self.not_understood()
        topic, days = question.topic, question.days
        sites = [self.site(site_id) for site_id in question.sites]
        over = topic == "work" and rules.work_over(self.today.isoformat(), self.now)
        dates, ranges = days.resolve(today_is_over=over)
        if days.unclear:
            return self.not_understood()

        elsewhere = question.town or question.elsewhere
        if topic in ("power", "calm") and (sites or elsewhere):
            return self.whole_uk_only(topic)
        if sites and elsewhere:
            return self.one_at_a_time(topic, sites, [d.isoformat() for d in dates])
        if question.town and not question.elsewhere:
            return self.unknown_town(topic, question.town)
        if elsewhere:
            return self.unknown_place(topic)

        site = sites[0] if len(sites) == 1 else None
        today, last = self.today, calendar_date.fromisoformat(self.dates[-1])
        # Days we could answer for, from everything the question named
        named = sorted(
            {d for d in dates if today <= d <= last}
            | {
                today + timedelta(days=n)
                for n in range((last - today).days + 1)
                if any(a <= today + timedelta(days=n) <= b for a, b in ranges)
            }
        )
        past = days.past or any(d < today for d in dates)
        past = past or any(b < today for _, b in ranges)
        if past and not named:
            return self.past(topic, site)
        far = days.far or any(d > last for d in dates)
        far = far or any(a > last for a, _ in ranges)
        if far and not named and not past:
            return self.no_forecast(topic, site)

        many = len(dates) > 1 or bool(ranges) or days.spread or past or far
        everything = topic in ("storms", "calm") or question.when or question.pick
        if days.whole and not dates and not everything:
            many = True
        if many or len(sites) > 1:
            return self.one_at_a_time(topic, sites, [d.isoformat() for d in named])

        date = dates[0].isoformat() if dates else None
        if date and date not in self.dates:
            return self.no_forecast(topic, site)
        full = days.full
        if topic == "work":
            answer = self.work(site, date, question.when, full)
        elif topic == "power":
            answer = self.power(date, question.pick, full)
        elif topic == "storms":
            answer = self.storms(site, date, full)
        else:
            answer = self.calm(date, full)
        if question.promise and answer["confidence"]:
            answer["answer"] = f"{CANNOT_PROMISE} {answer['answer']}"
        return answer


def answer(forecast, now, asked):
    """The ten fields for one `Question`."""
    return Answers(forecast, now, asked.limit, asked.unit).reply(asked.question)
