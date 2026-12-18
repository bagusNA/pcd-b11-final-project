"""Mengunduh band B02 (biru) untuk empat scene Sentinel-2 primary/backup.

Band B02 belum ikut diekspor dari CDSE Browser. Skrip ini mengambil B02 10 m
dari Planetary Computer dan memotongnya ke grid yang sama dengan berkas
`*_B03_(Raw).tiff` di `data/raw/sentinel2/<year>/<day>/`. Nilai DN dikonversi
ke reflektansi: baseline >= 04.00 memakai BOA_ADD_OFFSET -1000.

Catatan provenance: untuk 2016, Planetary Computer hanya menyediakan baseline
N0212 sedangkan band lain berasal dari Browser N0500. B02 ini dipakai untuk
visualisasi true color, bukan untuk NDWI/MNDWI.

Output: data/raw/sentinel2/<year>/<day>/<day>-00_00_<day>-23_59_Sentinel-2_L2A_B02_(Raw).tiff

Jalankan dari root repo:
    uv run python scripts/fetch_b02.py
"""
import csv
import glob
import json
import os
import re
import urllib.parse
import urllib.request

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCENES = os.path.join(ROOT, "data", "raw", "scenes.csv")
RAW_DIR = os.path.join(ROOT, "data", "raw", "sentinel2")
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a"
COLLECTION = "sentinel-2-l2a"
BBOX = "110.489,-6.934,110.552,-6.872"
TILE = "T49MDN"


def find_item(product_id, day):
    """Cari item Planetary Computer untuk tanggal dan tile yang sama."""
    params = {
        "collections": COLLECTION,
        "bbox": BBOX,
        "datetime": f"{day}T00:00:00Z/{day}T23:59:59Z",
        "limit": 20,
    }
    url = STAC + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=90) as resp:
        items = json.load(resp)["features"]
    hits = [it for it in items if f"_{TILE}_" in it["id"]]
    if not hits:
        raise RuntimeError(f"B02 tidak ditemukan di Planetary Computer: {product_id}")
    if len(hits) > 1:
        raise RuntimeError(f"Lebih dari satu item untuk {day}/{TILE}: "
                           f"{[it['id'] for it in hits]}")
    return hits[0]


def baseline_of(product_id):
    """Kode baseline produk, mis. N0500 -> '05.00'."""
    m = re.search(r"_N(\d{4})_", product_id)
    if not m:
        return None
    code = m.group(1)
    return f"{int(code[:2]):02d}.{int(code[2:]):02d}"


def fetch_one(row, token):
    """Tulis satu band B02 pada grid mengikuti B03 raw; return ringkasan."""
    product_id = row["product_id"]
    day = row["datetime_utc"][:10]
    year = day[:4]
    folder = os.path.join(RAW_DIR, year, day)
    template = sorted(glob.glob(os.path.join(folder, "*_B03_(Raw).tiff")))[0]
    dst_path = os.path.join(
        folder, f"{day}-00_00_{day}-23_59_Sentinel-2_L2A_B02_(Raw).tiff"
    )
    if os.path.exists(dst_path):
        print(f"  lewati (sudah ada) {os.path.relpath(dst_path, ROOT)}")
        return None

    item = find_item(product_id, day)
    baseline = float(item["properties"]["s2:processing_baseline"])
    offset = 1000.0 if baseline >= 4.0 else 0.0
    href = item["assets"]["B02"]["href"] + "?" + token

    with rasterio.open(template) as ref:
        dst_transform, dst_crs = ref.transform, ref.crs
        shape, profile = ref.shape, ref.profile
        bounds = ref.bounds

    with rasterio.open(href) as src:
        win = from_bounds(
            bounds.left - 60, bounds.bottom - 60,
            bounds.right + 60, bounds.top + 60,
            transform=src.transform,
        )
        dn = src.read(1, window=win)
        src_transform, src_crs = src.window_transform(win), src.crs

    refl = np.where(dn > 0, np.maximum((dn.astype("float32") - offset) / 10000.0, 0), 0)
    b02 = np.zeros(shape, dtype="float32")
    reproject(
        refl.astype("float32"), b02,
        src_transform=src_transform, src_crs=src_crs,
        dst_transform=dst_transform, dst_crs=dst_crs,
        src_nodata=0, dst_nodata=0,
        resampling=Resampling.nearest,
    )

    out_profile = profile.copy()
    out_profile.update(count=1, dtype="float32", nodata=None)
    os.makedirs(folder, exist_ok=True)
    with rasterio.open(dst_path, "w", **out_profile) as dst:
        dst.write(b02, 1)

    expected = baseline_of(product_id)
    note = ""
    if expected and expected != f"{baseline:05.2f}":
        note = f" (beda baseline: Browser N{expected.replace('.', '')} vs PC {baseline:.2f})"
    print(f"  tulis {os.path.relpath(dst_path, ROOT)} | "
          f"PC baseline {baseline:.2f}{note} | "
          f"valid {int((b02 > 0).sum())} px, range "
          f"{b02[b02 > 0].min():.4f}-{b02[b02 > 0].max():.4f}")
    return dict(day=day, item=item["id"], baseline=baseline, offset=offset,
                expected=expected)


def main():
    with open(SCENES, encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["mission"].startswith("Sentinel")]
    if len(rows) != 4:
        raise RuntimeError(f"harus ada 4 scene Sentinel-2, ditemukan {len(rows)}")
    token = json.load(urllib.request.urlopen(SAS, timeout=60))["token"]
    for row in rows:
        print(f"{row['scene_key']} {row['role']}")
        fetch_one(row, token)


if __name__ == "__main__":
    main()
