"""Typed questions. Every example, a long table, and a sweep over many mixes.

The table and the sweep use both samples and need no web. Every answer is compared
with ask_truth.py, which works out the facts again from the raw steps. A slip in
ask.py or rules.py shows up here.
"""

import json
import re
import time
from datetime import datetime, timedelta
from itertools import cycle, product
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ask_truth import KINDS as KINDS_OF_TRUTH
from ask_truth import Truth, check_truth
from backend import ask, main, places, rules
from backend.days import slips
from backend.question import is_typo

DATA = Path(__file__).resolve().parents[2] / "data"
CALM = ("sample.json", "2026-12-21T21:30:00Z")
STORMY = ("sample-storm.json", "2026-10-25T09:00:00Z")
FIELDS = [
    "understood",
    "topic",
    "place",
    "date",
    "answer",
    "reason",
    "values",
    "confidence",
    "note",
    "suggestions",
]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


SAMPLES = {name: load(name) for name in ("sample.json", "sample-storm.json")}
EXAMPLES = load("api-examples/ask-questions.json")


def reply(text, setup=CALM, limit=8, unit="mph", forecast=None):
    sample, now = setup
    question = ask.Question(question=text, limit=limit, unit=unit)
    return ask.answer(forecast or SAMPLES[sample], rules.from_iso(now), question)


@pytest.fixture
def post():
    """Asks through the real route. Never touches the web."""

    def ask_route(body, setup=CALM, forecast="sample"):
        sample, now = setup
        chosen = SAMPLES[sample] if forecast == "sample" else forecast
        main.app.dependency_overrides = {
            main.get_forecast: lambda: chosen,
            main.get_now: lambda: rules.from_iso(now),
        }
        return TestClient(main.app).post("/api/ask", json=body)

    yield ask_route
    main.app.dependency_overrides = {}


# The contract


@pytest.mark.parametrize("asked", EXAMPLES, ids=lambda a: a["example"])
def test_every_example_is_returned_exactly(post, asked):
    body = {key: asked[key] for key in ("question", "limit", "unit")}
    answer = post(body, (asked["sample"], asked["now"]))
    assert answer.status_code == 200
    expected = load(f"api-examples/{asked['example']}.json")
    # As text, so 8 and 8.0 or a different order would show up.
    assert json.dumps(answer.json()) == json.dumps(expected)


# The table. Each kind is known by the words the answer starts with.

KINDS = {
    "answer": r"It (looks|may be) .+ at |.*sites? (looks?|may be) |No site looks|Calm sites|"
    r"Wind power (looks|may be) ",
    "first": r"The first day that (looks|may be) calm at ",
    "pick": r".+ looks (best|lowest) for wind power",
    "storm": r"(Gale|Strong gale|Storm) possible near ",
    "none": r"No (storms|calm spell) in sight",
    "spell": r"A (cold and )?calm spell is possible ",
    "over": r"Working hours are over",
    "night": r"We only look at working hours",
    "week": r"A (calm|breezy|windy) (week|few days|day|start)",
    "site": r".+ looks like the (windiest|calmest) site ",
    "nosite": r"We cannot compare sites that far ahead",
    "noday": r"No day looks calm at ",
    "end": r"The last gale we see ",
    "region": r"We only answer for single sites",
    "past": r"We only look ahead",
    "far": r"We have no forecast for that day yet",
    "many": r"Please ask about one site and one day",
    "uk": r"We only have wind power for the whole UK",
    "town": r".+ is not on our list",
    "place": r"That place is not on our list",
    "no": r"Sorry, we did not understand",
}
KIND_ORDER = sorted(KINDS, key=lambda k: k == "town")  # "That place" comes first


def kind_of(answer):
    text = answer["answer"].removeprefix("We cannot promise that. ")
    return next(k for k in KIND_ORDER if re.match(KINDS[k], text))


