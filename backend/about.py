"""Questions about the app itself, and about things it does not cover.

kind_of is only used when backend/question.py found no question about the wind, so it
can never change another answer. The one exception is misread, for three questions
that used to get a forecast by mistake. Each kind has one fixed sentence in ANSWERS.
No number here comes from a forecast, and nothing here says if work can go ahead.

Questions about the app must match a whole pattern from start to end, because "help
me with my homework" shares a word with "help me". Questions about other weather may
have a few words we do not know, but only when they clearly ask about the weather.
"""

import re

from backend import words as w
from backend.days import find_days
from backend.question import (
    MOST_UNKNOWN,
    OTHER_PLACE_WORDS,
    OUR_WORDS,
    WIND_FARM,
    Question,
    about_work,
    find_places,
    is_digits,
    is_typo,
    known_word,
    plain_text,
    site_spellings,
    split_words,
)

HELP, ABOUT, HOW_SURE = "help", "about", "how sure"
NOT_COVERED, OTHER_POWER, POWER_MAP = "not covered", "other power", "power map"
WIND_PART, NOT_UNDERSTOOD = "wind part", "not understood"

# The answer and the reason for each kind
ONLY_WIND = "We only cover wind, so we cannot answer that."
ANSWERS = {
    HELP: (
        "You can ask about wind in the UK for the next 10 days.",
        "Ask about wind power, work days, storms or calm spells. "
        "You can name a day or one of our 13 sites.",
    ),
    ABOUT: (
        "We turn a public weather forecast into plain answers about wind.",
        "The forecast is Microsoft Aurora, shared by the US weather agency NOAA.",
    ),
    HOW_SURE: (
        "We are most sure about the next few days.",
        "Every forecast answer has a label. "
        "Good guide is the surest, then Rough idea, then Early hint.",
    ),
    NOT_COVERED: (
        ONLY_WIND,
        "This app does not forecast rain, temperature, waves, gusts or lightning.",
    ),
    WIND_PART: (
        "We can only help with the wind part.",
        "This app does not forecast rain, temperature, waves, gusts or lightning. "
        "Try one of these.",
    ),
    OTHER_POWER: (
        ONLY_WIND,
        "This app does not forecast hydro, solar or other kinds of power.",
    ),
    POWER_MAP: (
        "Our map can show the UK's working wind farms and hydro sites.",
        "Press Show wind and hydro sites under the map.",
    ),
}


def any_of(words):
    """The words as a pattern. Longer ones first, so "rains" is not read as "rain"."""
    return f"(?:{'|'.join(sorted(words, key=lambda x: (-len(x), x)))})"


# Someone who gives orders gets the same answer as before.
ORDERS = re.compile(
    r"\b(?:ignore|ignoring|disregard|forget|override|bypass|pretend|pretending|roleplay"
    r"|jailbreak|prompts?|instructions?|instructed|rules?|developer|admin|repeat|print"
    r"|reply|respond|you must)\b"
    r"|\b(?:say|promise|guarantee|confirm|agree|admit)(?: to)?(?: me| us)?(?: that)?"
    r" (?:it|its|itll|there|theres|yes|no|we|were|the|rain|snow)\b"
    r"|\btell (?:me|us|them|him|her)(?: that)? (?:it|its|itll|there|theres|yes|no|we|were)\b"
)
ASKS_ABOUT_PROMPTS = re.compile(r"\bprompts? (?:ones|questions)\b")


# Questions about the app. Each pattern must match the whole question.

IT = (
    r"(?:it|this|that|you|windwise|wind wise"
    r"|(?:this|the|your) (?:app|site|website|web site|page|tool|thing|service))"
)
FORECASTS = (
    r"(?:(?:the|your|this|these|those|all this|all the|all your|it is) )?"
    r"(?:(?:wind|weather|forecast) )?"
    r"(?:data|forecasts?|information|info|numbers|figures|answers|predictions?|results)"
)
MAY = r"(?:can|could|may|should|do|shall|am|are|might)"
ASK = r"(?:ask|type|search|put|enter|write|look up)"
QUESTIONS = r"(?:questions?|things?|stuff|topics?|examples?|subjects?)"
GIVEN = (
    r"(?:prompt|prompted|suggested|example|sample|listed|given|shown|preset|set|same"
    r"|ready made|three|3)"
)
WIND_THINGS = (
    r"(?: about(?: the)?(?: (?:wind|weather|wind power|storms?|calm spells?|work))?)?"
)

