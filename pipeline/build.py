"""Build data/latest.json from the newest Aurora runs.

Run it with `uv run python -m pipeline.build`. Add --force to rebuild.
"""
import argparse
import json
import math
import multiprocessing
import os
import re
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from pipeline.forecast import (GW, SITES, at, is_published, read_run, run_times,
                               uk_wind_power_gw)

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "latest.json"
RUNS = 4                # runs to compare, also the number of reader processes
LOOK_BACK = 8           # run times to try, which is 4 days
READ_LIMIT = 200        # seconds allowed for reading all the runs
STEPS = 41
GALE = 17.2             # m/s
MAX_BYTES = 300_000
WIND_RANGE = (0, 60)    # m/s, far wider than normal UK weather
TEMP_RANGE = (-30, 45)  # C
GW_RANGE = (0, 18)
TOP_GW = round(sum(GW.values()), 1)

# The plain average over these places is the UK temperature.
CITIES = {
    "London": (51.51, -0.13),
    "Birmingham": (52.48, -1.90),
    "Manchester": (53.48, -2.24),
    "Leeds": (53.80, -1.55),
    "Glasgow": (55.86, -4.25),
    "Cardiff": (51.48, -3.18),
}


class BadForecast(Exception):
    """The forecast cannot be used. The message says why in plain words."""


