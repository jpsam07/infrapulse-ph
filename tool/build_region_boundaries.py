# /// script
# requires-python = ">=3.11"
# dependencies = ["shapely>=2.1"]
# ///
"""Rebuild web/public/geo/ph_regions.geojson from official Philippine region boundaries.

Source: geoBoundaries PHL ADM1 (NAMRIA, PSA, and OCHA; CC BY 3.0 IGO), 2020 boundaries.
Usage: uv run --script tool/build_region_boundaries.py <geoBoundaries-PHL-ADM1_simplified.geojson>
Download link: https://www.geoboundaries.org/api/current/gbOpen/PHL/ADM1/ (simplifiedGeometryGeoJSON)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import shapely
from shapely.geometry import mapping, shape
from shapely.geometry.polygon import orient

OUT_PATH = Path(__file__).resolve().parents[1] / "web/public/geo/ph_regions.geojson"
SIMPLIFY_TOLERANCE_DEG = 0.015
MIN_ISLAND_AREA_DEG2 = 0.0015  # About 18 square kilometers

REGIONS: dict[str, tuple[str, str, str]] = {
    "PH-00": ("NCR", "National Capital Region", "Luzon"),
    "PH-01": ("Region I", "Ilocos Region", "Luzon"),
    "PH-02": ("Region II", "Cagayan Valley", "Luzon"),
    "PH-03": ("Region III", "Central Luzon", "Luzon"),
    "PH-05": ("Region V", "Bicol Region", "Luzon"),
    "PH-06": ("Region VI", "Western Visayas", "Visayas"),
    "PH-07": ("Region VII", "Central Visayas", "Visayas"),
    "PH-08": ("Region VIII", "Eastern Visayas", "Visayas"),
    "PH-09": ("Region IX", "Zamboanga Peninsula", "Mindanao"),
    "PH-10": ("Region X", "Northern Mindanao", "Mindanao"),
    "PH-11": ("Region XI", "Davao Region", "Mindanao"),
    "PH-12": ("Region XII", "SOCCSKSARGEN", "Mindanao"),
    "PH-13": ("Region XIII", "Caraga", "Mindanao"),
    "PH-14": ("BARMM", "Bangsamoro Autonomous Region in Muslim Mindanao", "Mindanao"),
    "PH-15": ("CAR", "Cordillera Administrative Region", "Luzon"),
    "PH-40": ("Region IV-A", "CALABARZON", "Luzon"),
    "PH-41": ("Region IV-B", "MIMAROPA", "Luzon"),
}


def main(source: Path) -> None:
    features = json.loads(source.read_text(encoding="utf-8"))["features"]
    codes = [f["properties"]["shapeISO"] for f in features]
    if sorted(codes) != sorted(REGIONS):
        raise SystemExit(f"Unexpected region codes: {sorted(set(codes) ^ set(REGIONS))}")

    # Coverage simplification moves shared borders once, so neighbors keep touching.
    geoms = shapely.coverage_simplify([shape(f["geometry"]) for f in features], SIMPLIFY_TOLERANCE_DEG)

    out = []
    for code, geom in sorted(zip(codes, geoms, strict=True)):
        parts = sorted(getattr(geom, "geoms", [geom]), key=lambda p: p.area, reverse=True)
        kept = [orient(p) for i, p in enumerate(parts) if i == 0 or p.area >= MIN_ISLAND_AREA_DEG2]
        coords = [
            [[[round(x, 3), round(y, 3)] for x, y in ring] for ring in mapping(p)["coordinates"]]
            for p in kept
        ]
        key, name, island_group = REGIONS[code]
        out.append(
            {
                "type": "Feature",
                "properties": {"region_key": key, "name": name, "island_group": island_group},
                "geometry": {"type": "MultiPolygon", "coordinates": coords},
            }
        )
    OUT_PATH.write_text(
        json.dumps({"type": "FeatureCollection", "features": out}, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(f"Wrote {len(out)} regions, {OUT_PATH.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