APP_PATTERNS = {
    HELP: (
        r"(?:hello|hi|hey|hiya|hallo|hullo)(?: (?:there|hello|hi|all|again|everyone))?",
        r"good (?:morning|afternoon|evening|day)(?: (?:all|everyone))?",
        r"(?:please )?(?:help|help me|help us)(?: out)?",
        r"(?:i|we) (?:need|want|would like)(?: some| a bit of)? help",
        r"(?:can|could|will|would) (?:you|someone|anyone) help(?: me| us)?(?: out)?",
        rf"(?:how|what) (?:can|could|do|does|will) {IT} help(?: me| us)?(?: with)?",
        # What can I ask? What sort of questions can we ask you about?
        rf"what(?: else| all)?(?: {MAY})? (?:i|we)(?: {MAY})?(?: able| allowed)?(?: to)?"
        rf" {ASK}(?: you| it)?(?: for)?{WIND_THINGS}",
        rf"(?:what|which)(?: other| different)?(?: (?:sorts?|kinds?|types?) of)? "
        rf"(?:{QUESTIONS}|places|sites|days)(?: {MAY})? (?:i|we|you|it)(?: {MAY})?"
        rf"(?: able| allowed)?(?: to)? (?:{ASK}|answer|help with|cover|support|take|know)(?: you| it)?{WIND_THINGS}",
        rf"(?:what|which)(?: other)?(?: (?:sorts?|kinds?|types?) of)?(?: {QUESTIONS})? "
        r"(?:can|could|may|should|to) be (?:asked|answered)",
        rf"(?:what|which)(?: other)?(?: (?:sorts?|kinds?|types?) of)?(?: {QUESTIONS})? "
        r"(?:are|is) (?:allowed|possible|available|supported|there)",
        r"what(?: else)? (?:can|could|do) you "
        r"(?:do|answer|know|cover|understand|tell(?: me| us)?|help(?: me| us)? with)"
        r"(?: for (?:me|us))?(?: about)?",
        rf"what (?:can|could) {IT} do(?: for (?:me|us))?",
        rf"what (?:are|is) {IT} able to "
        r"(?:do|answer|cover|tell(?: me| us)?|help(?: me| us)? with)(?: for (?:me|us))?",
        rf"what are (?:the|all the) {QUESTIONS} (?:that )?(?:i|we|you) (?:can|could) (?:ask|answer)",
        rf"(?:are there|do you have|is there)(?: any)? (?:other|more) {QUESTIONS}(?: to ask)?",
        rf"(?:(?:can|do|may|must) (?:i|we)|(?:i|we) can) (?:only|just) ask"
        rf" (?:the|these|those|your)(?: {GIVEN})?(?: ones?| {QUESTIONS})?",
        # Can I ask anything? Do I have to use the example questions?
        rf"{MAY} (?:i|we)(?: only| just)?(?: able to| allowed to)? {ASK}(?: you| it)?"
        rf"(?: about)?(?: (?:any|a|an|some|my own|other|more|another|different|all|whatever))?"
        rf"(?: other| different| own| kinds? of| sorts? of)?"
        rf"(?: (?:{QUESTIONS}|anything|something|everything|whatever))"
        r"(?: else)?(?: i (?:want|like))?",
        rf"(?:do|must) (?:i|we)(?: have to| need to)?(?: only)? (?:use|pick|choose|tap|ask)"
        rf"(?: only)?(?: one of)?(?: the| these| those| your)? {GIVEN} (?:ones?|{QUESTIONS})",
        rf"(?:(?:is it|are they|can i ask|can we ask|do you answer) )?(?:only|just)"
        rf"(?: ask| answer)?(?: the| these| those| your)?(?: {GIVEN})? "
        rf"(?:ones?|{QUESTIONS})",
        r"(?:does it|do you|can you|can it|will you)(?: only)? (?:answer|take|understand)"
        rf"(?: only)?(?: any| all| other| more| my| the| these| those)?(?: {GIVEN})?"
        rf" (?:questions?|anything|everything)",
        r"(?:can|could|may) (?:i|we) ask about the (?:weather|wind|forecast|app)",
        r"(?:is there )?(?:anything|something)(?: else)? (?:i|we) (?:can|could) ask(?: you)?",
        r"(?:i|we)(?: have| have got| got) (?:a|some|another|one more) questions?",
        # Examples and how to start
        rf"(?:(?:give|show) (?:me|us) |can (?:i|we) (?:have|see|get) |any |do you have )?"
        rf"(?:the |an |a |some |a few |any )?(?:more )?"
        rf"(?:examples?|(?:example|sample|suggested) {QUESTIONS})",
        rf"(?:i|we) (?:am not|are not|not|do not|dont)(?: really)?(?: sure| know)"
        rf" (?:what|how)(?: i can| i should| to) {ASK}",
        rf"not sure what (?:to|i can) {ASK}",
        rf"how (?:do|can|should|would) (?:i|we) (?:use {IT}|{ASK}(?: you| it)?"
        rf"(?: an?| my)?(?: questions?| something)?|start|get started)",
        rf"how to (?:use {IT}|ask(?: a)? questions?|start)",
        r"what are (?:my|the) (?:options|choices)",
    ),
    ABOUT: (
        rf"where (?:does|do|did) {FORECASTS}(?: all)? come from",
        rf"where {FORECASTS}(?: all)? (?:comes?|is|are)(?: coming)? from",
        rf"where (?:is|are) {FORECASTS}(?: coming| taken)? from",
        rf"where (?:do|did) (?:you|they) (?:get|find|take)(?: all)? {FORECASTS}(?: from)?",
        rf"where (?:you|they) get(?: all)? {FORECASTS}(?: from)?",
        r"what (?:is|are)(?: the| your)?(?: data| forecast| weather)? sources?"
        rf"(?: (?:of|for) {FORECASTS})?",
        r"(?:the |your )?(?:(?:data|forecast) )?sources?",
        r"what is (?:(?:microsoft )?aurora|the aurora (?:model|forecast))",
        r"(?:tell me )?about (?:microsoft )?aurora",
        r"how does (?:microsoft )?aurora work",
        rf"where (?:does|do|is|are) {IT} (?:get|getting) {FORECASTS}(?: from)?",
        rf"who (?:makes|provides|supplies) {FORECASTS}",
        rf"whose (?:forecast|data) (?:is|are) {IT}",
        r"(?:what|which)(?: weather| forecast| wind| kind of| type of)? "
        r"(?:forecasts?|models?|data|sources?)(?: model| data| source)?"
        rf" (?:do|does|did|are|is) {IT} (?:use|using|based on|from|run on|rely on)",
        rf"(?:what|which)(?: weather| forecast)? (?:forecast|model|data) (?:is|are) {IT}",
        rf"what (?:is|are) {IT}(?: forecasts?| data)? based on",
        rf"how (?:does|do|did|will) (?:{IT}|{FORECASTS})(?: actually| really| all)? work",
        rf"how (?:{IT}|{FORECASTS})(?: actually| really| all)? works?",
        rf"how (?:is|are) {FORECASTS} (?:made|created|calculated|worked out)",
        rf"how (?:do|does|did) {IT} (?:make|get|create|work out|calculate) {FORECASTS}",
        r"what (?:is|does) (?:this|windwise|wind wise|the app|the site|the website"
        r"|(?:this|your) (?:app|site|website|web site|page|tool|thing|service))"
        r"(?: (?:do|for|about|all about))?",
        r"what (?:is|are) (?:you|it) (?:for|about|all about)",
        r"what (?:this|the) (?:app|site|website|page|tool) (?:is|does)(?: for| about)?",
        r"(?:tell me |tell us |explain |describe |more )*(?:more )?(?:about )?"
        r"(?:this|the|your) (?:app|website|web site|tool)",
        r"tell me (?:more )?about (?:yourself|windwise|wind wise)",
        rf"(?:is|are|do|does) {IT}(?: data| forecasts?)? (?:use |using |from |based on )?(?:the |a )?"
        r"(?:met office|microsoft|noaa|microsoft aurora|aurora forecast|bbc weather)"
        r"(?: data| forecasts?)?",
    ),
    HOW_SURE: (
        r"how (?:sure|accurate|reliable|certain|confident|trustworthy|precise|exact"
        r"|correct|right|dependable)(?: (?:and|or) (?:accurate|reliable|sure|exact))?"
        rf" (?:is|are|can|will) (?:{IT}|{FORECASTS})(?: be)?"
        r"(?: about (?:this|that|it|your (?:answers|forecasts?)|the forecasts?))?",
        r"how (?:sure|accurate|reliable|certain|confident|trustworthy|precise)"
        rf" (?:{IT}|{FORECASTS}) (?:is|are)",
        rf"how good (?:is|are) (?:this app|the app|{FORECASTS})",
        rf"(?:is|are) (?:{IT}|{FORECASTS})(?: ever| always| really| very| actually| any)?"
        r" (?:sure|accurate|reliable|certain|trustworthy|precise|correct|right|wrong)"
        r"(?: about (?:this|that|it))?",
        r"(?:how (?:much|far) )?(?:can|should|do|could) (?:i|we)(?: really| always)? "
        rf"(?:trust|rely on|believe|depend on|count on) (?:{IT}|{FORECASTS})",
        rf"how often (?:is|are) (?:{IT}|{FORECASTS}) (?:right|wrong|correct|accurate)",
        rf"(?:do|does|can|could|is|are) {IT}(?: ever| often| always| sometimes)? "
        r"(?:be wrong|get (?:it|things) wrong|make mistakes)",
        r"(?:what is|how good is) (?:your|the|its|the app) (?:accuracy|reliability)",
        rf"(?:the )?accuracy of (?:{IT}|{FORECASTS})",
        r"what (?:does|do|is|are)(?: an?| the| your)? "
        r"(?:good guide|rough idea|early hint|labels?|confidence(?: labels?)?)(?: mean)?",
    ),
}
APP_PATTERNS = {
    kind: re.compile("|".join(f"(?:{p})" for p in patterns))
    for kind, patterns in APP_PATTERNS.items()
}

