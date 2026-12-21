"""Every route against its example, and every way a request can go wrong."""

import ast
import json
import logging
import re
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import main, rules

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
CALM = ("sample.json", "2026-12-21T21:30:00Z")
STORMY = ("sample-storm.json", "2026-10-25T09:00:00Z")
DATA_ROUTES = ["overview", "power", "sites", "sites/hornsea", "storms", "calm"]


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture
def client():
    """Opens the app on a chosen forecast and time. Never touches the web."""

    def open_app(forecast, now):
        if isinstance(forecast, str):
            forecast = load(forecast)
        main.app.dependency_overrides = {
            main.get_forecast: lambda: forecast,
            main.get_now: lambda: rules.from_iso(now),
        }
        return TestClient(main.app, raise_server_exceptions=False)

    yield open_app
    main.app.dependency_overrides = {}


@pytest.fixture
def app(client):
    return client(*CALM)


# The contract


@pytest.mark.parametrize(
    "example, path, setup",
    [
        ("overview", "overview?limit=8", CALM),
        ("overview", "overview", CALM),
        ("power", "power", CALM),
        ("sites", "sites?limit=8", CALM),
        ("sites", "sites", CALM),
        ("site-hornsea", "sites/hornsea?limit=8", CALM),
        ("site-hornsea", "sites/hornsea", CALM),
        ("storms", "storms", CALM),
        ("calm", "calm", CALM),
        ("health", "health", CALM),
        ("overview-stormy", "overview", STORMY),
        ("storms-stormy", "storms", STORMY),
        ("calm-stormy", "calm", STORMY),
    ],
)
def test_route_equals_its_example(client, example, path, setup):
    answer = client(*setup).get(f"/api/{path}")
    assert answer.status_code == 200
    expected = load(f"api-examples/{example}.json")
    assert answer.json() == expected
    # As text too, so 8 and 8.0 or a different order would show up.
    assert json.dumps(answer.json()) == json.dumps(expected)


def test_ask_equals_its_example(app):
    answer = app.post("/api/ask", json={"question": "What is the best pizza?"})
    assert answer.status_code == 200
    assert answer.json() == load("api-examples/ask-not-understood.json")


@pytest.mark.parametrize("sample, now", [CALM, STORMY])
def test_early_hints_carry_no_numbers(client, sample, now):
    app = client(sample, now)
    hints = 0
    for site in load(sample)["sites"]:
        for day in app.get(f"/api/sites/{site['id']}").json()["days"]:
            if day["confidence"] == "hint":
                hints += 1
                assert day["wind"] is None
                assert all(step["wind"] is None for step in day["steps"])
    for day in app.get("/api/overview").json()["days"]:
        if day["confidence"] == "hint":
            numbers = [
                day["power"]["gw"],
                *(day["work"][k] for k in ("calm", "check", "windy")),
            ]
            assert numbers == [None] * 4
            headlines = [
                day[k]["headline"] for k in ("power", "work", "storms", "calm")
            ]
            assert not re.search(r"\d", " ".join(headlines))
    assert hints


def test_the_limit_changes_the_work_days(app):
    def first_day(path):
        return app.get(path).json()["days"][1]

    assert first_day("/api/sites/hornsea?limit=9.7")["status"] == "calm"
    assert first_day("/api/sites/hornsea?limit=9.6")["status"] == "check"
    assert first_day("/api/sites/hornsea?limit=5.6")["status"] == "windy"
    assert first_day("/api/overview?limit=15")["work"]["calm"] == 13
    assert app.get("/api/sites?limit=15").json()["limit"] == 15


def test_after_midnight_today_moves_on(client):
    app = client("sample.json", "2026-12-22T00:00:00Z")
    for path in ("overview", "power", "sites/hornsea"):
        days = app.get(f"/api/{path}").json()["days"]
        assert days[0]["date"] == "2026-12-22"
        assert days[-1]["date"] == "2026-12-31"  # a short day with three steps
        assert len(days) == 10
    assert app.get("/api/power").json()["days"][-1]["steps_used"] == 3


# Things that go wrong


@pytest.mark.parametrize("path", ["overview", "sites", "sites/hornsea"])
@pytest.mark.parametrize("limit", ["2.9", "15.1", "-8", "nan", "inf", "lots", ""])
def test_a_bad_limit_is_422(app, path, limit):
    answer = app.get(f"/api/{path}?limit={limit}")
    assert answer.status_code == 422
    assert answer.json() == {"detail": "Please choose a wind limit from 3 to 15 m/s."}


@pytest.mark.parametrize("limit", [3, 15])
def test_the_ends_of_the_limit_are_fine(app, limit):
    assert app.get(f"/api/overview?limit={limit}").json()["limit"] == limit
    body = {"question": "Hello", "limit": limit}
    assert app.post("/api/ask", json=body).status_code == 200


@pytest.mark.parametrize("site", ["atlantis", "HORNSEA", "..%2f..%2fetc", "%00"])
def test_an_unknown_site_is_404(app, site):
    answer = app.get(f"/api/sites/{site}")
    assert answer.status_code == 404
    if "%2f" not in site:
        assert answer.json() == {"detail": "We do not know that site."}


