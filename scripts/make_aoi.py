"""Membuat AOI GeoJSON dari footprint valid citra Sentinel-2 2016 dan 2026.

AOI = irisan piksel valid (semua band > 0) kedua tanggal, di-inset 3 px agar
tepi citra tidak terpakai, lalu disederhanakan dengan cv2.approxPolyDP.
Output: data/aoi/timbulsloko.geojson, data/aoi/timbulsloko_utm49s.geojson,
dan results/figures/01_aoi.png.

Jalankan dari root repo:
    uv run python scripts/make_aoi.py
"""
import json
import os
import sys
from datetime import datetime, timezone

import cv2
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.warp import transform as warp_transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from edge_detection import interior_zone  # noqa: E402
from plot import add_attribution  # noqa: E402
from water_index import load_bands, stretch  # noqa: E402

RAW_DIR = os.path.join(ROOT, "data", "raw", "sentinel2")
AOI_DIR = os.path.join(ROOT, "data", "aoi")
FIG_DIR = os.path.join(ROOT, "results", "figures")
YEARS = (2016, 2026)
DATES = {2016: "2016-08-12", 2026: "2026-06-26"}
INSET_PX = 3
EPSILON_PX = 2.0
ANALYSIS_CRS = "EPSG:32749"
NAME = "Timbulsloko AOI"
METHOD = (
    "intersection of valid masks (all bands > 0) of both dates, "
    f"interior_zone margin {INSET_PX} px, largest contour, "
    f"cv2.approxPolyDP epsilon {EPSILON_PX:g} px"
)


def common_valid():
    """Return (bands, valid, profile) dengan valid = irisan kedua tanggal."""
    data = {}
    for year in YEARS:
        bands, valid, profile = load_bands(
            RAW_DIR, year, bands=("B03", "B04", "B08", "B11")
        )
        data[year] = (bands, valid, profile)
    valid = data[YEARS[0]][1] & data[YEARS[1]][1]
    return data[YEARS[0]][0], valid, data[YEARS[0]][2]


def aoi_ring(valid, transform):
    """Poligon AOI (lon, lat) dari kontur terbesar zona interior."""
    zone = interior_zone(valid, margin=INSET_PX)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(
        zone.astype("uint8"), connectivity=8
    )
    largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    mask = (labels == largest).astype("uint8")
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    contour = max(contours, key=cv2.contourArea)
    approx = cv2.approxPolyDP(contour, EPSILON_PX, True)[:, 0, :]
    xs, ys = rasterio.transform.xy(
        transform, approx[:, 1], approx[:, 0], offset="center"
    )
    return [(float(x), float(y)) for x, y in zip(xs, ys)]


def to_crs(ring, dst_crs):
    """Transformasi ring (lon, lat) ke CRS tujuan, return list (x, y)."""
    xs, ys = warp_transform("EPSG:4326", dst_crs, [p[0] for p in ring], [p[1] for p in ring])
    return [(float(x), float(y)) for x, y in zip(xs, ys)]


def area_km2(ring_utm):
    """Luas poligon (shoelace) dalam km²."""
    x = np.array([p[0] for p in ring_utm])
    y = np.array([p[1] for p in ring_utm])
    return float(0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) / 1e6)


def write_geojson(path, ring, area, epsg):
    """Tulis satu Polygon tanpa lubang (ring ditutup) ke GeoJSON."""
    closed = list(ring) + [ring[0]]
    feature = {
        "type": "Feature",
        "properties": {
            "name": NAME,
            "method": METHOD,
            "source_scenes": [DATES[y] for y in YEARS],
            "inset_px": INSET_PX,
            "area_km2": round(area, 3),
            "created_by": "opencode agent",
            "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        },
        "geometry": {"type": "Polygon", "coordinates": [closed]},
    }
    crs = {"type": "name", "properties": {"name": f"urn:ogc:def:crs:EPSG::{epsg}"}}
    fc = {"type": "FeatureCollection", "crs": crs, "features": [feature]}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(fc, fh, indent=2)
        fh.write("\n")
    print(f"  tulis {os.path.relpath(path, ROOT)}")


def check_inside(ring, valid, transform):
    """Pastikan seluruh piksel yang tersentuh poligon berada di dalam valid."""
    geom = [({"type": "Polygon", "coordinates": [ring]}, 1)]
    touched = rasterize(
        geom, out_shape=valid.shape, transform=transform, fill=0, all_touched=True
    ).astype(bool)
    outside = int((touched & ~valid).sum())
    print(f"  piksel tersentuh {int(touched.sum())}, di luar valid {outside}")
    assert outside == 0, "AOI keluar dari footprint valid"


def plot_aoi(bands, valid, ring, area, transform):
    """Plot AOI di atas komposit B04/B03/B08 Sentinel-2 2016."""
    rgb = np.dstack([stretch(bands[b], valid) for b in ("B04", "B03", "B08")])
    rgb[~valid] = np.nan
    left, top = transform.c, transform.f
    right = left + transform.a * valid.shape[1]
    bottom = top + transform.e * valid.shape[0]

    fig, ax = plt.subplots(figsize=(7.2, 7.2), layout="constrained")
    ax.imshow(rgb, extent=(left, right, bottom, top))
    xs = [p[0] for p in ring] + [ring[0][0]]
    ys = [p[1] for p in ring] + [ring[0][1]]
    ax.plot(xs, ys, color="#ffd166", linewidth=1.8,
            label=f"AOI ({area:.2f} km²)")
    ax.set_title("AOI Penelitian: Pantai Timbulsloko, Demak\n"
                 "Sentinel-2 L2A, komposit B04/B03/B08, 12 Agustus 2016",
                 fontsize=11, loc="left")
    ax.set_xlabel("Bujur (°)")
    ax.set_ylabel("Lintang (°)")
    ax.set_aspect("equal")
    ax.legend(loc="upper right", fontsize=8, framealpha=0.9)
    add_attribution(fig, ["sentinel2"])
    path = os.path.join(FIG_DIR, "01_aoi.png")
    os.makedirs(FIG_DIR, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f"  tulis {os.path.relpath(path, ROOT)}")


def main():
    bands, valid, profile = common_valid()
    transform = profile["transform"]
    ring = aoi_ring(valid, transform)
    ring_utm = to_crs(ring, ANALYSIS_CRS)
    area = area_km2(ring_utm)

    print(f"AOI: {len(ring)} verteks, luas {area:.3f} km² "
          f"(raster valid 2016/2026 = {valid.mean():.1%})")
    check_inside(ring, valid, transform)
    assert len(ring) >= 3, "kontur AOI tidak valid"

    write_geojson(os.path.join(AOI_DIR, "timbulsloko.geojson"), ring, area, 4326)
    write_geojson(os.path.join(AOI_DIR, "timbulsloko_utm49s.geojson"),
                  ring_utm, area, 32749)
    plot_aoi(bands, valid, ring, area, transform)


if __name__ == "__main__":
    main()