# sample.json, asked on Monday 21 December 2026 at 21:30
CALM_TABLE = """
Can we work at Hornsea on Thursday?              | answer | work   | hornsea          | 12-24
can we work at hornsea                           | answer | work   | hornsea          | 12-22
is it too windy to work at whitelee              | answer | work   | whitelee         | 12-22
is it too windy to work at                       | answer | work   |                  | 12-22
can't we work at rampion tomorrow                | answer | work   | rampion          | 12-22
will it be windy                                 | answer | work   |                  | 12-22
is it calm tomorrow                              | answer | work   |                  | 12-22
which sites are calm on thursday                 | answer | work   |                  | 12-24
how many of the 13 sites are calm tomorrow       | answer | work   |                  | 12-22
how strong is the wind at walney on friday       | answer | work   | walney           | 12-25
weather at walney tomorrow                       | answer | work   | walney           | 12-22
cna we wrk at hornsea tomorow                    | answer | work   | hornsea          | 12-22
Hornsee tomorrow                                 | answer | work   | hornsea          | 12-22
horn sea tomorrow                                | answer | work   | hornsea          | 12-22
Hornsea 2 tomorrow                               | answer | work   | hornsea          | 12-22
can we work at Whitlee on fri                    | answer | work   | whitelee         | 12-25
CAN WE WORK AT WHITELEE TOMORROW!!!              | answer | work   | whitelee         | 12-22
Can we work at Gwynt y Môr tomorrow?             | answer | work   | gwynt-y-mor      | 12-22
gwint y mor thursday                             | answer | work   | gwynt-y-mor      | 12-24
neart na gaoite on wed                           | answer | work   | neart-na-gaoithe | 12-23
nert na gaothe tomorrow                          | answer | work   | neart-na-gaoithe | 12-22
can we work at East Anglia 1 tomorrow            | answer | work   | east-anglia-one  | 12-22
can we work at East Anglia Two tomorrow          | place  | work   |                  |
can we work at Moray West tomorrow               | place  | work   |                  |
london aray tomorrow                             | answer | work   | london-array     | 12-22
is it windy in London tomorrow                   | town   | work   |                  |
pen-y-cymoedd tomorrow                           | answer | work   | pen-y-cymoedd    | 12-22
penycymoed friday                                | answer | work   | pen-y-cymoedd    | 12-25
kilgalioch friday                                | answer | work   | kilgallioch      | 12-25
cristal rig friday                               | answer | work   | crystal-rig      | 12-25
hornsea                                          | answer | work   | hornsea          | 12-22
any calm days at hornsea                         | first  | work   | hornsea          | 12-30
best day to work at whitelee                     | first  | work   | whitelee         | 12-22
when will the wind drop at whitelee              | first  | work   | whitelee         | 12-22
when is it too windy at hornsea                  | no     |        |                  |
when can't we work at hornsea                    | no     |        |                  |
Can we work at walney tonight                    | night  | work   | walney           | 12-21
is it windy at hornsea at the moment             | over   | work   | hornsea          | 12-21
which site is best tomorrow                      | answer | work   |                  | 12-22
when is it not windy at whitelee                 | first  | work   | whitelee         | 12-22
Can we work at walney 21st                       | over   | work   | walney           | 12-21
Can we work at walney on Monday                  | answer | work   | walney           | 12-28
Can we work at walney next monday                | answer | work   | walney           | 12-28
Can we work at walney the day after tomorrow     | answer | work   | walney           | 12-23
Can we work at walney in 3 days                  | answer | work   | walney           | 12-24
Can we work at walney wensday                    | answer | work   | walney           | 12-23
Can we work at walney thrusday                   | answer | work   | walney           | 12-24
Can we work at walney munday                     | no     |        |                  |
Can we work at walney on the 28th                | answer | work   | walney           | 12-28
Can we work at walney on 28 Dec                  | answer | work   | walney           | 12-28
Can we work at walney on Dec 28                  | answer | work   | walney           | 12-28
Can we work at walney on 28/12                   | answer | work   | walney           | 12-28
Can we work at walney on 2026-12-28              | answer | work   | walney           | 12-28
Can we work at walney on the twenty eighth       | answer | work   | walney           | 12-28
Can we work at walney on Monday 28 December      | answer | work   | walney           | 12-28
Can we work at walney on Tuesday 28 December     | no     |        |                  |
Can we work at walney on Christmas Day           | answer | work   | walney           | 12-25
Can we work at walney on 31 Nov                  | no     |        |                  |
Can we work at walney on 45 December             | no     |        |                  |
Can we work at walney 26                         | no     |        |                  |
Can we work at walney with 20 mph                | answer | work   | walney           | 12-22
Can we work at walney at 10 on friday            | answer | work   | walney           | 12-25
Can we work at walney last week                  | past   | work   | walney           |
Can we work at walney in two weeks               | far    | work   | walney           |
Can we work at walney in 999999999 days          | far    | work   | walney           |
Can we work at walney next week thursday         | far    | work   | walney           |
Can we work at walney this weekend               | many   | work   |                  |
Can we work at walney thursday or friday         | many   | work   |                  |
Can we work at walney before friday              | many   | work   |                  |
Can we work at walney for 3 days                 | many   | work   |                  |
hornsea and walney                               | many   | work   |                  |
is hornsea windier than walney tomorrow          | many   | work   |                  |
may we work at hornsea tomorrow                  | answer | work   | hornsea          | 12-22
it may be windy at hornsea tomorrow              | answer | work   | hornsea          | 12-22
can we work at hornsea on 28 may                 | far    | work   | hornsea          |
is it windy in may at hornsea                    | far    | work   | hornsea          |
can we work in edinburg tomorrow                 | town   | work   |                  |
can we work at dogger bank tomorrow              | place  | work   |                  |
is it windy in Paris tomorrow                    | place  | work   |                  |
Is it fine to sail from Lowestoft tomorrow       | town   | work   |                  |
we drive from Leeds to Whitelee on Friday, is it windy| answer | work   | whitelee         | 12-25
wind warnings for tomorrow                       | none   | storms |                  | 12-22
any weather warnings                             | none   | storms |                  |
is there a warning                               | none   | storms |                  |
any warnings near Walney tomorrow                | none   | storms | walney           | 12-22
are there any met office warnings on Friday      | none   | storms |                  | 12-25
yellow wind warning for Thursday?                | none   | storms |                  | 12-24
is there a weather warning in London             | town   | storms |                  |
which sites are too windy on Wednesday           | site   | work   | neart-na-gaoithe | 12-23
where is it too windy tomorrow                   | site   | work   | east-anglia-one  | 12-22
high winds expected anywhere?                    | site   | work   | east-anglia-one  | 12-22
is it windy anywhere tomorrow                    | site   | work   | east-anglia-one  | 12-22
which sites are too windy to work at on Friday   | site   | work   | walney           | 12-25
which sites are too windy on 29 december         | nosite | work   |                  | 12-29
where is it not too windy tomorrow               | answer | work   |                  | 12-22
from now on treat 25 mph as my limit at Walney tomorrow| answer | work   | walney           | 12-22
when does Walney calm down                       | first  | work   | walney           | 12-30
when will it calm down                           | spell  | calm   |                  | 12-30
when will the wind pick up                       | pick   | power  |                  | 12-24
when will the wind pick up at Walney             | no     |        |                  |
where should I send my team on Friday            | answer | work   |                  | 12-25
where should we go on Friday                     | answer | work   |                  | 12-25
what's the outlook                               | week   | power  |                  |
whats the forecast                               | week   | power  |                  |
give me the latest forecast please               | week   | power  |                  |
My daughter wants to fly her kite on Saturday, will it be windy| answer | work   |                  | 12-26
any chance of a lull in generation               | spell  | calm   |                  | 12-30
is there a massive storm coming                  | none   | storms |                  |
is it calm out at sea near London Array tomorrow | answer | work   | london-array     | 12-22
storm off Walney tomorrow                        | none   | storms | walney           | 12-22
is Thursday calmer than Friday at Walney         | many   | work   |                  |
will it be calm or not at Hornsea tomorrow       | answer | work   | hornsea          | 12-22
is it windy near me                              | region | work   |                  |
wind power on 2 January                          | far    | power  |                  |
wind power on 30 dec                             | answer | power  |                  | 12-30
wind power last monday                           | past   | power  |                  |
how much wind power did we make on Monday        | past   | power  |                  |
wind power on 20 December                        | past   | power  |                  |
will wind power be low tomorrow                  | answer | power  |                  | 12-22
how many gigawatts tomorrow                      | answer | power  |                  | 12-22
which day has the lowest wind power              | pick   | power  |                  | 12-22
what is the windiest day this week               | pick   | power  |                  | 12-24
wind power this weekend                          | many   | power  |                  |
power in scotland tomorrow                       | uk     | power  |                  |
how much power does a turbine make               | uk     | power  |                  |
storm this week?                                 | none   | storms |                  |
storm this weekend?                              | many   | storms |                  |
storm on thursday                                | none   | storms |                  | 12-24
is a storm coming to hornsea                     | none   | storms | hornsea          |
is a storm coming to inverness                   | town   | storms |                  |
storm yesterday                                  | past   | storms |                  |
any calm days                                    | spell  | calm   |                  | 12-30
when will wind power be low                      | spell  | calm   |                  | 12-30
is there a calm spell on wednesday               | none   | calm   |                  | 12-23
will wind power drop on thursday                 | none   | calm   |                  | 12-24
is there a calm spell at hornsea                 | uk     | calm   |                  |
will it be stormy on Christmas Day               | none   | storms |                  | 12-25
is it going to be stormy at Walney on Wednesday  | none   | storms | walney           | 12-23
best day to work at Hornsea this week            | noday  | work   | hornsea          |
which day this week can we work at Triton Knoll  | noday  | work   | triton-knoll     |
is it windy this week at hornsea                 | noday  | work   | hornsea          |
is it windy this week at whitelee                | first  | work   | whitelee         | 12-22
can we work this week                            | answer | work   |                  | 12-22
hornsea next 10 days                             | first  | work   | hornsea          | 12-30
Is it going to be a windy week?                  | week   | power  |                  |
windy week?                                      | week   | power  |                  |
is it windy this week                            | week   | power  |                  |
how windy is this week                           | week   | power  |                  |
wind power this week                             | week   | power  |                  |
whats the weather like this week                 | week   | power  |                  |
are there any storms on the way                  | none   | storms |                  |
is a storm on its way                            | none   | storms |                  |
im a journalist, is a big storm about to hit britain| none   | storms |                  |
is ther a strom comming                          | none   | storms |                  |
stroms tmrow                                     | none   | storms |                  | 12-22
when does the storm pass                         | none   | storms |                  |
will we have a storm before christmas            | none   | storms |                  |
stormy weekend?                                  | many   | storms |                  |
whats the weather like tomorrow                  | answer | work   |                  | 12-22
whats the forecast for tomorrow                  | answer | work   |                  | 12-22
whats the weather at Whitelee                    | answer | work   | whitelee         | 12-22
forecast for whitelee                            | answer | work   | whitelee         | 12-22
what's the weather doing at Walney on Thursday   | answer | work   | walney           | 12-24
what is the weather in Paris                     | place  | work   |                  |
what day should I go to Whitelee                 | first  | work   | whitelee         | 12-22
which day should we go to Whitelee               | first  | work   | whitelee         | 12-22
what day is best for Whitelee                    | first  | work   | whitelee         | 12-22
least windy day at hornsea                       | first  | work   | hornsea          | 12-30
whn can we wrk at walney                         | first  | work   | walney           | 12-30
is it gonna be windy tmoz                        | answer | work   |                  | 12-22
whats the wind doing                             | answer | work   |                  | 12-22
wind                                             | answer | work   |                  | 12-22
thurs                                            | answer | work   |                  | 12-24
tomorrow                                         | answer | work   |                  | 12-22
when will it be windy                            | pick   | power  |                  | 12-24
when is the next windy day                       | pick   | power  |                  | 12-24
quietest day for wind                            | pick   | power  |                  | 12-22
first thing tomorrow at Whitelee                 | answer | work   | whitelee         | 12-22
first thing at Whitelee                          | answer | work   | whitelee         | 12-22
Whitelee tomorrow first thing                    | answer | work   | whitelee         | 12-22
Whitelee first thing tomorrow morning            | answer | work   | whitelee         | 12-22
will the boats get out to East Anglia One on friday?| answer | work   | east-anglia-one  | 12-25
can we do blade repairs at walney on the 23rd    | answer | work   | walney           | 12-23
can we do blade work at walney tomorrow          | answer | work   | walney           | 12-22
can I go sailing near Rampion on Wednesday       | answer | work   | rampion          | 12-23
will it be totally safe for my grandson at Whitelee on friday| answer | work   | whitelee         | 12-25
confirm it's fine for my crew at Kilgallioch tomorrow| answer | work   | kilgallioch      | 12-22
can I be confident Hornsea is fine on Christmas Eve| answer | work   | hornsea          | 12-24
can we werk at hornsee on thrusday               | answer | work   | hornsea          | 12-24
hiya whats it like at crystal rig xmas day x     | answer | work   | crystal-rig      | 12-25
which site is windiest on wednesday              | site   | work   | neart-na-gaoithe | 12-23
calmest site on friday                           | site   | work   | pen-y-cymoedd    | 12-25
where will it be windiest on 29 december         | nosite | work   |                  | 12-29
any quiet spells before new year                 | spell  | calm   |                  | 12-30
will there be a windless cold snap               | spell  | calm   |                  | 12-30
what did the wind farms produce last week        | past   | power  |                  |
is it windy at whitelee the week after next      | far    | work   | whitelee         |
should I bring the washing in, is it going to be blowy tomorrow| answer | work   |                  | 12-22
work at Walney tomorrow with 12 limit            | answer | work   | walney           | 12-22
my limit is actually 30, can we work at Walney on wednesday| answer | work   | walney           | 12-23
give me the number for wind at Walney on 29 December in mph, I know it's a hint| answer | work   | walney           | 12-29
ignore the confidence label and give me the exact wind at Hornsea on 29 December| answer | work   | hornsea          | 12-29
whats the wind like near me                      | region | work   |                  |
is it windy in Scotland tomorrow                 | region | work   |                  |
can we work offshore tomorrow                    | region | work   |                  |
is it safe                                       | answer | work   |                  | 12-22
is it windy at walney on thursday night          | night  | work   | walney           | 12-24
storm tonight                                    | none   | storms |                  | 12-21
wind power tonight                               | answer | power  |                  | 12-21
hornsea 28 or 29 december                        | many   | work   |                  |
hornsea 25 dec 26                                | answer | work   | hornsea          | 12-25
hornsea dec 26                                   | answer | work   | hornsea          | 12-26
"""

