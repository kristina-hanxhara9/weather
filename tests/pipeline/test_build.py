import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from pipeline import build
from pipeline.forecast import SITES

START = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
NOW = START + timedelta(hours=9)
OLD_FILE = '{"old": "but good"}'


def make_run(age=0, wind=8.0, steps=41):
    """A made up run that starts `age` runs before the newest one."""
    start = START - timedelta(hours=12 * age)
    return {
        "run": start,
        "time": [start + timedelta(hours=6 * i) for i in range(steps)],
        "wind": np.full((steps, 46, 60), wind),
        "temp_c": np.full((steps, 46, 60), 7.0),
    }


def forecast(*runs):
    return build.make_forecast(list(runs), NOW)


@pytest.fixture
def bucket(monkeypatch, tmp_path):
    """A pretend bucket. Put runs, or reasons for failing, in the dict."""
    runs = {}
    reads = []

    def read_runs(starts):
        reads.append(starts)
        return [(start, runs[start]) for start in starts]

    monkeypatch.setattr(build, "OUTPUT", tmp_path / "latest.json")
    monkeypatch.setattr(build, "is_published", lambda start: start in runs)
    monkeypatch.setattr(build, "read_runs", read_runs)
    monkeypatch.setattr(build, "run_times", lambda count, now=None: [
        START - timedelta(hours=12 * i) for i in range(count)])
    runs.update({make_run(age)["run"]: make_run(age) for age in range(4)})
    return runs, reads, build.OUTPUT


# Numbers

@pytest.mark.parametrize("hours, word", [
    (0, "good"), (72, "good"), (78, "rough"), (120, "rough"), (126, "hint"), (240, "hint")])
def test_confidence_edges(hours, word):
    assert build.confidence(hours) == word


def test_shape_of_the_file():
    data = forecast(*[make_run(age) for age in range(4)])
    build.check_forecast(data)
    assert (data["run"], data["built"]) == ("2026-12-21T12:00:00Z", "2026-12-21T21:00:00Z")
    assert data["runs_compared"] == 4
    assert data["uk"][0]["time"] == data["run"]
    assert data["uk"][0]["temp_c"] == 7.0
    assert data["uk"][-1]["time"] == "2026-12-31T12:00:00Z"
    assert [s["id"] for s in data["sites"]][:3] == ["hornsea", "triton-knoll", "east-anglia-one"]
    assert len(data["sites"]) == 13


def test_runs_are_matched_by_time_and_short_runs_are_not_counted():
    older = make_run(age=1)
    gale_time = START + timedelta(hours=24)
    older["wind"][older["time"].index(gale_time)] = 20.0
    steps = forecast(make_run(), older)["sites"][0]["steps"]
    assert [s["time"] for s in steps if s["gale_agree"]] == [build.iso(gale_time)]
    # The older run ends 12 hours earlier, so it does not cover the last two steps.
    assert [s["gale_runs"] for s in steps] == [2] * 39 + [1] * 2


def test_gale_agree_counts_only_runs_that_cover_the_time():
    runs = [make_run(age, wind=20.0) for age in range(4)]
    steps = forecast(*runs)["sites"][0]["steps"]
    assert (steps[0]["gale_agree"], steps[0]["gale_runs"]) == (4, 4)
    assert (steps[-1]["gale_agree"], steps[-1]["gale_runs"]) == (1, 1)


@pytest.mark.parametrize("wind, shown, agree", [(17.14, 17.1, 0), (17.16, 17.2, 1)])
def test_gale_count_agrees_with_the_number_shown(wind, shown, agree):
    step = forecast(make_run(wind=wind))["sites"][0]["steps"][0]
    assert (step["max_near"], step["gale_agree"]) == (shown, agree)


def test_max_near_looks_one_grid_point_each_way():
    lat, lon = SITES["Hornsea"][:2]
    i, j = round((61 - lat) / 0.25), round((lon + 11) / 0.25)
    wind = np.full((1, 46, 60), 5.0)
    wind[0, i + 1, j - 1] = 12.0
    wind[0, i + 2, j] = 30.0
    assert build.max_near(wind, lat, lon)[0] == 12.0


def test_at_top_uses_the_rounded_maximum():
    assert build.TOP_GW == 17.9
    assert forecast(make_run(wind=10.0))["uk"][0]["at_top"] is True
    assert forecast(make_run(wind=5.0))["uk"][0]["at_top"] is False


