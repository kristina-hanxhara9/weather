"""Places people ask about that are not wind farm sites.

TOWNS holds main UK towns and ports with rough public coordinates. They are used
only to find the closest site. So are the middles of REGIONS. ELSEWHERE holds
names we know but cannot answer for.
"""

from math import asin, cos, radians, sin, sqrt

EARTH_KM = 6371

TOWNS = {
    "Aberdeen": (57.15, -2.09),
    "Aberystwyth": (52.42, -4.08),
    "Ayr": (55.46, -4.63),
    "Bangor": (53.23, -4.13),
    "Barrow in Furness": (54.11, -3.23),
    "Belfast": (54.60, -5.93),
    "Berwick": (55.77, -2.01),
    "Birmingham": (52.48, -1.90),
    "Blackpool": (53.82, -3.05),
    "Blyth": (55.13, -1.51),
    "Bournemouth": (50.72, -1.88),
    "Bridlington": (54.08, -0.19),
    "Brighton": (50.82, -0.14),
    "Bristol": (51.45, -2.59),
    "Cambridge": (52.21, 0.12),
    "Campbeltown": (55.42, -5.61),
    "Canterbury": (51.28, 1.08),
    "Cardiff": (51.48, -3.18),
    "Carlisle": (54.89, -2.94),
    "Chester": (53.19, -2.89),
    "Coventry": (52.41, -1.51),
    "Cromer": (52.93, 1.30),
    "Derby": (52.92, -1.48),
    "Dover": (51.13, 1.31),
    "Dumfries": (55.07, -3.61),
    "Dundee": (56.46, -2.97),
    "Eastbourne": (50.77, 0.28),
    "Edinburgh": (55.95, -3.19),
    "Exeter": (50.72, -3.53),
    "Falmouth": (50.15, -5.07),
    "Felixstowe": (51.96, 1.35),
    "Fishguard": (51.99, -4.98),
    "Folkestone": (51.08, 1.17),
    "Fort William": (56.82, -5.11),
    "Fraserburgh": (57.69, -2.01),
    "Glasgow": (55.86, -4.25),
    "Gloucester": (51.86, -2.24),
    "Great Yarmouth": (52.61, 1.73),
    "Grimsby": (53.57, -0.08),
    "Hartlepool": (54.69, -1.21),
    "Harwich": (51.94, 1.27),
    "Hastings": (50.85, 0.57),
    "Holyhead": (53.31, -4.63),
    "Hull": (53.74, -0.33),
    "Inverness": (57.48, -4.22),
    "Ipswich": (52.06, 1.16),
    "Kings Lynn": (52.75, 0.40),
    "Kirkwall": (58.98, -2.96),
    "Leeds": (53.80, -1.55),
    "Leicester": (52.64, -1.13),
    "Lerwick": (60.15, -1.14),
    "Lincoln": (53.23, -0.54),
    "Liverpool": (53.41, -2.98),
    "Llandudno": (53.32, -3.83),
    "London": (51.51, -0.13),
    "Londonderry": (55.00, -7.31),
    "Lowestoft": (52.48, 1.75),
    "Manchester": (53.48, -2.24),
    "Margate": (51.39, 1.39),
    "Middlesbrough": (54.57, -1.23),
    "Milford Haven": (51.71, -5.03),
    "Milton Keynes": (52.04, -0.76),
    "Montrose": (56.71, -2.47),
    "Newcastle": (54.97, -1.61),
    "Newhaven": (50.79, 0.05),
    "Northampton": (52.24, -0.90),
    "Norwich": (52.63, 1.30),
    "Nottingham": (52.95, -1.15),
    "Oban": (56.41, -5.47),
    "Oxford": (51.75, -1.26),
    "Penzance": (50.12, -5.54),
    "Perth": (56.40, -3.43),
    "Peterborough": (52.57, -0.24),
    "Peterhead": (57.51, -1.78),
    "Plymouth": (50.38, -4.14),
    "Poole": (50.72, -1.98),
    "Portsmouth": (50.80, -1.09),
    "Preston": (53.76, -2.70),
    "Ramsgate": (51.34, 1.42),
    "Scarborough": (54.28, -0.40),
    "Sheffield": (53.38, -1.47),
    "Skegness": (53.14, 0.34),
    "Southampton": (50.90, -1.40),
    "Southend": (51.54, 0.71),
    "St Andrews": (56.34, -2.80),
    "Stirling": (56.12, -3.94),
    "Stoke": (53.00, -2.18),
    "Stornoway": (58.21, -6.39),
    "Stranraer": (54.90, -5.03),
    "Sunderland": (54.91, -1.38),
    "Swansea": (51.62, -3.94),
    "Thurso": (58.59, -3.52),
    "Ullapool": (57.90, -5.16),
    "Weymouth": (50.61, -2.46),
    "Whitby": (54.49, -0.61),
    "Whitehaven": (54.55, -3.59),
    "Whitley Bay": (55.04, -1.45),
    "Wick": (58.44, -3.09),
    "Workington": (54.64, -3.55),
    "York": (53.96, -1.08),
}