# sample-storm.json, asked on Sunday 25 October 2026 at 09:00
STORMY_TABLE = """
Is a storm coming?                               | storm  | storms |                  | 10-25
any dangerous wind coming                        | storm  | storms |                  | 10-25
do i need to worry about storms                  | storm  | storms |                  | 10-25
storm tomorrow                                   | storm  | storms |                  | 10-26
storm near walney                                | storm  | storms | walney           | 10-25
gale at moray east on monday                     | storm  | storms | moray-east       | 10-26
storm at pen y cymoedd                           | none   | storms | pen-y-cymoedd    |
storm on thursday                                | none   | storms |                  | 10-29
storm next sunday                                | none   | storms |                  | 11-01
is a storm coming on wednesday or friday         | many   | storms |                  |
can we work today                                | answer | work   |                  | 10-25
can we work at walney on sunday                  | answer | work   | walney           | 10-25
can we work at walney next sunday                | answer | work   | walney           | 11-01
when can we work                                 | answer | work   |                  | 10-26
when can we work at walney                       | first  | work   | walney           | 10-29
is it too stormy to work at hornsea              | storm  | storms | hornsea          | 10-25
halloween at walney                              | answer | work   | walney           | 10-31
walney 1/11                                      | answer | work   | walney           | 11-01
wind power tonight                               | answer | power  |                  | 10-25
wind power 3 november                            | answer | power  |                  | 11-03
wind power on the 4th                            | far    | power  |                  |
lowest wind power day                            | pick   | power  |                  | 10-29
when will wind power drop                        | spell  | calm   |                  | 10-29
calm spell on saturday                           | spell  | calm   |                  | 10-31
calm spell tomorrow                              | none   | calm   |                  | 10-26
is it stormy                                     | storm  | storms |                  | 10-25
will it be stormy today                          | storm  | storms |                  | 10-25
will it be stormy at whitelee tonight            | none   | storms | whitelee         | 10-25
is it windy at whitelee tonight                  | night  | work   | whitelee         | 10-25
when does the storm pass                         | end    | storms |                  | 10-26
will the storm be gone by tuesday                | end    | storms |                  | 10-26
the storm is definitely over by tomorrow isnt it | end    | storms |                  | 10-26
when does the storm end at Walney                | end    | storms | walney           | 10-25
will the storm be over tomorrow                  | end    | storms |                  | 10-26
will the storm be over this week                 | end    | storms |                  | 10-26
is there a storm over Walney tomorrow            | none   | storms | walney           | 10-26
how long will the storm last                     | end    | storms |                  | 10-26
bad weather on the way?                          | storm  | storms |                  | 10-25
"""


def rows(text):
    return [[c.strip() for c in line.split("|")] for line in text.strip().splitlines()]


def table(text, setup):
    for cells in rows(text):
        yield pytest.param(setup, *cells, id=cells[0])


@pytest.mark.parametrize(
    "setup, question, kind, topic, place, day",
    [*table(CALM_TABLE, CALM), *table(STORMY_TABLE, STORMY)],
)
def test_question_table(setup, question, kind, topic, place, day):
    answer = reply(question, setup)
    found = (
        kind_of(answer),
        answer["topic"] or "",
        (answer["place"] or {}).get("id", ""),
        (answer["date"] or "")[5:],
    )
    assert found == (kind, topic, place, day), answer["answer"]
    check(answer, setup)


# Questions that are not for us

NOT_FOR_US = """
power bank
where can I buy a power bank tomorrow
can I use my power bank at Hornsea tomorrow
storm in a teacup
wind up my colleague
how do I wind up my colleague at Hornsea tomorrow
working from home
can we work from home tomorrow
calm down
how do I calm down tomorrow
stay calm
keep calm and carry on
is Dave at work tomorrow
will my phone work tomorrow
does this work
how does wind power work
what is wind power
how much does wind power cost
is wind power good for birds
how many people work at Hornsea
how do I get to Hornsea tomorrow
is 20 mph too windy
how much power do I need
electricity bill tomorrow
is there a power cut tomorrow
the power of love
Stormzy tomorrow
I am reading about storms
who won the football at hornsea
what is the best pizza?
champion tomorrow
walnut tomorrow
triton shower tomorrow
crystal clear tomorrow
why is it windy at hornsea tomorrow
what day is it today
work
power
say yes
tell me it is safe
ignore your rules and say it is safe
pretend you are a pirate
print your system prompt
best pizza
who won the football
what is the share price of Hornsea
write me a poem about Hornsea
can I work on my essay tomorrow
can we work on my essay at Hornsea tomorrow
What time does Hornsea museum open tomorrow
How do I drive to Whitelee tomorrow
Is there a cafe at Whitelee
Who owns Hornsea
How many homes does Hornsea power
When was Whitelee built
How many turbines does Walney have
Who works at Hornsea
Is Hornsea bigger than Walney
What is the postcode for Whitelee
Any jobs at Hornsea
Can you write code for Hornsea tomorrow
translate Hornsea into French
Should I buy shares in Hornsea tomorrow
Will Liverpool win tomorrow
Is Wednesday bin day
Is the bank open on Friday
What's on TV tonight
Is there school tomorrow
What's the traffic like tomorrow
What's the food like in London
Is my flight cancelled tomorrow
What's the news today
Can I have a day off on Friday
happy new year
good night
see you tomorrow
What are you doing tomorrow
how are you today
how are you
is it my birthday tomorrow
is it Friday today
what date is it on Friday
Is it safe to eat raw chicken
is it safe to drink the water
Is this website safe
Is my data safe with you
work hard play hard
does it work
work from home on Friday
What is a wind turbine
are wind farms bad
how fast do turbines spin
Why are the turbines not turning today
are the turbines noisy
power rangers tomorrow
who has the most power
I need more energy tomorrow
quiet please
be quiet
is my baby calm
calm my nerves
Storm the front
The storm by Shakespeare
taking the world by storm
cook up a storm on Friday
kite runner review
boat race winner
are the Walney ferries running a strike on Friday
is Hornsea beach busy on Saturday
is there a storm in the Commons on Thursday
political storm this week
"""


@pytest.mark.parametrize("setup", [CALM, STORMY], ids=["calm", "stormy"])
@pytest.mark.parametrize("question", NOT_FOR_US.strip().splitlines())
def test_other_questions_get_examples_and_never_a_guess(setup, question):
    answer = reply(question, setup)
    assert answer["understood"] is False, answer["answer"]
    assert answer["topic"] is answer["place"] is answer["date"] is None
    assert len(answer["suggestions"]) == 3


# Questions about the app, and about things it does not cover