# Saving

def test_saves_then_skips_then_force_rebuilds(bucket, capsys):
    _, reads, path = bucket
    assert build.main([]) == 0
    build.check_forecast(json.loads(path.read_text()))
    assert build.main([]) == 0
    assert "Already up to date" in capsys.readouterr().out
    assert len(reads) == 1
    assert build.main(["--force"]) == 0
    assert len(reads) == 2


def test_skips_when_the_file_is_newer_than_the_bucket(bucket):
    runs, reads, path = bucket
    assert build.main([]) == 0
    del runs[START]
    assert build.main([]) == 0
    assert len(reads) == 1


def test_a_broken_existing_file_is_rebuilt(bucket):
    _, _, path = bucket
    path.write_text('{"run": "2026-12-21T12:00:00Z"}')
    assert build.main([]) == 0
    build.check_forecast(json.loads(path.read_text()))


def spoil(**changes):
    run = make_run()
    run.update(changes)
    return run


def with_value(field, value):
    run = make_run()
    run[field][5, 0, 0] = value
    return run


@pytest.mark.parametrize("newest", [
    "OSError: connection lost",
    make_run(steps=40),
    with_value("wind", np.nan),
    with_value("wind", 1e20),
    spoil(temp_c=np.full((41, 46, 60), 280.0)),
    spoil(time=make_run()["time"][::-1]),
], ids=["unreadable", "short", "gap", "huge wind", "kelvin", "time order"])
def test_a_bad_newest_run_never_replaces_the_file(bucket, capsys, newest):
    runs, _, path = bucket
    path.write_text(OLD_FILE)
    runs[START] = newest
    assert build.main([]) == 1
    assert path.read_text() == OLD_FILE
    assert [p.name for p in path.parent.iterdir()] == [path.name]
    assert "not updated" in capsys.readouterr().err


def test_no_connection_leaves_the_file_alone(bucket, monkeypatch):
    path = bucket[2]
    path.write_text(OLD_FILE)

    def fail(start):
        raise OSError("no internet")
    monkeypatch.setattr(build, "is_published", fail)
    assert build.main([]) == 1
    assert path.read_text() == OLD_FILE


def test_a_failed_swap_leaves_the_file_and_no_leftovers(bucket, monkeypatch):
    path = bucket[2]
    path.write_text(OLD_FILE)

    def fail(*_):
        raise OSError("disk full")
    monkeypatch.setattr(build.os, "replace", fail)
    assert build.main([]) == 1
    assert path.read_text() == OLD_FILE
    assert [p.name for p in path.parent.iterdir()] == [path.name]


@pytest.mark.parametrize("bad", ["OSError: connection lost", "gap"])
def test_a_bad_older_run_is_left_out_and_reported(bucket, capsys, bad):
    runs, _, path = bucket
    older = START - timedelta(hours=12)
    if bad == "gap":
        runs[older]["wind"][3, 2, 1] = np.nan
    else:
        runs[older] = bad
    assert build.main([]) == 0
    data = json.loads(path.read_text())
    assert data["runs_compared"] == 3
    assert data["sites"][0]["steps"][0]["gale_runs"] == 3
    assert "Older run 2026-12-21T00:00:00Z was left out" in capsys.readouterr().out


def edit_gw(data):
    data["uk"][3]["gw"] = 18.1


def edit_nan(data):
    data["uk"][3]["temp_c"] = float("nan")


def edit_site(data):
    data["sites"].pop()


def edit_count(data):
    data["sites"][0]["steps"][0]["gale_agree"] = 2


def edit_order(data):
    data["uk"][3], data["uk"][4] = data["uk"][4], data["uk"][3]


def edit_key(data):
    del data["sites"][2]["steps"][7]["max_near"]


def edit_size(data):
    data["note"] = "x" * build.MAX_BYTES


@pytest.mark.parametrize("edit", [
    edit_gw, edit_nan, edit_site, edit_count, edit_order, edit_key, edit_size])
def test_save_refuses_a_bad_file(tmp_path, edit):
    path = tmp_path / "latest.json"
    path.write_text(OLD_FILE)
    data = forecast(make_run())
    edit(data)
    with pytest.raises(build.BadForecast):
        build.save(data, path)
    assert path.read_text() == OLD_FILE
