"""Every threshold edge and every sentence rule, on small made up forecasts."""

from datetime import datetime, timedelta, timezone

import pytest

from backend import rules

START = datetime(2026, 6, 1, tzinfo=timezone.utc)  # a Monday


def make(gw=8.0, temp=10.0, wind=5.0, near=6.0, steps=40, start=START, hint_from=999):
    """A forecast with two sites. Each value is one number, or a list with one per step."""

    def pick(value, i):
        return value[i] if isinstance(value, list) else value

    lengths = [len(v) for v in (gw, temp, wind, near) if isinstance(v, list)]
    count = lengths[0] if lengths else steps
    times = [rules.iso(start + timedelta(hours=6 * i)) for i in range(count)]
    sure = ["hint" if i >= hint_from else "good" for i in range(count)]

    def site(id, name, wind, near):
        return {
            "id": id,
            "name": name,
            "kind": "offshore",
            "lat": 53.9,
            "lon": 1.75,
            "steps": [
                {
                    "time": times[i],
                    "wind": pick(wind, i),
                    "max_near": pick(near, i),
                    "gale_agree": i % 4,
                    "gale_runs": 4,
                    "confidence": sure[i],
                }
                for i in range(count)
            ],
        }

    return {
        "run": rules.iso(start),
        "built": rules.iso(start + timedelta(hours=9)),
        "uk": [
            {
                "time": times[i],
                "gw": pick(gw, i),
                "at_top": False,
                "temp_c": pick(temp, i),
                "confidence": sure[i],
            }
            for i in range(count)
        ],
        "sites": [site("one", "One", wind, near), site("two", "Two", 5.0, 6.0)],
    }


def by_day(*values):
    """One value per day, repeated for its four steps."""
    return [v for v in values for _ in range(4)]


def dates(forecast, now=START):
    return rules.shown_dates(forecast, now)


# Days


def test_today_and_later_and_never_more_than_ten():
    forecast = make(steps=60)
    assert dates(forecast)[0] == "2026-06-01"
    assert len(dates(forecast)) == 10
    assert dates(forecast, START + timedelta(days=12)) == [
        "2026-06-13",
        "2026-06-14",
        "2026-06-15",
    ]


def test_the_day_changes_at_midnight_utc():
    forecast = make()
    assert dates(forecast, START + timedelta(hours=23, minutes=59))[0] == "2026-06-01"
    assert dates(forecast, START + timedelta(hours=24))[0] == "2026-06-02"


def test_a_time_in_another_zone_is_turned_into_utc():
    bst = timezone(timedelta(hours=1))
    now = datetime(2026, 6, 2, 0, 30, tzinfo=bst)  # still 1 June in UTC
    assert dates(make(), now)[0] == "2026-06-01"


@pytest.mark.parametrize("hour, first", [(12, "2026-06-01"), (18, "2026-06-02")])
def test_a_short_first_day_needs_two_steps(hour, first):
    assert dates(make(start=START + timedelta(hours=hour)))[0] == first


@pytest.mark.parametrize("steps, last", [(9, "2026-06-02"), (10, "2026-06-03")])
def test_a_short_last_day_needs_two_steps(steps, last):
    assert dates(make(steps=steps))[-1] == last


def test_a_short_day_uses_the_steps_it_has():
    forecast = make(
        gw=[4.0, 7.0, 9.0, 9.0],
        wind=[9.0, 20.0, 1.0, 1.0],
        start=START.replace(hour=12),
    )
    day = rules.power(forecast, START)["days"][0]
    assert (day["gw"], day["steps_used"]) == (5.5, 2)
    # Only 12:00 is a working step here. The 20 m/s at 18:00 does not count.
    assert rules.sites(forecast, START)["sites"][0]["days"][0]["wind"] == 9.0


def test_a_day_is_as_sure_as_its_least_sure_step():
    forecast = make(steps=8, hint_from=3)
    assert [d["confidence"] for d in rules.power(forecast, START)["days"]] == [
        "hint"
    ] * 2
    site = rules.one_site(forecast, START, "one")
    assert all(s["wind"] is None for s in site["days"][0]["steps"])


# Wind power


@pytest.mark.parametrize(
    "gw, level",
    [(0, "low"), (4.9, "low"), (5.0, "medium"), (11.0, "medium"), (11.1, "high")],
)
def test_power_levels(gw, level):
    assert rules.power_level(gw) == level


def test_the_level_comes_from_the_rounded_average():
    # 4.96 is shown as 5.0, so it is medium and not low.
    day = rules.power(make(gw=[4.9, 5.0, 5.0, 4.94]), START)["days"][0]
    assert (day["gw"], day["level"]) == (5.0, "medium")


