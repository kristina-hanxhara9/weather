"""Finds the days a question talks about.

It works on a list of plain lower case words and marks the ones it used, so the
rest of the question can be read without them.
"""

import re
from dataclasses import dataclass, field
from datetime import date, timedelta

WEEKDAYS = {
    "monday": 0,
    "tuesday": 1,
    "wednesday": 2,
    "thursday": 3,
    "friday": 4,
    "saturday": 5,
    "sunday": 6,
}
SHORT_WEEKDAYS = {
    "mon": 0,
    "tue": 1,
    "tues": 1,
    "wed": 2,
    "weds": 2,
    "thu": 3,
    "thur": 3,
    "thurs": 3,
    "fri": 4,
    "sat": 5,
    "sun": 6,
}
# "the sun" and "we sat" are not days.
NOT_BEFORE_SHORT = {"the", "i", "we", "he", "she", "it", "they", "is", "was", "get"}
MONTHS = {
    name: number
    for number, names in enumerate(
        (
            ("january", "jan"),
            ("february", "feb"),
            ("march", "mar"),
            ("april", "apr"),
            ("may",),
            ("june", "jun"),
            ("july", "jul"),
            ("august", "aug"),
            ("september", "sep", "sept"),
            ("october", "oct"),
            ("november", "nov"),
            ("december", "dec"),
        ),
        1,
    )
    for name in names
}
SURE_MONTHS = {m for m in MONTHS if len(m) > 3} - {"march", "sept"}
RELATIVE = {
    "today": 0,
    "todays": 0,
    "toady": 0,
    "todya": 0,
    "tonight": 0,
    "tonite": 0,
    "overnight": 0,
    "tomorrow": 1,
    "tomorrows": 1,
    "tomoz": 1,
    "tmoz": 1,
    "tomo": 1,
    "tmrow": 1,
    "tmrw": 1,
    "tmr": 1,
    "tmw": 1,
    "overmorrow": 2,
    "yesterday": -1,
    "yesterdays": -1,
}
HOLIDAYS = (
    (("christmas", "eve"), 12, 24),
    (("xmas", "eve"), 12, 24),
    (("christmas", "day"), 12, 25),
    (("xmas", "day"), 12, 25),
    (("christmas",), 12, 25),
    (("xmas",), 12, 25),
    (("boxing", "day"), 12, 26),
    (("new", "years", "eve"), 12, 31),
    (("new", "year", "eve"), 12, 31),
    (("hogmanay",), 12, 31),
    (("new", "years", "day"), 1, 1),
    (("new", "year", "day"), 1, 1),
    (("new", "year"), 1, 1),
    (("halloween",), 10, 31),
    (("bonfire", "night"), 11, 5),
)
# Days we cannot place. It is better to say we did not understand.
UNCLEAR = {"easter", "summer", "winter", "spring", "autumn", "birthday", "holiday"}

NUMBERS = {
    word: number
    for number, word in enumerate(
        "one two three four five six seven eight nine ten eleven twelve".split(), 1
    )
}
ORDINALS = {
    word: number
    for number, word in enumerate(
        "first second third fourth fifth sixth seventh eighth ninth tenth eleventh "
        "twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth "
        "nineteenth twentieth".split(),
        1,
    )
} | {"thirtieth": 30}
TENS = {"twenty": 20, "thirty": 30}

SPANS = {"day": 1, "days": 1, "week": 7, "weeks": 7, "fortnight": 14, "fortnights": 14}
LONG_SPANS = {"month", "months", "year", "years", "decade", "decades", "century"}
HOUR_SPANS = {"hour", "hours", "hrs", "hr", "minutes", "mins", "minute"}
SEVERAL = {"few", "couple", "several", "some", "many", "coming", "following"}