def test_other_mistakes_use_plain_words(app):
    assert app.get("/api/nothing").json() == {"detail": "We could not find that page."}
    wrong = app.get("/api/ask")
    assert (wrong.status_code, wrong.json()) == (
        405,
        {"detail": "That does not work here."},
    )


@pytest.mark.parametrize("path", [*DATA_ROUTES, "health"])
def test_no_forecast_is_503(client, path):
    answer = client(None, CALM[1]).get(f"/api/{path}")
    assert answer.status_code == 503
    assert answer.json() == {"detail": "We have no forecast right now."}


def test_a_very_old_forecast_is_503_but_health_still_answers(client):
    app = client("sample.json", "2027-01-20T21:27:20Z")
    for path in DATA_ROUTES:
        answer = app.get(f"/api/{path}")
        assert answer.status_code == 503
        assert answer.json() == {"detail": "We have no forecast right now."}
    health = app.get("/api/health")
    assert health.status_code == 200
    assert (health.json()["age_hours"], health.json()["stale"]) == (720.0, True)


def test_a_crash_shows_no_details(client):
    answer = client({"secret": "inside"}, CALM[1]).get("/api/power")
    assert answer.status_code == 500
    assert answer.json() == {
        "detail": "Something went wrong on our side. Please try again soon."
    }


# Ask


@pytest.mark.parametrize("length, status", [(1, 200), (300, 200), (301, 422)])
def test_question_length_is_counted_after_trimming(app, length, status):
    body = {"question": "  " + "a" * length + " \n"}
    assert app.post("/api/ask", json=body).status_code == status


@pytest.mark.parametrize(
    "body, word",
    [
        ({}, "question"),
        ({"question": ""}, "question"),
        ({"question": " \n\t "}, "question"),
        ({"question": None}, "question"),
        ({"question": 5}, "question"),
        ({"question": ["Hornsea"]}, "question"),
        ({"question": "Hi", "limit": 2.9}, "wind limit"),
        ({"question": "Hi", "limit": 15.1}, "wind limit"),
        ({"question": "Hi", "limit": "8"}, "wind limit"),
        ({"question": "Hi", "limit": True}, "wind limit"),
        ({"question": "Hi", "unit": "knots"}, "mph, kmh or ms"),
        ([], "could not read"),
    ],
)
def test_bad_questions_are_422(app, body, word):
    answer = app.post("/api/ask", json=body)
    assert answer.status_code == 422
    assert list(answer.json()) == ["detail"]
    assert word in answer.json()["detail"]


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{",
        b'{"question": "\\ud800"}',
        b'{"question": "Hi", "limit": NaN}',
    ],
)
def test_broken_bodies_are_422(app, raw):
    answer = app.post(
        "/api/ask", content=raw, headers={"content-type": "application/json"}
    )
    assert answer.status_code == 422
    assert isinstance(answer.json()["detail"], str)


def test_a_body_that_is_not_text_is_refused_in_plain_words(app):
    answer = app.post(
        "/api/ask", content=b"\xff", headers={"content-type": "application/json"}
    )
    assert answer.status_code == 400
    assert answer.json() == {"detail": "We could not read that. Please try again."}


@pytest.mark.parametrize("unit", ["mph", "kmh", "ms"])
def test_every_unit_is_accepted(app, unit):
    assert (
        app.post("/api/ask", json={"question": "Hi", "unit": unit}).status_code == 200
    )


def test_the_question_is_never_repeated_or_logged(app, caplog, capfd):
    caplog.set_level(logging.DEBUG)
    for text in ("zebra <script>", "zebra" * 100):
        assert "zebra" not in app.post("/api/ask", json={"question": text}).text
    out, err = capfd.readouterr()
    assert "zebra" not in caplog.text + out + err


# The pretend time


def test_pretend_time():
    assert rules.iso(main.fixed_time("2026-10-25T09:00:00Z")) == "2026-10-25T09:00:00Z"
    assert main.fixed_time("") is None
    with pytest.raises(ValueError, match="must look like"):
        main.fixed_time("yesterday")


# The backend stays small


def test_backend_imports_only_what_it_should():
    allowed = set(sys.stdlib_module_names) | {
        "fastapi",
        "pydantic",
        "starlette",
        "backend",
    }
    files = list((ROOT / "backend").rglob("*.py"))
    assert files
    for file in files:
        for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or "backend"]
            for name in names:
                assert name.split(".")[0] in allowed, f"{file.name} imports {name}"


def test_the_app_starts_with_the_settings_and_without_the_data_tools():
    """A fresh Python where the data tools cannot be imported, set up by env vars only."""
    code = """
import sys
for name in ("pipeline", "numpy", "h5py", "fsspec", "aiohttp", "requests"):
    sys.modules[name] = None
from backend import main, rules
print(rules.storms(main.get_forecast(), main.get_now())["storms"][0]["site_id"])
"""
    env = {
        "PATH": "",
        "PYTHONDONTWRITEBYTECODE": "1",
        "FORECAST_FILE": "data/sample-storm.json",
        "WINDWISE_NOW": STORMY[1],
    }
    done = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=env, capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "crystal-rig"


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_no_help_pages_that_load_other_websites(path):
    assert TestClient(main.app).get(path).status_code == 404
