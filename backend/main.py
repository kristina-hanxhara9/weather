"""The Windwise backend. Run it with `uv run uvicorn backend.main:app --reload`.

Settings, all optional:
  FORECAST_URL   where to read the forecast. Empty means use only the local file.
  FORECAST_FILE  another local file, such as data/sample-storm.json.
  WINDWISE_NOW   pretend it is this time, such as 2026-10-25T09:00:00Z.
"""

import os
from datetime import datetime, timezone
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend import ask, rules
from backend.source import source_from

NO_FORECAST = "We have no forecast right now."
UNKNOWN_SITE = "We do not know that site."
BAD_INPUT = {
    "limit": f"Please choose a wind limit from {rules.MIN_LIMIT} to {rules.MAX_LIMIT} m/s.",
    "question": f"Please ask a question of 1 to {ask.MAX_QUESTION} characters.",
    "unit": "Please choose mph, kmh or ms.",
}
BAD_REQUEST = "We could not read that. Please try again."
PLAIN_WORDS = {
    400: BAD_REQUEST,
    404: "We could not find that page.",
    405: "That does not work here.",
}
OUR_FAULT = "Something went wrong on our side. Please try again soon."


def fixed_time(text):
    """The pretend time from WINDWISE_NOW, or None when it is not set."""
    if not text:
        return None
    try:
        return rules.from_iso(text)
    except ValueError:
        raise ValueError(
            "WINDWISE_NOW must look like 2026-10-25T09:00:00Z, in UTC."
        ) from None


# FastAPI's own help pages load scripts from another website, so they are off.
app = FastAPI(title="Windwise", docs_url=None, redoc_url=None, openapi_url=None)
source = source_from(os.environ)
pretend_now = fixed_time(os.environ.get("WINDWISE_NOW", "").strip())


# What each route needs. Tests swap these two for their own.


def get_now():
    return pretend_now or datetime.now(timezone.utc)


def get_forecast():
    return source.get()


Now = Annotated[datetime, Depends(get_now)]


def any_forecast(forecast: Annotated[dict | None, Depends(get_forecast)]):
    if forecast is None:
        raise HTTPException(503, NO_FORECAST)
    return forecast


def current_forecast(forecast: Annotated[dict, Depends(any_forecast)], now: Now):
    """A forecast that still has a day to show."""
    if not rules.shown_dates(forecast, now):
        raise HTTPException(503, NO_FORECAST)
    return forecast


Forecast = Annotated[dict, Depends(current_forecast)]
Limit = Annotated[
    float, Query(ge=rules.MIN_LIMIT, le=rules.MAX_LIMIT, allow_inf_nan=False)
]


# Routes


@app.get("/api/overview")
def overview(forecast: Forecast, now: Now, limit: Limit = rules.DEFAULT_LIMIT):
    return rules.overview(forecast, now, limit)


@app.get("/api/power")
def power(forecast: Forecast, now: Now):
    return rules.power(forecast, now)


@app.get("/api/sites")
def sites(forecast: Forecast, now: Now, limit: Limit = rules.DEFAULT_LIMIT):
    return rules.sites(forecast, now, limit)


@app.get("/api/sites/{site_id}")
def one_site(
    site_id: str, forecast: Forecast, now: Now, limit: Limit = rules.DEFAULT_LIMIT
):
    answer = rules.one_site(forecast, now, site_id, limit)
    if answer is None:
        raise HTTPException(404, UNKNOWN_SITE)
    return answer


@app.get("/api/storms")
def storms(forecast: Forecast, now: Now):
    return rules.storms(forecast, now)


@app.get("/api/calm")
def calm(forecast: Forecast, now: Now):
    return rules.calm(forecast, now)


@app.post("/api/ask")
def ask_question(question: ask.Question, forecast: Forecast, now: Now):
    return ask.answer(forecast, now, question)


@app.get("/api/health")
def health(forecast: Annotated[dict, Depends(any_forecast)], now: Now):
    return rules.health(forecast, now)


# Errors in plain words. None of them repeat what the person sent.


@app.exception_handler(RequestValidationError)
def bad_input(request, problem):
    fields = [str(error["loc"][-1]) for error in problem.errors()]
    known = [BAD_INPUT[field] for field in fields if field in BAD_INPUT]
    return JSONResponse({"detail": known[0] if known else BAD_REQUEST}, 422)


@app.exception_handler(StarletteHTTPException)
def refused(request, problem):
    detail = problem.detail
    if detail not in (NO_FORECAST, UNKNOWN_SITE):  # not one of our own messages
        detail = PLAIN_WORDS.get(problem.status_code, BAD_REQUEST)
    return JSONResponse({"detail": detail}, problem.status_code, problem.headers)


@app.exception_handler(Exception)
def our_fault(request, problem):
    return JSONResponse({"detail": OUR_FAULT}, 500)