@pytest.mark.parametrize("gw, top", [(17.8, False), (17.9, True), (18.0, True)])
def test_top_of_the_scale(gw, top):
    assert rules.power(make(gw=gw), START)["days"][0]["at_top"] is top


def test_an_early_hint_never_shows_the_top_number():
    day = rules.power(make(gw=18.0, hint_from=0), START)["days"][0]
    assert (day["gw"], day["at_top"], day["level"]) == (None, False, "high")


# Work days


@pytest.mark.parametrize(
    "wind, limit, status",
    [
        (8.0, 8, "calm"),
        (8.1, 8, "check"),
        (12.0, 8, "check"),
        (12.1, 8, "windy"),
        (3.0, 3, "calm"),
        (3.1, 3, "check"),
        (7.0, 3, "check"),
        (7.1, 3, "windy"),
        (15.0, 15, "calm"),
        (19.0, 15, "check"),
        (19.1, 15, "windy"),
        (6.5, 6.5, "calm"),
        (10.5, 6.5, "check"),
        (10.6, 6.5, "windy"),
    ],
)
def test_work_status(wind, limit, status):
    assert rules.work_status(wind, limit) == status


def test_four_over_any_limit_is_still_check_first():
    for tenths in range(30, 151):
        limit, edge = tenths / 10, (tenths + 40) / 10
        assert rules.work_status(edge, limit) == "check"
        assert rules.work_status((tenths + 41) / 10, limit) == "windy"


def test_the_stronger_working_step_decides():
    forecast = make(wind=[30.0, 7.0, 9.0, 30.0])
    day = rules.sites(forecast, START)["sites"][0]["days"][0]
    assert (day["wind"], day["status"]) == (9.0, "check")


@pytest.mark.parametrize(
    "hour, minute, over",
    [(0, 0, False), (17, 59, False), (18, 0, True), (23, 59, True)],
)
def test_work_is_over_from_18_utc_today_only(hour, minute, over):
    days = rules.overview(make(), START.replace(hour=hour, minute=minute))["days"]
    assert days[0]["work"]["over"] is over
    assert (days[0]["work"]["headline"] == "Working hours are over for today") is over
    assert not any(d["work"]["over"] for d in days[1:])


@pytest.mark.parametrize(
    "calm_sites, over, hint, headline",
    [
        (0, True, True, "Working hours are over for today"),
        (0, False, True, "Calm sites look unlikely"),
        (6, False, True, "A few sites may be calm"),
        (7, False, True, "Many sites may be calm"),
        (0, False, False, "No site looks calm"),
        (1, False, False, "1 of 13 sites looks calm"),
        (2, False, False, "2 of 13 sites look calm"),
        (13, False, False, "13 of 13 sites look calm"),
    ],
)
def test_work_headlines(calm_sites, over, hint, headline):
    assert rules.work_headline(calm_sites, 13, over, hint) == headline


def test_exactly_half_calm_is_only_a_few():
    assert rules.work_headline(5, 10, False, True) == "A few sites may be calm"


# Storms


@pytest.mark.parametrize(
    "wind, level",
    [
        (17.1, None),
        (17.2, "gale"),
        (20.7, "gale"),
        (20.8, "strong_gale"),
        (24.4, "strong_gale"),
        (24.5, "storm"),
    ],
)
def test_storm_levels(wind, level):
    assert rules.storm_level(wind) == level


def test_a_drop_below_a_gale_splits_the_storm():
    near = [17.2, 21.0, 21.0, 17.1, 25.0, 6.0, 6.0, 6.0]
    first, second = rules.storms(make(near=near), START)["storms"]
    assert first["start"] == "2026-06-01T00:00:00Z"
    assert first["end"] == "2026-06-01T12:00:00Z"
    # Two equal peaks. The first one is used, with its own count.
    assert (first["peak_time"], first["agree"]) == ("2026-06-01T06:00:00Z", 1)
    assert first["level"] == "strong_gale"
    assert (second["level"], second["start"]) == ("storm", second["end"])


def test_a_storm_from_yesterday_keeps_its_true_start_until_it_ends():
    forecast = make(near=[6.0, 6.0, 6.0, 18.0, 18.0, 6.0, 6.0, 6.0])
    # The last gale step is at 00:00 on day 2 and stands for the time up to 06:00.
    before, after = (
        START + timedelta(days=1, hours=h, minutes=m) for h, m in ((5, 59), (6, 0))
    )
    assert (
        rules.storms(forecast, before)["storms"][0]["start"] == "2026-06-01T18:00:00Z"
    )
    assert rules.storms(forecast, after)["storms"] == []