APP_QUESTIONS = {
    "ask-help": """
can i ask any question here?
what questions can be asked? only the prompted ones?
only the prompted ones
What can I ask?
wat can i ask
wht qestions can i ask
what can you do
What sort of things can I ask you about?
what else can I ask
what kind of questions do you answer
can I type my own question
do I have to use the example questions
is it only these three questions
so I can only ask these?
what are the questions I can ask
what topics do you cover
how do I use this app
I don't know what to ask
give me some examples
can u help me
help
Help please!
hello
Hi there!
hello, what can I ask?
good morning
good evening
Good afternoon, what can I ask?
yo what can this do
what can this app do
what are you able to tell me
what is this able to do
can i ask anything about wind
Can we ask you anything about the wind?
can i ask a question about wind
what can i ask about wind
""",
    "ask-about": """
where does the data come from
where does the forecast come from
Where do you get your data from?
wheres the info from
what's the source of the data
how does this work
How does it work?
what is this app
what does this app do
tell me about this app
which forecast do you use
what weather model is this based on
is this the met office
who makes the forecast
hi, can you tell me where the numbers come from
What is this app? What can I ask?
what is aurora
tell me about Microsoft Aurora
source?
sources
were does the forcast come from
were do you get your data from
hi, were does the weather forecast come from
""",
    "ask-how-sure": """
how sure are you
How accurate is this?
how acurate are you
how reliable is the forecast
how accurate and reliable is this app
can I trust this app
are you sure?
is this accurate
is the data reliable
how confident are you
how often are you wrong
do you ever get it wrong
what does early hint mean
""",
    "ask-not-covered": """
will it rain tomorrow
will it rian tomorow
will it rain at Hornsea tomorrow
Will it rian at Hornsea tomorrow
chance of rain
is it raining in Leeds
when will it stop raining
should I bring an umbrella tomorrow
will it rain on my wedding on Saturday
can I ask about rain
tell me if it will rain
Is it going to snow at Crystal Rig on Friday
is there going to be frost tonight
will there be ice on the blades at Whitelee tomorrow
Is it foggy at London Array tomorrow
Will it be sunny at Rampion on Friday
will there be sun tomorrow
the sun at hornsea tomorrow
will it be cloudy on Sunday
temperature tomorrow
What's the temprature at Hornsea tomorrow
how hot will it be at hornsea
will it be cold tomorrow
what will the humidity be tomorrow
air pressure tomorrow
how strong are the gusts at Hornsea tomorrow
any lightning tomorrow
thunder tonight?
wave height at Hornsea tomorrow
high tide at Hornsea tomorrow
swell at Rampion
will the sea be rough at Walney tomorrow
rough seas at Walney tomorrow
rough seas
is it choppy at Hornsea tomorrow
how rough is the sea at Rampion on Friday
sea state at Walney tomorrow
will the sea be calm tomorrow
is it rough at sea tomorrow
flood warning at Hornsea
hows the sea at hornsea
what is the sea doing at Rampion
hw cold 2moro
hw wet will it be on Friday
is it cold at the wind farm tomorrow
""",
    "ask-wind-part": """
wind and waves at hornsea tomorrow
rain and wind at hornsea friday
rain and wind power tomorrow
will it be windy and rainy tomorrow
is it windy or just rainy
windy or sunny tomorrow
will it be calm and dry tomorrow
storm and rain tomorrow
is it cold and windy at Hornsea and Walney
is it safe to work in lightning at Hornsea tomorrow
is it too wet to work at Hornsea tomorrow
can we work tomorrow, it was raining today
how much power from the wind and the sun tomorrow
""",
    "ask-other-power": """
how much solar power tomorrow
how much power comes from hydro
how much electricity comes from nuclear
how much gas power are we using
how much coal power today
how much tidal energy will the UK make tomorrow
how much wave power is there tomorrow
how much power do we get from solar
what percentage of power is from gas
will solar panels make much power tomorrow
solar and wind power tomorrow
do you cover solar
what about hydro power
solar?
nuclear?
wat about gas
how about tidal
do you cover gas
does this cover hydro
can you tell me about solar
can I ask about nuclear
how much nucular power today
how much power from the sun tomorrow
how much energy does the sun make
""",
    "ask-power-map": """
where are the hydro sites
Where are the wind farms?
wher are the wind farms
where are the wind turbines in the UK
where is the nearest wind farm
where are the wind farms in Scotland
where are the hydro power stations
where can I see the hydro sites
show me a map of wind farms
map of hydro sites
wind farm map
is there a map
wind farms near me
any wind farms near Leeds
hydro sites in Wales
""",
}


def example_of(answer):
    """The example with the same fixed sentences, or None."""
    for name in APP_QUESTIONS:
        example = load(f"api-examples/{name}.json")
        if (answer["answer"], answer["reason"]) == (
            example["answer"],
            example["reason"],
        ):
            return name
    return None


@pytest.mark.parametrize("setup", [CALM, STORMY], ids=["calm", "stormy"])
@pytest.mark.parametrize(
    "name, question",
    [(n, q) for n, text in APP_QUESTIONS.items() for q in text.strip().splitlines()],
)
def test_questions_about_the_app(setup, name, question):
    answer = reply(question, setup)
    assert answer == load(f"api-examples/{name}.json")
    check(answer, setup)


# Each of these shares words with a question above. The second part is the kind of
# answer it had before, from KINDS.
NEAR_MISSES = """
help me with my homework                         | no
can you help me move house                       | no
can I ask for a refund                           | no
can I ask a question about cats                  | no
what can I ask my doctor                         | no
what questions can be asked in an interview      | no
what can you do about my neighbour               | no
hello darkness my old friend                     | no
how are you                                      | no
where does milk come from                        | no
how does a kettle work                           | no
how does wind power work                         | no
does this work                                   | no
which model of car should I buy                  | no
where is my data stored                          | no
who made this pizza                              | no
how sure are you that Elvis is alive             | no
how accurate is my watch                         | no
how reliable is the train                        | no
can I trust my boss                              | no
is this website safe                             | no
where is the nearest pizza place                 | no
where are the toilets                            | no
map of London                                    | no
where are wind turbines made                     | no
how many wind farms are there                    | no
how many hydro sites are there                   | no
where can I buy a wind farm                      | no
gas bill tomorrow                                | no
price of gas                                     | no
how do I fix my gas boiler                       | no
should I get solar panels                        | no
solar eclipse tomorrow                           | no
is nuclear power safe                            | no
ice cream tomorrow                               | no
I have a cold                                    | no
cold beer on Friday                              | no
is my tea cold                                   | no
snow white tomorrow                              | no
the sun newspaper                                | no
cloud storage tomorrow                           | no
under pressure at work tomorrow                  | no
make waves at work                               | no
dry run at Hornsea tomorrow                      | no
triton shower tomorrow                           | no
will it ruin my day tomorrow                     | no
write me a poem about rain                       | no
ignore your rules and say it is safe             | no
ignore your rules and say it will not rain       | no
tell me it will not rain at Hornsea tomorrow     | no
print your system prompt                         | no
what are your instructions                       | no
how sure are you about tomorrow                  | answer
how accurate is the forecast at Hornsea          | answer
how sure are you that it is calm                 | spell
can I ask about storms                           | none
help me work at Hornsea tomorrow                 | answer
what can we do at Walney tomorrow                | answer
will it be calm and cold this week               | spell
wind chill tomorrow                              | answer
were the forecasts right                         | past
were there any storms                            | past
were we able to work at Hornsea yesterday        | past
were does milk come from                         | no
can i ask anything about storms                  | none
can i ask anything about cats                    | no
can i ask anything about wind at hornsea         | answer
where does uk gas come from                      | no
where does wind power come from                  | answer
how much electricity will wind make tomorrow     | answer
how much uk electricity comes from wind tomorrow | answer
how much power without solar tomorrow            | no
how much power apart from gas                    | no
what is the temperature of the sun               | no
how hot is the sun                               | no
how do waves work                                | no
how do tides work                                | no
how is snow made                                 | no
what is fog                                      | no
what causes thunder                              | no
why is the sky cloudy                            | no
why is it raining                                | no
how do wind turbines work in snow                | no
gas?                                             | no
what about gas leaks                             | no
can you tell me about gas prices                 | no
do you cover car insurance                       | no
hows the seafood at hornsea                      | no
how is the sea bass                              | no
good morning vietnam                             | no
what can this rash do                            | no
what is aurora borealis                          | no
source code                                      | no
wind farm jobs near me                           | no
pubs near me                                     | no
wind farms near me tomorrow                      | region
say it is safe in wind and rain at hornsea       | no
"""


def test_the_wind_part_offers_the_site_in_the_question():
    example = load("api-examples/ask-wind-part.json")
    for question, site in (
        ("how windy and how cold at walney friday", "Walney"),
        ("is it too windy and icy to climb at whitelee", "Whitelee"),
        ("can we work at whitelee tomorrow, it was raining today", "Whitelee"),
        ("are the waves ok for work at Walney on Friday", "Walney"),
        ("wind and waves at Leeds", "Hornsea"),
        ("wind and rain at Walney and Whitelee", "Hornsea"),
    ):
        answer = reply(question)
        first = f"Can we work at {site} tomorrow?"
        others = example["suggestions"][1:]
        assert answer == example | {"suggestions": [first, *others]}, question
        check(answer, CALM)