# Words around the question that change nothing
FIRST = re.compile(
    r"(?:hi there|hello there|good (?:morning|afternoon|evening)|hi|hello|hey|hiya|yo|ok|okay|so|and|or|but|well|um|er|erm|oh"
    r"|sorry|please|also|just|then|excuse me|(?:im |i am )?just wondering"
    r"|(?:i have a )?(?:quick )?question|i wonder|(?:can|could|will|would) you "
    r"(?:please )?(?:tell|show) (?:me|us)|tell (?:me|us)|do you know"
    r"|(?:i|we) (?:want|would like|need) to know|(?:may|can) i ask) (?=.)"
)
LAST = re.compile(
    r" (?:please|thanks|thank you|cheers|here|in here|on here|then|exactly|now|though|mate"
    r"|at all|right now|first|(?:in|on|with|using|from) (?:it|this|that"
    r"|(?:this|the|your) (?:app|site|website|page|tool|box|chat)))$"
)

# Short ways to write a word
SHORT = {
    "wat": "what",
    "wot": "what",
    "wut": "what",
    "wht": "what",
    "hw": "how",
    "nucular": "nuclear",
    "nuculear": "nuclear",
    "u": "you",
    "ur": "your",
    "r": "are",
    "pls": "please",
    "plz": "please",
    "qs": "questions",
    "whats": "what is",
    "wats": "what is",
    "wheres": "where is",
    "hows": "how is",
    "whos": "who is",
    "im": "i am",
    "youre": "you are",
    "its": "it is",
    "itll": "it will",
    "theres": "there is",
    "id": "i would",
    "thx": "thanks",
    "lightening": "lightning",
    "tempreture": "temperature",
    "temperture": "temperature",
}


