from datetime import datetime, timedelta, timezone

import h5py
import numpy as np
import pytest

from pipeline import forecast
from pipeline.forecast import GW, SITES, at, turbine_output, uk, uk_wind_power_gw

START = datetime(2026, 12, 21, 12, tzinfo=timezone.utc)
UK_LATS = 61 - 0.25 * np.arange(46)
UK_LONS = -11 + 0.25 * np.arange(60)


@pytest.fixture
def world():
    """Whole world maps of latitude and of longitude, laid out like the real files."""
    lats = np.linspace(90, -90, 721, dtype="f4")
    lons = np.arange(1440, dtype="f4") * 0.25
    return np.meshgrid(lats, lons, indexing="ij")


def test_uk_box_joins_across_zero_longitude(world):
    lats, lons = world
    box = uk(np.stack([lats, lons]))
    assert box.shape == (2, 46, 60)
    np.testing.assert_allclose(box[0], np.repeat(UK_LATS[:, None], 60, axis=1))
    west_is_negative = np.where(box[1] > 180, box[1] - 360, box[1])
    np.testing.assert_allclose(west_is_negative, np.tile(UK_LONS, (46, 1)))


def test_read_run_from_a_small_file(world, tmp_path, monkeypatch):
    lats, lons = world
    path = tmp_path / "run.nc"
    with h5py.File(path, "w") as f:
        f["time"] = [int(START.timestamp()) + 21600 * i for i in range(3)]
        for name, field in (("u10", lats * 0 + 3), ("v10", lats * 0 + 4), ("t2", lats + 273.15)):
            f[name] = np.stack([field, field, field + 1])
    monkeypatch.setattr(forecast, "url_for", lambda run: str(path))

    full = forecast.read_run(START)
    assert full["time"] == [START + timedelta(hours=6 * i) for i in range(3)]
    np.testing.assert_allclose(full["wind"][0], 5)
    np.testing.assert_allclose(full["temp_c"][0][:, 0], UK_LATS, atol=1e-3)

    late = forecast.read_run(START, since=START + timedelta(hours=12), temperature=False)
    assert late["time"] == full["time"][2:]
    np.testing.assert_array_equal(late["wind"], full["wind"][2:])
    assert "temp_c" not in late


def test_at_blends_the_four_nearest_points():
    lat_map, lon_map = np.meshgrid(UK_LATS, UK_LONS, indexing="ij")
    for lat, lon, _, _ in SITES.values():
        assert at(lat_map[None], lat, lon)[0] == pytest.approx(lat)
        assert at(lon_map[None], lat, lon)[0] == pytest.approx(lon)


def test_at_on_a_grid_point_uses_only_that_point():
    grid = np.zeros((1, 46, 60))
    grid[0, 30, 50] = 9.0
    assert at(grid, 61 - 30 * 0.25, -11 + 50 * 0.25)[0] == 9.0


def test_turbine_curve():
    wind = np.array([0, 3, 8, 12, 20, 26.9, 27, 40])
    expected = [0, 0, (512 - 27) / (1728 - 27), 1, 1, 1, 0, 0]
    np.testing.assert_allclose(turbine_output(wind), expected)


def test_uk_power_stays_within_its_limits():
    def power(wind):
        return uk_wind_power_gw(np.full((1, 46, 60), float(wind)))[0]

    assert power(0) == pytest.approx(GW["constant"])
    assert power(10) == pytest.approx(sum(GW.values()))
    assert power(40) == pytest.approx(GW["constant"])
    levels = [power(w) for w in np.arange(0, 40, 0.5)]
    assert 0 <= min(levels) and max(levels) <= 18


@pytest.mark.parametrize("hour, first", [(0, 0), (11, 0), (12, 12), (23, 12)])
def test_run_times_go_back_12_hours_at_a_time(hour, first):
    now = datetime(2026, 12, 21, hour, 30, tzinfo=timezone.utc)
    times = forecast.run_times(3, now)
    assert times[0] == datetime(2026, 12, 21, first, tzinfo=timezone.utc)
    assert times[0] - times[2] == timedelta(hours=24)


@pytest.mark.network
def test_a_recent_run_is_published():
    recent = forecast.run_times(8)
    assert any(forecast.is_published(run) for run in recent)
    assert not forecast.is_published(recent[0] + timedelta(days=2))