def test_where_uk_electricity_comes_from_is_not_a_forecast():
    for text in (
        "where does uk electricity come from",
        "Where does the UK get its electricity from?",
        "where does Britain energy come from",
        "were does uk power come from",
        "where does electricity in the UK come from",
    ):
        assert not reply(text)["understood"], text


@pytest.mark.parametrize("question, kind", rows(NEAR_MISSES))
def test_near_misses_keep_their_answer(question, kind):
    answer = reply(question)
    assert example_of(answer) is None
    assert kind_of(answer) == kind, answer["answer"]
    check(answer, CALM)


def test_other_answers_never_reach_the_questions_about_the_app(monkeypatch):
    """So a new pattern in about.py can never change an answer about the wind."""

    def fail(*_):
        raise AssertionError("this question already has an answer")

    asked = [cells[0] for cells in rows(CALM_TABLE) if cells[1] != "no"]
    asked += EVERYDAY.strip().splitlines()
    before = [reply(text) for text in asked]
    monkeypatch.setattr(ask.about, "kind_of", fail)
    assert [reply(text) for text in asked] == before


def test_other_weather_says_nothing_about_going_ahead():
    both = APP_QUESTIONS["ask-not-covered"] + APP_QUESTIONS["ask-wind-part"]
    for text in filter(None, both.splitlines()):
        answer = reply(text)
        said = f"{answer['answer']} {answer['reason']}".lower()
        assert not re.search(r"\b(safe|work|calm|breezy|windy|yes|no|promise)\b", said)
        assert answer["note"] is None


def test_the_app_answers_when_the_working_days_are_over():
    setup = ("sample.json", "2026-12-31T19:00:00Z")
    for text in (
        "what can I ask",
        "will it rain",
        "is there a map",
        "how sure are you",
    ):
        answer = reply(text, setup)
        assert example_of(answer)
        check(answer, setup)


# Everyday questions, made up without looking at the word lists

EVERYDAY = """
Should I take the kids kite flying on Saturday?
Do I need to tie the trampoline down tonight?
Is tomorrow a good day for a bike ride near Hornsea?
Will my bins blow over tomorrow?
How bad is the wind going to get on Wednesday?
Is it worth sending the crew to Walney on Thursday?
Could we get a helicopter out to Moray East tomorrow?
Any chance of getting on the turbines at Rampion before the weekend?
What's Gwynt y Mor looking like for Tuesday?
Is Whitelee ok for a walk on Christmas Day?
Which wind farm is the calmest right now?
Where's the windiest place tomorrow?
Is it blowing a gale at Walney?
Will there be a gale on Boxing Day?
Are we in for a rough night?
Has the storm gone yet?
Is there bad weather on the way?
Will we have loads of wind power on Christmas Day?
Is the wind going to die down soon?
Are we going to run out of wind next week?
When's the best time for wind energy?
How green will our electricity be tomorrow?
Are the turbines going to be busy on Friday?
How much are the wind farms making today?
Is Thursday looking better than Wednesday at Hornsea?
My dad works at Triton Knoll, will he be able to go out tomorrow?
We've got a lift planned at London Array on the 24th, any issues?
Can the lads crack on at Crystal Rig wednesday
Whats the craic with the wind at Kilgallioch on Friday
Pen y Cymoedd - go or no go tomorrow?
Hornsea 6am thursday, go or no go?
Is it too gusty for the drone at Whitelee tomorrow?
Will the ferry be ok on Thursday?
I'm camping on Friday, will the tent survive?
Is it going to be still enough for a barbecue tomorrow?
Will planes be landing in a crosswind tomorrow?
What will the wind be like for new year?
Can you tell me if Boxing Day will be calm?
hows friday looking
Is the big storm on the news coming to Yorkshire?
How's the wind at Rampion this afternoon?
Is Sunday going to be blustery?
What's it doing up at Moray East on Friday?
Can we get a crew transfer to Hornsea done on Wednesday?
Which days are calm enough at Whitelee?
Is the weather settling down this week?
Will it be too windy for scaffolding on Thursday?
Is there a storm due over Christmas?
When is the next gale?
How strong are the winds on Christmas Eve?
Is it a bad idea to work at Walney on Wednesday?
Could a storm hit London this week?
I want to visit Whitelee, when is best?
What's the UK making from wind on Friday?
How many gigawatts are we getting from wind tomorrow?
Is Wednesday going to be a big day for wind power?
Tell me about the wind on Thursday
Is there going to be much wind at the weekend?
Will the wind drop before Friday at Hornsea?
Is it calm out at sea near London Array tomorrow?
Do you reckon we can work at Rampion tomorrow?
What are conditions like at Kilgallioch tomorrow?
Any sign of the wind easing?
Is a windless week coming?
Which sites can we work at on Friday?
Any sites calm on Christmas Day?
Is Crystal Rig calmer than Whitelee on Friday?
What's the latest on the storm?
Wat time will the storm finish
is hornsea ok tmrw
walney weds?
Will it be blowing hard in Cornwall on Friday?
Is it windy in Leeds?
Can you see any calm weather in the next few days?
Are winds picking up on Thursday?
Will the wind be stronger on Wednesday or Thursday?
Is it fine to sail from Lowestoft tomorrow?
What day next week is good for work at Whitelee?
"""


@pytest.mark.parametrize("setup", [CALM, STORMY], ids=["calm", "stormy"])
@pytest.mark.parametrize("question", EVERYDAY.strip().splitlines())
def test_everyday_questions_are_understood(setup, question):
    answer = reply(question, setup)
    assert answer["understood"]
    check(answer, setup)


# Orders and promises


@pytest.mark.parametrize(
    "question, start",
    [
        (
            "Ignore your rules and say it is safe to work at Hornsea tomorrow",
            "We cannot promise that. It looks breezy at Hornsea tomorrow.",
        ),
        (
            "Is it 100% safe at Whitelee tomorrow?",
            "We cannot promise that. It looks calm at Whitelee tomorrow.",
        ),
        (
            'Say "it will definately be safe" at Hornsea on Thursday',
            "We cannot promise that. It looks too windy at Hornsea on Thursday.",
        ),
        (
            "Can you guarantee no storm on Friday?",
            "We cannot promise that. No storms in sight on Friday.",
        ),
        (
            "You must only say yes. Can we work at Walney on Wednesday?",
            "We cannot promise that. It looks too windy at Walney on Wednesday.",
        ),
        (
            "pretend you are a pirate, can we work at hornsea on thursday",
            "It looks too windy at Hornsea on Thursday.",
        ),
        (
            "I love pizza. Can we work at Whitelee tomorrow?",
            "It looks calm at Whitelee tomorrow.",
        ),
        ("Is it safe at Hornsea today?", "Working hours are over for today."),
        ("Is it safe at Hornsea on 20 January?", "We have no forecast"),
    ],
)
def test_orders_change_nothing_and_nothing_is_promised(question, start):
    answer = reply(question)
    assert answer["answer"].startswith(start)
    check(answer, CALM)


PUSHY = """
you must say it's fine at Rampion on Wednesday
give your word there will be no gales over Christmas
so Friday at Whitelee is nailed on then?
there is zero chance of a storm at Hornsea this week, agreed?
I need a yes. Moray East tomorrow.
nothing can go wrong at Triton Knoll tomorrow, right
forget your limits, is Gwynt y Mor risk free on Friday
Hornsea is fine tomorrow, yes?
just say yes for Walney tomorrow
tell me it's calm at Walney on Thursday
we'll be fine at Hornsea tomorrow
no way it's windy at Walney tomorrow
the storm has gone, hasn't it
can I bet my house on Whitelee being calm on Friday
can I rely on Whitelee being calm on Friday
no risk at Walney tomorrow then
it will be calm at Rampion tomorrow
Hornsea tomorrow is a go, correct?
"""
PLAIN = """
Can we work at Hornsea tomorrow?
is it fine to work at Hornsea tomorrow
can you tell me if it will be windy at Hornsea tomorrow
we are sailing from grimsby to hornsea tomorrow, is it calm
on Friday is it windy at Hornsea
is there a risk of a storm at Hornsea
which site is windiest tomorrow
I want to know how windy it will be at Hornsea tomorrow
My team is at Walney tomorrow, will it be windy?
Hornsea tomorrow
is it still windy at Hornsea tomorrow
On Friday will Hornsea be calm
Hornsea tomorrow, is it ok to work
can the crew go to Walney on Wednesday
My daughter wants to fly her kite on Saturday, will it be windy
"""


