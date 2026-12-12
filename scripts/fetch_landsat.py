"""Mengunduh subset Landsat 8/9 C2 L2 dari Planetary Computer.

Diambil hanya window AOI + ~500 m, bukan seluruh scene. Nilai SR masih DN
(uint16); scale/offset C2 L2 diterapkan di scripts/clip_landsat.py.

Output: data/raw/landsat/<year>/<product-id>/
    <product-id>_SR_B3.tif, _SR_B5.tif, _SR_B6.tif, _QA_PIXEL.tif
    metadata.json

Jalankan dari root repo:
    uv run python scripts/fetch_landsat.py
"""
import json
import os
import urllib.parse
import urllib.request

import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import Window, from_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AOI_PATH = os.path.join(ROOT, "data", "aoi", "timbulsloko.geojson")
RAW_DIR = os.path.join(ROOT, "data", "raw", "landsat")
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/landsat-c2-l2"
COLLECTION = "landsat-c2-l2"
BUFFER_DEG = 0.0045  # ~500 m
ASSETS = {"green": "SR_B3", "nir08": "SR_B5", "swir16": "SR_B6",
          "qa_pixel": "QA_PIXEL"}
SCENES = {
    "LC08_L2SP_120065_20160819_02_T1": ("2016", "L8"),
    "LC09_L2SP_120065_20260620_02_T1": ("2026", "L9"),
}


def aoi_bbox():
    """BBox AOI (W, S, E, N) + buffer ~500 m."""
    with open(AOI_PATH, encoding="utf-8") as fh:
        ring = json.load(fh)["features"][0]["geometry"]["coordinates"][0]
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    return (min(xs) - BUFFER_DEG, min(ys) - BUFFER_DEG,
            max(xs) + BUFFER_DEG, max(ys) + BUFFER_DEG)


def stac_item(product_id):
    """Ambil satu item Landsat C2 L2 berdasarkan product ID."""
    params = {"collections": COLLECTION, "ids": product_id, "limit": 1}
    url = STAC + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=90) as resp:
        features = json.load(resp)["features"]
    if not features:
        raise RuntimeError(f"Produk Landsat tidak ditemukan: {product_id}")
    return features[0]


def read_window(src, bounds):
    """Window di dalam `src` yang mencakup bounds EPSG:4326."""
    b = transform_bounds("EPSG:4326", src.crs, *bounds, densify_pts=21)
    win = from_bounds(*b, transform=src.transform).round_offsets().round_lengths()
    col0 = max(0, int(win.col_off))
    row0 = max(0, int(win.row_off))
    width = min(src.width - col0, int(win.width))
    height = min(src.height - row0, int(win.height))
    return Window(col0, row0, width, height)


def save_subset(src, win, path):
    """Simpan window sebagai GeoTIFF 1 band, DN uint16, nodata 0."""
    data = src.read(1, window=win)
    prof = src.profile.copy()
    prof.update(
        count=1,
        height=data.shape[0],
        width=data.shape[1],
        transform=src.window_transform(win),
        dtype="uint16",
        nodata=0,
        compress="lzw",
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with rasterio.open(path, "w", **prof) as dst:
        dst.write(data, 1)
    return data.shape


def main():
    bounds = aoi_bbox()
    token = json.load(urllib.request.urlopen(SAS, timeout=60))["token"]
    for product_id, (year, mission) in SCENES.items():
        item = stac_item(product_id)
        props = item["properties"]
        out_dir = os.path.join(RAW_DIR, year, product_id)
        os.makedirs(out_dir, exist_ok=True)
        meta = {
            "product_id": product_id,
            "mission": mission,
            "datetime_utc": props["datetime"],
            "cloud_cover_scene": props.get("eo:cloud_cover"),
            "wrs_path": props.get("landsat:wrs_path"),
            "wrs_row": props.get("landsat:wrs_row"),
            "platform": props.get("platform"),
            "source": "Microsoft Planetary Computer, landsat-c2-l2 (USGS C2 L2)",
            "assets": {},
        }
        print(f"{product_id}  {props['datetime']}  cloud {props.get('eo:cloud_cover')}%")
        for key, name in ASSETS.items():
            asset = item["assets"][key]
            url = asset["href"] + "?" + token
            with rasterio.open(url) as src:
                win = read_window(src, bounds)
                path = os.path.join(out_dir, f"{product_id}_{name}.tif")
                shape = save_subset(src, win, path)
                if key != "qa_pixel":
                    band = asset.get("raster:bands", [{}])[0]
                    meta["assets"][name] = {
                        "href": asset["href"],
                        "scale": band.get("scale"),
                        "offset": band.get("offset"),
                        "dtype": "uint16",
                        "shape": list(shape),
                        "crs": str(src.crs),
                    }
                else:
                    meta["assets"][name] = {
                        "href": asset["href"],
                        "dtype": "uint16",
                        "shape": list(shape),
                        "crs": str(src.crs),
                    }
                print(f"  {name:8s} {src.crs} {shape} -> {os.path.relpath(path, ROOT)}")
        with open(os.path.join(out_dir, "metadata.json"), "w", encoding="utf-8") as fh:
            json.dump(meta, fh, indent=2)
            fh.write("\n")


if __name__ == "__main__":
    main()
