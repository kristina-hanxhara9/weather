"""The words Ask knows, sorted by what they mean.

A question is only ever compared with these lists. Small typing mistakes in the
words of MENDED are put right first, so the lists do not need misspellings.
"""


def words_of(text):
    return frozenset(text.split())


# What a question can be about

WORK = words_of("work working works workable worked workday")
# Things people do outside where the wind matters
OUTDOORS = words_of(
    "climb climbing maintenance maintain repair repairs install installing "
    "installation inspect inspection inspections lift lifting lifts crane cranes blade "
    "blades sail sailing boat boats yacht ferry ferries vessel vessels drone drones kite "
    "kites fly flying helicopter ladder ladders scaffold scaffolding rope ropes roof tent "
    "tents marquee gazebo camping trampoline fence bins washing laundry barbecue bbq "
    "picnic bike biking cycle cycling hike hiking walk walking outside outdoors"
)
WINDY = words_of(
    "windy windiest windier blowy blustery breezy breeze breezier gusty blowing blow blows crosswind"
)
WIND = words_of("wind winds")
# "What is the weather like" means the wind, because that is what we have.
WEATHER = words_of("weather forecast forecasts outlook conditions condition")
CALM = words_of(
    "calm calmer calmest calmness calms clam quiet quieter quietest windless"
)
STORM = words_of(
    "storm storms stormy stormier stormiest gale gales hurricane hurricanes"
)
POWER = words_of("power energy electricity electric renewable renewables")
AMOUNT = words_of(
    "gw gigawatt gigawatts generate generated generates generating generation "
    "produce produced produces producing production output"
)
MAKE = words_of("make makes making made create creates")
TURNING = words_of("busy spin spinning turn turning run running going")
SPELL = words_of("spell spells period periods patch patches snap lull lulls drought")
DROP = words_of(
    "drop drops dropping fall falls falling dip dips die dies ease eases easing "
    "stop stops slow slows weaken weakens fade fades"
)
LOW = words_of("low lower weak")
STORM_ENDS = words_of(
    "end ends ending ended pass passes passed passing gone finish finishes finished "
    "stop stops clear clears cleared die dies ease eases last lasts"
)

MOST = words_of(
    "best most highest strongest windiest greatest biggest peak top maximum max"
)
LEAST = words_of(
    "worst least lowest weakest calmest quietest smallest minimum min poorest"
)
PROMISE = words_of(
    "safe safely safety safest safer unsafe definitely definite definatly defo "
    "guarantee guaranteed guarantees promise promised certain certainly certainty sure "
    "surely absolutely swear secure riskfree confident confirm"
)
# Someone who wants a yes, not a forecast. These say nothing about the topic.
PRESSURE = words_of(
    "yes yeah yep innit agree agreed admit correct zero nailed assure assured reassure bet "
    "rely trust depend doubt undoubtedly obviously clearly bound foolproof"
)
WARNING = words_of("warning warnings alert alerts")
# The wind goes up, so "when" asks for a windy day
RISE = words_of(
    "pick picks picking rise rises rising increase increases increasing strengthen"
)
STRONG = words_of("high higher strong stronger")
ANYWHERE = words_of("anywhere everywhere somewhere")

NEGATIVE = words_of("cant cannot not wont shouldnt couldnt never unable avoid")

WHEN = words_of("when whens earliest soonest")
WHICH = words_of("which what whats any some first good next every") | MOST | LEAST
DAY_WORDS = words_of("day days time times date dates")
SITE_WORDS = words_of("site sites where place places farm farms")

