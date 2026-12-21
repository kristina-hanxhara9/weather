"""The example answers must hold together and trace back to the real samples."""
import json
from pathlib import Path

import pytest

from pipeline.build import check_forecast

DATA = Path(__file__).resolve().parent.parent / "data"
EXAMPLES = sorted((DATA / "api-examples").glob("*.json"))


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def example(name):
    return load(f"api-examples/{name}.json")


def steps_on(steps, date):
    return [s for s in steps if s["time"].startswith(date)]


def everything(value):
    """Every dictionary inside a value."""
    if isinstance(value, dict):
        yield value
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from everything(item)


@pytest.mark.parametrize("name", ["sample.json", "sample-storm.json"])
def test_samples_are_valid_forecasts(name):
    check_forecast(load(name))


def test_every_route_has_an_example():
    names = {p.stem.split("-")[0] for p in EXAMPLES}
    assert names == {"overview", "power", "sites", "site", "storms", "calm", "ask", "health"}


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_early_hints_have_no_exact_numbers(path):
    for item in everything(json.loads(path.read_text(encoding="utf-8"))):
        if item.get("confidence") == "hint":
            for part in everything(item):
                for key in ("gw", "wind", "peak_wind", "lowest_gw", "avg_temp_c",
                            "hours", "check", "windy"):
                    assert part.get(key) is None
            assert not item.get("values")


@pytest.mark.parametrize("example_name, sample", [
    ("overview", "sample.json"), ("overview-stormy", "sample-storm.json")])
def test_power_numbers_come_from_the_sample(example_name, sample):
    uk = load(sample)["uk"]
    shown = [d for d in example(example_name)["days"] if d["power"]["gw"] is not None]
    assert shown
    for day in shown:
        values = [s["gw"] for s in steps_on(uk, day["date"])]
        assert day["power"]["gw"] == round(sum(values) / len(values), 1)


def test_site_winds_come_from_the_sample():
    sites = {s["id"]: s["steps"] for s in load("sample.json")["sites"]}
    answer = example("sites")
    assert [s["id"] for s in answer["sites"]] == list(sites)
    for site in answer["sites"]:
        for day in site["days"]:
            work = [s["wind"] for s in steps_on(sites[site["id"]], day["date"])
                    if s["time"][11:13] in ("06", "12")]
            limit = answer["limit"]
            expected = ("calm" if max(work) <= limit
                        else "check" if max(work) <= limit + 4 else "windy")
            assert day["status"] == expected
            assert day["wind"] in (None, max(work))


def test_storms_come_from_the_sample():
    sites = {s["id"]: s["steps"] for s in load("sample-storm.json")["sites"]}
    storms = example("storms-stormy")["storms"]
    assert storms
    for storm in storms:
        peak = steps_on(sites[storm["site_id"]], storm["peak_time"])[0]
        assert (storm["peak_wind"], storm["agree"], storm["runs"]) == (
            peak["max_near"], peak["gale_agree"], peak["gale_runs"])


@pytest.mark.parametrize("suffix, sample", [
    ("", "sample.json"), ("-stormy", "sample-storm.json")])
def test_overview_storms_use_only_that_days_steps(suffix, sample):
    sites = load(sample)["sites"]
    # At 21:30 only the 18:00 step is left. At 09:00 the 00:00 step has passed.
    first = "2026-10-25T06" if suffix else "2026-12-21T18"
    for day in example("overview" + suffix)["days"]:
        strongest = {s["id"]: max(x["max_near"] for x in steps_on(s["steps"], day["date"])
                                  if x["time"] >= first)
                     for s in sites}
        top = max(strongest.values())
        level = ("storm" if top >= 24.5 else "strong_gale" if top >= 20.8
                 else "gale" if top >= 17.2 else None)
        assert day["storms"]["level"] == level
        if level and day["confidence"] != "hint":
            floor = {"storm": 24.5, "strong_gale": 20.8, "gale": 17.2}[level]
            count = sum(v >= floor for v in strongest.values())
            assert count == 1 or f"near {count} sites" in day["storms"]["headline"]
        assert day["storms"]["site_ids"] == [k for k, v in strongest.items() if v >= 17.2]


def test_overview_work_counts_match_the_sites():
    assert example("overview")["limit"] == example("sites")["limit"]
    sites = example("sites")["sites"]
    for i, day in enumerate(example("overview")["days"]):
        for status in ("calm", "check", "windy"):
            count = sum(s["days"][i]["status"] == status for s in sites)
            assert day["work"][status] in ((None,) if day["confidence"] == "hint" else (count,))


@pytest.mark.parametrize("suffix, sample", [
    ("", "sample.json"), ("-stormy", "sample-storm.json")])
def test_calm_spells_stay_under_the_limit(suffix, sample):
    uk = load(sample)["uk"]
    spells = example("calm" + suffix)["spells"]
    assert spells
    for spell in spells:
        inside = [s for s in uk if spell["start"] <= s["time"] < spell["end"]]
        assert len(inside) >= 4 and all(s["gw"] < 5 for s in inside)
        cold = sum(s["temp_c"] for s in inside) / len(inside) < 3
        assert spell["kind"] == ("cold_calm" if cold else "calm")
        assert spell["lowest_gw"] in (None, min(s["gw"] for s in inside))


def test_nothing_says_safe():
    for path in EXAMPLES:
        if path.stem == "ask-questions":  # what people type, not what we say
            continue
        assert "safe" not in path.read_text(encoding="utf-8").lower()


def test_every_ask_example_has_a_question_and_the_same_fields():
    names = [q["example"] for q in example("ask-questions")]
    files = {p.stem for p in EXAMPLES if p.stem.startswith("ask-")} - {"ask-questions"}
    assert len(names) == len(files) and set(names) == files
    fields = set(example("ask-work"))
    for name in names:
        answer = example(name)
        assert set(answer) == fields and len(fields) == 10
        assert answer["confidence"] or not answer["values"]
        assert len(answer["suggestions"]) <= 3