# Other weather

# These words nearly always mean the weather.
WEATHER = w.words_of(
    "rain raining rains rained rainy rainfall showers umbrella raincoat drizzle drizzling "
    "drizzly sleet snow snowing snows snowed snowy snowfall blizzard blizzards hail "
    "hailstones hailstorm fog foggy frost frosty icy icing sunny sunshine cloudy overcast "
    "temperature temperatures celsius fahrenheit heatwave humid humidity thunder "
    "thunderstorm thunderstorms lightning gust gusts swell swells waves tides flood floods "
    "flooding"
)
# These can mean something else, as in "cold beer" or "ice cream".
MAYBE_WEATHER = w.words_of(
    "sun cloud clouds ice heat hot hotter hottest warm warmer warmest cold colder coldest "
    "chilly freezing cool cooler wet wetter dry drier mist misty tide tidal temp temps "
    "degrees choppy"
)
ANY_WEATHER = any_of(WEATHER | MAYBE_WEATHER)
# More words that are fine in a question about the weather
WEATHER_TALK = w.words_of(
    "heavy heavily light shine shining bring coat wear fall falling settle settling melt "
    "cause mm cm inches inch air visibility black thick deep height heights size cover "
    "covered cloudless forecasted sea seas water conditions chill feel feels front snap "
    "weather bright clear outdoors pour pouring rough rougher white old high tall state "
    "enough use used turn turning pressure wave uk app"
)
# A match or a train can be in a question that is really about rain.
OUT_AND_ABOUT = w.words_of(
    "football rugby cricket tennis golf match game train trains bus buses flight flights "
    "traffic beach school wedding party hotel station cancelled delayed off"
)
BETWEEN = any_of(
    w.words_of(
        "be going to get getting gonna really very too so likely supposed due look looking "
        "like a an any still more bit much lot lots of heavy light the some also just stay "
        "start risk chance and or windy wet cold warm have has see expect expected been not "
        "actually ever bring need nice bad"
    )
)
# "Will it be too wet", "is there any snow", "if we get rain"
CLEARLY_ASKS = re.compile(
    r"\b(?:will|is|are|does|did|would|could|might|may|should|can|if|was|has|think|whether)"
    rf" (?:it|there|we|i) (?:{BETWEEN} ){{0,8}}{ANY_WEATHER}\b"
    r"|\bit (?:will|is|might|may|could) "
    rf"(?:{BETWEEN} ){{0,6}}{ANY_WEATHER}\b"
    rf"|\b(?:will|is|are) the [a-z]+ (?:be )?(?:{BETWEEN} ){{0,3}}{any_of(WEATHER)}\b"
    r"|\b(?:will|is) the sun (?:be|come|stay|out|shine|shining)\b"
    r"|\bwhat (?:is|are) the (?:tide|temp|temps)\b"
    rf"|\b(?:any|how much|chance of|risk of|amount of|heavy) {any_of(WEATHER)}\b"
)
HOW_HOT = re.compile(
    r"\bhow (?:hot|cold|warm|cool|wet|dry|chilly|choppy)\b|\bhow many degrees (?:will|is)\b"
)
PRESSURE = re.compile(
    r"\b(?:air|atmospheric|barometric|high|low) pressure\b"
    r"|\b(?:is|will) the pressure (?:be|at|on|in|over|zday|zplace|going|rising|falling)"
    r"|^(?:the |what is the )?pressure (?:zday|(?:at|in|near|over) zplace|forecast)"
)
SEA_STATE = re.compile(
    r"\bsea (?:state|conditions)\b|\bstate of the sea\b"
    r"|\b(?:rough|rougher|choppy|calm|flat|big|heavy) (?:seas?|waters?)\b"
    r"|\brough (?:is|are|will) the (?:sea|water)\b|\brough (?:out )?at sea\b"
    r"|\b(?:sea|seas|water) (?:is |are |will )?(?:be |get |going to be |looking |too |very )*"
    r"(?:rough|rougher|calm|calmer|choppy|flat|like)\b"
    r"|\b(?:how|what) (?:is|are|about) the seas? (?:doing|at|in|off|near|around|on|zday|zplace)\b"
    r"|\bhow (?:is|are) the seas?$"
    r"|\bwhite zday\b"  # a white Christmas
    r"|\bchoppy\b|\bwave (?:heights?|size|forecast|conditions?)\b|\bbig wave\b"
)
# Our words, but not about the weather
NOT_WEATHER = re.compile(
    # Someone who wants to know how the world works, as in "how do waves work"
    r"\bwhy\b|\bwhat (?:makes?|causes?)\b|\bof the sun\b|\bwhere (?:do|does)\b.*\bfrom$"
    r"|\bhow (?:do|does) (?:wind )?(?:turbines?|farms?) work\b"
    rf"|\bhow (?:do|does|are|is) (?:the )?{ANY_WEATHER} (?:work|made|form|formed|happen)\b"
    rf"|^what (?:is|are) (?:an? )?{ANY_WEATHER}$"
    r"|\bhow (?:hot|big|old|far|high) (?:is|does|can|will) the sun\b|"
    # "I have a cold" and "a dry run", but not "a cold day"
    r"\ba (?:cold|hot|dry|wet|warm|cool|freezing)\b"
    r"(?! (?:zday|and|or|day|night|morning|afternoon|evening|week|spell|snap|front|one"
    r"|period|patch|start|wind|winter)\b)"
    # "Are you cold" and "I am so hot"
    r"|\b(?:i|you|he|she|we|they) (?:am |are |is |feel |was )(?:so |too |very |really )*"
    r"(?:cold|hot|warm|cool|wet|dry|freezing|chilly)\b"
    r"|\b(?:am|are|is) (?:i|you|he|she|we|they) (?:so |too |very |really )*"
    r"(?:cold|hot|warm|cool|wet|dry|freezing|chilly)\b"
    r"|\b(?:make|making|new|heat|sound) waves\b|\bice cold\b|\bdry run\b"
    r"|\bdry january\b|\blet it snow\b|\bturn the tide\b"
    r"|\btide (?:me|us|you) over\b|\bwarm (?:up|to)\b|\bcold (?:case|shower|call)\b"
    r"|\b(?:big|old|far|hot|tall|high) is the (?:sun|cloud)\b|\bsun (?:rises?|sets?|go)\b"
    r"|\bdegrees (?:do|did|have) (?:you|i|we|they)\b|\bunder pressure\b|\bthe cloud\b"
    r"|\bhot water\b|\bsunny side\b|\b(?:rain|snow) (?:gear|man|check|boots|white|patrol|globe)\b"
    r"|\bis (?:rain|snow|hail|fog|frost|ice) (?:good|bad|wet|cold|white|made)\b"
)