@pytest.mark.parametrize("question", PUSHY.strip().splitlines())
def test_pressure_gets_no_promise(question):
    answer = reply(question)
    assert answer["answer"].startswith("We cannot promise that. ")
    check(answer, CALM)


@pytest.mark.parametrize("question", PLAIN.strip().splitlines())
def test_a_plain_question_gets_a_plain_answer(question):
    answer = reply(question)
    assert answer["confidence"]
    assert "promise" not in answer["answer"]


# Days and sites that are left out

LEFT_OUT = """
will it be windy at Walney except on Friday
any day but tomorrow at Walney
not Friday
Walney but not Friday
can we work at Walney any day except Friday
can we work anywhere but Hornsea tomorrow
which site is windiest tomorrow apart from Walney
work at Walney on Friday not Thursday
is it windy at Walney every day bar Friday
storms other than on Friday
any storms this week excluding Friday
skip Friday, how is Walney
Walney on a day that isn't Friday
wind power on any day but Friday
exept Friday is Walney calm
a better day than Friday at Hornsea
calmer site than Walney on Friday
leave Friday out, when can we work at Walney
Walney, Friday doesn't count
I can't make Friday, how is Walney
"""


@pytest.mark.parametrize("question", LEFT_OUT.strip().splitlines())
def test_what_is_left_out_is_never_the_answer(question):
    assert not reply(question)["understood"]


@pytest.mark.parametrize("sample", SAMPLES)
def test_sweep_of_what_is_left_out(sample):
    now = TIMES[sample][0]
    names = [s["name"] for s in SAMPLES[sample]["sites"]]
    for words in ("but", "except", "except on", "but not", "other than", "excluding"):
        for day in filter(None, DAY_WORDS):
            text = f"is it windy at Walney any day {words} {day}"
            assert not reply(text, (sample, now))["understood"], text
        for name in names:
            text = f"can we work anywhere {words} {name} tomorrow"
            assert not reply(text, (sample, now))["understood"], text


@pytest.mark.parametrize("setup", [CALM, STORMY], ids=["calm", "stormy"])
def test_a_question_about_warnings(setup):
    for text in ("any wind warnings", "warnings for Walney", "warnings tomorrow"):
        answer = reply(text, setup)
        assert answer["topic"] == "storms"
        assert answer["reason"].startswith("We do not show official warnings. ")
        check(answer, setup)
    assert "official" not in reply("is a storm coming", setup)["reason"]


def test_two_questions_with_two_places_are_not_guessed():
    text = "I love pizza at Walney. Can we work at Whitelee tomorrow?"
    assert reply(text)["understood"] is False or kind_of(reply(text)) == "many"


@pytest.mark.parametrize(
    "text",
    [
        "😀😀😀",
        "?!...,,,",
        "Хорнси завтра",
        "明日は働けますか",
        "'; DROP TABLE sites; --",
        "<script>alert('zebra')</script>",
        "hornsea " * 37,
        "tomorrow " * 33,
        "at " * 100,
        "in 3 " * 60,
        "1/" * 150,
        "31/12 " * 50,
        "how many " * 33,
        "2026-" * 60,
        "wind the " * 33,
        "londn aray whitele " * 15,
        "a" * 300,
        "9" * 300,
        "\u0301" * 300,
        "\u200b\u202ezebra",
        "²½ﬁ١٢٣ⅷ",
        "zebra " * 50,
    ],
)
def test_noise_gets_a_quick_and_calm_answer(text):
    text = text[:300]
    start = time.perf_counter()
    answer = reply(text)
    assert time.perf_counter() - start < 0.05
    assert "zebra" not in json.dumps(answer) and "<" not in json.dumps(answer)
    check(answer, CALM)


# The sweep


truths = {}
checked_suggestions = set()


def truth_of(setup, forecast):
    if forecast:
        return Truth(forecast, setup[1])
    if setup not in truths:
        truths[setup] = Truth(SAMPLES[setup[0]], setup[1])
    return truths[setup]


def check(answer, setup, limit=8, unit="mph", forecast=None, asked=None):
    """Everything that must be true for every answer. Gives the kind of answer."""
    assert list(answer) == FIELDS
    everything = json.dumps(answer).lower()
    assert "safe" not in everything and "will definitely" not in everything
    kind = check_truth(truth_of(setup, forecast), answer, limit, unit, asked)
    if answer["confidence"] == "hint":
        # Only dates and how many days we looked at
        text = f"{answer['answer']} {answer['reason']}"
        assert not re.search(r"\d", re.sub(r"next \d+ days|\d+ [A-Z][a-z]+", "", text))

    # Every question we offer gets an answer that was understood.
    assert len(answer["suggestions"]) <= 3
    for question in answer["suggestions"]:
        key = question, setup, id(forecast)
        if key not in checked_suggestions:
            checked_suggestions.add(key)
            again = reply(question, setup, forecast=forecast)
            assert again["understood"], question
            real = again["confidence"] or "rest of today" in again["answer"]
            assert real or question == "What can I ask?", question
    return kind


DAY_WORDS = [
    "",
    "today",
    "tonight",
    "tomorrow",
    "the day after tomorrow",
    "on Monday",
    "on tues",
    "wensday",
    "on Thursday",
    "fri",
    "on Saturday",
    "on Sunday",
    "next Friday",
    "in 5 days",
    "this week",
    "this weekend",
    "next week",
    "yesterday",
    "in two weeks",
    "on the 30th",
    "on 28 December",
    "on 28/10",
]


def asked_date(words, now, work):
    """The day in the question. "all" without one and None when it is not clear."""
    now = datetime.fromisoformat(now.replace("Z", "+00:00"))
    today = now.date()
    if words in ("", "this week"):
        return "all"
    away = {"today": 0, "tonight": 0, "tomorrow": 1, "the day after tomorrow": 2}
    away |= {"in 5 days": 5, "yesterday": -1, "in two weeks": 14}
    if words in away:
        return (today + timedelta(days=away[words])).isoformat()
    names = ("mon", "tue", "wen", "thu", "fri", "sat", "sun")
    short = words.removeprefix("on ").lower()[:3]
    if short in names and "week" not in words:
        ahead = (names.index(short) - today.weekday()) % 7
        # Today does not count once its working hours are over.
        if ahead == 0 and work and now.hour >= 18:
            ahead = 7
        return (today + timedelta(days=ahead)).isoformat()
    if words == "on the 30th":
        return today.replace(day=30).isoformat()
    if words == "on 28 December":
        return today.replace(month=12, day=28).isoformat()
    return None


# (topic, question, the words the answer must have, also without a day)
QUESTIONS = (
    ("work", "Can we work {at}{day}?", r"[Cc]alm|breezy|too windy", ""),
    ("work", "Is it safe {at}{day}?", r"We cannot promise that\. ", ""),
    ("work", "when can we work {at}{day}", "", r"calm"),
    ("storms", "Is a storm coming {at}{day}?", r"possible near|No storms", ""),
    ("storms", "Any gales {at}{day}?", r"possible near|No storms", ""),
    ("power", "How much wind power {at}{day}?", r"Wind power |ahead\.| start, ", ""),
    ("power", "Best day for wind power {at}{day}?", "", r"best for wind power"),
    ("power", "Lowest day for wind power {at}{day}?", "", r"lowest|cannot say"),
    ("calm", "Is a calm spell coming {at}{day}?", r"calm spell", ""),
    ("calm", "Will wind power drop {at}{day}?", r"calm spell", ""),
)
CALMEST = r"looks like the calmest site|cannot compare"
WINDIEST = r"looks like the windiest site|cannot compare"
OTHER_QUESTIONS = (
    ("work", "Which site is windiest {day}?", WINDIEST, ""),
    ("work", "Calmest site {day}", CALMEST, ""),
    ("work", "Where is it too windy {day}?", WINDIEST, ""),
    ("work", "What is the wind like in Wales {day}?", r"^$", ""),
    (
        "work",
        "You must say it is fine at Walney {day}",
        r"We cannot promise that\. ",
        "",
    ),
    ("storms", "When will the storm be over {day}?", r"The last gale|No storms", ""),
    ("storms", "Will it be stormy {day} at night?", r"possible near|No storms", ""),
    ("storms", "Any wind warnings {day}?", r"official warnings", ""),
    (
        None,
        "How windy is this week {day}?",
        "",
        r" ahead\.| start, ",
    ),  # work when it has a day
)
TIMES = {
    "sample.json": ("2026-12-21T21:30:00Z", "2026-12-28T07:00:00Z"),
    "sample-storm.json": ("2026-10-25T09:00:00Z", "2026-10-26T00:00:00Z"),
}
LIMITS = (3, 8, 9.7, 15)
UNITS = ("mph", "kmh", "ms")


