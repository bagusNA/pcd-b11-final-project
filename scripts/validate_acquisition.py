"""Validasi akuisisi: band, grid, cloud, AOI, label, tide, attribution.

Output: results/metrics/01_acquisition_check.csv (PASS/FAIL per check).

Jalankan dari root repo:
    uv run python scripts/validate_acquisition.py

Gate ini sengaja FAIL selama label belum diisi dan tide 2016 belum tersedia;
itu gap yang tercatat, bukan check yang dilonggarkan.
"""
import csv
import glob
import json
import os

import numpy as np
import rasterio
from matplotlib.path import Path as MplPath

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENES = os.path.join(ROOT, "data", "raw", "scenes.csv")
TIDE = os.path.join(ROOT, "data", "raw", "tide.csv")
AOI = os.path.join(ROOT, "data", "aoi", "timbulsloko.geojson")
GT = os.path.join(ROOT, "data", "ground_truth")
PROC_S2 = os.path.join(ROOT, "data", "processed", "sentinel2")
PROC_LS = os.path.join(ROOT, "data", "processed", "landsat")
OUT = os.path.join(ROOT, "results", "metrics", "01_acquisition_check.csv")
S2_BANDS = ("B02", "B03", "B04", "B08", "B11", "SCL")
LS_BANDS = ("SR_B3", "SR_B5", "SR_B6", "QA_PIXEL")


def add(rows, check, ok, detail):
    rows.append({"check": check, "status": "PASS" if ok else "FAIL",
                 "detail": detail})


