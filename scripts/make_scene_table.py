"""Membuat tabel scene dan statistik awan/shadow di dalam AOI.

Output:
    data/raw/scenes.csv
    results/metrics/01_scene_table.csv

S2 cloud %: (SCL 8/9/10) / valid. Cloud+shadow: tambah SCL 3.
Landsat cloud %: QA_PIXEL bit 1-3. Cloud+shadow: tambah bit 4.
Valid = di dalam AOI (S2: SCL > 0; Landsat: SR finite).

Jalankan dari root repo:
    uv run python scripts/make_scene_table.py
"""
import csv
import glob
import json
import os

import numpy as np
import rasterio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = os.path.join(ROOT, "data", "raw", "scenes_candidates.csv")
PROC_S2 = os.path.join(ROOT, "data", "processed", "sentinel2")
PROC_LS = os.path.join(ROOT, "data", "processed", "landsat")
OUT_RAW = os.path.join(ROOT, "data", "raw", "scenes.csv")
OUT_MET = os.path.join(ROOT, "results", "metrics", "01_scene_table.csv")
DOWNLOAD_DATE = "2026-12-12"

FIELDS = [
    "scene_key", "mission", "product_id", "datetime_utc", "level",
    "tile_path_row", "cloud_pct_aoi", "cloud_shadow_pct_aoi", "bands",
    "native_res_m", "crs", "source", "download_date", "role", "notes",
]


def read_band(path):
    """Baca satu band dari GeoTIFF."""
    with rasterio.open(path) as src:
        return src.read(1)


def mission_name(product_id):
    """Nama misi dari product ID (S2A/S2B/S2C, LC08/LC09)."""
    if product_id.startswith("S2"):
        return f"Sentinel-2{product_id[2].upper()}"
    if product_id.startswith("LC0"):
        return f"Landsat-{product_id[3]}"
    raise ValueError(f"product ID tidak dikenal: {product_id}")


def s2_rows():
    """Baris untuk empat scene Sentinel-2 primary/backup."""
    with open(CANDIDATES, encoding="utf-8") as fh:
        candidates = [r for r in csv.DictReader(fh)
                      if r["role"] in ("primary", "backup")]
    rows = []
    for r in candidates:
        day = r["datetime_utc"][:10]
        folder = os.path.join(PROC_S2, day)
        files = [os.path.join(folder, f"{day}_{b}_10m.tif")
                 for b in ("B02", "B03", "B04", "B08", "B11", "SCL")]
        missing = [f for f in files if not os.path.exists(f)]
        if missing:
            raise FileNotFoundError(f"file S2 tidak lengkap untuk {day}: {missing}")
        scl = read_band(files[-1])
        valid = scl > 0
        cloud = np.isin(scl, [8, 9, 10]) & valid
        shadow = (scl == 3) & valid
        cloud_pct = 100 * cloud.sum() / valid.sum()
        cloud_shadow_pct = 100 * (cloud | shadow).sum() / valid.sum()
        b02_note = ("B02 PC N0212 (beda baseline dari Browser N0500), "
                    "visualisasi true color"
                    if day.startswith("2016")
                    else "B02 PC N0512, visualisasi true color")
        notes = ("Browser 10 m, no stretch; B11/SCL native 20 m resampled to 10 m; "
                 f"{b02_note}; "
                 f"scene cloud {r['cloud_cover_scene']}%; "
                 f"SCL baseline {'N0212' if day.startswith('2016') else 'N0512'}")
        if r["role"] == "backup" and r["cloud_ok"].lower() == "false":
            notes += "; backup exception (scene cloud >20%)"
        rows.append({
            "scene_key": r["scene_key"],
            "mission": mission_name(r["product_id"]),
            "product_id": r["product_id"],
            "datetime_utc": r["datetime_utc"],
            "level": "L2A",
            "tile_path_row": r["tile"],
            "cloud_pct_aoi": round(float(cloud_pct), 3),
            "cloud_shadow_pct_aoi": round(float(cloud_shadow_pct), 3),
            "bands": "B02,B03,B04,B08,B11,SCL",
            "native_res_m": 10,
            "crs": "EPSG:32749",
            "source": "CDSE Browser (B03/B04/B08/B11) + Planetary Computer (SCL, B02)",
            "download_date": DOWNLOAD_DATE,
            "role": r["role"],
            "notes": notes,
        })
    return rows


def landsat_rows():
    """Baris untuk dua scene Landsat C2 L2."""
    rows = []
    for meta_path in sorted(glob.glob(os.path.join(PROC_LS, "*", "metadata.json"))):
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
        day = meta["datetime_utc"][:10]
        mission = meta["mission"]
        folder = os.path.dirname(meta_path)
        files = {
            "SR_B3": os.path.join(folder, f"{day}_{mission}_SR_B3_30m.tif"),
            "SR_B5": os.path.join(folder, f"{day}_{mission}_SR_B5_30m.tif"),
            "SR_B6": os.path.join(folder, f"{day}_{mission}_SR_B6_30m.tif"),
            "QA_PIXEL": os.path.join(folder, f"{day}_{mission}_QA_PIXEL_30m.tif"),
        }
        missing = [f for f in files.values() if not os.path.exists(f)]
        if missing:
            raise FileNotFoundError(f"file Landsat tidak lengkap untuk {day}: {missing}")
        qa = read_band(files["QA_PIXEL"])
        sr = read_band(files["SR_B3"])
        valid = np.isfinite(sr)
        cloud = ((qa & 0b1110) != 0) & valid
        shadow = ((qa & 0b10000) != 0) & valid
        cloud_pct = 100 * cloud.sum() / valid.sum()
        cloud_shadow_pct = 100 * (cloud | shadow).sum() / valid.sum()
        rows.append({
            "scene_key": f"{mission}_{day}",
            "mission": mission_name(meta["product_id"]),
            "product_id": meta["product_id"],
            "datetime_utc": meta["datetime_utc"],
            "level": "C2 L2",
            "tile_path_row": (f"{int(meta['wrs_path']):03d}/"
                              f"{int(meta['wrs_row']):03d}"),
            "cloud_pct_aoi": round(float(cloud_pct), 3),
            "cloud_shadow_pct_aoi": round(float(cloud_shadow_pct), 3),
            "bands": "SR_B3,SR_B5,SR_B6,QA_PIXEL",
            "native_res_m": 30,
            "crs": "EPSG:32749",
            "source": "Planetary Computer (USGS C2 L2 Tier 1)",
            "download_date": DOWNLOAD_DATE,
            "role": "landsat",
            "notes": (f"scene cloud {meta['cloud_cover_scene']:.1f}%; "
                      "SR scale 0.0000275, offset -0.2; native EPSG:32649 "
                      "reprojected to EPSG:32749; QA_PIXEL bits 1-4"),
        })
    return rows


def main():
    rows = s2_rows() + landsat_rows()
    rows.sort(key=lambda r: (r["datetime_utc"], r["role"]))
    for path in (OUT_RAW, OUT_MET):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(f"tulis {os.path.relpath(path, ROOT)} ({len(rows)} baris)")
    for r in rows:
        print(f"  {r['scene_key']:14s} {r['role']:8s} cloud {r['cloud_pct_aoi']:6.3f}%  "
              f"cloud+shadow {r['cloud_shadow_pct_aoi']:6.3f}%")


if __name__ == "__main__":
    main()