OTHER_NAMES = {
    "barrow": "Barrow in Furness",
    "berwick upon tweed": "Berwick",
    "derry": "Londonderry",
    "kingston upon hull": "Hull",
    "newcastle upon tyne": "Newcastle",
    "southend on sea": "Southend",
    "stoke on trent": "Stoke",
    "yarmouth": "Great Yarmouth",
}

# These are also everyday words, so they need a word such as "at" in front.
EVERYDAY = {"barrow", "derby", "hull", "stoke", "wick"}

# The whole country is what we do have for wind power.
WHOLE_UK = (
    "united kingdom",
    "great britain",
    "whole country",
    "the country",
    "the nation",
    "nationwide",
    "nationally",
    "national",
    "britain",
    "british",
    "uk",
    "gb",
)

# Countries and regions, with a rough middle when one of our sites could be close
REGIONS = {
    "scotland": (56.5, -4.2),
    "scottish": (56.5, -4.2),
    "highlands": (57.5, -4.5),
    "orkney": (59.0, -3.0),
    "shetland": (60.3, -1.3),
    "wales": (52.3, -3.7),
    "welsh": (52.3, -3.7),
    "england": (52.8, -1.5),
    "ireland": (54.6, -6.7),
    "northern ireland": (54.6, -6.7),
    "isle of man": (54.2, -4.5),
    "isle of wight": (50.7, -1.3),
    "north sea": (55.0, 2.0),
    "irish sea": (54.0, -4.5),
    "english channel": (50.3, -0.5),
    "the channel": (50.3, -0.5),
    "midlands": (52.6, -1.5),
    "yorkshire": (54.0, -1.2),
    "cumbria": (54.6, -3.0),
    "lancashire": (53.9, -2.6),
    "northumberland": (55.2, -2.0),
    "lincolnshire": (53.1, -0.2),
    "norfolk": (52.7, 1.0),
    "suffolk": (52.2, 1.0),
    "essex": (51.8, 0.6),
    "kent": (51.2, 0.7),
    "sussex": (50.9, -0.1),
    "devon": (50.7, -3.8),
    "cornwall": (50.4, -4.9),
    "the north": (54.8, -2.5),
    "up north": (54.8, -2.5),
    "the south": (51.0, -1.0),
    "down south": (51.0, -1.0),
    "belgium": None,
    "denmark": None,
    "europe": None,
    "france": None,
    "germany": None,
    "holland": None,
    "netherlands": None,
    "norway": None,
    "spain": None,
    "sweden": None,
}

# Wind farms with a name close to one of ours, and other names of several words
ELSEWHERE = (
    "awel y mor",
    "dogger bank",
    "east anglia 2",
    "east anglia 3",
    "east anglia hub",
    "east anglia one north",
    "east anglia three",
    "east anglia two",
    "moray firth",
    "moray west",
    "new york",
)


def distance_km(a, b):
    """Great circle distance between two (lat, lon) points."""
    lat_a, lon_a, lat_b, lon_b = map(radians, (*a, *b))
    half = (
        sin((lat_b - lat_a) / 2) ** 2
        + cos(lat_a) * cos(lat_b) * sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * EARTH_KM * asin(sqrt(half))


def closest_site(point, sites):
    return min(sites, key=lambda s: distance_km(point, (s["lat"], s["lon"])))
