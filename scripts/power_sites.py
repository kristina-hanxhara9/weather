# /// script
# requires-python = ">=3.12"
# dependencies = ["pyproj"]
# ///
"""Make data/power-sites.json, the map of working wind and hydro sites.

The list is the Renewable Energy Planning Database from the UK government. A new one comes out
every three months. Download the CSV by hand, then run this with the file and its month.

  uv run scripts/power_sites.py repd.csv "October 2026"

https://www.gov.uk/government/publications/renewable-energy-planning-database-quarterly-extract
"""
import csv
import json
import sys
from pathlib import Path

from pyproj import Transformer

OUTPUT = Path(__file__).resolve().parent.parent / "data" / "power-sites.json"
KINDS = {
    "Wind Onshore": "onshore",
    "Wind Offshore": "offshore",
    "Small Hydro": "hydro",
    "Large Hydro": "hydro",
    "Pumped Storage Hydroelectricity": "pumped",
}


def main(source, published):
    # Every location is on the British grid, Northern Ireland too.
    to_degrees = Transformer.from_crs(27700, 4326, always_xy=True)
    found = set()
    with open(source, encoding="cp1252", newline="") as file:
        for row in csv.DictReader(file):
            kind = KINDS.get(row["Technology Type"])
            if not kind or row["Development Status (short)"] != "Operational":
                continue
            lon, lat = to_degrees.transform(
                float(row["X-coordinate"]), float(row["Y-coordinate"])
            )
            name = " ".join(row["Site Name"].split())
            if not (49.5 < lat < 61.5 and -9 < lon < 4 and name):
                sys.exit(f"{name or 'A site with no name'} is not in the UK. Nothing was saved.")
            found.add((name, kind, round(lat, 3), round(lon, 3)))
    if len(found) < 500:
        sys.exit(f"Only {len(found)} sites were found. Nothing was saved.")
    sites = [
        json.dumps(dict(zip(("name", "kind", "lat", "lon"), site)), ensure_ascii=False)
        for site in sorted(found, key=lambda s: (s[0].lower(), s))
    ]
    OUTPUT.write_text(
        f'{{"published": {json.dumps(published)}, "sites": [\n' + ",\n".join(sites) + "\n]}\n",
        encoding="utf-8",
    )
    print(f"Saved {len(sites)} sites.")


if __name__ == "__main__":
    main(*sys.argv[1:])