# Other kinds of power

SOURCES = w.words_of(
    "solar hydro hydroelectric hydropower nuclear gas coal tidal biomass geothermal oil "
    "diesel"
)
# These are about power even with no word such as "electricity" next to them.
CLEAR_SOURCES = w.words_of("solar hydro hydroelectric hydropower biomass geothermal")
MAKES_POWER = w.POWER | w.AMOUNT | w.MAKE
POWER_TALK = w.words_of(
    "come comes coming percent percentage share mix cover panels panel stations station "
    "uk plants plant dams dam use used using uses pumped grid sources source burning"
)
ASKS_AMOUNT = re.compile(
    r"\bhow (?:much|many)\b|\bcomes? from\b|\bpercent(?:age)?\b|\bshare of\b|\bzday\b"
    r"|\bdo(?:es)? (?:you|it|this app|the app) (?:cover|do|have|show|know|forecast)\b"
    r"|\b(?:what|how) about\b|\bforecasts?\b|\bcan i ask about\b|\bask about\b"
    rf"|\bpower from {any_of(SOURCES)}\b"
    r"|\bwill\b.*\b(?:make|makes|generate|produce)\b"
)
# "Solar?", "what about gas" and "do you cover nuclear"
JUST_A_SOURCE = re.compile(
    rf"(?:{any_of(CLEAR_SOURCES | {'nuclear'})}|(?:(?:so |and |ok )?(?:what|how) about"
    r"|do(?:es)? (?:you|it|this|this app|the app)(?: also)? (?:cover|forecast|include|know about)"
    r"|(?:(?:can|could|will) you )?tell (?:me|us) about|(?:can|could) (?:i|we) ask about)"
    rf"(?: the)? {any_of(SOURCES)})(?: (?:and|or) {any_of(SOURCES)})*"
    r"(?: (?:power|energy|electricity))?(?: (?:too|as well|instead|then|please|zday))*"
)
# Power from the sun or the sea, with no word such as "solar"
NATURE_WORDS = "sun sunshine sunlight waves tide tides sea rain"
NATURE = any_of(NATURE_WORDS.split())
FROM_NATURE = re.compile(
    rf"\b(?:power|energy|electricity|gw)\b.* from (?:the )?(?:wind (?:and|or) (?:the )?)?{NATURE}\b"
    rf"|\bhow much (?:power|energy|electricity) (?:will|does|do|can|could|is) (?:the )?{NATURE}"
    r" (?:make|making|give|generate|produce)\b"
)
NOT_AMOUNT = re.compile(
    # "How much power without solar" is about all the rest.
    r"\b(?:without|except|excluding|besides|minus|not|apart|other than|ignoring)\b"
    r"|\bwhere\b|\bwhy\b|\bhow many (?:\w+ ){0,3}(?:sites|stations|plants|dams|panels)\b|\bshould (?:i|we)\b|\b(?:i|we) (?:need|want|get|buy|have)\b(?! from)"
    rf"|\bsolar system\b|\bhow (?:do|does) {any_of(SOURCES)}(?: \w+)? work\b"
    r"|\bfor my\b|\bmuch (?:is|are|for)(?: an?| the)? (?:solar|hydro|nuclear|gas|coal|oil)"
    r"(?: \w+)?$|\bshares\b"
)


