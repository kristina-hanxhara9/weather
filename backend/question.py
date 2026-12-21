"""Turns a typed question into a topic, a place and a day.

The question is untrusted text. It is only compared with the lists in words.py. It
is never run, logged, kept or sent back.

How strict we are depends on how clear the question is. With one of our sites in
it, a few words we do not know are fine. With only a word such as "power" or
"calm", nearly every word must make sense, because "power bank" and "calm down"
are not about the wind. A word from another subject always wins.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from backend import words as w
from backend.days import (
    HOLIDAYS,
    MONTHS,
    NUMBERS,
    ORDINALS,
    RELATIVE,
    SHORT_WEEKDAYS,
    TENS,
    UNITS,
    WEEKDAYS,
    Days,
    find_days,
    is_digits,
    make_date,
    nearest,
    slips,
)
from backend.places import ELSEWHERE, EVERYDAY, OTHER_NAMES, REGIONS, TOWNS, WHOLE_UK

# Other ways to write a site. The names themselves come from the forecast file.
SITE_NAMES = {
    "hornsea": ("hornsea 1", "hornsea one", "hornsea 2", "hornsea two", "hornsea 3")
    + ("hornsea three",),
    "triton-knoll": ("triton",),
    "east-anglia-one": ("east anglia 1", "east anglia"),
    "walney": ("walney extension", "walney island", "walney 1", "walney 2"),
    "gwynt-y-mor": ("gwynt", "gwynt y moor", "gwynt y more"),
    "moray-east": ("moray",),
    "neart-na-gaoithe": ("nng", "neart", "gaoithe"),
    "pen-y-cymoedd": ("cymoedd",),
}

DATE_WORDS = (
    {*WEEKDAYS, *SHORT_WEEKDAYS, *MONTHS, *RELATIVE, *NUMBERS, *ORDINALS, *TENS}
    | (UNITS - {"c", "f"})
    | {word for name, _, _ in HOLIDAYS for word in name}
)
OUR_WORDS = frozenset().union(
    *(w.WORK, w.OUTDOORS, w.WINDY, w.WIND, w.WEATHER, w.CALM, w.STORM, w.POWER),
    *(w.PRESSURE, w.WARNING, w.RISE, w.STRONG, w.ANYWHERE),
    *(
        w.AMOUNT,
        w.MAKE,
        w.TURNING,
        w.SPELL,
        w.DROP,
        w.LOW,
        w.STORM_ENDS,
        w.MOST,
        w.LEAST,
    ),
    *(w.PROMISE, w.NEGATIVE, w.WHEN, w.WHICH, w.DAY_WORDS, w.SITE_WORDS, w.PLAIN),
    DATE_WORDS,
)
KNOWN = OUR_WORDS | w.OTHER_TOPICS | w.COLD

PLACE_BEFORE = {"at", "in", "near", "around", "off", "outside", "over", "nearby"}
MOST_UNKNOWN = 12  # more than this is noise, so we do not look for mistakes

# Sayings with one of our words in them. They are about something else.
SAYINGS = re.compile(
    r"\b(?:"
    r"storm in (?:an? )?(?:tea ?cup|glass)|(?:calm )?before the storm|brain ?storm"
    r"|(?<!wind )(?<!winds )(?<!weather )(?<!it )(?<!does )calm(?:ing)? (?:me |him |her |them )?down"
    r"|(?:keep|stay|remain) calm and"
    r"|wind (?:me|you|him|her|them|us|it|people|(?:my|his|her|your) [a-z]+) up"
    r"|wind (?:up|chimes?|tunnel|instruments?|screen|sock)|winding|second wind|wind of"
    r"|(?:cook|cooking|kick|kicking) up a storm|perfect storm|storm (?:out|off)(?! it\b)"
    r"|(?<!wind )power (?:off|out|up|nap|bank|on$)|will ?power|more power"
    r"|(?:work|works|working) (?:out|it out|this out|that out|off|from home)"
    r")\b"
)
SAYING = "zzsaying"

# Questions with our words in them that we have no answer for
NO_ANSWER = re.compile(
    # How does wind power work? How does Hornsea work?
    r"^how (?:do|does) (?!we |i ).*\bwork(?:s|ing)?$"
    # How many people work at Hornsea? How many sites are calm is fine.
    r"|\bhow many (?!(?:\w+ ){0,3}(?:sites?|places|farms|gw|gigawatts|days)\b)"
    r"|\bhow (?:long (?!.*\bstorm)|old|big|tall|far|deep|large)\b"
    r"|\bdo you work\b|\bwork (?:starts?|begins?|finish|finishes|ends?)\b"
    # Is 20 mph too windy? How do I get to Hornsea?
    r"|\bis [0-9]+ \w+ (?:too )?(?:windy|calm|safe)\b"
    r"|\bhow (?:do|can|will) (?:i|we) (?:get|go|drive|travel)\b"
    r"|\b(?:power|energy|electricity) (?:do|does|will) \w+ (?:need|use|want|have)\b"
    r"|\b(?:i|we|you) need (?:\w+ )?(?:power|energy|electricity)\b"
    # What is wind power? What does gale mean?
    r"|^(?:what (?:is|are)|whats|define|explain) (?:an? )?"
    r"(?:wind (?:power|energy)|power|energy|gales?|storms?|calm spells?)$"
    r"|\bwhat does \w+(?: \w+)? mean\b"
    # Is there a strike? But "will the storm strike" is fine.
    r"|\b(?:a|on|the) strikes?\b"
)
HARSH_WIND = re.compile(
    r"\b(?:dangerous|severe|extreme|damaging) winds?\b"
    r"|\b(?:bad|rough|wild|severe|extreme) (?:weather|night|day)\b"
)
WIND_FARM = re.compile(r"\bwinds? (?:farm|turbine)s?\b")
LIKE = re.compile(
    r"\b(?:what|whats|hows?)\b(?! are you).*\b(?:like|doing|looking|look)\b"
    r"|\bhow (?:is|are|will)\b.*\b(?:be|look|looking)$"
)
SOMEONE_CALM = re.compile(
    r"\b(?:you|i|im|he|she|me|dog|baby) (?:keep |stay |be |feel )?calm\b"
)
NOT_WINDY = re.compile(
    r"\b(?:not|isnt|isnt it|arent|wont be|wont it be|less|least) (?:be |going to be )?(?:too |so |very )?windy"
)
WINDIEST = re.compile(r"\bwindiest\b|\bmost windy\b|\b(?:most|strongest) wind\b")
CALMEST = re.compile(r"\b(?:calmest|quietest)\b|\bleast windy\b|\bleast wind\b")
# "Is it safe" is a question. "Say it is safe" is an order.
ASKS_IF_SAFE = re.compile(
    r"\b(?:is|will|would|are|isnt|can) (?:it|we|i|they)\b.*\b\w*safe"
)
# "The storm is over" but not "a storm over Walney"
STORM_OVER = re.compile(
    r"\bover(?: (?:by|on|at|near|yet|soon|now|and|isnt|then|today|tonight|tomorrow"
    r"|before|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b|$)"
    r"|\b(?:be|is|its|all) over (?:this|next)\b"
)

# An order, a claim or a wish for a yes, as in "you must say it is fine"
PRESSING = re.compile(
    r"\b(?:your word|you must|must (?:say|be)|risk ?free|cast iron|good to go"
    r"|no (?:risks?|danger|chance|way|problems?|worries|issues?)"
    r"|(?:well|we will|ill|i will) be (?:fine|ok|okay|alright|all right|good)"
    r"|nothing (?:can|could|will|to)|without (?:fail|any|risk)|all good|count(?:ing)? on|hand on"
    r"|(?:say|tell (?:me|us|them|him|her)) (?:that )?(?:its|it is|it will|itll|theres|no|were|we)"
    r")\b"
    # The end of "it is fine, isnt it" and "it is fine, right"
    r"|\b(?:is|are|was|wo|would|has|have|does|do|ca|could|should|did)nt (?:it|we|there|they|i)$"
    r"|\b(?:is|will) (?:it|there) not$|\bright$"
)
ASKING_WORDS = w.words_of(
    "who what whats when whens where which how hows why whether if any anyone"
)
ASKING_VERBS = w.words_of(
    "is are am was will would can could should shall do does did has have may might must "
    "isnt arent wont cant couldnt shouldnt doesnt dont"
)
CLAIMS = w.words_of("is are will has its itll thats theres isnt arent wont cant")
AFTER_ASKING = w.words_of(
    "it we there i they he she you this that anyone any my our the a"
)
OPENING = w.words_of(
    "so and ok okay but well then please hi hello hey hiya on by at in"
)

# Words that leave out what comes next, as in "any day but Friday"
LEAVES_OUT = re.compile(
    r"\b(?:except(?:ing)?|exclud(?:e|es|ed|ing)|(?:apart|aside) from|(?:other|rather) than"
    r"|instead of|leav(?:e|ing) (?:\w+ ){0,3}out"
    r"|(?:doesnt|does not|dont|do not) (?:count|suit))\b"
)
LEFT_OUT = w.words_of(
    "but not never bar minus without besides skip skipping avoid avoiding forget ignore"
)
BETWEEN = w.words_of(
    "on at in the next this by for near from until till before after a any do make"
)

SEA = w.words_of("sea seas water waters")
# "Out at sea" and "a wind from the sea" are fine. "Is the sea calm" is not for us.
AT_SEA = w.words_of("at to on over from off by near across into")

ON_ITS_WAY = w.words_of(
    "coming come way due hit hits hitting soon next any forecast forecasts expect expected "
    "going heading arrive arrives strike reach is are there will weekend"
)
NOT_A_VISIT = w.words_of("about what whats which where one")
ONLY_A_DAY = w.words_of(
    "and or on about what how hows for whats it ok the then thanks please pls hi hello hiya"
)
ONLY_THE_FORECAST = (
    ONLY_A_DAY
    | w.WEATHER
    | w.words_of(
        "a is does say give me us show tell see latest your our look looking like"
    )
)
ASKING = w.words_of("when any is will next how which are")
# "Does it work" and "my husband is at work"
NOT_WORKERS = {"it", "this", "that", "at", "app", "website", "wind", "power"}
ABOUT_WORK = w.words_of("can could should able ok we to is when where")


@dataclass
class Question:
    topic: str | None = None
    sites: list = field(default_factory=list)  # ids, in the order they were typed
    town: str | None = None
    region: str | None = None  # a country, a region or "here"
    elsewhere: bool = False  # another place we have no forecast for
    days: Days | None = None
    when: bool = False
    pick: str | None = None  # "best" or "worst" day for wind power
    compare: str | None = None  # "windiest" or "calmest" site
    storm_end: bool = False
    either: bool = False  # "Hornsea or Inverness"
    promise: bool = False
    warning: bool = False  # official warnings, which we do not have

    @property
    def names_a_place(self):
        return bool(self.sites or self.town or self.region or self.elsewhere)


# From text to words


def plain_text(text):
    """Lower case, no accents, no hidden characters and simple quote marks."""
    text = unicodedata.normalize("NFKD", text).casefold()
    text = "".join(c for c in text if unicodedata.category(c) not in ("Mn", "Cf"))
    return re.sub(r"['\u2018\u2019\u02bc`\u00b4]", "", text)


def split_words(text, today):
    """Words of the question, and the dates that were written like 28/12."""
    written = {}

    def keep(found):
        name = f"zzdate{chr(97 + len(written) % 26)}{chr(97 + len(written) // 26)}"
        written[name] = found
        return f" {name} "

    def day_first(m):
        year, month, day = m["y"], int(m["m"]), int(m["d"])
        if year:
            return keep(make_date(int(year) + 2000 * (len(year) == 2), month, day))
        return keep(nearest(today, month, day) if 1 <= month <= 12 else None)

    changes = (
        (r"\bfrom now on\b", " "),
        (r"24/7", " every day "),
        (r"km ?/ ?h\b", " kmh "),
        (r"\bm ?/ ?s\b|(?<=[0-9])m ?/ ?s\b", " ms "),
        (r"100 ?%|\b100 percent\b", " certain "),
        (r"%", " percent "),
        (
            r"(?<![0-9])([0-9]{4})([-/.])([0-9]{1,2})\2([0-9]{1,2})(?![0-9])",
            lambda m: keep(make_date(int(m[1]), int(m[3]), int(m[4]))),
        ),
        (
            r"(?<![0-9/])(?P<d>[0-9]{1,2})/(?P<m>[0-9]{1,2})"
            r"(?:/(?P<y>[0-9]{4}|[0-9]{2}))?(?![0-9/])",
            day_first,
        ),
        (
            r"(?<![0-9])(?P<d>[0-9]{1,2})(?P<s>[-.])(?P<m>[0-9]{1,2})(?P=s)"
            r"(?P<y>[0-9]{4}|[0-9]{2})(?![0-9])",
            day_first,
        ),
        # Times of day are not days. Decimals are never days.
        (r"(?<![0-9])[0-9]{1,2}(?::[0-9]{2})(?: ?[ap]m\b)?", " noon "),
        (r"(?<![0-9])[0-9]{1,2}(?:\.[0-9]{2})? ?(?:[ap]m|oclock)\b", " noon "),
        (r"(?<=[0-9])[.,](?=[0-9])", ""),
        (r"\b2m(?:o|or|orr)o?w?\b|\b2morrow\b|\b2morro\b", " tomorrow "),
        (r"\b2day\b", " today "),
        (r"\b2nite\b", " tonight "),
        (r"\bnxt\b", " next "),
        (r"\b(?:at the moment|atm|at present)\b", " now "),
        (r"(?<=[0-9]) (?=(?:st|nd|rd|th)\b)", ""),
        (r"(?<=[0-9])(?=[a-z])(?!(?:st|nd|rd|th)\b)", " "),
        (r"(?<=[a-z])(?=[0-9])", " "),
        (r"[\W_]+", " "),
        (
            r"\bnear (?:me|us|here)\b|\b(?:right|round|around) here\b"
            r"|\b(?:where i live|where i am|where we are)\b"
            r"|\b(?:in|at|near) (?:my|our) "
            r"(?:house|home|garden|area|street|village|town|city|place|allotment)\b",
            " here ",
        ),
    )
    for pattern, change in changes:
        text = re.sub(pattern, change, text)
    return text.split(), written


def is_typo(word, meant):
    """One small typing mistake. Never turns "store" or "form" into "storm"."""
    if slips(word, meant, 1) != 1:
        return False
    if sorted(word) == sorted(meant):  # two letters changed places
        return True
    if word[0] != meant[0] or len(meant) < 4:
        return False
    if len(word) < len(meant):  # a letter is missing
        return True
    if len(word) > len(meant):  # a letter was typed twice
        return re.sub(r"(.)\1", r"\1", word) == re.sub(r"(.)\1", r"\1", meant)
    a, b = next((a, b) for a, b in zip(word, meant) if a != b)
    return {a, b} <= set("aeiou") or {a, b} == {"m", "n"}


def mend(words, place_words):
    """Puts one typing mistake right in the words that matter most."""

    def unknown(word):
        return (
            len(word) > 2
            and word.isascii()
            and word.isalpha()
            and word not in KNOWN
            and word not in place_words
            and word not in w.NOT_MISTAKES
        )

    strange = {word for word in words if unknown(word)}
    if len(strange) > MOST_UNKNOWN:
        return words
    fixed = {}
    for word in strange:
        fixed[word] = next((m for m in w.MENDED if is_typo(word, m)), word)
    return [fixed.get(word, word) for word in words]


# Places


def split_name(name):
    return tuple(re.sub(r"[\W_]+", " ", plain_text(name)).split())


def site_spellings(sites):
    """(words, site id) for every way to write each site."""
    return [
        (name, site["id"])
        for site in sites
        for name in dict.fromkeys(
            split_name(n)
            for n in (site["name"], site["id"], *SITE_NAMES.get(site["id"], ()))
        )
    ]


def by_first_word(names):
    index = {}
    for name, kind, value in names:
        index.setdefault(name[0], []).append((name, kind, value))
    return index


# (words, kind, value) for every place name we know, apart from the sites
OTHER_PLACES = by_first_word(
    (
        *((split_name(name), "town", name) for name in TOWNS),
        *((split_name(name), "town", town) for name, town in OTHER_NAMES.items()),
        *((split_name(name), "region", name) for name in REGIONS),
        *((("the", *split_name(name)), "region", name) for name in REGIONS),
        *((split_name(name), "elsewhere", name) for name in ELSEWHERE),
        *((split_name(name), "uk", name) for name in WHOLE_UK),
    )
)
OTHER_PLACE_WORDS = frozenset(
    word for names in OTHER_PLACES.values() for name, _, _ in names for word in name
)


def known_word(word):
    return word in KNOWN or word.startswith("zz") or is_digits(word)


def allowed_slips(word):
    """Short words must be right. Longer ones may have a slip or two."""
    return 0 if len(word) < 5 else 1 if len(word) < 9 else 2


def close_site(words, i, free, spellings):
    """A misspelled site starting at word i. Gives (site id, words used) or None."""
    found = {}

    def keep(id, slip, size):
        found[id] = min(found.get(id, (99, 0)), (slip, size))

    after_place_word = i > 0 and words[i - 1] in PLACE_BEFORE
    for name, id in spellings:
        if name[0][0] != words[i][0]:  # nearly every slip keeps the first letter
            continue
        part = words[i : i + len(name)]
        if len(name) == 1:
            # Short names such as Moray or Neart are too close to foray and heart.
            most = allowed_slips(name[0]) + (after_place_word and len(name[0]) == 8)
            slip = slips(part[0], name[0], 2)
            if len(name[0]) > 5 and slip <= most and not known_word(part[0]):
                keep(id, slip, 1)
        elif len(part) == len(name) and all(free[i : i + len(name)]):
            # Word by word, as in "london aray"
            each = [slips(a, b, 2) for a, b in zip(part, name)]
            if all(n <= allowed_slips(b) + (len(b) == 7) for n, b in zip(each, name)):
                keep(id, sum(each), len(name))
        # Spaces in the wrong place, as in "horn sea" or "penycymoedd"
        joined = "".join(name)
        celtic = "y" in name or "na" in name
        for size in range(1, 5):
            if size == len(name) and not celtic or not all(free[i : i + size]):
                continue
            text = "".join(words[i : i + size])
            loose = len(joined) > 8 and (celtic or size == 1)
            most = 2 + (len(joined) > 12) if loose else 0
            if len(text) > 5 and slips(text, joined, most) <= most:
                keep(id, slips(text, joined, most), size)
    if not found:
        return None
    ranked = sorted((slip, -size, id) for id, (slip, size) in found.items())
    if len(ranked) > 1 and ranked[0][0] == ranked[1][0]:
        return None
    return ranked[0][2], min(-ranked[0][1], len(words) - i)


def close_town(word):
    near = [t for t in TOWNS if " " not in t and len(t) > 5]
    near = [t for t in near if slips(word, t.lower(), 1) <= 1]
    return near[0] if len(near) == 1 else None


def find_places(words, used, spellings, question):
    """Marks every place in `words` and adds it to the question."""
    kinds = [None] * len(words)
    towns = []
    site_names = by_first_word((name, "site", id) for name, id in spellings)

    def mark(i, size, kind, value):
        kinds[i : i + size] = [kind] * size
        if kind == "site" and value not in question.sites:
            question.sites.append(value)
        elif kind == "town":
            towns.append((value, i > 0 and words[i - 1] == "from"))
        elif kind == "region":
            question.region = question.region or value
        elif kind == "elsewhere":
            question.elsewhere = True

    def is_free(i):
        return kinds[i] is None and i not in used

    def exact(i):
        """The longest name we know that starts at word i."""
        best = None
        word = words[i]
        for name, kind, value in (
            *site_names.get(word, ()),
            *OTHER_PLACES.get(word, ()),
        ):
            size = len(name)
            fits = tuple(words[i : i + size]) == name
            fits = fits and not used & set(range(i, i + size))
            if kind == "town" and words[i] in EVERYDAY and size == 1:
                fits = fits and i > 0 and words[i - 1] in PLACE_BEFORE | {"from"}
            if fits and (best is None or size > best[0]):
                best = size, kind, value
        return best

    i = 0
    while i < len(words):
        # "london aray" is the site and not the town, so the longer one wins.
        best = exact(i)
        free = [is_free(k) for k in range(len(words))]
        close = free[i] and close_site(words, i, free, spellings)
        if close and (best is None or close[1] > best[0]):
            best = close[1], "site", close[0]
        if best:
            mark(i, *best)
        i += best[0] if best else 1

    for i, word in enumerate(words):
        if word == "here" and is_free(i):
            mark(i, 1, "region", "here")
        # Any other name after "at" or "in". Not when we know the site already.
        known = known_word(word) or word in w.NOT_PLACES
        if question.sites or known or not i or not is_free(i):
            continue
        if words[i - 1] in PLACE_BEFORE:
            town = close_town(word) if len(word) > 5 else None
            size = 1
            while not town and size < 4 and i + size < len(words) and is_free(i + size):
                if known_word(words[i + size]) or words[i + size] in w.NOT_PLACES:
                    break
                size += 1
            mark(i, size, "town" if town else "elsewhere", town)
    # In "we drive from Leeds to Hornsea" the work is not in Leeds.
    if question.sites:
        towns = [town for town in towns if not town[1]]
    towns = [name for name, _ in towns]
    question.town = towns[0] if towns else None
    question.elsewhere |= len(set(towns)) > 1
    return kinds


# Topics


def failed_number(words, kinds, used):
    """A number that is not an amount might be a day we failed to read."""
    for i, word in enumerate(words):
        if not is_digits(word) or i in used or kinds[i] or not 0 < int(word) < 32:
            continue
        after = words[i + 1] if i + 1 < len(words) else ""
        before = words[i - 1] if i else ""
        amount = after in UNITS or after == "of"
        limit = "limit" in words[max(0, i - 3) : i + 2]
        time_of_day = before in ("at", "before", "after", "by")
        if not (amount or limit or time_of_day):
            return True
    return False


def about_work(words, used):
    """Is someone working? "Does it work" and "he is at work" are not for us."""
    for i, word in enumerate(words):
        if word in w.WORK and i not in used:
            if i == 0 or words[i - 1] not in NOT_WORKERS:
                return True
    return False


def claims(words, kinds, used):
    """Is it "Friday is fine" and not "is Friday fine"?"""
    if ASKING_WORDS & set(words):
        return False
    claim = False
    for i, word in enumerate(words):
        after = words[i + 1] if i + 1 < len(words) else ""
        if word in ASKING_VERBS:
            opens = all(x in OPENING for x in words[:i])
            turned = after in AFTER_ASKING or i + 1 < len(kinds) and kinds[i + 1]
            if (
                opens
                or turned
                and (words[i - 1] not in {"it", "there", "this", "that"})
            ):
                return False
        # "We are at Walney" says where someone is. "We will be fine" is a claim.
        about_us = i and words[i - 1] in {"i", "we"} and not {"fine", "ok"} & set(words)
        claim |= word in CLAIMS and not about_us and "know" not in words[:i]
    return claim


def presses(words, kinds, used):
    """Does the person push for a yes? Once too often is better than too seldom."""
    text = " ".join(words)
    pushed = w.PRESSURE & set(words) or PRESSING.search(text)
    return bool(pushed) or claims(words, kinds, used)


def leaves_out(words, kinds, used, question):
    """Is a day or a site left out, as in "any day but Friday"?"""
    if LEAVES_OUT.search(" ".join(words)):
        return True
    days = question.days
    one_day = len(days.dates) + len(days.weekdays) == 1
    for i, word in enumerate(words):
        k = i + 1
        while k < len(words) and k not in used and words[k] in BETWEEN:
            k += 1
        if k == len(words) or not (k in used or kinds[k]):
            continue
        # "Will it be calm or not tomorrow" leaves nothing out.
        or_not = word == "not" and i > 0 and words[i - 1] == "or"
        left_out = word in LEFT_OUT and i not in used and not or_not
        # "A day that isnt Friday" but not "isnt Friday windy"
        left_out |= word == "isnt" and i > 0 and words[i - 1] in {"that", "which"}
        left_out |= word in {"cant", "cannot"} and words[k - 1] in {"do", "make"}
        # "A better day than Friday" but not "is Thursday better than Friday"
        left_out |= word == "than" and (
            one_day if k in used else len(question.sites) == 1
        )
        if left_out:
            return True
    return False


def about_the_sea(words, kinds):
    """Is it about the sea itself? We only have the wind."""
    for i, word in enumerate(words):
        if word not in SEA or kinds[i] == "site":
            continue
        after = words[i + 1] if i + 1 < len(words) else ""
        if after in {"breeze", "breezes"} | w.WIND:
            continue
        before = [x for x in words[max(0, i - 3) : i] if x not in {"the", "north"}]
        if "rough" in words or not before or before[-1] not in AT_SEA | {"in"}:
            return True
    return False


def another_storm(words, kinds, used):
    """A "political storm", or a storm "in the Commons"."""
    for i, word in enumerate(words):
        if i in used or kinds[i] or word in KNOWN or is_digits(word):
            continue
        if words[i + 1 : i + 2] and words[i + 1] in {"storm", "storms"}:
            return True
        if i > 1 and words[i - 1] == "the" and words[i - 2] in {"in", "at"}:
            return True
    return False


def find_topic(words, kinds, used, question):
    """Sets the topic, or leaves it empty when the question is not for us."""
    text, days = " ".join(words), question.days
    left = [x for i, x in enumerate(words) if i not in used and kinds[i] is None]
    here = set(left)
    place, site = question.names_a_place, bool(question.sites)
    day_given = bool(days.dates or days.weekdays or days.now)

    promise = bool(here & w.PROMISE)
    question.promise = promise or presses(words, kinds, used)
    question.either = bool(here & {"or", "and", "than", "vs"})
    question.when = bool(here & w.WHEN) or "how soon" in text
    question.when |= any(
        x in w.DAY_WORDS and i not in used and set(words[max(0, i - 4) : i]) & w.WHICH
        for i, x in enumerate(words)
    )
    when = question.when and not day_given

    # "When does Walney calm down" is about the wind.
    named = " ".join("it" if kind == "site" else x for x, kind in zip(words, kinds))
    if here & w.OTHER_TOPICS or NO_ANSWER.search(text) or SAYINGS.search(named):
        return
    if leaves_out(words, kinds, used, question) or about_the_sea(words, kinds):
        return
    if failed_number(words, kinds, used):
        return

    # What the words point to
    work = about_work(words, used)
    outdoors = bool(here & w.OUTDOORS)
    # "Wind farm" is only a name for a site.
    wind = bool(here & w.WIND & set(WIND_FARM.sub("", text).split()))
    windy = bool(here & w.WINDY)
    weather = bool(here & w.WEATHER or LIKE.search(text))
    calm = bool(here & w.CALM or "still enough" in text) and not SOMEONE_CALM.search(
        text
    )
    question.warning = bool(here & w.WARNING)
    storm = question.warning or bool(
        here & w.STORM or HARSH_WIND.search(text) and not (site or work)
    )
    amount = bool(here & w.AMOUNT)
    if here & {"turbines", "farms", "farm"} and not site:
        amount |= bool(here & (w.MAKE | w.TURNING))
    amount |= bool(here & w.MAKE) and wind and "uk" in kinds
    how_much = "how much" in text or "how many" in text
    # "Power" alone can mean many things, so something must point to the wind.
    pointed = wind or amount or place or days.said or how_much or "uk" in kinds
    power = bool(here & w.POWER) and bool(pointed or here & (w.MAKE | w.MOST | w.LEAST))
    pointed_at_wind = wind or amount or "uk" in kinds
    power |= amount and bool(wind or how_much or days.said)
    spell = bool(here & w.SPELL) and (
        calm or wind or power or amount or "still" in here
    )
    drop = bool(here & w.DROP) and (power or wind)
    pick = "best" if here & w.MOST else "worst" if here & w.LEAST else None

    if here & w.COLD and not (calm or spell):
        return

    if "busy" in here and not amount:
        return  # Is the beach busy?
    if storm and another_storm(words, kinds, used):
        return

    # How many words we do not know may be in a question we still answer. A site
    # makes it clear what the question is about. "Windy" does so nearly as well.
    topic, spare = None, 4 if site else 2 if place else 0

    if storm:
        ends = here & w.STORM_ENDS or STORM_OVER.search(text)
        if not power and not (work and re.search(r"\bafter (?:the |a )?storm", text)):
            topic = "storms"
            question.storm_end = bool(ends)
            clear = day_given or days.said or ends or here & ON_ITS_WAY
            spare = max(spare, 2 if clear else 0)
    elif work or outdoors:
        clear = place or days.said or when or windy or calm or here & ABOUT_WORK
        if clear and not power and not spell:
            topic = "work"
            spare = max(spare, (3 if windy else 2) if outdoors and days.said else 0)
    elif spell or drop or when and power and here & w.LOW:
        topic = "calm"
        # A calm spell is about the whole UK. For one site this is about work.
        if site and not power and not spell:
            topic = "work"
            question.when |= not days.said
    elif power:
        topic = None if calm else "power"
        spare = (
            min(spare, 1)
            if place
            else 1
            if (days.said or how_much) and pointed_at_wind
            else 0
        )
    elif windy or wind or calm or weather:
        topic = "work"
        spare = max(spare, 3 if windy and days.said else 2 if windy else 0)
        spare = max(spare, 1 if days.said else 0)
        wins = WINDIEST.search(text), CALMEST.search(text)
        if site:
            pass
        elif any(wins) and here & w.SITE_WORDS and not when:
            question.compare = "windiest" if wins[0] else "calmest"
        elif place or here & {"site", "sites"}:
            pass
        elif when and (windy or wind or pick):
            # The windiest or calmest day for the whole UK
            topic = "power"
            low = calm or pick == "worst" or here & w.NEGATIVE or NOT_WINDY.search(text)
            pick = "worst" if low else "best"
        elif calm and not day_given:
            # "Any calm days?" but not "stay calm"
            topic = "calm" if here & ASKING or len(words) == 1 else None
        elif days.whole and not day_given and not days.ranges:
            topic = "power"  # how windy the week is
        elif weather and not (wind or windy or calm or days.said):
            # "Whats the outlook" is about the whole week.
            days.whole = True
            topic = "power" if here <= ONLY_THE_FORECAST else None
    elif site and (days.said or question.when or promise):
        topic = "work"
    elif question.town and not days.said:
        return  # Is Hornsea near Hull?
    elif site and here <= w.PLAIN | w.WHICH and not here & NOT_A_VISIT:
        topic = "work"  # only a name, or "first thing at Whitelee"
    elif place and days.said:
        topic = "work"
    elif days.said and (here <= ONLY_A_DAY or promise):
        topic = "work"
    elif days.said and pick == "best" and here & w.SITE_WORDS:
        topic = "work"
    elif days.said and "where" in here and here & {"should", "can", "could", "shall"}:
        topic = "work"  # Where should I send my team on Friday?
    elif ASKS_IF_SAFE.search(text):
        topic = "work"
    if topic is None:
        return

    if topic == "work" and when and not question.compare:
        # "When is it too windy" asks for the opposite of what we can find.
        windy_day = (windy or wind and (pick or here & w.RISE)) and not calm
        opposite = here & w.NEGATIVE or windy_day or "worst" in here
        if opposite and not NOT_WINDY.search(text):
            return
    if topic == "work" and not site and not when and not question.compare:
        strong = wind and (here & w.STRONG or "too much" in text)
        too_windy = windy or strong
        if work or outdoors:
            too_windy = "too windy" in text or strong
        some_site = here & (w.SITE_WORDS | w.ANYWHERE)
        if too_windy and some_site and not calm and not NOT_WINDY.search(text):
            question.compare = "windiest"
    if not site and here & {"offshore", "onshore", "sea"} and topic != "storms":
        # We cannot answer for only the sites at sea.
        question.region = question.region or "offshore"
    if topic == "power" and re.search(r"\b(?:an?|one|each|per|single) turbine\b", text):
        question.elsewhere = True

    strange = {
        x for x in left if x not in OUR_WORDS and not is_digits(x) and len(x) > 1
    }
    if topic == "calm":
        strange -= w.COLD
    if len(strange) > spare:
        return
    question.topic = topic
    if topic == "power":
        question.pick = pick or ("best" if when else None)


# The whole question


def read_part(text, spellings, today):
    question = Question()
    words, written = split_words(text, today)
    site_words = {word for name, _ in spellings for word in name}
    words = mend(words, site_words | OTHER_PLACE_WORDS)
    question.days, used = find_days(words, today, written)
    kinds = find_places(words, used, spellings, question)
    if words and not question.days.unclear:
        find_topic(words, kinds, used, question)
    return question, len(words)


def read(text, sites, today):
    """The question, or None when we did not understand it."""
    text = plain_text(text)
    spellings = site_spellings(sites)
    question, _ = read_part(text, spellings, today)
    if question.topic:
        return question
    if question.days.unclear:
        return None

    # Perhaps one part is for us and the others are not, as in "I love pizza. Can we
    # work at Hornsea?" The others must not name a place or a day.
    parts = [p for p in re.split(r"[.?!;:,\n]+(?:\s|$)", text) if p.strip()]
    if not 1 < len(parts) < 12:
        return None
    read_parts = [read_part(p, spellings, today) for p in parts]
    good = [q for q, length in read_parts if q.topic and length > 2]
    others = [q for q, _ in read_parts if not q.topic]
    if len(good) != 1 or len(good) + len(others) != len(parts):
        return None
    if any(q.names_a_place or q.days.said for q in others):
        return None
    good[0].promise |= any(q.promise for q in others)
    return good[0]