def read_rows(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def grid_of(path):
    with rasterio.open(path) as src:
        return src.shape, src.transform, src.crs


def check_s2(rows, r):
    day = r["datetime_utc"][:10]
    folder = os.path.join(PROC_S2, day)
    paths = {b: os.path.join(folder, f"{day}_{b}_10m.tif") for b in S2_BANDS}
    missing = [b for b, p in paths.items() if not os.path.exists(p)]
    add(rows, f"s2_bands_{day}", not missing,
        f"{len(S2_BANDS)} bands present" if not missing else f"missing {missing}")
    if missing:
        return
    grids = {b: grid_of(paths[b]) for b in S2_BANDS}
    same = len(set(grids.values())) == 1
    add(rows, f"s2_grid_{day}", same,
        f"shape/transform/CRS {'equal' if same else 'differ'}")
    with rasterio.open(paths["SCL"]) as src:
        scl = src.read(1)
    add(rows, f"s2_scl_{day}", set(np.unique(scl)) <= set(range(12)),
        f"classes {sorted(int(v) for v in np.unique(scl))}")
    maxes = {}
    for b in ("B02", "B03", "B04", "B08", "B11"):
        with rasterio.open(paths[b]) as src:
            maxes[b] = float(src.read(1).max())
    add(rows, f"s2_nonzero_{day}", all(v > 0 for v in maxes.values()),
        f"band maxima {maxes}")
    limit = 10.0 if r["role"] == "primary" else 20.0
    cloud = float(r["cloud_pct_aoi"])
    add(rows, f"s2_cloud_{day}", cloud < limit,
        f"AOI cloud {cloud:.3f}% < {limit:g}%")


def check_landsat(rows, r):
    day = r["datetime_utc"][:10]
    mission = r["scene_key"].split("_")[0]
    folder = os.path.join(PROC_LS, day)
    paths = {b: os.path.join(folder, f"{day}_{mission}_{b}_30m.tif")
             for b in LS_BANDS}
    missing = [b for b, p in paths.items() if not os.path.exists(p)]
    add(rows, f"landsat_bands_{day}", not missing,
        "4 bands present" if not missing else f"missing {missing}")
    if missing:
        return
    grids = {b: grid_of(paths[b]) for b in LS_BANDS}
    same = len(set(grids.values())) == 1
    add(rows, f"landsat_grid_{day}", same,
        f"shape/transform/CRS {'equal' if same else 'differ'}")
    with rasterio.open(paths["QA_PIXEL"]) as src:
        qa = src.read(1)
    add(rows, f"landsat_qa_{day}", qa.max() > 0,
        f"QA unique {len(np.unique(qa))} values")
    maxes = {}
    for b in ("SR_B3", "SR_B5", "SR_B6"):
        with rasterio.open(paths[b]) as src:
            maxes[b] = float(np.nanmax(src.read(1)))
    add(rows, f"landsat_nonzero_{day}", all(v > 0 for v in maxes.values()),
        f"band maxima {maxes}")
    cloud = float(r["cloud_pct_aoi"])
    add(rows, f"landsat_cloud_{day}", cloud < 20,
        f"AOI cloud {cloud:.3f}% < 20%")


def aoi_area_check(rows, scenes):
    with open(AOI, encoding="utf-8") as fh:
        area = float(json.load(fh)["features"][0]["properties"]["area_km2"])
    for r in scenes:
        day = r["datetime_utc"][:10]
        if r["mission"].startswith("Sentinel"):
            path = os.path.join(PROC_S2, day, f"{day}_SCL_10m.tif")
            px_area = 100.0
            with rasterio.open(path) as src:
                valid = src.read(1) > 0
        else:
            mission = r["scene_key"].split("_")[0]
            path = os.path.join(PROC_LS, day, f"{day}_{mission}_SR_B3_30m.tif")
            px_area = 900.0
            with rasterio.open(path) as src:
                valid = np.isfinite(src.read(1))
        measured = valid.sum() * px_area / 1e6
        ok = abs(measured - area) / area < 0.01
        add(rows, f"aoi_area_{day}", ok,
            f"valid {measured:.3f} km² vs AOI {area:.3f} km²")


def label_checks(rows):
    with open(AOI, encoding="utf-8") as fh:
        ring = json.load(fh)["features"][0]["geometry"]["coordinates"][0]
    path = MplPath(ring)
    for year in (2016, 2026):
        fc = json.load(open(os.path.join(GT, f"labels_{year}.geojson"),
                            encoding="utf-8"))
        feats = fc["features"]
        rand = [f for f in feats if f["properties"]["sample_type"] == "random"]
        add(rows, f"labels_random_{year}", len(rand) == 150,
            f"{len(rand)} random points (target 150)")
        filled = [f for f in feats if f["properties"]["label"].strip()]
        add(rows, f"labels_filled_{year}", len(filled) == len(feats),
            f"{len(filled)}/{len(feats)} points have a label")
        inside = [f for f in feats
                  if path.contains_point(f["geometry"]["coordinates"])]
        add(rows, f"labels_inside_{year}", len(inside) == len(feats),
            f"{len(inside)}/{len(feats)} inside AOI")
        counts = {}
        for f in filled:
            key = f["properties"]["label"]
            counts[key] = counts.get(key, 0) + 1
        balanced = counts.get("land", 0) >= 30 and counts.get("water", 0) >= 30
        add(rows, f"labels_balance_{year}", balanced, f"counts {counts}")


def tide_checks(rows):
    tide = read_rows(TIDE)
    missing = [r["scene_key"] for r in tide
               if r["height_m"].strip() in ("", "NA")]
    add(rows, "tide_all_scenes", not missing,
        "all heights present" if not missing else f"missing {missing}")
    for year in ("2016", "2026"):
        subset = [r for r in tide if r["scene_key"].startswith(f"S2_{year}")]
        filled = [r for r in subset if r["height_m"].strip() not in ("", "NA")]
        add(rows, f"tide_{year}", bool(subset) and len(filled) == len(subset),
            f"{len(filled)}/{len(subset)} heights present")


def attribution_checks(rows):
    required = [
        os.path.join(ROOT, "src", "plot.py"),
        os.path.join(ROOT, "scripts", "make_aoi.py"),
        os.path.join(ROOT, "scripts", "plot_export_preview.py"),
        os.path.join(ROOT, "scripts", "plot_label_points.py"),
    ]
    ok = all("add_attribution" in open(p, encoding="utf-8").read()
             for p in required)
    add(rows, "attribution_new_figures", ok,
        "new acquisition figures call add_attribution")
    old = glob.glob(os.path.join(ROOT, "results", "figures", "GroundTruth_*.png"))
    old += glob.glob(os.path.join(ROOT, "results", "figures",
                                  "Perbandingan_Enhancement_*.png"))
    add(rows, "attribution_all_figures", not old,
        "old 01-03 PNGs still need regeneration" if old else "all figures covered")


def main():
    scenes = read_rows(SCENES)
    rows = []
    add(rows, "scene_table_rows", len(scenes) == 6,
        f"{len(scenes)} rows (expected 6)")
    blanks = sum(1 for r in scenes for v in r.values() if not str(v).strip())
    add(rows, "scene_table_blank", blanks == 0, f"{blanks} blank fields")

    for r in scenes:
        if r["mission"].startswith("Sentinel"):
            check_s2(rows, r)
        else:
            check_landsat(rows, r)

    aoi_area_check(rows, scenes)
    label_checks(rows)
    tide_checks(rows)
    attribution_checks(rows)

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["check", "status", "detail"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    passed = sum(r["status"] == "PASS" for r in rows)
    print(f"tulis {os.path.relpath(OUT, ROOT)}: {passed}/{len(rows)} PASS")
    for r in rows:
        if r["status"] == "FAIL":
            print(f"  FAIL {r['check']}: {r['detail']}")


if __name__ == "__main__":
    main()
