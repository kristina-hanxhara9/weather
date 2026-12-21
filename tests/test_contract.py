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
                for key in ("gw", "wind", "peak_wind", "lowest_gw", "avg_temp_c"):
                    assert part.get(key) is None
            assert not any(c.isdigit() for c in item.get("reason", ""))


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
