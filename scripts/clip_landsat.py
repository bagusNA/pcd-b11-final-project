"""Clip subset Landsat C2 L2 ke AOI, reproject ke EPSG:32749, terapkan skala SR.

Input : data/raw/landsat/<year>/<product-id>/ (SR_B3, SR_B5, SR_B6, QA_PIXEL)
Output: data/processed/landsat/<date>/<date>_<L8|L9>_<band>_30m.tif

SR C2 L2: reflectance = DN * 0.0000275 - 0.2 (float32, nodata NaN).
QA_PIXEL tetap uint16 (nodata 0).

Jalankan dari root repo:
    uv run python scripts/clip_landsat.py
"""
import glob
import json
import os
import sys

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import reproject, transform_geom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from water_index import save_tif  # noqa: E402

RAW_DIR = os.path.join(ROOT, "data", "raw", "landsat")
PROC_DIR = os.path.join(ROOT, "data", "processed", "landsat")
AOI_PATH = os.path.join(ROOT, "data", "aoi", "timbulsloko.geojson")
BANDS = ("SR_B3", "SR_B5", "SR_B6")
DST_CRS = "EPSG:32749"
RES = 30.0


def aoi_geometry(crs):
    """Polygon AOI yang ditransformasi ke `crs`."""
    with open(AOI_PATH, encoding="utf-8") as fh:
        geom = json.load(fh)["features"][0]["geometry"]
    return transform_geom("EPSG:4326", crs, geom)


def output_grid():
    """Grid 30 m EPSG:32749 yang menutup AOI, sejajar kelipatan 30 m."""
    geom = aoi_geometry(DST_CRS)
    ring = geom["coordinates"][0]
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    left = np.floor(min(xs) / RES) * RES
    bottom = np.floor(min(ys) / RES) * RES
    right = np.ceil(max(xs) / RES) * RES
    top = np.ceil(max(ys) / RES) * RES
    width = int(round((right - left) / RES))
    height = int(round((top - bottom) / RES))
    return from_origin(left, top, RES, RES), (height, width), geom


def reproject_band(path, dst_transform, dst_shape, resampling, dtype):
    """Reproject satu band ke grid tujuan; return array `dtype`."""
    dst = np.zeros(dst_shape, dtype=dtype)
    with rasterio.open(path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=0,
            dst_transform=dst_transform,
            dst_crs=DST_CRS,
            dst_nodata=0,
            resampling=resampling,
        )
    return dst


def process(product_dir):
    """Clip satu produk Landsat; return ringkasan."""
    meta_path = os.path.join(product_dir, "metadata.json")
    with open(meta_path, encoding="utf-8") as fh:
        meta = json.load(fh)
    day = meta["datetime_utc"][:10]
    mission = meta["mission"]
    transform, shape, geom = output_grid()
    inside = rasterize(
        [(geom, 1)], out_shape=shape, transform=transform, fill=0
    ).astype(bool)

    out_dir = os.path.join(PROC_DIR, day)
    os.makedirs(out_dir, exist_ok=True)
    for band in BANDS:
        path = os.path.join(product_dir, f"{meta['product_id']}_{band}.tif")
        dn = reproject_band(path, transform, shape, Resampling.bilinear, "float32")
        scale = meta["assets"][band]["scale"]
        offset = meta["assets"][band]["offset"]
        refl = dn * scale + offset
        refl[~inside] = np.nan
        out = os.path.join(out_dir, f"{day}_{mission}_{band}_30m.tif")
        prof = dict(driver="GTiff", crs=DST_CRS, transform=transform,
                    width=shape[1], height=shape[0], count=1,
                    dtype="float32", nodata=np.nan)
        save_tif(out, refl, prof, nodata=np.nan, dtype="float32")
        print(f"  {band}: {refl[inside].min():.3f} .. {refl[inside].max():.3f}")

    qa_path = os.path.join(product_dir, f"{meta['product_id']}_QA_PIXEL.tif")
    qa = reproject_band(qa_path, transform, shape, Resampling.nearest, "uint16")
    qa[~inside] = 0
    qa_out = os.path.join(out_dir, f"{day}_{mission}_QA_PIXEL_30m.tif")
    prof = dict(driver="GTiff", crs=DST_CRS, transform=transform,
                width=shape[1], height=shape[0], count=1,
                dtype="uint16", nodata=0)
    save_tif(qa_out, qa, prof, nodata=0, dtype="uint16")

    valid = inside & ((qa & 1) == 0)
    cloud = ((qa & 0b11110) != 0) & valid
    rate = 100 * cloud.sum() / max(valid.sum(), 1)
    print(f"{day} {mission}: {shape[1]}x{shape[0]} px, cloud/shadow {rate:.2f}%")
    meta["processed"] = {
        "grid": [shape[1], shape[0]],
        "crs": DST_CRS,
        "res_m": RES,
        "cloud_shadow_pct_aoi": round(float(rate), 3),
    }
    with open(os.path.join(out_dir, "metadata.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")


def main():
    products = sorted(glob.glob(os.path.join(RAW_DIR, "*", "LC0*")))
    if not products:
        raise RuntimeError("tidak ada produk Landsat di data/raw/landsat")
    for product in products:
        print(os.path.basename(product))
        process(product)


if __name__ == "__main__":
    main()