def test_a_gale_that_has_passed_is_not_in_todays_headline():
    forecast = make(near=[25.0, 18.0, 6.0, 6.0, 6.0, 6.0, 6.0, 6.0])
    seen = [
        rules.overview(forecast, START + timedelta(hours=h))["days"][0]["storms"][
            "headline"
        ]
        for h in (0, 6, 12)
    ]
    assert seen == [
        "Storm possible near One",
        "Gale possible near One",
        "No storms in sight",
    ]


def test_a_short_last_day_with_every_step_passed_still_works():
    # The forecast ends at 06:00 on day 2, and it is now the evening of that day.
    forecast = make(near=25.0, steps=6)
    days = rules.overview(forecast, START + timedelta(days=1, hours=20))["days"]
    assert days[0]["storms"] == {
        "headline": "No storms in sight",
        "level": None,
        "site_ids": [],
    }


def test_storms_are_sorted_by_start_then_strength_then_name():
    forecast = make(near=18.0, steps=8)
    one, two = forecast["sites"]
    for step in two["steps"]:
        step["max_near"] = 18.0
    names = [s["site_name"] for s in rules.storms(forecast, START)["storms"]]
    assert names == ["One", "Two"]
    two["steps"][3]["max_near"] = 25.0
    names = [s["site_name"] for s in rules.storms(forecast, START)["storms"]]
    assert names == ["Two", "One"]
    one["steps"][0]["max_near"] = two["steps"][0]["max_near"] = 6.0
    one["steps"][1]["max_near"] = 6.0
    names = [s["site_name"] for s in rules.storms(forecast, START)["storms"]]
    assert names == ["Two", "One"]


def test_an_early_hint_storm_has_no_wind_number():
    storm = rules.storms(make(near=22.0, hint_from=30), START)["storms"][0]
    assert (storm["peak_wind"], storm["confidence"]) == (None, "hint")
    assert (storm["level"], storm["runs"]) == ("strong_gale", 4)


def test_storm_headlines_use_only_that_day():
    near = by_day(25.0, 18.0, 6.0, 18.0)
    forecast = make(near=near, hint_from=12)
    cards = [d["storms"] for d in rules.overview(forecast, START)["days"]]
    assert [c["headline"] for c in cards] == [
        "Storm possible near One",
        "Gale possible near One",
        "No storms in sight",
        "Gale possible near some sites",
    ]
    assert cards[3]["site_ids"] == ["one"]
    forecast["sites"][1]["steps"][0]["max_near"] = 21.0
    card = rules.overview(forecast, START)["days"][0]["storms"]
    # Two is only a strong gale, so it is marked but not counted as a storm.
    assert (card["headline"], card["level"]) == ("Storm possible near One", "storm")
    assert card["site_ids"] == ["one", "two"]
    forecast["sites"][1]["steps"][0]["max_near"] = 24.5
    card = rules.overview(forecast, START)["days"][0]["storms"]
    assert card["headline"] == "Storm possible near 2 sites"


# Calm spells


@pytest.mark.parametrize(
    "gw, found",
    [
        ([4.9] * 3 + [5.0] * 5, 0),  # 18 hours
        ([4.9] * 4 + [5.0] * 4, 1),  # 24 hours
        ([4.9] * 3 + [5.0] + [4.9] * 3, 0),  # broken in the middle
    ],
)
def test_a_calm_spell_needs_24_hours(gw, found):
    spells = rules.calm(make(gw=gw), START)["spells"]
    assert len(spells) == found
    if found:
        assert (spells[0]["hours"], spells[0]["end"]) == (24, "2026-06-02T00:00:00Z")
        assert spells[0]["reaches_forecast_end"] is False


@pytest.mark.parametrize(
    "temps, kind, shown",
    [
        ([2.9] * 4, "cold_calm", 2.9),
        ([3.0] * 4, "calm", 3.0),
        ([2.9, 3.0, 3.0, 2.94], "calm", 3.0),  # 2.96 is shown as 3.0
        ([-0.1, 0.0, 0.0, 0.0], "cold_calm", 0.0),
    ],
)
def test_cold_is_under_three(temps, kind, shown):
    spell = rules.calm(make(gw=2.0, temp=temps), START)["spells"][0]
    assert (spell["kind"], str(spell["avg_temp_c"])) == (kind, str(shown))


