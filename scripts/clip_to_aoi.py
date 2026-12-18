"""Clip ekspor Browser ke AOI dan satukan grid 10 m untuk semua band.

Input : data/raw/sentinel2/<year>/<date>/ (B02, B03, B04, B08, B11, SCL_20m)
Output: data/processed/sentinel2/<date>/<date>_<band>_10m.tif

Reflectance sudah 10 m dari Browser (tanpa resampling ulang); SCL 20 m
diresample nearest-neighbour ke grid 10 m yang sama. Piksel di luar AOI = 0
(nodata).

Jalankan dari root repo:
    uv run python scripts/clip_to_aoi.py
"""
import glob
import json
import os
import sys

import numpy as np
import rasterio
from rasterio.features import rasterize
from rasterio.mask import mask
from rasterio.warp import Resampling, reproject, transform_geom
from rasterio.windows import from_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.water_index import save_tif  # noqa: E402

RAW_DIR = os.path.join(ROOT, "data", "raw", "sentinel2")
PROC_DIR = os.path.join(ROOT, "data", "processed", "sentinel2")
AOI_PATH = os.path.join(ROOT, "data", "aoi", "timbulsloko.geojson")
BANDS = ("B03", "B04", "B08", "B11", "B02")  # B03 dipakai sebagai acuan grid
SCL_MIN, SCL_MAX = 0, 11


def aoi_geometry(crs):
    """Geometri AOI (polygon pertama) yang sudah ditransformasi ke `crs`."""
    with open(AOI_PATH, encoding="utf-8") as fh:
        geom = json.load(fh)["features"][0]["geometry"]
    return transform_geom("EPSG:4326", crs, geom)


def scene_dirs():
    """Semua folder <year>/<date> yang punya 5 band dan SCL 20 m."""
    for path in sorted(glob.glob(os.path.join(RAW_DIR, "*", "20??-??-??"))):
        names = os.listdir(path)
        if all(any(f"_{b}_(Raw)" in n for n in names) for b in BANDS) and \
                any("_SCL_20m" in n for n in names):
            yield path


def raw_band(scene_dir, band):
    """Path band pertama yang cocok di folder scene."""
    files = sorted(glob.glob(os.path.join(scene_dir, f"*_{band}_(*.tiff")))
    if not files:
        raise FileNotFoundError(f"{band} tidak ada di {scene_dir}")
    return files[0]


def base_profile(profile):
    """Profil output 1 band (grid diisi saat clip)."""
    prof = profile.copy()
    prof.update(count=1, dtype="float32", nodata=0, compress="lzw")
    return prof


def clip_reflectance(path, geom, prof, out_path):
    """Clip satu band reflectance ke AOI; tulis float32, nodata 0."""
    with rasterio.open(path) as src:
        data, transform = mask(src, [geom], crop=True, filled=True, nodata=0)
    data = np.asarray(data, dtype="float32")
    if data.ndim == 3:
        data = data[0]
    p = prof.copy()
    p.update(height=data.shape[0], width=data.shape[1], transform=transform)
    save_tif(out_path, data, p, nodata=0, dtype="float32")
    return data, transform


def clip_scl(path, geom, ref_shape, ref_transform, full_profile):
    """Resample SCL ke grid 10 m, crop ke window yang sama, mask luar AOI."""
    scl = np.zeros((full_profile["height"], full_profile["width"]), dtype="uint8")
    with rasterio.open(path) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=scl,
            src_transform=src.transform,
            src_crs=src.crs,
            src_nodata=0,
            dst_transform=full_profile["transform"],
            dst_crs=full_profile["crs"],
            dst_nodata=0,
            resampling=Resampling.nearest,
        )
    left = ref_transform.c
    top = ref_transform.f
    right = left + ref_transform.a * ref_shape[1]
    bottom = top + ref_transform.e * ref_shape[0]
    win = from_bounds(left, bottom, right, top, transform=full_profile["transform"])
    row0 = int(round(win.row_off))
    col0 = int(round(win.col_off))
    h, w = ref_shape
    scl = scl[row0:row0 + h, col0:col0 + w]
    inside = rasterize(
        [(geom, 1)], out_shape=(h, w), transform=ref_transform, fill=0
    ).astype(bool)
    scl[~inside] = 0
    return scl


def process(scene_dir):
    """Clip semua band satu scene; return ringkasan untuk dicetak."""
    day = os.path.basename(scene_dir)
    with rasterio.open(raw_band(scene_dir, "B03")) as src:
        profile = src.profile
        geom = aoi_geometry(src.crs)

    out_dir = os.path.join(PROC_DIR, day)
    os.makedirs(out_dir, exist_ok=True)

    data, ref_transform = clip_reflectance(
        raw_band(scene_dir, "B03"), geom, base_profile(profile),
        os.path.join(out_dir, f"{day}_B03_10m.tif"),
    )
    ref_shape = data.shape
    prof = base_profile(profile)
    prof.update(height=ref_shape[0], width=ref_shape[1], transform=ref_transform)
    for band in BANDS[1:]:
        bdata, btransform = clip_reflectance(
            raw_band(scene_dir, band), geom, prof,
            os.path.join(out_dir, f"{day}_{band}_10m.tif"),
        )
        assert bdata.shape == ref_shape, f"{band} shape beda"
        assert btransform == ref_transform, f"{band} transform beda"

    scl_path = sorted(glob.glob(os.path.join(scene_dir, "*_SCL_20m.tif")))[0]
    scl = clip_scl(scl_path, geom, ref_shape, ref_transform, profile)
    save_tif(os.path.join(out_dir, f"{day}_SCL_10m.tif"), scl, prof,
             nodata=0, dtype="uint8")

    inside = rasterize(
        [(geom, 1)], out_shape=ref_shape, transform=ref_transform, fill=0
    ).astype(bool)
    valid = (data > 0) & inside
    classes = {int(v): int(c) for v, c in zip(*np.unique(scl[inside], return_counts=True))}
    assert set(classes) <= set(range(SCL_MIN, SCL_MAX + 1)), "kelas SCL di luar 0-11"
    assert valid.sum() == inside.sum(), "ada piksel AOI tanpa data reflectance"
    print(f"{day}: {ref_shape[1]}x{ref_shape[0]} px, AOI {inside.sum()} px, "
          f"valid {valid.sum()}, B03 {data[valid].min():.3f}-{data[valid].max():.3f}, "
          f"SCL {classes}")
    return len(list(glob.glob(os.path.join(out_dir, "*_10m.tif"))))


def main():
    scenes = list(scene_dirs())
    if not scenes:
        raise RuntimeError("tidak ada scene lengkap di data/raw/sentinel2")
    for scene_dir in scenes:
        process(scene_dir)


if __name__ == "__main__":
    main()