# A number in front of one of these is an amount and never a day.
UNITS = {
    *SPANS,
    *LONG_SPANS,
    *HOUR_SPANS,
    *"mph kmh kph ms mps knots knot kn kts kt km miles mile metres meters metre m "
    "gw gigawatt gigawatts mw megawatt megawatts kw kwh gwh mwh percent degrees c f "
    "sites site farms farm turbines turbine places people runs forecasts gale gales "
    "storm storms per".split(),
}
# "before Friday" is about more than one day.
SPREAD = {"before", "after", "until", "till", "from", "since", "between", "by"}
SPREAD |= {"through", "beyond", "past"}
UP_TO = {"before", "until", "till", "by"}
NIGHT = {"tonight", "tonite", "overnight", "night", "evening"}
# Ordinary words that are one slip away from a day or a month
NOT_DAYS = {"sundry", "remember", "match", "marsh", "marco"}
PAST_WORDS = {"did", "was", "were", "had", "happened", "didnt", "wasnt"}
NOT_PAST = {"can", "could", "will", "going", "is", "are", "should", "wondering"}

FAR = "far"  # after anything we could know
PAST = "past"
FAR_AWAY = 3000  # days, so that very large numbers stay easy to handle


def slips(a, b, most):
    """Spelling slips between two words. Swapped neighbours count once.

    Gives a number above `most` as soon as the words are clearly different.
    """
    if a == b:
        return 0
    if abs(len(a) - len(b)) > most:
        return most + 1
    before, last = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        row = [i]
        for j, y in enumerate(b, 1):
            cost = min(last[j] + 1, row[-1] + 1, last[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                cost = min(cost, before[j - 2] + 1)
            row.append(cost)
        if min(row) > most:
            return most + 1
        before, last = last, row
    return last[-1]


def closest_word(word, choices, most):
    """The one choice within `most` slips, or None when none or two are as close."""
    scored = [(slips(word, c, most), c) for c in choices]
    best = min((s for s, _ in scored), default=most + 1)
    names = [c for s, c in scored if s == best]
    return names[0] if best <= most and len(names) == 1 else None


def number(word):
    """A small whole number, written in digits or as a word."""
    if word in NUMBERS:
        return NUMBERS[word]
    if word.isascii() and word.isdigit():
        return int(word) if len(word) < 7 else FAR_AWAY
    return None


def is_digits(word):
    return word.isascii() and word.isdigit()


def ordinal(word):
    found = re.fullmatch(r"([0-9]{1,4})(?:st|nd|rd|th)", word)
    return int(found[1]) if found else None


def day_word(word):
    """tomorrow, tonight, a weekday and so on, with small spelling mistakes.

    Gives (kind, value), "unclear" when two readings are as close, or None.
    """
    if word in RELATIVE:
        return "relative", RELATIVE[word]
    if word.rstrip("s") in WEEKDAYS:
        return "weekday", WEEKDAYS[word.rstrip("s")]
    if len(word) < 5 or word in NOT_DAYS or word[-1] not in "yswto":
        return None
    near = [w for w in WEEKDAYS if slips(word, w, 1) == 1]
    if len(near) == 1:
        return "weekday", WEEKDAYS[near[0]]
    if near:
        return "unclear"
    if slips(word, "wednesday", 2) <= 2:
        return "weekday", 2
    for known in ("tomorrow", "yesterday"):
        if len(word) > 5 and slips(word, known, 2) <= 2:
            return "relative", RELATIVE[known]
    return None


def month_word(word, sure=False):
    """The month number. Spelling mistakes are only allowed next to a number."""
    if word in MONTHS:
        return MONTHS[word]
    if sure or len(word) < 5 or word in NOT_DAYS:
        return None
    known = closest_word(word, [m for m in MONTHS if len(m) > 4], 2)
    return MONTHS[known] if known and slips(word, known, 2) <= len(known) // 4 else None


def make_date(year, month, day):
    try:
        return date(year, month, day)
    except ValueError:
        return None


def nearest(today, month, day):
    """A date with no year. The closest one, so 31 December in January is past."""
    found = [make_date(y, month, day) for y in range(today.year - 1, today.year + 5)]
    return min(
        (d for d in found if d),
        key=lambda d: (abs((d - today).days), d < today),
        default=None,
    )


def next_numbered(today, day):
    """The next 28th, counting today."""
    for ahead in range(12):
        month = today.month - 1 + ahead
        found = make_date(today.year + month // 12, month % 12 + 1, day)
        if found and found >= today:
            return found
    return None


def month_end(year, month):
    return date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)


@dataclass
class Days:
    """What the question said about days, before we know the topic."""

    today: date
    words: list = field(default_factory=list, repr=False)
    dates: list = field(default_factory=list)  # (date, first word, last word)
    weekdays: list = field(default_factory=list)  # (weekday, said next, first, last)
    ranges: list = field(default_factory=list)  # (first date, last date)
    whole: bool = False  # "this week" and the like
    long: bool = False  # "the next 10 days", so more than a week
    several: bool = False  # "for 3 days" and "every day"
    spread: bool = False  # "before Friday" and "from Friday"
    up_to: bool = False  # only "before Friday" and the like
    night: bool = False  # tonight, or Friday evening
    past: bool = False
    far: bool = False
    now: bool = False  # a weak today, as in "tell me now"
    full: bool = False  # the question said next
    unclear: bool = False

    @property
    def said(self):
        return bool(
            self.dates
            or self.weekdays
            or self.ranges
            or self.whole
            or self.several
            or self.spread
            or self.past
            or self.far
            or self.unclear
        )

    def add(self, found, first, last):
        """A date, an offset in days, FAR, PAST or None for an impossible date."""
        if found is None:
            self.unclear = True
        elif found == FAR:
            self.far = True
        elif found == PAST:
            self.past = True
        else:
            if isinstance(found, int):
                if found > FAR_AWAY:
                    self.far = True
                    return
                found = self.today + timedelta(days=found)
            self.dates.append((found, first, last))

    def touch(self, end, start):
        """Side by side, as in "Monday 28" or "Monday the 28th"."""
        return start == end + 1 or (
            start == end + 2 and self.words[end + 1] in ("the", "of")
        )

    def resolve(self, today_is_over=False):
        """(dates, ranges) once the topic is known. A weekday is the next one."""
        dates = {d for d, _, _ in self.dates}
        for weekday, said_next, first, last in self.weekdays:
            same = [
                (d, a, b)
                for d, a, b in self.dates
                if d.weekday() == weekday or self.touch(last, a) or self.touch(b, first)
            ]
            if same:
                # "Tuesday 28 December" when it is a Monday has two readings.
                if any(d.weekday() != weekday for d, _, _ in same):
                    self.unclear = True
                continue
            ahead = (weekday - self.today.weekday()) % 7
            if ahead == 0 and (said_next or today_is_over):
                ahead = 7
            dates.add(self.today + timedelta(days=ahead))
        if self.now and not dates and not self.ranges:
            dates.add(self.today)
        ranges = [r for r in self.ranges if not any(r[0] <= d <= r[1] for d in dates)]
        return sorted(dates), ranges


def find_days(words, today, written):
    """Reads every day in `words`. `written` holds dates found as 28/12.

    Returns the days and the set of word positions that were used.
    """
    days, used, i = Days(today, words), set(), 0
    while i < len(words):
        length = one_day(words, i, today, written, days)
        if length:
            used.update(range(i, i + length))
            before = i - 1
            while before >= 0 and words[before] in ("the", "this", "next", "on"):
                before -= 1
            if before >= 0 and words[before] in SPREAD:
                days.spread = True
                days.up_to |= words[before] in UP_TO
                used.add(before)
        i += length or 1
    for i, word in enumerate(words):
        # "Last night" is used already, and "good evening" is only polite.
        if word in NIGHT and (word in RELATIVE or i not in used):
            days.night |= i == 0 or words[i - 1] != "good"
    if days.night and not days.said:
        days.dates.append((today, 0, 0))
    talks_of_past = PAST_WORDS & set(words) and not NOT_PAST & set(words)
    if talks_of_past and not days.dates:
        days.past, days.weekdays = True, []
    return days, used


def one_day(words, i, today, written, days):
    """Reads one day that starts at word i. Returns how many words it took."""

    def at(k):
        return words[i + k] if 0 <= i + k < len(words) else ""

    word = at(0)

    if word in written:
        days.add(written[word], i, i)
        return 1

    # The day after tomorrow
    skip = 1 if word == "the" else 0
    if at(skip) == "day" and at(skip + 1) in ("after", "before"):
        known = day_word(at(skip + 2))
        if at(skip + 1) == "after" and known == ("relative", 1):
            days.add(2, i, i + skip + 2)
            return skip + 3
        if at(skip + 1) == "before" and known == ("relative", -1):
            days.add(PAST, i, i)
            return skip + 3

    return (
        numbered(at, i, today, days)
        or counted(at, i, today, days)
        or stretch(at, i, today, days)
        or named(at, i, today, days)
    )


def numbered(at, i, today, days):
    """28th, 28 December, Dec 28 and the twenty eighth."""
    word = at(0)
    day, size = ordinal(word), 1
    is_ordinal = day is not None
    if word in TENS and ORDINALS.get(at(1), 99) < 10:
        day, size, is_ordinal = TENS[word] + ORDINALS[at(1)], 2, True
    elif word in ORDINALS:
        day, is_ordinal = ORDINALS[word], True
    elif day is None and is_digits(word):
        day = number(word)

    def year_at(k):
        year = number(at(k)) if is_digits(at(k)) else None
        return year if year and 1900 <= year <= 2100 else None

    day_first = day is not None

    def add(month, day, k):
        year, short = year_at(k), number(at(k)) if is_digits(at(k)) else None
        if day_first and short == today.year % 100 and at(k + 1) not in UNITS:
            year = today.year  # 25 Dec 26
        found = make_date(year, month, day) if year else nearest(today, month, day)
        k += bool(year)
        days.add(found, i, i + k - 1)
        return k

    if day is not None:
        k = size + (at(size) == "of")
        month = month_word(at(k))
        # The first of "28 or 29 December"
        k2 = 1 + (at(1) in ("or", "and", "to"))
        second = ordinal(at(k2)) or is_digits(at(k2)) and at(k2)
        if size == 1 and second and month_word(at(k2 + 1)):
            days.add(nearest(today, month_word(at(k2 + 1)), day), i, i)
            return 1
        if month and not (at(k) == "may" and at(k + 1) == "be" and not is_ordinal):
            return add(month, day, k + 1)
        # "first" and "second" alone are ordinary words. "the third" too.
        follows = at(size)
        alone = ordinal(word) is not None or size == 2 or word in ORDINALS and day > 3
        if alone and follows not in {"calm", "windy", "storm", "best", "time", "day"}:
            days.add(next_numbered(today, day) if day else None, i, i + size - 1)
            return size
        after_weekday = (day_word(at(-1)) or " ")[0] == "weekday"
        after_weekday |= at(-1) in SHORT_WEEKDAYS
        after_the = at(-1) == "the" and at(-2) == "on"
        if is_digits(word) and follows not in UNITS and (after_weekday or after_the):
            days.add(next_numbered(today, day), i, i)
            return 1
        return 0

    k = 1 + (at(1) == "the")
    day = ordinal(at(k))
    if day is None and at(k) in ORDINALS:
        day = ORDINALS[at(k)]
    if day is None and at(k) in TENS and at(k + 1) in ORDINALS:
        day = TENS[at(k)] + ORDINALS[at(k + 1)]
        k += 1
    if day is None and is_digits(at(k)) and at(k + 1) not in UNITS and not year_at(k):
        day = number(at(k))
    if day is not None:
        month = month_word(word)
        if month:
            return add(month, day, k + 1)

    # A whole month, as in "in January"
    month = month_word(word, sure=True)
    asked = at(-1) in {"in", "during", "for", "next", "this", "last", "by", "until"}
    if month and (asked or word in SURE_MONTHS or year_at(1)):
        year = year_at(1)
        if at(-1) == "last" and not year:
            days.past = True
            return 1
        first = date(year or today.year, month, 1)
        if not year and month_end(today.year, month) < today:
            first = first.replace(year=today.year + 1)
        days.ranges.append((first, month_end(first.year, month)))
        return 1 + bool(year)
    return 0


def counted(at, i, today, days):
    """in 3 days, two weeks from now, 3 days ago, a week on Friday."""
    k = 1 if at(0) in ("in", "within") else 0
    if at(k) in ("about", "around", "exactly", "just"):
        k += 1
    if at(k) in ("a", "an") and at(k + 1) in ("few", "couple", "bit", "while"):
        k += 1
    vague = at(k) in SEVERAL or at(k) in ("bit", "while")
    count = 1 if at(k) in ("a", "an") else number(at(k))
    if vague and at(k + 1) == "of":
        k += 1
    unit = at(k + 1)
    if count is None and not vague:
        return 0
    if unit not in SPANS and unit not in LONG_SPANS and unit not in HOUR_SPANS:
        return 0
    size = k + 2
    after = " ".join((at(size), at(size + 1)))
    if at(size) == "ago":
        days.past = True
        return size + 1
    began = k > 0 and at(0) in ("in", "within")
    if unit in ("week", "fortnight") and not began:
        # a week today, a week tomorrow, a week on Friday
        on = size + (at(size) in ("on", "from"))
        known = day_word(at(on))
        if known and known != "unclear":
            kind, value = known
            if kind == "weekday":
                value = (value - today.weekday()) % 7
            days.add(value + count * SPANS[unit], i, i + on)
            return on + 1
    if after in ("from now", "from today"):
        size += 2
    elif at(size) in ("time", "later", "ahead", "away"):
        size += 1
    elif not began:
        if unit in LONG_SPANS or unit in HOUR_SPANS or not vague and count == 1:
            return 0
        days.several = True  # for 3 days
        return size
    if vague or at(0) == "within":
        days.whole = True
    elif unit in LONG_SPANS:
        days.far = True
    elif unit in HOUR_SPANS:
        days.now = True
        days.spread |= count > 1 and unit.startswith("h")
    else:
        days.add(count * SPANS[unit], i, i + size - 1)
    return size


def stretch(at, i, today, days):
    """this week, next weekend, the next few days, last month."""
    word, after = at(0), at(1)
    monday = today - timedelta(days=today.weekday())

    if word == "last" or word == "previous":
        known = day_word(after)
        named = known and known != "unclear"
        if named or after in {
            *SPANS,
            *LONG_SPANS,
            *SHORT_WEEKDAYS,
            "night",
            "weekend",
            "summer",
            "winter",
            "spring",
            "autumn",
            "few",
        }:
            days.past = True
            return 2
        return 0

    if word in ("next", "coming", "following", "upcoming"):
        k = 1
        if at(k) in SEVERAL or number(at(k)) is not None:
            count = number(at(k)) or 1
            k += 1 + (at(k + 1) == "of")
            if at(k) in SPANS or at(k) in HOUR_SPANS:
                days.whole = True
                days.long |= count * SPANS.get(at(k), 0) > 7
                return k + 1
            return 0
        if after == "days" or after == "hours":
            days.whole = True
            return 2
        if after == "week":
            if at(-1) == "the" or word == "coming":  # over the next week
                days.whole = True
                return 2
            first, size = monday + timedelta(days=7), 2
            on = size + (at(size) == "on")
            weekday = weekday_at(at, on)
            if weekday is not None:  # next week Tuesday
                days.full = True
                days.add(first + timedelta(days=weekday), i, i + on)
                return on + 1
            days.ranges.append((first, first + timedelta(days=6)))
            return 2
        if after == "weekend":
            days.ranges.append(coming_weekend(today, monday))
            return 2
        if after in LONG_SPANS:
            year, month = today.year, today.month
            if after == "month":
                first = month_end(year, month) + timedelta(days=1)
                last = month_end(first.year, first.month)
            else:
                first, last = date(year + 1, 1, 1), date(year + 1, 12, 31)
            days.ranges.append((first, last))
            return 2
        if after in UNCLEAR:
            days.far = True
            return 2
        return 0

    if word == "week" and (after, at(2)) == ("after", "next"):
        first = monday + timedelta(days=14)
        days.ranges.append((first, first + timedelta(days=6)))
        return 3
    if word in ("weekend", "weekends"):
        days.ranges.append(coming_weekend(today, monday))
        return 1
    if word in ("week", "weeks", "fortnight"):
        days.whole = True
        days.long |= word != "week"
        return 1
    if word in ("daily", "everyday", "weekdays", "weekday", "workdays"):
        days.several = True
        return 1
    if word == "all" and after == "day":
        return 2
    if word in ("every", "each", "all") and after in ("day", "days", "week"):
        days.whole |= word == "all" and after == "week"
        days.several |= not days.whole
        return 2
    if word in ("this", "coming") and after in ("month", "year"):
        days.several = True
        return 2
    return 0


def coming_weekend(today, monday):
    return max(today, monday + timedelta(days=5)), monday + timedelta(days=6)


def weekday_at(at, k):
    known = day_word(at(k))
    if known and known != "unclear" and known[0] == "weekday":
        return known[1]
    return SHORT_WEEKDAYS.get(at(k))


def named(at, i, today, days):
    """Weekdays, tomorrow, tonight, now and holidays."""
    word = at(0)
    for name, month, day in HOLIDAYS:
        if tuple(at(k) for k in range(len(name))) == name:
            days.add(nearest(today, month, day), i, i + len(name) - 1)
            return len(name)
    if word == "this" and at(1) in ("morning", "afternoon", "evening"):
        days.night |= at(1) == "evening"
        days.add(0, i, i + 1)
        return 2
    if word in ("now", "currently"):
        days.now = True
        return 1
    if word in UNCLEAR:
        days.unclear = True
        return 1

    known = day_word(word)
    if known == "unclear":
        days.unclear = True
        return 1
    if known and known[0] == "relative":
        size = 1
        if at(1) == "week":  # tomorrow week
            days.add(known[1] + 7, i, i + 1)
            size = 2
        elif known[1] < 0:
            days.past = True
        else:
            days.add(known[1], i, i)
        return size

    weekday = known[1] if known else None
    if word in SHORT_WEEKDAYS and at(-1) not in NOT_BEFORE_SHORT:
        weekday = SHORT_WEEKDAYS[word]
    if weekday is not None:
        said_next = at(-1) == "next"
        days.full |= said_next
        size = 1
        if at(1) == "week" or (at(1), at(2)) == ("next", "week"):
            monday = today - timedelta(days=today.weekday())
            days.full = True
            size = 2 if at(1) == "week" else 3
            ahead = (weekday - today.weekday()) % 7 + 7
            found = today + timedelta(days=ahead)
            if size == 3:
                found = monday + timedelta(days=7 + weekday)
            days.add(found, i, i + size - 1)
        elif (at(1), at(2)) == ("last", "week"):
            days.past = True
            size = 3
        else:
            days.weekdays.append((weekday, said_next, i, i))
        return size

    # The year alone, as in "in 2028"
    year = number(word) if is_digits(word) else None
    if year and 1900 <= year <= 2100 and at(1) not in UNITS:
        days.ranges.append((date(year, 1, 1), date(year, 12, 31)))
        return 1
    return 0