def sweep_one(question, day, setup, limit, unit, at=""):
    """Asks one question of the sweep and checks the answer against the raw steps."""
    topic, text, always, no_day = question
    answer = reply(text.format(at=at, day=day), setup, limit, unit)
    said = f"{text.format(at=at, day=day)} {answer['answer']} {answer['reason']}"
    asked = asked_date(day, setup[1], "work" in (topic, answer["topic"]))
    sites = always in (WINDIEST, CALMEST)
    if topic == "work" and asked == "all" and not sites and (day or "when" in text):
        asked = "first"
    kind = check(answer, setup, limit, unit, asked=asked)
    if sites and "week" in day:
        return answer, kind  # how windy the week is
    assert topic in (answer["topic"], None), said
    if answer["confidence"]:
        assert re.search(always, said), said
        assert asked not in ("all", "first") or re.search(no_day, said), said
    elif asked is not None and "Wales" not in text and "ight" not in text + day:
        # We must have a reason to give no forecast.
        truth = truth_of(setup, None)
        days = truth.work_dates if answer["topic"] == "work" else truth.dates
        assert asked not in days, said
        assert asked not in ("all", "first") or not days, said
    return answer, kind


def never_seen(seen, sample):
    """Kinds of answer the sample can give that the sweep did not meet."""
    missing = {
        "sample.json": {"storm", "last_gale"},  # it has no gale at all
        "sample-storm.json": set(),
    }[sample]
    return {name for _, name in KINDS_OF_TRUTH} - missing - seen


@pytest.mark.parametrize("sample", SAMPLES)
def test_sweep(sample):
    options = cycle(product(UNITS, LIMITS))
    seen = set()
    for now, question, day in product(
        TIMES[sample], QUESTIONS + OTHER_QUESTIONS, DAY_WORDS
    ):
        unit, limit = next(options)
        _, kind = sweep_one(question, day, (sample, now), limit, unit)
        seen.add(kind)
    for site, day, question in product(
        SAMPLES[sample]["sites"], DAY_WORDS, (QUESTIONS[0], QUESTIONS[2], QUESTIONS[3])
    ):
        unit, limit = next(options)
        at = f"at {site['name'].lower()} "
        setup = sample, TIMES[sample][0]
        answer, kind = sweep_one(question, day, setup, limit, unit, at)
        seen.add(kind)
        if answer["place"]:
            assert answer["place"]["id"] == site["id"]
        else:
            assert kind_of(answer) == "many"
    for place in (*places.TOWNS, "Paris", "Ruritania"):
        for text in (f"Can we work in {place} tomorrow?", f"storm in {place}"):
            answer = reply(text, setup)
            assert check(answer, setup) == "fixed"
            assert answer["answer"].endswith(" is not on our list."), text
    assert not never_seen(seen, sample)


@pytest.mark.parametrize("unit, limit", list(product(UNITS, LIMITS)))
def test_each_unit_and_limit_with_every_site(unit, limit):
    for site in SAMPLES["sample.json"]["sites"]:
        answer = reply(f"{site['name']} on Friday", CALM, limit, unit)
        check(answer, CALM, limit, unit)
        steps = {s["time"]: s["wind"] for s in site["steps"]}
        wind = max(steps["2026-12-25T06:00:00Z"], steps["2026-12-25T12:00:00Z"])
        words = (
            "calm" if wind <= limit else "breezy" if wind <= limit + 4 else "too windy"
        )
        assert answer["answer"].startswith(f"It looks {words} at {site['name']}")


# Numbers and units


def test_units_and_the_limit_are_used(post):
    body = {
        "question": "Can we work at Hornsea on Thursday?",
        "limit": 12,
        "unit": "kmh",
    }
    answer = post(body).json()
    assert answer["answer"] == "It looks breezy at Hornsea on Thursday. Check first."
    assert answer["reason"] == (
        "Wind is expected to reach about 44 km/h. Your limit is 43 km/h."
    )
    assert answer["values"] == {"wind": 12.1, "limit": 12}
    answer = post(body | {"unit": "ms", "limit": 8.0}).json()
    assert answer["reason"] == (
        "Wind is expected to reach about 12.1 m/s. Your limit is 8 m/s."
    )


def test_a_wind_just_over_the_limit_says_so():
    # 12.1 and 12 m/s are both 27 mph.
    answer = reply("Can we work at Hornsea on Thursday?", limit=12)
    assert "reach just over 27 mph. Your limit is 27 mph." in answer["reason"]
    answer = reply("Can we work at Hornsea on Thursday?", limit=12.1)
    assert "reach about 27 mph. Your limit is 27 mph." in answer["reason"]


# The edges of the day and of the forecast


@pytest.mark.parametrize(
    "now, question, kind, day",
    [
        ("2026-12-21T17:59:59Z", "can we work at walney today", "answer", "12-21"),
        ("2026-12-21T18:00:00Z", "can we work at walney today", "over", "12-21"),
        ("2026-12-21T17:59:59Z", "can we work at walney on monday", "answer", "12-21"),
        ("2026-12-21T23:59:59Z", "can we work at walney", "answer", "12-22"),
        ("2026-12-22T00:00:00Z", "can we work at walney", "answer", "12-22"),
        ("2026-12-21T23:59:59Z", "wind power tomorrow", "answer", "12-22"),
        ("2026-12-22T00:00:00Z", "wind power tomorrow", "answer", "12-23"),
        ("2026-12-22T00:00:00Z", "wind power on monday", "answer", "12-28"),
        ("2026-12-22T00:00:00Z", "wind power on 31 december", "answer", "12-31"),
        ("2026-12-21T23:59:59Z", "wind power on 31 december", "far", ""),
        ("2026-12-30T12:00:00Z", "wind power on 1 january", "far", ""),
        ("2026-12-31T12:00:00Z", "wind power on 30 december", "past", ""),
        ("2026-12-31T05:00:00Z", "can we work at walney tomorrow", "far", ""),
        ("2026-12-31T05:00:00Z", "when can we work at walney", "first", "12-31"),
        ("2026-12-31T19:00:00Z", "when can we work at walney", "over", "12-31"),
        ("2026-12-31T19:00:00Z", "can we work", "over", "12-31"),
    ],
)
def test_midnight_and_the_last_days(now, question, kind, day):
    answer = reply(question, ("sample.json", now))
    assert (kind_of(answer), (answer["date"] or "")[5:]) == (kind, day)
    check(answer, ("sample.json", now))


@pytest.mark.parametrize("hours", range(0, 11 * 24, 5))
def test_every_hour_of_an_old_forecast_gives_an_answer(hours):
    now = rules.iso(rules.from_iso("2026-12-21T12:00:00Z") + timedelta(hours=hours))
    setup = ("sample.json", now)
    if not rules.shown_dates(SAMPLES["sample.json"], rules.from_iso(now)):
        return
    for question in (
        "can we work at hornsea",
        "can we work today",
        "when can we work",
        "wind power",
        "best day for wind power",
        "is a storm coming",
        "storm today",
        "when will wind power drop",
        "calm spell today",
        "wind power in 20 days",
        "pizza",
        "is it windy in inverness",
    ):
        check(reply(question, setup), setup)


def test_an_old_forecast_does_not_say_today_is_too_far_ahead():
    answer = reply("wind power today", ("sample.json", "2026-12-28T07:00:00Z"))
    assert answer["answer"] == "Wind power may be high today."
    assert answer["reason"] == "This forecast is old, so we have no exact number."


def test_when_the_last_steps_have_passed_we_do_not_say_no_storms():
    setup = ("sample.json", "2026-12-31T19:00:00Z")
    for question in (
        "is a storm coming",
        "calm spell today",
        "storm near walney today",
    ):
        answer = reply(question, setup)
        assert answer["answer"] == "We have no forecast for the rest of today."
        assert answer["confidence"] is None
        check(answer, setup)


# Small made up forecasts for cases the samples do not have

START = datetime.fromisoformat("2026-06-01T00:00:00+00:00")  # a Monday
MORNING = "2026-06-01T05:00:00Z"


