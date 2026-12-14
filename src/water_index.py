"""Water Index (Teknik 4): pembacaan band Sentinel-2, perhitungan NDWI dan MNDWI.

Berisi juga fungsi bantu baca/tulis raster yang dipakai notebook 04-06.
"""
import glob
import os

import numpy as np
import rasterio

from src.segmentation import otsu_threshold

BANDS = ("B03", "B08", "B11")  # Green, NIR, SWIR1


def load_bands(raw_dir, year, bands=BANDS):
    """Baca band dari <raw_dir>/<year>/ (default B03, B08, B11).

    Return (data, valid, profile). valid=False pada piksel nodata (tepi citra
    miring), dihitung dari semua band yang dibaca.
    """
    data, profile = {}, None
    for b in bands:
        files = glob.glob(os.path.join(raw_dir, str(year), f"*_{b}_(Raw).tiff"))
        if not files:
            raise FileNotFoundError(f"Band {b} tahun {year} tidak ditemukan di {raw_dir}/{year}")
        with rasterio.open(files[0]) as src:
            data[b] = src.read(1).astype("float32")
            profile = src.profile
    valid = np.all([arr > 0 for arr in data.values()], axis=0)
    return data, valid, profile


def pixel_size_m(profile):
    """Ukuran piksel (m), akar dari luas satu piksel.

    CRS terproyeksi (mis. EPSG:32749): langsung dari transform. CRS geografis
    (EPSG:4326): derajat dikonversi dengan lintang tengah citra.
    """
    t = profile["transform"]
    crs = rasterio.crs.CRS.from_user_input(profile["crs"]) if profile.get("crs") else None
    if crs is not None and crs.is_projected:
        return float(np.sqrt(abs(t.a * t.e)))
    lat = t.f + t.e * profile["height"] / 2
    dx = abs(t.a) * 111320 * np.cos(np.radians(lat))
    dy = abs(t.e) * 110574
    return float(np.sqrt(dx * dy))


def norm_diff(a, b):
    """(a - b) / (a + b)"""
    return ((a - b) / (a + b + 1e-9)).astype("float32")


def compute_indices(bands, valid):
    """Return (ndwi, mndwi); piksel nodata = NaN.

    NDWI  = (Green - NIR)   / (Green + NIR)
    MNDWI = (Green - SWIR1) / (Green + SWIR1)
    """
    ndwi = norm_diff(bands["B03"], bands["B08"])
    mndwi = norm_diff(bands["B03"], bands["B11"])
    ndwi[~valid] = np.nan
    mndwi[~valid] = np.nan
    return ndwi, mndwi


def index_stats(index_img, valid, name="indeks"):
    """Statistik satu indeks air pada piksel `valid` + ambang Otsu per scene.

    `valid` di sini adalah piksel *pasti* (`certain`, tanpa kelas SCL gelap),
    bukan seluruh `valid` geometri: kelas 2 tidak pasti sehingga tidak boleh
    menggeser histogram atau ambang.

    `Separabilitas` = rasio varians antar-kelas Otsu terhadap varians total
    (0-1); makin dekat 1, makin mudah kelas air/darat dipisahkan.

    Returns
    -------
    dict
        `Indeks`, `Piksel`, `Median`, `Otsu`, `Persen_gt0` (%), `Separabilitas`.
    """
    v = np.asarray(index_img, dtype=float)[np.asarray(valid, dtype=bool)]
    t = otsu_threshold(index_img, valid)
    lo, hi = v[v <= t], v[v > t]
    w0, w1 = len(lo) / len(v), len(hi) / len(v)
    between = w0 * w1 * (lo.mean() - hi.mean()) ** 2
    return dict(
        Indeks=name.upper(),
        Piksel=int(len(v)),
        Median=round(float(np.median(v)), 3),
        Otsu=round(t, 3),
        Persen_gt0=round(float((v > 0).mean() * 100), 1),
        Separabilitas=round(float(between / v.var()), 3),
    )


def stretch(band, valid, p=(2, 98)):
    """Histogram stretching persentil, hanya untuk visualisasi (bukan untuk perhitungan indeks)."""
    lo, hi = np.percentile(band[valid], p)
    return np.clip((band - lo) / (hi - lo), 0, 1)


def save_tif(path, arr, profile, nodata=None, dtype=None):
    """Simpan array sebagai GeoTIFF 1 band dengan georeferensi dari `profile`."""
    prof = profile.copy()
    prof.update(count=1, dtype=dtype or arr.dtype, nodata=nodata, compress="lzw")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with rasterio.open(path, "w", **prof) as dst:
        dst.write(arr.astype(prof["dtype"]), 1)
