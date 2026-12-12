"""Membuat titik label acak untuk evaluasi segmentasi air/darat.

150 titik per epoch di dalam AOI, hanya pada piksel valid dan bebas awan/bayangan
(SCL bukan 1, 3, 8, 9, 10). Sampling dilakukan pada grid 10 m EPSG:32749,
disimpan sebagai GeoJSON EPSG:4326 dengan seed 42.

Output:
    data/ground_truth/labels_2016.geojson
    data/ground_truth/labels_2026.geojson
    data/ground_truth/label_points.csv

Jalankan dari root repo:
    uv run python scripts/make_label_points.py
"""
import csv
import json
import os

import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC_DIR = os.path.join(ROOT, "data", "processed", "sentinel2")
GT_DIR = os.path.join(ROOT, "data", "ground_truth")
SCENES = {2016: "2016-08-12", 2026: "2026-06-26"}
N_POINTS = 150
MIN_LAND = 30
SEED = 42
EXCLUDE_SCL = (1, 3, 8, 9, 10)  # saturated, shadow, cloud classes
LAND_SCL = (4, 5)  # vegetation, not vegetated


def eligible_mask(scl):
    """Piksel yang layak dilabeli: valid, bukan awan/bayangan/saturated."""
    return (scl > 0) & ~np.isin(scl, EXCLUDE_SCL)


def features(rows, cols, scl, transform, crs, year, day, start_id, sample_type):
    """Bangun fitur GeoJSON dari baris/kolom piksel."""
    xs, ys = rasterio.transform.xy(transform, rows, cols, offset="center")
    lons, lats = warp_transform(crs, "EPSG:4326", xs, ys)
    points = []
    for i, (row, col, x, y, lon, lat) in enumerate(
            zip(rows, cols, xs, ys, lons, lats), start=start_id):
        points.append({
            "type": "Feature",
            "properties": {
                "point_id": f"{year}_{i:03d}",
                "epoch": year,
                "sample_type": sample_type,
                "label": "",
                "confidence": "",
                "source_image": f"S2_{day}",
                "labeler": "",
                "date_labeled": "",
                "notes": "",
                "scl_class": int(scl[row, col]),
                "utm_e": round(float(x), 1),
                "utm_n": round(float(y), 1),
            },
            "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]},
        })
    return points


def make_points(year, day):
    """Return list fitur GeoJSON untuk satu epoch (random + supplement land)."""
    path = os.path.join(PROC_DIR, day, f"{day}_SCL_10m.tif")
    with rasterio.open(path) as src:
        scl = src.read(1)
        transform = src.transform
        crs = src.crs
    mask = eligible_mask(scl)
    idx = np.argwhere(mask)
    if len(idx) < N_POINTS:
        raise RuntimeError(f"{day}: hanya {len(idx)} piksel layak, butuh {N_POINTS}")

    rng = np.random.default_rng(SEED)
    chosen = rng.choice(len(idx), N_POINTS, replace=False)
    rows, cols = idx[chosen, 0], idx[chosen, 1]
    order = np.lexsort((cols, rows))  # urut utara-selatan agar mudah dilabeli
    rows, cols = rows[order], cols[order]
    points = features(rows, cols, scl, transform, crs, year, day, 1, "random")

    land_count = sum(p["properties"]["scl_class"] in LAND_SCL for p in points)
    need = max(0, MIN_LAND - land_count)
    if need:
        selected = np.zeros_like(mask)
        selected[rows, cols] = True
        land_idx = np.argwhere(np.isin(scl, LAND_SCL) & mask & ~selected)
        rng2 = np.random.default_rng(SEED + 1)
        chosen2 = rng2.choice(len(land_idx), need, replace=False)
        rows2, cols2 = land_idx[chosen2, 0], land_idx[chosen2, 1]
        order2 = np.lexsort((cols2, rows2))
        rows2, cols2 = rows2[order2], cols2[order2]
        points += features(rows2, cols2, scl, transform, crs, year, day,
                           N_POINTS + 1, "targeted_land")
    print(f"{day}: {len(idx)} piksel layak, {len(points)} titik "
          f"(random {N_POINTS}, land acak {land_count}, supplement {need})")
    return points


def write_geojson(path, points, name):
    """Tulis FeatureCollection GeoJSON (WGS84)."""
    fc = {"type": "FeatureCollection", "name": name, "features": points}
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(fc, fh, indent=2)
        fh.write("\n")
    print(f"tulis {os.path.relpath(path, ROOT)}")


def write_csv(path, points):
    """Tulis CSV gabungan untuk pemeriksaan cepat."""
    cols = ["point_id", "epoch", "sample_type", "label", "confidence",
            "source_image", "labeler", "date_labeled", "notes", "scl_class",
            "utm_e", "utm_n", "lon", "lat"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols, lineterminator="\n")
        writer.writeheader()
        for p in points:
            row = dict(p["properties"])
            row["lon"], row["lat"] = p["geometry"]["coordinates"]
            writer.writerow({k: row.get(k, "") for k in cols})
    print(f"tulis {os.path.relpath(path, ROOT)}")


def main():
    all_points = []
    for year, day in SCENES.items():
        points = make_points(year, day)
        write_geojson(os.path.join(GT_DIR, f"labels_{year}.geojson"), points,
                      f"labels_{year}")
        all_points += points
    write_csv(os.path.join(GT_DIR, "label_points.csv"), all_points)


if __name__ == "__main__":
    main()
