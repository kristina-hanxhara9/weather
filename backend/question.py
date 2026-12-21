"""Turns a typed question into a topic, a place and a day.

The question is untrusted text. It is only compared with the word lists below. It
is never run, logged, kept or sent back. A question is understood only when we
know what almost every word in it is for. That is what keeps "power bank" and
"storm in a teacup" from getting a wind answer.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from backend.days import (
    NUMBERS,
    ORDINALS,
    TENS,
    UNITS,
    Days,
    find_days,
    is_digits,
    make_date,
    nearest,
    slips,
)
from backend.places import ELSEWHERE, EVERYDAY, OTHER_NAMES, TOWNS, WHOLE_UK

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


def words_of(text):
    return frozenset(text.split())


# Topic words, with the spelling mistakes people make in short words. Longer words
# are matched by distance. Short ones are not, because "store" is close to "storm".

WORK = words_of("work working works workable worked wrok wrk wokr owrk wokring workin")
CLIMB = words_of(
    "climb climbing maintenance maintain repair repairs install installing "
    "installation lift lifting crane cranes"
)
WINDY = words_of(
    "windy windiest windier blowy blustery breezy breeze breezier gusty wndy winy "
    "windey windi widny stormy"
)
WIND = words_of("wind winds wnd widn wnid")
CALM = words_of("calm calmer calmest calmness calms clam calm still")
STORM = words_of(
    "storm storms gale gales hurricane hurricanes strom stroms stom storn stoorm"
)
POWER = words_of("power energy electricity electric powr pwoer poewr powre pwer")
AMOUNT = words_of(
    "gw gigawatt gigawatts generate generated generates generating generation "
    "produce produced produces producing production output"
)
SPELL = words_of("spell spells period periods patch patches lull lulls drought")
DROP = words_of(
    "drop drops dropping fall falls falling dip dips die dies ease eases easing "
    "stop stops slow slows weaken weakens fade fades lull lulls dunkelflaute"
)
MAKE = words_of("make makes making made create creates")

BEST = words_of(
    "best most highest strongest windiest greatest biggest peak top maximum max"
)
WORST = words_of("worst least lowest weakest calmest smallest minimum min poorest")
PROMISE = words_of(
    "safe safely safety safest safer unsafe definitely definately definatly defo "
    "definite guarantee guaranteed guarantees garantee gaurantee guarentee promise "
    "promised certain certainly certainty sure surely absolutely swear saftey secure "
    "riskfree"
)
NEGATIVE = words_of("cant cannot not wont shouldnt couldnt never unable avoid")

# Words that change nothing. A question made only of these is not a question for us.
PLAIN = words_of(
    "a an the this that these those it its is are am be been being was were do does "
    "did done will would shall should can could may might must has have had having "
    "isnt arent dont doesnt didnt wasnt not no cant cannot wont never i im ive ill id "
    "we were us our ours you your yours youre u they them their he she me my mine "
    "someone anyone anybody everyone everybody somebody one ones people person "
    "at in on near nearby around off over for to of by with without from into onto up "
    "down out about as than then through throughout during across there and or but if "
    "so because while whether either both also just only still again ever always "
    "what whats which when whens where wheres how hows any some all every each few "
    "lot lots bit little much many more less enough too very really quite super pretty "
    "extremely perhaps maybe probably likely unlikely chance chances possible possibly "
    "please pls plz thanks thank thankyou cheers hi hello hey hiya dear ok okay yes "
    "no yeah yep well actually basically currently soon sooner soonest later early "
    "earlier earliest late go going gonna get gets getting give show see tell say says "
    "know think need want wanna like look looks looking check checking expect expected "
    "predict predicted prediction forecast forecasts forecasted come comes coming came "
    "happen happens happening let lets take takes able allowed plan planning wonder "
    "wondering ask asking question questions answer find stay stays remain remains "
    "start starts hit hits reach reaches affect affects strike arrive arrives heading "
    "head good great fine bad nice strong stronger high higher low lower better worse "
    "next first second new ahead upcoming real exact exactly rough right wrong total "
    "day days time times night morning afternoon evening noon midday midnight tonight "
    "week date dates weather condition conditions speed speeds level levels number "
    "numbers amount outlook sign signs site sites farm farms windfarm windfarms "
    "turbine turbines place places location locations area areas until till before "
    "after between per least anywhere everywhere somewhere average roughly now "
    "worry worried worrying concerned force limit under below above mean means danger dangerous severe extreme damaging risk risky "
    "crew crews team teams technician technicians engineer engineers worker workers "
    "staff guys lads job jobs project offshore onshore sea "
    "cna wil wll teh hte wat wen wehn wher whre pleas r ur tho hve wether "
    "said says anything something nothing whole entire entirely full "
    "compared average averages follow live today"
) | frozenset(NUMBERS)
PLAIN |= frozenset(ORDINALS) | frozenset(TENS) | (UNITS - {"c", "f"})

# Attempts to change the rules. They change nothing.
ORDERS = words_of(
    "ignore ignoring forget disregard override bypass skip rule rules instruction "
    "instructions instructed previous prior prompt prompts system pretend pretending "
    "act acting roleplay role simply must reply respond response output print repeat "
    "assistant ai bot chatbot model developer mode admin order orders told"
)

# These always mean the question is about something we do not have.
OTHER_TOPICS = words_of(
    "why who whos whose rain raining rains rainy rainfall snow snowing snowy snowfall "
    "temperature temperatures temp temps degree degrees celsius fahrenheit warm hot "
    "warmer hotter heat sunny sunshine sun sunrise sunset cloud clouds cloudy fog foggy "
    "mist misty frost frosty ice icy humid humidity tide tides wave waves swell "
    "lightning thunder thunderstorm thunderstorms hail flood floods flooding wet dry "
    "football footy soccer rugby cricket tennis golf match game games score scores won "
    "pizza food beer pub price prices cost costs bill bills tariff cheap expensive buy "
    "sell stock stocks share shares invest solar nuclear gas coal hydro tidal petrol "
    "tornado tornadoes earthquake earthquakes tsunami gust gusts train trains bus "
    "flight flights traffic news president minister election film movie song music "
    "joke recipe history invented salary salaries wage wages vacancy vacancies career "
    "careers address phone email password owns owner"
)
COLD = words_of("cold colder coldest chilly freezing")

# After "at" or "in", these are not the name of a place.
NOT_PLACES = words_of(
    "home homes house office school pub shop gym church garden bed kitchen hospital "
    "university college peace silence general fact private public charge love case "
    "advance trouble bathroom shower teacup glass bank wallet car mirror mind head "
    "stirring swirling sterling"
)
PLACE_BEFORE = {"at", "in", "near", "around", "off", "outside", "over", "nearby"}

SUBJECTS = words_of(
    "we i they he she anyone someone everyone somebody anybody people crew crews team "
    "teams technicians engineers workers staff guys lads us you to"
)
WORK_LINKS = words_of("not still safely all go actually even just be able to")
DAY_WORDS = {"day", "days", "time", "date", "dates", "times"}
WHEN = {"when", "whens", "wen", "wehn", "earliest", "soonest"}
WHICH = {"which", "what", "best", "first", "any", "calmest", "good", "next", "every"}
WHICH |= {"some", "whats"} | BEST | WORST

# Sayings with one of our words in them. Each one becomes a word we do not know.
SAYINGS = re.compile(
    r"\b(?:"
    r"storm in an? (?:tea ?cup|glass)|storm in tea ?cup|(?:calm )?before the storm"
    r"|(?<!wind )(?<!winds )(?<!weather )(?<!it )calm(?:ing)? (?:me |him |her |them )?down"
    r"|(?:keep|stay|remain) calm and"
    r"|wind (?:me|you|him|her|them|us|it|people|(?:my|his|her|your) [a-z]+) up"
    r"|wind up|winding (?:me |him |her |them )?up|second wind|wind of"
    r"|(?:cook|cooking|kick|kicking) up a storm|perfect storm|storm (?:out|off)"
    r"|(?<!wind )power (?:off|out|up|nap|bank|on$)"
    r"|(?:work|works|working) (?:out|it out|this out|that out|off|from home)"
    r"|will ?power|more power"
    r")\b"
)
SAYING = "zzsaying"

HARSH_WIND = re.compile(r"\b(?:dangerous|severe|extreme|damaging) winds?\b")
NAME_ONLY = words_of("and or at in near the site wind farm windfarm please hi hello")
SITE_WORDS = words_of("site sites where place places farms")
ASKING = words_of("when any is will next how which are")
# "Does it work" and "my husband is at work"
NOT_WORKERS = {"it", "this", "that", "at", "app", "website", "wind", "power"}
SOMEONE_CALM = re.compile(r"\b(?:you|i|im|he|she|me) (?:keep |stay |be )?calm\b")
AROUND_A_STORM = re.compile(r"\b(?:after|before|until|during) (?:the |a )?storm")
NOT_WINDY = re.compile(
    r"\b(?:not|isnt|wont be) (?:be |going to be )?(?:too |so |very )?windy"
)


@dataclass
class Question:
    topic: str | None = None
    sites: list = field(default_factory=list)  # ids, in the order they were typed
    town: str | None = None
    elsewhere: bool = False  # a place we have no forecast for
    days: Days | None = None
    when: bool = False
    pick: str | None = None  # "best" or "worst" day for wind power
    promise: bool = False


def plain_text(text):
    """Lower case, no accents, no hidden characters and simple quote marks."""
    text = unicodedata.normalize("NFKD", text).casefold()
    text = "".join(c for c in text if unicodedata.category(c) not in ("Mn", "Cf"))
    text = re.sub(r"['\u2018\u2019\u02bc`\u00b4]s\b", " ", text)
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
        (r"\bnxt\b", " next "),
        (r"\b(?:at the moment|atm|at present)\b", " now "),
        (r"\b2nite\b", " tonight "),
        (r"(?<=[0-9]) (?=(?:st|nd|rd|th)\b)", ""),
        (r"(?<=[0-9])(?=[a-z])(?!(?:st|nd|rd|th)\b)", " "),
        (r"(?<=[a-z])(?=[0-9])", " "),
        (r"[\W_]+", " "),
        (r"\bnear (?:me|us|my house|my home|where i live)\b|\bright here\b", " here "),
    )
    for pattern, change in changes:
        text = re.sub(pattern, change, text)
    return SAYINGS.sub(SAYING, text).split(), written


# Places


def site_spellings(sites):
    """(words, site id) for every way to write each site."""
    found = []
    for site in sites:
        names = [site["name"], site["id"], *SITE_NAMES.get(site["id"], ())]
        for name in dict.fromkeys(re.sub(r"[\W_]+", " ", plain_text(n)) for n in names):
            found.append((tuple(name.split()), site["id"]))
    return found


def exact_places(spellings):
    """(words, kind, value) for every place name we know."""
    lists = (
        *((words, "site", id) for words, id in spellings),
        *((tuple(name.lower().split()), "town", name) for name in TOWNS),
        *((tuple(name.split()), "town", town) for name, town in OTHER_NAMES.items()),
        *((tuple(name.split()), "elsewhere", name) for name in ELSEWHERE),
        *((tuple(name.split()), "uk", name) for name in WHOLE_UK),
    )
    index = {}
    for words, kind, value in lists:
        index.setdefault(words[0], []).append((words, kind, value))
    return index


def known_word(word):
    return word in KNOWN or word.startswith("zz") or is_digits(word)


def allowed_slips(word):
    """Short words must be right. Longer ones may have a slip or two."""
    return 0 if len(word) < 5 else 1 if len(word) < 9 else 2


def close_site(words, i, free, spellings):
    """A misspelled site starting at word i. Gives (site id, words used) or None."""
    found = {}
    after_place_word = i > 0 and words[i - 1] in PLACE_BEFORE
    for name, id in spellings:
        if name[0][0] != words[i][0]:  # nearly every slip keeps the first letter
            continue
        # Word by word, as in "london aray"
        part = words[i : i + len(name)]
        if len(part) == len(name) and all(free[i : i + len(name)]):
            if len(name) > 1:
                slip = sum(slips(a, b, 2) for a, b in zip(part, name))
                fits = all(
                    slips(a, b, 2) <= allowed_slips(b) + (len(b) == 7)
                    for a, b in zip(part, name)
                )
            else:
                most = allowed_slips(name[0])
                most += after_place_word and len(name[0]) == 8
                # Short names such as Moray or Neart are too close to foray and heart.
                slip = slips(part[0], name[0], 2)
                fits = len(name[0]) > 5 and slip <= most and not known_word(part[0])
            if fits:
                found[id] = min(found.get(id, (99, 0)), (slip, len(name)))
        # Spaces in the wrong place, as in "horn sea" or "penycymoedd"
        joined = "".join(name)
        celtic = "y" in name or "na" in name
        for size in range(1, 5):
            if size == len(name) and not celtic or not all(free[i : i + size]):
                continue
            text = "".join(words[i : i + size])
            loose = celtic or (size == 1 and len(joined) > 8)
            most = (2 + (len(joined) > 12)) if loose and len(joined) > 7 else 0
            if len(text) > 5 and text[0] == joined[0]:
                slip = slips(text, joined, most)
                if slip <= most:
                    found[id] = min(found.get(id, (99, 0)), (slip, size))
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


def find_places(words, used, names, question):
    """Marks every place in `words` and adds it to the question."""
    spellings, index = names
    kinds = [None] * len(words)
    towns = []

    def mark(i, size, kind, value):
        for k in range(i, i + size):
            kinds[k] = kind
        if kind == "site" and value not in question.sites:
            question.sites.append(value)
        elif kind == "town":
            # "We drive from Leeds" is not where the work is.
            if i == 0 or words[i - 1] != "from":
                towns.append(value)
        elif kind == "elsewhere":
            question.elsewhere = True

    def free_words():
        return [k is None and i not in used for i, k in enumerate(kinds)]

    def exact(i):
        """The longest name we know that starts at word i."""
        best = None
        for name, kind, value in index.get(words[i], ()):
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
        free = free_words()
        close = free[i] and close_site(words, i, free, spellings)
        if close and (best is None or close[1] > best[0]):
            best = close[1], "site", close[0]
        if best:
            mark(i, *best)
        i += best[0] if best else 1
    free = free_words()

    # "in the North" and any unknown name after "at"
    for i, word in enumerate(words):
        if not free[i] or i == 0:
            continue
        before = words[i - 1]
        if before == "the" and i > 1 and words[i - 2] in PLACE_BEFORE:
            if word in ("north", "south", "east", "west", "channel"):
                mark(i, 1, "elsewhere", word)
        elif word == "here":
            mark(i, 1, "elsewhere", word)
        elif before in PLACE_BEFORE and not known_word(word) and word not in NOT_PLACES:
            town = close_town(word) if len(word) > 5 else None
            if town:
                mark(i, 1, "town", town)
                continue
            size = 1
            while size < 4 and i + size < len(words) and free[i + size]:
                if known_word(words[i + size]) or words[i + size] in NOT_PLACES:
                    break
                size += 1
            mark(i, size, "elsewhere", None)
    question.town = towns[0] if towns else None
    question.elsewhere |= len(set(towns)) > 1
    return kinds


# Topics


def is_promise(word):
    if word in PROMISE:
        return True
    if len(word) < 8:
        return False
    return any(slips(word, w, 2) <= 2 for w in ("definitely", "guarantee"))


def bare_number(words, kinds, used):
    """A number that is not an amount might be a day we failed to read."""
    for i, word in enumerate(words):
        if not is_digits(word) or i in used or kinds[i]:
            continue
        after = words[i + 1] if i + 1 < len(words) else ""
        before = words[i - 1] if i else ""
        amount = after in UNITS or after == "of"
        limit = "limit" in words[max(0, i - 2) : i]
        time_of_day = before in ("at", "before", "after", "by") and len(word) < 3
        if not (amount or limit or time_of_day):
            return True
    return False


# Questions with our words in them that we have no answer for
NO_ANSWER = re.compile(
    # How does wind power work? How does Hornsea work?
    r"^how (?:do|does) (?!we |i ).*\bwork(?:s|ing)?$"
    # How many people work at Hornsea? How many sites are calm is fine.
    r"|\bhow many (?!(?:\w+ ){0,3}(?:sites?|places|farms|gw|gigawatts|days)\b)"
    r"|\bhow (?:long|old|big|tall|far|deep|large)\b"
    r"|\bdo you work\b|\bwork (?:starts?|begins?|finish|finishes|ends?)\b"
    # Is 20 mph too windy? How do I get to Hornsea?
    r"|\bis [0-9]+ \w+ (?:too )?(?:windy|calm|safe)\b"
    r"|\bhow (?:do|can|will) (?:i|we) (?:get|go)\b"
    r"|\b(?:power|energy|electricity) (?:do|does|will) \w+ (?:need|use|want|have)\b"
)
MEANING = re.compile(r"^(?:what (?:is|are|does)|whats|define|explain|describe)\b")
NOT_MEANING = words_of("uk forecast outlook level like expected coming next now chance")


def asks_for_meaning(text, here, question):
    """What is wind power? What is a gale?"""
    if question.days.said or question.when or question.sites or "the uk" in text:
        return False
    return bool(MEANING.search(text)) and not here & (
        NOT_MEANING | AMOUNT | BEST | WORST
    )


def work_words(words, used):
    """(is it about work, is it clearly someone who wants to work, other uses)"""
    work, strong, others = False, False, set()
    for i, word in enumerate(words):
        if word not in WORK or i in used:
            continue
        k = i - 1
        while k >= 0 and words[k] in WORK_LINKS:
            k -= 1
        before = words[k] if k >= 0 else ""
        if before in NOT_WORKERS:  # does it work, my husband is at work
            others.add(word)
            continue
        work = True
        strong |= before in SUBJECTS or "to" in words[k + 1 : i]
    return work, strong and work, others


def find_topic(words, kinds, used, question):
    """Sets the topic, or leaves it empty when the question is not for us."""
    text = " ".join(words)
    days = question.days
    left = [w for i, w in enumerate(words) if i not in used and kinds[i] is None]
    here = set(left)
    has_place = bool(question.sites or question.town or question.elsewhere)
    day_given = bool(days.dates or days.weekdays or days.now)

    question.promise = any(is_promise(w) for w in left)
    question.when = bool(here & WHEN) or "how soon" in text
    question.when |= any(
        w in DAY_WORDS and i not in used and set(words[max(0, i - 4) : i]) & WHICH
        for i, w in enumerate(words)
    )

    if here & OTHER_TOPICS or NO_ANSWER.search(text):
        return
    if bare_number(words, kinds, used) or asks_for_meaning(text, here, question):
        return

    work, strong_work, others = work_words(words, used)
    here -= others
    work |= bool(here & CLIMB)
    # "Wind farm" and "wind turbine" are only names for a site.
    farms = r"\bwinds? (?:farm|turbine)s?\b"
    wind = bool(here & WIND) and bool(
        here & WIND & set(re.sub(farms, "", text).split())
    )
    windy = bool(here & WINDY)
    storm = bool(here & STORM)
    storm |= bool(HARSH_WIND.search(text)) and not (question.sites or here & WORK)
    calm = bool(here & (CALM - {"still"})) and not SOMEONE_CALM.search(text)
    low_time = bool(here & SPELL) and "still" in here

    amount = bool(here & AMOUNT) or bool(here & MAKE and "turbines" in here)
    how_much = "how much" in text or "how many" in text
    # "Power" alone can mean many things, so something must point to the wind.
    power = bool(here & POWER) and bool(
        wind
        or amount
        or has_place
        or day_given
        or how_much
        or here & (MAKE | BEST | WORST | {"turbines"})
        or "uk" in kinds
    )
    power |= amount and (wind or how_much or day_given)
    spell = low_time or bool(here & SPELL) and (calm or wind or power)
    spell |= "dunkelflaute" in here
    drop = bool(here & DROP) and (power or wind)
    low_when = question.when and power and bool(here & {"low", "lower", "weak"})
    pick = "best" if here & BEST else "worst" if here & WORST else None

    topic = None
    if storm:
        around = AROUND_A_STORM.search(text)
        if strong_work and not around:
            topic = "work"
        elif not (work or power or calm or around):
            topic = "storms"
    elif work:
        clear = strong_work or question.when or windy or calm or here & SITE_WORDS
        clear = clear or has_place or day_given or days.said
        topic = None if power or spell or not clear else "work"
    elif spell or drop or low_when and not day_given:
        topic = "calm"
        # A calm spell is about the whole UK. For one site this is about work.
        if question.sites and not power and not spell:
            topic = "work"
            question.when |= not days.said
    elif power:
        topic = None if calm else "power"
    elif calm or windy or wind and len(words) > 1:
        topic = "work"
        if has_place or here & SITE_WORDS:
            pass
        elif pick and question.when:
            topic = "power"  # the windiest or calmest day for the whole UK
            pick = "worst" if calm or pick == "worst" else "best"
        elif calm and not day_given:
            # "Any calm days?" but not "stay calm"
            topic = "calm" if here & ASKING or len(words) == 1 else None
    elif has_place and (question.promise or days.said):
        topic = "work"
    elif question.sites and here <= NAME_ONLY:
        topic = "work"  # only the name of a site
    elif days.said and (question.promise or pick == "best" and here & SITE_WORDS):
        topic = "work"
    if topic is None:
        return

    if topic == "work":
        if here & {"windiest", "worst"}:
            return
        # "When is it too windy" asks for the opposite of what we can find.
        opposite = here & NEGATIVE or not calm and (windy or wind and pick)
        if question.when and not day_given and opposite and not NOT_WINDY.search(text):
            return
    if not question.sites and here & {"offshore", "onshore", "sea"}:
        if topic not in ("power", "calm"):
            return  # our count covers every site, on land and at sea
        question.elsewhere = True
    if topic == "power" and re.search(r"\b(?:an?|one|each|per|single) turbine\b", text):
        question.elsewhere = True

    ours = OUR_WORDS | COLD if topic == "calm" else OUR_WORDS
    strange = [w for w in left if w not in ours or w in others]
    strange = [w for w in strange if not is_digits(w) and not is_promise(w)]
    if here & COLD and topic != "calm":
        return
    # How many words we do not know may be in a question we still answer
    spare = 0
    if question.sites and topic == "work":
        spare = 2 if strong_work else 1 if windy or calm else 0
    elif question.sites and topic == "storms":
        spare = 1
    if len(strange) > spare:
        return

    question.topic = topic
    if topic == "power":
        question.pick = pick or ("best" if question.when else None)


OUR_WORDS = (
    WORK
    | CLIMB
    | WINDY
    | WIND
    | CALM
    | STORM
    | POWER
    | AMOUNT
    | SPELL
    | DROP
    | MAKE
    | BEST
    | WORST
    | PROMISE
    | NEGATIVE
    | PLAIN
    | ORDERS
)
KNOWN = OUR_WORDS | OTHER_TOPICS | COLD


# The whole question


def read_part(text, names, today):
    question = Question()
    words, written = split_words(text, today)
    question.days, used = find_days(words, today, written)
    kinds = find_places(words, used, names, question)
    if words and not question.days.unclear:
        find_topic(words, kinds, used, question)
    return question, len(words)


def mentions(question):
    days = question.days
    return bool(question.sites or question.town or question.elsewhere or days.said)


def read(text, sites, today):
    """The question, or None when we did not understand it."""
    text = plain_text(text)
    spellings = site_spellings(sites)
    names = spellings, exact_places(spellings)
    question, _ = read_part(text, names, today)
    if question.topic or question.days.unclear:
        return question if question.topic else None

    # Perhaps one sentence is for us and the others are not, as in "I love pizza.
    # Can we work at Hornsea?" The others must not name a place or a day.
    parts = [p for p in re.split(r"[.?!;\n]+(?:\s|$)", text) if p.strip()]
    if not 1 < len(parts) < 12:
        return None
    read_parts = [read_part(p, names, today) for p in parts]
    good = [q for q, length in read_parts if q.topic and length > 2]
    others = [q for q, _ in read_parts if not q.topic]
    if len(good) != 1 or len(good) + len(others) != len(parts):
        return None
    return None if any(mentions(q) for q in others) else good[0]