def test_an_early_hint_spell_keeps_its_kind_and_loses_its_numbers():
    spell = rules.calm(make(gw=2.0, temp=1.0, hint_from=39), START)["spells"][0]
    assert (spell["kind"], spell["reaches_forecast_end"]) == ("cold_calm", True)
    assert spell["hours"] is spell["lowest_gw"] is spell["avg_temp_c"] is None


def test_a_spell_is_gone_as_soon_as_it_ends():
    forecast = make(gw=[2.0] * 5 + [9.0] * 7)  # ends at 06:00 on day 2
    assert len(rules.calm(forecast, START + timedelta(hours=29))["spells"]) == 1
    assert rules.calm(forecast, START + timedelta(hours=30))["spells"] == []


def test_a_spell_that_ended_at_midnight_is_gone_today():
    forecast = make(gw=by_day(2.0, 9.0, 9.0))
    assert len(rules.calm(forecast, START + timedelta(hours=23))["spells"]) == 1
    assert rules.calm(forecast, START + timedelta(hours=24))["spells"] == []


def test_a_spell_belongs_to_every_date_it_touches():
    # From 18:00 on day 1 to 00:00 on day 3, so it does not touch day 3.
    forecast = make(gw=[9.0] * 3 + [2.0] * 5 + [9.0] * 4)
    cards = [d["calm"]["kind"] for d in rules.overview(forecast, START)["days"]]
    assert cards == ["calm", "calm", None]


def test_cold_wins_when_two_spells_touch_one_day():
    gw = [2.0] * 5 + [9.0] + [2.0] * 6
    temp = [10.0] * 6 + [0.0] * 6
    days = rules.overview(make(gw=gw, temp=temp), START)["days"]
    assert [d["calm"]["headline"] for d in days] == [
        "Possible calm spell",
        "Possible cold and calm spell",
        "Possible cold and calm spell",
    ]


# The sentence


def say(*gw, hint_from=99):
    return rules.sentence(
        rules.power_days(make(gw=by_day(*gw), hint_from=hint_from * 4), START)
    )


@pytest.mark.parametrize(
    "gw, sentence",
    [
        # No change
        ((3, 3, 3, 3, 3), "A calm week ahead."),
        ((8, 8, 8, 8), "A breezy few days ahead."),
        ((14, 14, 14), "A windy few days ahead."),
        # Calmer and windier
        ((14, 14, 8, 3), "A windy start, calmer from Wednesday."),
        ((3, 8, 14), "A calm start, windier from Tuesday."),
        ((8, 8, 14, 14), "A breezy start, windier from Wednesday."),
        ((8, 8, 3, 3), "A breezy start, calmer from Wednesday."),
        # One odd day is not a change
        ((14, 3, 14, 3, 14), "A windy week ahead."),
        ((8, 3, 14, 3, 14), "A breezy week ahead."),
        # The first change wins
        ((8, 8, 3, 3, 14, 14), "A breezy start, calmer from Wednesday."),
        ((8, 14, 14, 3, 3), "A breezy start, windier from Tuesday."),
        # The last day has no day after it
        ((14, 14, 3), "A windy few days ahead."),
        ((14, 3), "A windy few days ahead."),
        ((14,), "A windy day ahead."),
        # Day 6 after today still counts, with day 7 behind it. Day 7 does not.
        ((14, 14, 14, 14, 14, 14, 3, 3, 3), "A windy start, calmer from Sunday."),
        ((14, 14, 14, 14, 14, 14, 14, 3, 3), "A windy week ahead."),
    ],
)
def test_sentences(gw, sentence):
    assert say(*gw) == sentence


def test_possibly_is_for_early_hints_only():
    assert say(14, 14, 3, 3, hint_from=2) == (
        "A windy start, possibly calmer from Wednesday."
    )
    assert say(3, 3, 14, 14, hint_from=2) == (
        "A calm start, possibly windier from Wednesday."
    )
    assert say(14, 14, 3, 3, hint_from=3) == "A windy start, calmer from Wednesday."


# Age


def test_the_18_hour_line():
    forecast = make()
    built = START + timedelta(hours=9)
    edge = built + timedelta(hours=18)
    assert rules.health(forecast, edge)["stale"] is False
    late = rules.health(forecast, edge + timedelta(seconds=1))
    assert (late["stale"], late["age_hours"]) == (True, 18.0)
    assert rules.overview(forecast, edge + timedelta(seconds=1))["stale"] is True


def test_age_is_never_below_zero():
    assert rules.health(make(), START)["age_hours"] == 0


def test_a_whole_limit_has_no_decimal():
    assert str(rules.sites(make(), START, 8.0)["limit"]) == "8"
    assert str(rules.sites(make(), START, 8.5)["limit"]) == "8.5"
