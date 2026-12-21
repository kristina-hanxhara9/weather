import time
from datetime import datetime, timedelta, timezone

import fsspec
import h5py
import numpy as np
import requests

BUCKET = "https://noaa-oar-mlwp-data.s3.amazonaws.com"
LAT = slice(116, 162)   # 61.0 N down to 49.75 N
WEST = 1396             # 349 E, which is 11 W
EAST = 16               # up to 3.75 E

# name: (lat, lon, MW used as a weight, kind)
SITES = {
    "Hornsea": (53.90, 1.75, 2604, "offshore"),
    "Triton Knoll": (53.50, 0.80, 857, "offshore"),
    "East Anglia ONE": (52.23, 2.49, 714, "offshore"),
    "London Array": (51.63, 1.50, 630, "offshore"),
    "Walney": (54.05, -3.60, 1026, "offshore"),
    "Gwynt y Mor": (53.45, -3.58, 576, "offshore"),
    "Moray East": (58.17, -2.70, 950, "offshore"),
    "Neart na Gaoithe": (56.27, -2.32, 448, "offshore"),
    "Rampion": (50.67, -0.27, 400, "offshore"),
    "Whitelee": (55.68, -4.23, 539, "onshore"),
    "Crystal Rig": (55.90, -2.50, 200, "onshore"),
    "Kilgallioch": (55.07, -4.83, 239, "onshore"),
    "Pen y Cymoedd": (51.70, -3.60, 228, "onshore"),
}

# Fitted in the test described in section 3. Do not tune by eye.
WIND_FACTOR = {"offshore": 1.2, "onshore": 2.4}
GW = {"offshore": 13.031, "onshore": 4.057, "constant": 0.829}


def url_for(run):
    return (f"{BUCKET}/AURO_v100_GFS/{run:%Y}/{run:%m%d}/"
            f"AURO_v100_GFS_{run:%Y%m%d%H}_f000_f240_06.nc")


def is_published(run, tries=3):
    """Ask only for the file's headers, which is quick and downloads nothing."""
    for attempt in range(tries):
        try:
            answer = requests.head(url_for(run), timeout=30)
            if answer.status_code == 404:
                return False
            answer.raise_for_status()
            return True
        except requests.RequestException:
            if attempt == tries - 1:
                raise
            time.sleep(3)


def uk(field, first=0):
    """Read the UK box for each time step from `first` on. It crosses 0 longitude."""
    steps = []
    for i in range(first, field.shape[0]):
        row = field[i, LAT, :]
        steps.append(np.concatenate([row[:, WEST:], row[:, :EAST]], axis=1))
    return np.stack(steps)


def read_run(run, tries=3, since=None, temperature=True):
    """Read one run. `since` skips earlier steps, to save time on older runs."""
    for attempt in range(tries):
        try:
            opened = fsspec.open(url_for(run), block_size=2**21,
                                 cache_type="readahead").open()
            with opened as remote, h5py.File(remote, "r") as f:
                times = [datetime.fromtimestamp(int(t), timezone.utc)
                         for t in f["time"][:]]
                first = sum(t < since for t in times) if since else 0
                if first == len(times):
                    raise ValueError("the run has no steps in the wanted period")
                data = {
                    "run": run,
                    "time": times[first:],
                    "wind": np.hypot(uk(f["u10"], first), uk(f["v10"], first)),
                }
                if temperature:
                    data["temp_c"] = uk(f["t2"], first) - 273.15
                return data
        except FileNotFoundError:
            return None          # this run is not published yet
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(3)


def run_times(count, now=None):
    """Start times of the last few runs, newest first. Some may not be out yet."""
    now = now or datetime.now(timezone.utc)
    newest = now.replace(hour=12 if now.hour >= 12 else 0,
                         minute=0, second=0, microsecond=0)
    return [newest - timedelta(hours=12 * i) for i in range(count)]


def latest_runs(count=4, now=None):
    """Newest first. Several runs let us see if forecasts agree."""
    found = []
    for run in run_times(count + 4, now):
        data = read_run(run)
        if data:
            found.append(data)
        if len(found) == count:
            break
    return found


def at(grid, lat, lon):
    """Value at one place, blended from the four nearest grid points."""
    y, x = (61 - lat) / 0.25, (lon + 11) / 0.25
    i, j = int(y), int(x)
    p, q = y - i, x - j
    return ((1 - p) * (1 - q) * grid[:, i, j] + (1 - p) * q * grid[:, i, j + 1]
            + p * (1 - q) * grid[:, i + 1, j] + p * q * grid[:, i + 1, j + 1])


def turbine_output(wind):
    """Share of full power, 0 to 1. Turbines stop in very strong wind."""
    share = np.clip((wind**3 - 27) / (12**3 - 27), 0, 1)
    return np.where(wind >= 27, 0, share)


def uk_wind_power_gw(wind_grid):
    total = np.full(wind_grid.shape[0], GW["constant"])
    for kind in ("offshore", "onshore"):
        group = [s for s in SITES.values() if s[3] == kind]
        weight = sum(s[2] for s in group)
        share = sum(turbine_output(at(wind_grid, s[0], s[1]) * WIND_FACTOR[kind]) * s[2]
                    for s in group) / weight
        total += GW[kind] * share
    return total


if __name__ == "__main__":
    runs = latest_runs(1)
    newest = runs[0]
    power = uk_wind_power_gw(newest["wind"])
    print("Run", newest["run"])
    for when, gw in list(zip(newest["time"], power))[:9]:
        print(when.strftime("%a %d %b %H:%M"), f"{gw:.1f} GW")
