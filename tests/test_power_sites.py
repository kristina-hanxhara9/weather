"""The map of power sites. It holds places only, never a forecast or another number."""
import json
from collections import Counter
from pathlib import Path

DATA = json.loads(
    (Path(__file__).parent.parent / "data" / "power-sites.json").read_text(encoding="utf-8")
)
SITES = DATA["sites"]


def test_shape():
    assert set(DATA) == {"published", "sites"}
    assert all(set(s) == {"name", "kind", "lat", "lon"} for s in SITES)
    assert {s["kind"] for s in SITES} == {"onshore", "offshore", "hydro", "pumped"}


def test_places_are_in_the_uk_and_listed_once():
    assert all(s["name"] and 49.5 < s["lat"] < 61.5 and -9 < s["lon"] < 4 for s in SITES)
    assert max(Counter(tuple(s.values()) for s in SITES).values()) == 1


def test_well_known_places():
    """Public locations, so a wrong grid or swapped columns cannot slip through."""
    at = {s["name"]: (s["lat"], s["lon"]) for s in SITES}
    for name, lat, lon in [
        ("Whitelee", 55.68, -4.28),
        ("Dinorwig", 53.12, -4.11),
        ("London Array Phase 1", 51.62, 1.50),
        ("Slieve Kirk (formerly Altahullion Phase III & Glenconway 2)", 54.94, -7.17),
    ]:
        assert abs(at[name][0] - lat) < 0.1 and abs(at[name][1] - lon) < 0.15, name