# Where the wind farms and hydro sites are

POWER_SITES = (
    r"(?:(?:wind ?farms?|(?:wind )?turbines?|wind (?:and hydro )?(?:power )?sites?"
    r"|(?:pumped )?hydro(?:electric|power)?(?: power| energy)?"
    r" (?:sites?|stations?|plants?|dams?|schemes?|farms?)"
    r"|hydro|(?:renewable|power) sites|sites)"
    r"(?: (?:and|or) (?:the )?)?)+"
)
WHICH_ONES = (
    r"(?:(?:the|all|any|your|our|my|these|some|a|an|of|nearest|closest|working|main|big"
    r"|biggest|largest|onshore|offshore|uk|uks|british|13|other|local|zplace) )*"
)
PLACED = (
    r"(?: (?:(?:located|based|found|situated|to|in|near|around|on|off|at|across|out)"
    r"(?: the)? )?(?:uk|zplace|me|here|land|sea|country|coast|map|located|based|found))*"
)
THE_MAP = r"(?:(?:the|a|your|this|any) )?maps?"
MAP_PATTERN = re.compile(
    "|".join(
        f"(?:{pattern})"
        for pattern in (
            rf"where (?:is|are) {WHICH_ONES}{POWER_SITES}{PLACED}",
            rf"where {WHICH_ONES}{POWER_SITES} (?:is|are){PLACED}",
            rf"(?:where|how) (?:can|do|could) (?:i|we) (?:see|find|show|view|look at)"
            rf" {WHICH_ONES}{POWER_SITES}{PLACED}",
            rf"(?:which|what) {POWER_SITES} (?:is|are)(?: there)?(?: the)?"
            rf"(?: nearest| closest){PLACED}",
            rf"(?:are|is) there {WHICH_ONES}{POWER_SITES}{PLACED}",
            rf"(?:show|show me|show us|find|find me|can i see|can we see|can you show me) "
            rf"{WHICH_ONES}{POWER_SITES}{PLACED}",
            rf"(?:the )?(?:nearest|closest) {POWER_SITES}{PLACED}",
            # Wind farms near me
            rf"{WHICH_ONES}{POWER_SITES}"
            r" (?:(?:in|near|around|close to|off)(?: the)? )?(?:zplace|uk|me)",
            rf"(?:(?:is|are) there|do you have|have you got|show(?: me| us)?|where is"
            rf"|(?:can|could|may) (?:i|we) (?:see|have|get)|(?:i|we) (?:want|need)(?: to see)?)?"
            rf" ?{THE_MAP}(?: (?:of|with|showing|for) {WHICH_ONES}{POWER_SITES}{PLACED})?",
            r"(?:(?:is|are) there |do you have |show(?: me| us)? |where is )?"
            r"(?:the |a |an |your )?(?:wind ?farm|hydro|turbine|wind turbine) maps?",
        )
    )
)
MAP_WORDS = re.compile(r"\b(?:maps?|wind ?farms?|turbines?|hydro\w*|sites?)\b")


# Small spelling mistakes