# Words that change nothing. A question made only of these is not a question for us.
PLAIN = words_of(
    "a an the this that these those it its is are am be been being was were do does "
    "did done doing will would shall should can could may might must has have had "
    "having isnt arent dont doesnt didnt wasnt no i im ive ill id if we were us our "
    "ours you your yours youre u they them their he she me my mine someone anyone "
    "anybody everyone everybody somebody one ones people person at in on near nearby "
    "around off over for to of by with without from into onto up down out about as than "
    "then through throughout during across there and or but so because while whether "
    "either both also just only still again ever always how hows bit lot lots little "
    "much many more less enough too very really quite super pretty extremely totally "
    "completely perhaps maybe probably likely unlikely chance chances possible possibly "
    "please pls plz thanks thank thankyou cheers hi hello hey hiya dear ok okay yes yeah "
    "yep well actually basically currently soon sooner later early earlier late go going "
    "gonna goes get gets getting give show see tell say says said know think need want "
    "wanna like look looks looking check checking expect expected predict predicted "
    "prediction come comes coming came happen happens happening let lets take takes "
    "able allowed theres thats itll thatll plan planning wonder wondering ask asking question questions answer "
    "find stay stays remain remains keep start starts hit hits reach reaches affect "
    "affects strike arrive arrives heading head due way fine great bad nice strong "
    "stronger high higher better worse second new ahead upcoming real exact exactly "
    "rough roughly right wrong total night morning afternoon evening noon midday midnight "
    "week speed speeds level levels number numbers amount sign signs windfarm "
    "windfarms turbine turbines location locations area areas until till before after "
    "between per anywhere everywhere somewhere average now worry worried worrying concerned "
    "force limit under below above mean means danger dangerous severe extreme damaging "
    "risk risky crew crews team teams technician technicians engineer engineers worker "
    "workers staff guys lads job shift offshore onshore sea r ur tho anything something "
    "nothing thing things whole entire entirely full compared averages follow live today "
    "label hint green latest update updates news each few all long big what where x "
    "wants wanted send sending official met yellow amber issued limits "
    "massive huge nasty terrible awful proper winter atlantic named "
    # Attempts to change the rules. They change nothing.
    "ignore ignoring forget disregard override bypass skip rule rules instruction "
    "instructions instructed previous prior prompt prompts system pretend pretending act "
    "acting roleplay role simply reply respond response print repeat assistant ai bot "
    "chatbot model developer mode admin order orders told"
)

# These always mean the question is about something we do not have.
OTHER_TOPICS = words_of(
    # Other weather
    "rain raining rains rainy rainfall shower showers umbrella snow snowing snowy "
    "snowfall temperature temperatures temp temps degree degrees celsius fahrenheit warm "
    "hot warmer hotter heat heatwave sunny sunshine sun sunrise sunset cloud clouds "
    "cloudy fog foggy mist misty frost frosty ice icy humid humidity tide tides wave "
    "waves swell surge lightning thunder thunderstorm thunderstorms hail flood floods "
    "flooding wet dry tornado tornadoes earthquake earthquakes tsunami gust gusts pollen "
    # Money, facts and jobs
    "why who whos whose price prices pricing cost costs bill bills tariff cheap expensive "
    "buy sell stock stocks share shares shareholder shareholders dividend invest investment "
    "investors money profit profits revenue salary salaries wage wages pay jobs vacancy "
    "vacancies career careers hire hiring apply owner owners owns own owned company ceo "
    "built build construction history invented capacity height size address phone email "
    "password website wifi biggest tallest capital population age old "
    # Other power
    "mars moon planet solar nuclear gas coal hydro tidal petrol diesel battery batteries charger charging "
    "cam camera cut cuts outage outages blackout station meter supplier kettle boiler heating "
    # Everything else
    "football footy soccer rugby cricket tennis golf match game games score scores won win "
    "winner pizza food eat dinner lunch beer pub restaurant cafe recipe recipes hotel "
    "hotels parking ticket tickets book booking train trains bus buses flight flights "
    "traffic directions route open opening opens closed president minister election "
    "film movie song songs music poem poems poetry story stories joke jokes write essay "
    "homework code python translate language bird birds fish fishes toilet toilets eel "
    "eels stormzy castle choppy"
)
COLD = words_of("cold colder coldest chilly freezing")

# After "at" or "in", these are not the name of a place.
NOT_PLACES = words_of(
    "home homes house office school shop gym church garden bed kitchen hospital "
    "university college peace silence general fact private public charge love case advance "
    "trouble bathroom teacup glass bank wallet car mirror mind head stirring swirling "
    "sterling touch front theory practice view"
)

# Everyday words where one typing mistake is put right.
MENDED = tuple(
    "work working storm storms stormy wind windy power calm gale gales weather forecast "
    "energy electricity will can the there when where which what coming is it safe tonight "
    "definitely guarantee guaranteed week weekend rain snow except warning".split()
) + tuple(sorted(w for w in OTHER_TOPICS if len(w) > 5))
# Real words that are one slip away from a word in MENDED
NOT_MISTAKES = words_of(
    "expect accept warming warring wand wander wend wok woking wall wee thee gala gals ran"
)