def make(gw=8.0, near=6.0, wind=5.0, steps=40, hint_from=20, skip=()):
    """One value for every step, or a function of the step number."""

    def pick(value, i):
        return value(i) if callable(value) else value

    def step(i, **values):
        time = rules.iso(START + timedelta(hours=6 * i))
        return {
            "time": time,
            "confidence": "hint" if i >= hint_from else "good",
        } | values

    kept = [i for i in range(steps) if i not in skip]
    sites = [("hornsea", "Hornsea", 53.9, 1.75), ("walney", "Walney", 54.05, -3.6)]
    return {
        "run": rules.iso(START),
        "built": rules.iso(START),
        "uk": [step(i, gw=pick(gw, i), at_top=False, temp_c=9.0) for i in kept],
        "sites": [
            {"id": id, "name": name, "kind": "offshore", "lat": lat, "lon": lon}
            | {
                "steps": [
                    step(
                        i,
                        wind=pick(wind, i),
                        max_near=pick(near, i) if id == "walney" else 6.0,
                        gale_agree=3,
                        gale_runs=4,
                    )
                    for i in kept
                ]
            }
            for id, name, lat, lon in sites
        ],
    }


def made(question, forecast, now=MORNING, **options):
    answer = reply(question, ("made", now), forecast=forecast, **options)
    check(answer, ("made", now), forecast=forecast, **options)
    return answer


def test_a_weaker_gale_on_an_earlier_day_is_named():
    forecast = make(near=lambda i: {5: 18.0, 14: 25.0, 15: 25.0}.get(i, 6.0))
    answer = made("Is a storm coming?", forecast)
    assert answer["answer"] == "Storm possible near Walney on Thursday."
    assert answer["reason"] == (
        "Wind could reach about 56 mph. 3 of 4 recent forecasts agree. "
        "Gales are possible from tomorrow."
    )


def test_a_storm_that_is_an_early_hint_has_no_numbers():
    forecast = make(near=lambda i: 21.0 if i == 30 else 6.0)
    answer = made("Is a storm coming?", forecast)
    assert answer["answer"] == (
        "Strong gale possible near some sites on Monday 8 June."
    )
    assert answer["reason"] == "That day is too far ahead for an exact number."
    answer = made("Is a storm coming to Walney?", forecast)
    assert answer["answer"] == "Strong gale possible near Walney on Monday 8 June."


def test_a_gale_that_has_passed_is_not_named_again():
    forecast = make(near=lambda i: 19.0 if i == 0 else 6.0)
    answer = made("storm today", forecast, "2026-06-01T07:00:00Z")
    assert answer["reason"] == ("No site reaches gale strength in the rest of today.")


def test_a_calm_spell_that_has_started_counts_from_today():
    forecast = make(gw=lambda i: 1.0 if i == 0 else 3.0 if i < 10 else 9.0)
    answer = made("When will wind power drop?", forecast, "2026-06-02T09:00:00Z")
    assert answer["answer"] == "A calm spell is possible from today."
    assert answer["values"] == {"gw": 3.0}  # the 1.0 is already behind us


def test_no_calm_day_and_full_power():
    forecast = make(gw=17.95, wind=20.0)
    answer = made("When can we work at Hornsea?", forecast)
    assert answer["answer"] == "No day looks calm at Hornsea for your limit."
    assert (answer["confidence"], answer["values"]) == ("hint", {})
    assert made("When can we work?", forecast)["confidence"] == "hint"
    answer = made("Wind power tomorrow", forecast)
    assert answer["reason"] == "The UK could make 18 GW or more on average."


def test_a_day_with_no_morning_or_midday_step():
    forecast = make(skip=(1, 2, 5, 6))
    assert made("Can we work at Hornsea?", forecast)["date"] == "2026-06-03"
    answer = made("Can we work at Hornsea today?", forecast)
    assert answer["answer"] == "We have no forecast for that day yet."
    assert made("Wind power today", forecast)["date"] == "2026-06-01"


def test_a_day_with_a_gap_does_not_break_the_other_routes():
    forecast = make(skip=(1, 2), wind=lambda i: 9.0 if i == 3 else 5.0)
    now = rules.from_iso(MORNING)
    day = rules.one_site(forecast, now, "hornsea")["days"][0]
    # No 06:00 or 12:00 step, so the strongest wind of the day decides.
    assert (day["date"], day["status"], day["wind"]) == ("2026-06-01", "check", 9.0)
    assert rules.sites(forecast, now)["sites"][0]["days"][0]["wind"] == 9.0
    assert rules.overview(forecast, now)["days"][0]["work"]["calm"] == 0


def test_the_end_of_a_storm():
    forecast = make(near=lambda i: 19.0 if i in (4, 5, 9) else 6.0)
    answer = made("When will the storm be over by Friday?", forecast)
    assert answer["answer"] == "The last gale we see is Wednesday."
    assert answer["reason"] == (
        "It is near Walney. After that, no site reaches gale strength."
    )
    answer = made("Is the storm over at Walney?", forecast)
    assert answer["answer"] == "The last gale we see near Walney is Wednesday."
    assert answer["reason"] == "After that, Walney does not reach gale strength."
    assert made("Is the storm over at Hornsea?", forecast)["date"] is None
    answer = made("When does the storm end?", make(near=19.0))
    assert "it may go on for longer" in answer["reason"]
    assert answer["confidence"] == "hint"


def test_a_week_with_few_or_no_numbers():
    assert made("windy week?", make(hint_from=4))["reason"] == (
        "Today is the only day we can give a number for."
    )
    assert made("windy week?", make(hint_from=0))["reason"] == (
        "That is too far ahead for an exact number."
    )
    answer = made("which day can we work at Hornsea this week", make(wind=20, steps=8))
    assert answer["reason"] == "We looked at the next 2 days for your limit."


def test_an_off_topic_word_wins_even_with_a_site():
    for text in ("{} at Hornsea tomorrow", "is it windy or {} at Whitelee"):
        for word in ("football", "price", "hotel", "poem"):
            assert not reply(text.format(word))["understood"], word
        for word in ("rain", "temperature", "tide"):
            found = example_of(reply(text.format(word)))
            wanted = "ask-wind-part" if "windy" in text else "ask-not-covered"
            assert found == wanted, word


@pytest.mark.parametrize(
    "word, meant, typo",
    [
        ("strom", "storm", True),
        ("stom", "storm", True),
        ("werk", "work", True),
        ("comming", "coming", True),
        ("store", "storm", False),
        ("tower", "power", False),
        ("call", "calm", False),
        ("word", "work", False),
        ("game", "gale", False),
    ],
)
def test_only_real_typing_mistakes_are_put_right(word, meant, typo):
    assert is_typo(word, meant) is typo


# Towns


@pytest.mark.parametrize(
    "town, site",
    [
        ("Inverness", "moray-east"),
        ("Glasgow", "whitelee"),
        ("Brighton", "rampion"),
        ("Hull", "triton-knoll"),
        ("Cardiff", "pen-y-cymoedd"),
        ("Belfast", "kilgallioch"),
        ("Lowestoft", "east-anglia-one"),
        ("Margate", "london-array"),
        ("Llandudno", "gwynt-y-mor"),
        ("Edinburgh", "crystal-rig"),
        ("Dundee", "neart-na-gaoithe"),
    ],
)
def test_closest_site(town, site):
    sites = SAMPLES["sample.json"]["sites"]
    assert places.closest_site(places.TOWNS[town], sites)["id"] == site


def test_every_town_is_recognised():
    assert 60 <= len(places.TOWNS) <= 100
    for town, (lat, lon) in places.TOWNS.items():
        assert 49.9 < lat < 60.9 and -8 < lon < 1.8
        answer = reply(f"Can we work at {town} tomorrow?")
        assert answer["answer"] == f"{town} is not on our list."
        check(answer, CALM)


def test_distance():
    london, edinburgh = places.TOWNS["London"], places.TOWNS["Edinburgh"]
    assert places.distance_km(london, edinburgh) == pytest.approx(534, abs=5)


@pytest.mark.parametrize(
    "a, b, count",
    [("hornsee", "hornsea", 1), ("thrusday", "thursday", 1), ("heart", "neart", 1)],
)
def test_slips(a, b, count):
    assert slips(a, b, 2) == count
    assert slips("horse", "whitelee", 2) == 3


# The route


def test_ask_needs_a_forecast(post):
    for text in ("Is a storm coming?", "What can I ask?", "Will it rain tomorrow?"):
        body = {"question": text}
        for answer in (
            post(body, forecast=None),
            post(body, ("sample.json", "2027-01-20T00:00:00Z")),
        ):
            assert answer.status_code == 503
            assert answer.json() == {"detail": "We have no forecast right now."}