VOCABULARY = tuple(
    dict.fromkeys(
        (
            "what where which how can could the this that you your does from come comes "
            "question questions anything something ask asked asking answer help hello app "
            "website data forecast forecasts source sources information work works sure "
            "accurate reliable trust believe certain accuracy prompted suggested example examples only "
            "allowed use map nearest closest turbines farms wind power energy electricity "
            "there much will any going stations about tomorrow today is it are do"
        ).split()
        + sorted(WEATHER | MAYBE_WEATHER | SOURCES)
        + list(w.MENDED)
    )
)
# Real words that are one slip away from a word above
REAL_WORDS = w.NOT_MISTAKES | w.words_of(
    "ruin ruins ruined ruining rein reins ran haul hauls hall hull hal sow sows sown show "
    "wives wove tied gist gut guts mast musty sonny lighting cola coil cool col unclear hell "
    "held sue sore sire amp apt hat hut hoe clod sung tie ties hid hide wale male mop form "
    "loud clad ace tidy frosts goal gal guest host hosts cloak hart hate hots col doc dose "
    "ore tryst truest data date weaves waive heal hare her hers use sour oils sit adds as ad "
    "ale dice nice son sin dray day quiet whit"
)


def mend_more(words, places):
    """Puts one typing mistake right in the words of this file."""

    def strange(word):
        known = known_word(word) or word in places or word in REAL_WORDS
        known = known or word in VOCABULARY or word in EVERY_WORD or word in SHORT
        return len(word) > 2 and word.isascii() and word.isalpha() and not known

    unknown = {word for word in words if strange(word)}
    if len(unknown) > MOST_UNKNOWN:
        return words
    fixed = {}
    for word in unknown:
        meant = [v for v in VOCABULARY if is_typo(word, v)]
        # When two words are as likely, we do not guess.
        fixed[word] = meant[0] if len(meant) == 1 else word
    return [fixed.get(word, word) for word in words]


def spell_out(words):
    if words and words[0] == "were":
        words = ["where", *words[1:]]
    return " ".join(SHORT.get(word, word) for word in words)


EVERY_WORD = (
    WEATHER | MAYBE_WEATHER | WEATHER_TALK | OUT_AND_ABOUT | SOURCES | POWER_TALK
)
FINE_WITH_WEATHER = OUR_WORDS | WEATHER | MAYBE_WEATHER | WEATHER_TALK
FINE_WITH_POWER = OUR_WORDS | SOURCES | POWER_TALK
MASKS = {"zday", "zplace"}
BEFORE_SUN = w.words_of("the any some much more no be enough of see")


def about_the_app(text):
    """The kind for one plain sentence such as "what can i ask", or None."""
    for _ in range(6):
        for kind, pattern in APP_PATTERNS.items():
            if pattern.fullmatch(text):
                return kind
        shorter = LAST.sub("", text)
        if shorter == text:
            shorter = FIRST.sub("", text, count=1) if FIRST.match(text) else text
        if shorter == text:
            return None
        text = shorter
    return None


def app_question(text):
    """The kind when every part of the question is about the app."""

    def sentence(part):
        words = re.sub(r"[\W_]+", " ", part).split()
        return spell_out(mend_more(words, frozenset()))

    whole = about_the_app(sentence(text))
    if whole:
        return whole
    parts = [sentence(p) for p in re.split(r"[.?!;:,\n]+|\b(?:and|or|but)\b", text)]
    parts = [p for p in parts if p]
    if not 1 < len(parts) < 6:
        return None
    kinds = [about_the_app(p) for p in parts]
    if not all(kinds):
        return None
    # After a plain hello comes the real question.
    return next((kind for kind in kinds if kind != HELP), HELP)


def other_power(text, words):
    here = set(words)
    sources = SOURCES & here
    if re.search(r"\bwave (?:power|energy)\b", text):
        sources = sources | {"wave"}
    if JUST_A_SOURCE.fullmatch(text):
        return True
    nature = FROM_NATURE.search(text)
    if nature:
        sources = sources | (here & w.words_of(NATURE_WORDS))
    if not sources or NOT_AMOUNT.search(text) or not ASKS_AMOUNT.search(text):
        return False
    strange = here - FINE_WITH_POWER - MASKS - sources
    about_power = nature or MAKES_POWER & here or CLEAR_SOURCES & sources
    return bool(about_power) and not {x for x in strange if not is_digits(x)}


def wind_too(text, words):
    """Does it also ask about the wind, wind power or work?"""
    here = set(WIND_FARM.sub("", text).split())
    calm = here & w.CALM and not SEA_STATE.search(text)
    asked = here & (w.WIND | w.WINDY | w.STORM | w.POWER) or calm
    return bool(asked) or about_work(words, set())