def iso(when):
    return when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def from_iso(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def rounded(values):
    """One decimal, as plain numbers. Adding 0 turns -0.0 into 0.0."""
    return [round(float(v), 1) + 0.0 for v in values]


def confidence(hours):
    """How far to trust a step, by hours since the run started."""
    if hours <= 72:
        return "good"
    return "rough" if hours <= 120 else "hint"


# Working out the numbers

def max_near(wind, lat, lon):
    """Strongest wind in the 3 by 3 block around the nearest grid point."""
    i, j = round((61 - lat) / 0.25), round((lon + 11) / 0.25)
    block = wind[:, i - 1:i + 2, j - 1:j + 2].max(axis=(1, 2))
    return np.maximum(block, at(wind, lat, lon))


def site_steps(runs, lat, lon):
    """Steps of the newest run, with a gale count over every run, matched by time."""
    newest = runs[0]
    strongest = [dict(zip(r["time"], rounded(max_near(r["wind"], lat, lon))))
                 for r in runs]
    steps = []
    for when, wind in zip(newest["time"], rounded(at(newest["wind"], lat, lon))):
        there = [by_time[when] for by_time in strongest if when in by_time]
        steps.append({
            "time": iso(when),
            "wind": wind,
            "max_near": strongest[0][when],
            "gale_agree": sum(v >= GALE for v in there),
            "gale_runs": len(there),
            "confidence": confidence((when - newest["run"]) / timedelta(hours=1)),
        })
    return steps


def make_forecast(runs, built):
    """Turn runs, newest first, into the contents of the data file."""
    newest = runs[0]
    power = rounded(uk_wind_power_gw(newest["wind"]))
    temps = rounded(np.mean([at(newest["temp_c"], *place) for place in CITIES.values()],
                            axis=0))
    return {
        "run": iso(newest["run"]),
        "built": iso(built),
        "runs_compared": len(runs),
        "uk": [{"time": iso(when), "gw": gw, "at_top": gw >= TOP_GW, "temp_c": temp,
                "confidence": confidence((when - newest["run"]) / timedelta(hours=1))}
               for when, gw, temp in zip(newest["time"], power, temps)],
        "sites": [{"id": slug(name), "name": name, "kind": kind, "lat": lat, "lon": lon,
                   "steps": site_steps(runs, lat, lon)}
                  for name, (lat, lon, _, kind) in SITES.items()],
    }


# Checks

def need(ok, reason):
    if not ok:
        raise BadForecast(reason)


def check_range(what, value, limits):
    need(isinstance(value, (int, float)) and math.isfinite(value),
         f"{what} is not a number")
    need(limits[0] <= value <= limits[1],
         f"{what} is {value}, outside {limits[0]} to {limits[1]}")


def check_run(data):
    """Check the raw numbers of one run, before they are blended together."""
    need(data["time"] and all(a < b for a, b in zip(data["time"], data["time"][1:])),
         "the times are not in order")
    fields = [("wind", WIND_RANGE)]
    if "temp_c" in data:
        fields.append(("temp_c", TEMP_RANGE))
    for name, limits in fields:
        need(len(data[name]) == len(data["time"]), f"{name} has missing steps")
        need(np.isfinite(data[name]).all(), f"{name} has gaps in it")
        for value in (data[name].min(), data[name].max()):
            check_range(name, float(value), limits)


def check_forecast(data):
    """Raise BadForecast unless this is a complete and sensible data file."""
    try:
        times = [step["time"] for step in data["uk"]]
        need(len(times) == STEPS, f"there are {len(times)} steps, not {STEPS}")
        when = [from_iso(t) for t in times]
        need(all(a < b for a, b in zip(when, when[1:])), "the times are not in order")
        need(when[0] == from_iso(data["run"]), "the first step is not the run start")
        from_iso(data["built"])
        need(1 <= data["runs_compared"] <= RUNS, "the number of runs is wrong")
        for step in data["uk"]:
            check_range("UK wind power", step["gw"], GW_RANGE)
            check_range("UK temperature", step["temp_c"], TEMP_RANGE)
        need(len(data["sites"]) == len(SITES),
             f"there are {len(data['sites'])} sites, not {len(SITES)}")
        for site in data["sites"]:
            name = site["name"]
            need([step["time"] for step in site["steps"]] == times,
                 f"the times at {name} do not match the UK times")
            for step in site["steps"]:
                check_range(f"wind at {name}", step["wind"], WIND_RANGE)
                check_range(f"strongest wind near {name}", step["max_near"], WIND_RANGE)
                need(step["max_near"] >= step["wind"],
                     f"the strongest wind near {name} is below the wind there")
                need(0 <= step["gale_agree"] <= step["gale_runs"] <= data["runs_compared"],
                     f"the gale count at {name} does not add up")
                need(step["gale_runs"] >= 1, f"no run covers {name} at {step['time']}")
    except (KeyError, TypeError, ValueError, AttributeError) as problem:
        raise BadForecast(f"the file has the wrong shape ({problem!r})") from problem


# Files

def saved_run(path):
    """Run time of the existing file, or None if it is missing or not usable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        check_forecast(data)
        return from_iso(data["run"])
    except (OSError, ValueError, BadForecast):
        return None


def save(data, path):
    """Check the exact text to be saved, then swap it in as one step."""
    path = Path(path)
    try:
        text = json.dumps(data, separators=(",", ":"), allow_nan=False) + "\n"
    except ValueError as problem:
        raise BadForecast("a value is not a number") from problem
    check_forecast(json.loads(text))
    size = len(text.encode())
    need(size < MAX_BYTES, f"the file is {size} bytes, the limit is {MAX_BYTES}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        with open(temporary, "w", encoding="utf-8") as out:
            out.write(text)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return size


# Reading

def _read(start, since, temperature):
    """Runs in its own process. Errors go back as text, which always survives the trip."""
    try:
        data = read_run(start, since=since, temperature=temperature)
        return data or "it is not published"
    except Exception as problem:
        return f"{type(problem).__name__}: {problem}"


def read_runs(starts):
    """Read several runs at once. Yields (start, data, or the reason it failed).

    HDF5 lets only one thread work at a time, so each run gets its own process.
    Older runs only need wind, from the start of the newest run on.
    """
    deadline = time.monotonic() + READ_LIMIT
    with multiprocessing.get_context("spawn").Pool(min(len(starts), RUNS)) as pool:
        jobs = [pool.apply_async(_read, (start, starts[0], start == starts[0]))
                for start in starts]
        for start, job in zip(starts, jobs):
            try:
                yield start, job.get(max(0, deadline - time.monotonic()))
            except multiprocessing.TimeoutError:
                yield start, f"reading took more than {READ_LIMIT} seconds"


def find_newest(now):
    for start in run_times(LOOK_BACK, now):
        if is_published(start):
            return start
    raise BadForecast("no run was published in the last 4 days")


def find_older(newest):
    """Up to three older runs. A failed check here only costs us that run."""
    older = []
    for start in run_times(LOOK_BACK, newest)[1:]:
        try:
            if is_published(start):
                older.append(start)
            else:
                print(f"Older run {iso(start)} is not published, trying an earlier one.")
        except Exception as problem:
            print(f"Older run {iso(start)} could not be checked. {problem}")
        if len(older) == RUNS - 1:
            break
    return older


def collect(newest):
    """Read and check the runs. Only a bad newest run stops the job."""
    good = []
    for start, result in read_runs([newest, *find_older(newest)]):
        try:
            need(not isinstance(result, str), result)
            check_run(result)
            good.append(result)
        except BadForecast as problem:
            if start == newest:
                raise BadForecast(f"the newest run {iso(start)} is bad, {problem}") from None
            print(f"Older run {iso(start)} was left out, {problem}.")
    return good


def build(path=OUTPUT, force=False, now=None):
    now = now or datetime.now(timezone.utc)
    newest = find_newest(now)
    existing = saved_run(path)
    if existing and existing >= newest and not force:
        print(f"Already up to date with run {iso(existing)}. Nothing to do.")
        return
    print(f"Reading run {iso(newest)} and up to {RUNS - 1} older runs.")
    runs = collect(newest)
    data = make_forecast(runs, built=datetime.now(timezone.utc))
    size = save(data, path)
    print(f"Saved {path} from run {data['run']}. "
          f"Compared {len(runs)} of {RUNS} runs. {size / 1000:.0f} KB.")


def main(args=None):
    parser = argparse.ArgumentParser(description="Build data/latest.json.")
    parser.add_argument("--force", action="store_true",
                        help="rebuild even if the newest run is already saved")
    force = parser.parse_args(args).force
    try:
        build(OUTPUT, force)
    except Exception as problem:
        if not isinstance(problem, BadForecast):
            traceback.print_exc()
        print(f"The forecast was not updated. {problem}\nAny old file was left as it was.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
