"""Where the forecast comes from. The web is always a stand in here."""

import http.server
import json
import threading
from pathlib import Path

import pytest

from backend import source

DATA = Path(__file__).resolve().parents[2] / "data"
SAMPLE = (DATA / "sample.json").read_bytes()  # run of 21 December
STORM = (DATA / "sample-storm.json").read_bytes()  # run of 25 October
DECEMBER, OCTOBER = "2026-12-21T12:00:00Z", "2026-10-25T00:00:00Z"


class Web:
    """Counts the visits and gives whatever it was told to give."""

    def __init__(self, monkeypatch):
        self.visits = 0
        self.answer = SAMPLE
        monkeypatch.setattr(source, "fetch", self.fetch)

    def fetch(self, url):
        self.visits += 1
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.fixture
def web(monkeypatch):
    return Web(monkeypatch)


class Clock:
    now = 5.0

    def __call__(self):
        return self.now


def test_the_web_copy_is_kept_for_ten_minutes(web):
    clock = Clock()
    s = source.ForecastSource("https://x", DATA / "sample-storm.json", clock)
    assert s.get()["run"] == DECEMBER
    clock.now += 599
    s.get()
    assert web.visits == 1
    clock.now += 1
    s.get()
    assert web.visits == 2


@pytest.mark.parametrize(
    "answer",
    [
        OSError("no internet"),
        TimeoutError(),
        b"",
        b"<html>Not found</html>",
        b"[]",
        b"{}",
        b"[" * 100_000,
        SAMPLE[:-500],
        SAMPLE.replace(b'"gw":11.9', b'"gw":NaN', 1),
        SAMPLE.replace(b'"gw":11.9', b'"gw":"11.9"', 1),
        SAMPLE.replace(b'"good"', b'"certain"', 1),
        SAMPLE.replace(b"2026-12-21T18:00:00Z", b"2026-12-21T19:00:00Z"),
        SAMPLE.replace(b"2026-12-21T18:00:00Z", b"2026-12-21T19:00:00Z", 1),
    ],
    ids=lambda a: repr(a)[:30],
)
def test_any_web_failure_uses_the_file_without_asking_again(web, answer):
    web.answer = answer
    clock = Clock()
    s = source.ForecastSource("https://x", DATA / "sample-storm.json", clock)
    assert [s.get()["run"] for _ in range(3)] == [OCTOBER] * 3
    assert web.visits == 1
    web.answer = SAMPLE
    clock.now += 600
    assert s.get()["run"] == DECEMBER


def test_a_later_web_failure_keeps_the_newest_forecast(web):
    web.answer = SAMPLE
    clock = Clock()
    s = source.ForecastSource("https://x", DATA / "sample-storm.json", clock)
    assert s.get()["run"] == DECEMBER
    web.answer = OSError("no internet")
    clock.now += 600
    assert s.get()["run"] == DECEMBER
    assert web.visits == 2


def test_a_newer_local_run_wins(web):
    web.answer = STORM
    assert (
        source.ForecastSource("https://x", DATA / "sample.json").get()["run"]
        == DECEMBER
    )


def test_the_web_wins_when_the_runs_are_the_same(web, tmp_path):
    changed = json.loads(SAMPLE)
    changed["built"] = "2026-12-21T23:00:00Z"
    web.answer = json.dumps(changed).encode()
    s = source.ForecastSource("https://x", DATA / "sample.json")
    assert s.get()["built"] == "2026-12-21T23:00:00Z"


def test_nothing_at_all_then_a_file_appears(web, tmp_path):
    web.answer = OSError()
    file = tmp_path / "latest.json"
    s = source.ForecastSource("https://x", file)
    assert s.get() is None
    file.write_bytes(SAMPLE)
    assert s.get()["run"] == DECEMBER
    assert web.visits == 1


def test_many_visitors_cause_one_download(web):
    s = source.ForecastSource("https://x", DATA / "sample-storm.json")
    threads = [threading.Thread(target=s.get) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert web.visits == 1


def test_settings(web):
    plain = source.source_from({})
    assert (plain.url, plain.path) == (source.DEFAULT_URL, DATA / "latest.json")
    # An empty address means the web is never asked.
    offline = source.source_from(
        {"FORECAST_URL": "", "FORECAST_FILE": "data/sample.json"}
    )
    assert offline.get()["run"] == DECEMBER
    # A file on its own is used as it is, even when the web has a newer run.
    file_only = source.source_from({"FORECAST_FILE": "data/sample-storm.json"})
    assert file_only.get()["run"] == OCTOBER
    assert web.visits == 0
    both = source.source_from(
        {"FORECAST_URL": "https://x", "FORECAST_FILE": str(DATA / "sample-storm.json")}
    )
    assert both.get()["run"] == DECEMBER


# The real download code, against a tiny server on this computer.


@pytest.fixture
def server():
    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = {"/ok": SAMPLE, "/big": b"x" * 1_000_001}.get(self.path)
            self.send_response(200 if body else 404)
            self.end_headers()
            try:
                self.wfile.write(body or b"no")
            except ConnectionError:
                pass  # the reader stopped early, as it should

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as running:
        threading.Thread(target=running.serve_forever, daemon=True).start()
        yield f"http://127.0.0.1:{running.server_port}"
        running.shutdown()


def test_the_real_download(server, monkeypatch):
    monkeypatch.setenv("no_proxy", "127.0.0.1")
    assert source.fetch(server + "/ok") == SAMPLE
    with pytest.raises(ValueError, match="too big"):
        source.fetch(server + "/big")
    with pytest.raises(OSError):
        source.fetch(server + "/missing")
    monkeypatch.setattr(source, "TOTAL_TIMEOUT", 0)
    with pytest.raises(ValueError, match="too slow"):
        source.fetch(server + "/ok")