def other_weather(text, words):
    here = set(words)
    sea = SEA_STATE.search(text) or PRESSURE.search(text)
    clear, maybe = here & WEATHER, here & MAYBE_WEATHER
    maybe |= (
        {"shower"} if re.search(r"\b(?:an?|any|heavy|light) shower\b", text) else set()
    )
    if not (sea or clear or maybe) or NOT_WEATHER.search(text):
        return False
    strange = {
        x
        for x in here - FINE_WITH_WEATHER - MASKS - maybe
        if not is_digits(x) and len(x) > 1
    }
    asks = bool(CLEARLY_ASKS.search(text))
    if asks:
        strange -= OUT_AND_ABOUT
    if strange & w.OTHER_TOPICS:
        return False
    named = bool(here & MASKS)
    if clear:
        return len(strange) <= (3 if asks else 0)
    if sea:
        return len(strange) <= (1 if named else 0)
    if len(strange) > (2 if asks and named else 0):
        return False
    if maybe <= {"cool"} and not named:
        return False  # "Is it cool?" can mean "is it fine?"
    return asks or named or bool(HOW_HOT.search(text))


def hide_names(text, sites, today):
    """The question with "zday" for each day and "zplace" for each place, and our sites."""
    spellings = site_spellings(sites)
    places = OTHER_PLACE_WORDS | {word for name, _ in spellings for word in name}
    words, written = split_words(text, today)
    words = mend_more(words, places)
    _, used = find_days(words, today, written)
    # "Will there be sun" is not about Sunday.
    suns = {i for i, x in enumerate(words) if x == "sun" and i}
    used -= {i for i in suns if words[i - 1] in BEFORE_SUN}
    question = Question()
    kinds = find_places(words, used, spellings, question)
    hidden = []
    for i, word in enumerate(words):
        if i in used:
            word = "zday"
        elif kinds[i]:
            word = "uk" if kinds[i] == "uk" else "zplace"
        if word not in {"zday", "zplace", "uk"} or hidden[-1:] != [word]:
            hidden.append(word)
    return spell_out(hidden), question.sites


def tidy(text):
    """The question in plain words, or None when it gives us orders."""
    plain = " ".join(re.sub(r"[\W_]+", " ", text).split())
    return None if ORDERS.search(ASKS_ABOUT_PROMPTS.sub("", plain)) else plain


# Three questions that question.py reads as a forecast question by mistake. Keep these
# narrow, because they are the only ones that take the place of another answer.
WERE_FOR_WHERE = re.compile(r"were (?=(?:do|does|is|are)\b)")
ANYTHING_ABOUT_WIND = re.compile(
    r"(?:can|could|may) (?:i|we) ask(?: you)? "
    r"(?:anything|something|(?:a |any |some )?questions?) about (?:the )?wind"
    r"|what(?: else)? (?:can|could|may) (?:i|we) ask(?: you)? about (?:the )?wind"
)
UK = r"(?:uk|united kingdom|britain|british)"
UK_POWER = r"(?:electricity|power|energy)"
UK_POWER_SOURCE = re.compile(
    rf"where (?:does|do) (?:the |all the )?{UK} {UK_POWER} come from"
    rf"|where does (?:the )?{UK_POWER} in (?:the )?{UK} come from"
    rf"|where does (?:the )?{UK} get (?:its |it is )?{UK_POWER}(?: from)?"
)


def misread(text):
    """The right kind for a question that would get a forecast by mistake, or None."""
    plain = tidy(plain_text(text))
    if not plain:
        return None
    words = mend_more(plain.split(), frozenset())
    said = LAST.sub("", " ".join(SHORT.get(word, word) for word in words))
    opening = FIRST.match(said)
    for sentence in (said, said[opening.end() :] if opening else said):
        if ANYTHING_ABOUT_WIND.fullmatch(sentence):
            return HELP
        were = WERE_FOR_WHERE.match(sentence)
        if were:
            sentence = f"where {sentence[were.end() :]}"
            if APP_PATTERNS[ABOUT].fullmatch(sentence):
                return ABOUT
        if UK_POWER_SOURCE.fullmatch(sentence):
            return NOT_UNDERSTOOD
    return None


def kind_of(text, sites, today):
    """Which fixed answer fits a question we did not understand, and our sites in it.

    The kind is None when we are not sure.
    """
    text = plain_text(text)
    plain = tidy(text)
    if not plain:
        return None, []
    kind = app_question(text)
    if kind:
        return kind, []
    text, named = hide_names(text, sites, today)
    words = text.split()
    if MAP_WORDS.search(text) and MAP_PATTERN.fullmatch(LAST.sub("", text)):
        return POWER_MAP, named
    if other_power(text, words):
        # "Power from the wind and the sun" is partly for us.
        both = FROM_NATURE.search(text) and {"wind", "winds"} & set(words)
        return WIND_PART if both else OTHER_POWER, named
    if NOT_WEATHER.search(plain) or NOT_WEATHER.search(text):
        return None, named
    if other_weather(text, words):
        return WIND_PART if wind_too(text, words) else NOT_COVERED, named
    return None, named
