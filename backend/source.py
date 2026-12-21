"""Where the forecast comes from.

The newest file is read from the web and kept in memory. If that fails, the
file inside the app is used. Nothing is ever written to disk.
"""

import json
import logging
import math
import os
import threading
import time
import urllib.request
from datetime import timedelta
from pathlib import Path

from backend.rules import CONFIDENCE_ORDER, STEP_HOURS, from_iso, iso

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FILE = ROOT / "data" / "latest.json"
DEFAULT_URL = (
    "https://raw.githubusercontent.com/kristina-hanxhara9/weather/HEAD/data/latest.json"
)
KEEP_SECONDS = 600
TIMEOUT = 4  # seconds without any news from the web
TOTAL_TIMEOUT = 8  # seconds for the whole file
MAX_BYTES = 1_000_000  # a normal file is about 63 KB

log = logging.getLogger("uvicorn.error")


# Checks


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def is_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def check_steps(steps, times, numbers):
    need([s["time"] for s in steps] == times, "the times are not every 6 hours")
    for step in steps:
        need(all(is_number(step[key]) for key in numbers), "a number is missing")
        need(step["confidence"] in CONFIDENCE_ORDER, "a confidence label is unknown")


def check_shape(data):
    """Raise an error unless the rules can work on this file."""
    from_iso(data["run"])
    from_iso(data["built"])
    first = from_iso(data["uk"][0]["time"])
    need(first.hour % STEP_HOURS == 0, "the steps start at an odd hour")
    times = [
        iso(first + timedelta(hours=STEP_HOURS * i)) for i in range(len(data["uk"]))
    ]
    check_steps(data["uk"], times, ("gw", "temp_c"))
    need(data["sites"], "there are no sites")
    for site in data["sites"]:
        need(all(type(site[k]) is str for k in ("id", "name", "kind")), "a bad site")
        need(is_number(site["lat"]) and is_number(site["lon"]), "a site has no place")
        check_steps(
            site["steps"], times, ("wind", "max_near", "gale_agree", "gale_runs")
        )
    ids = [site["id"] for site in data["sites"]]
    need(len(set(ids)) == len(ids), "two sites share an id")


def parse(raw):
    data = json.loads(raw)
    check_shape(data)
    return data


# Reading


def fetch(url):
    """The raw bytes behind a web address, within the time and size limits."""
    deadline = time.monotonic() + TOTAL_TIMEOUT
    request = urllib.request.Request(url, headers={"User-Agent": "forecast-reader"})
    raw = b""
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        while chunk := response.read1(65536):
            raw += chunk
            need(len(raw) <= MAX_BYTES, "the file is too big")
            need(time.monotonic() < deadline, "the download is too slow")
    return raw


class ForecastSource:
    """Gives the newest usable forecast, or None when there is none."""

    def __init__(self, url=DEFAULT_URL, path=DEFAULT_FILE, clock=time.monotonic):
        self.url = url
        self.path = Path(path)
        self.clock = clock
        self.lock = threading.Lock()
        self.forecast = None
        self.checked = None  # when we last looked

    def get(self):
        # The lock means many visitors at once cause one download, not many.
        with self.lock:
            now = self.clock()
            if self.checked is None or now - self.checked >= KEEP_SECONDS:
                self.checked = now
                # Keep what we have if it is still the newest. A failed download
                # must never take people back to an older forecast.
                choices = (self.from_web(), self.forecast, self.from_file())
                found = [f for f in choices if f]
                # max keeps the first one, the web, when the runs are the same.
                self.forecast = max(found, key=lambda f: f["run"], default=None)
            elif self.forecast is None:
                self.forecast = self.from_file()
            return self.forecast

    def from_web(self):
        if not self.url:
            return None
        try:
            return parse(fetch(self.url))
        except Exception as problem:  # whatever went wrong, the file is next
            log.warning("The web forecast could not be used. %r", problem)
            return None

    def from_file(self):
        try:
            return parse(self.path.read_bytes())
        except Exception as problem:
            log.warning("The local forecast could not be used. %r", problem)
            return None


def source_from(env=os.environ):
    """Read the settings. Choosing a file on its own means only that file is used."""
    file = env.get("FORECAST_FILE", "").strip()
    url = env.get("FORECAST_URL", "" if file else DEFAULT_URL).strip()
    return ForecastSource(url, ROOT / file if file else DEFAULT_FILE)
