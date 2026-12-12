"""Pra-pemrosesan (Teknik 1-2): masking awan/bayangan SCL dan pemeriksaan grid/registrasi.

Mask SCL tiga status (lihat `cloud_mask`):
    0   bersih   -> dipakai untuk geometri dan statistik
    1   tercemar -> awan, bayangan, piksel jenuh; dijadikan nodata
    2   gelap    -> SCL kelas 2; tetap dipakai untuk geometri (agar badan air tidak
                    berlubang), tetapi dikeluarkan dari histogram, Otsu, dan
                    statistik indeks karena kelasnya tidak pasti
    255 di luar AOI -> bukan data

Nodata raster adalah 0; piksel di luar AOI sudah 0 sejak `scripts/clip_to_aoi.py`.
"""
import os

import numpy as np
import rasterio
from scipy import ndimage as ndi
from skimage.registration import phase_cross_correlation

BANDS = ("B03", "B04", "B08", "B11")  # Green, Red, NIR, SWIR1

# Nilai mask SCL
MASK_CLEAN, MASK_BAD, MASK_DARK, MASK_OUTSIDE = 0, 1, 2, 255

# Kelas SCL yang dibuang: 1 jenuh/rusak, 3 bayangan awan, 8/9/10 awan, 11 salju
SCL_BAD = (1, 3, 8, 9, 10, 11)
# Kelas SCL "dark area pixels": bukan error, tetapi klasifikasinya tidak pasti
SCL_DARK = (2,)
SCL_CLOUD = (8, 9, 10)
SCL_SHADOW = 3


def scene_path(proc_dir, day, band, masked=False):
    """Path raster satu band: <proc_dir>/<day>/<day>_<band>[_masked]_10m.tif."""
    suffix = "_masked" if masked else ""
    return os.path.join(proc_dir, day, f"{day}_{band}{suffix}_10m.tif")


def load_scene(proc_dir, day, bands=BANDS, masked=False):
    """Baca band dan SCL satu tanggal dari data/processed/sentinel2/<day>/.

    masked=True membaca versi yang sudah di-mask. Return (data, scl, valid, profile);
    `valid` = semua band > 0 (pada raster masked ini sudah bebas awan). AOI = scl > 0.
    Profil diambil dari band pertama sehingga grid/CRS/transform ikut terbawa.
    """
    data, profile, shape = {}, None, None
    for b in bands:
        path = scene_path(proc_dir, day, b, masked)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Band {b} {day} tidak ada: {path}")
        with rasterio.open(path) as src:
            data[b] = src.read(1).astype("float32")
            if profile is None:
                profile = src.profile
                shape = src.shape
            assert src.shape == shape, f"Band {b} {day} shape beda: {src.shape} != {shape}"
    with rasterio.open(scene_path(proc_dir, day, "SCL")) as src:
        scl = src.read(1)
        assert src.shape == shape, f"SCL {day} shape beda: {src.shape} != {shape}"
    valid = np.all([arr > 0 for arr in data.values()], axis=0)
    return data, scl, valid, profile


def cloud_mask(scl, bad=SCL_BAD, dark=SCL_DARK):
    """Klasifikasikan SCL menjadi mask tiga status (0 bersih, 1 tercemar, 2 gelap, 255 luar AOI)."""
    mask = np.full(scl.shape, MASK_CLEAN, dtype="uint8")
    mask[scl == 0] = MASK_OUTSIDE
    mask[np.isin(scl, bad)] = MASK_BAD
    mask[np.isin(scl, dark)] = MASK_DARK
    return mask


def is_clean(mask):
    """True pada piksel bersih: aman untuk histogram, Otsu, dan statistik indeks."""
    return mask == MASK_CLEAN


def is_valid(mask):
    """True pada piksel yang dipakai untuk geometri (bersih atau kelas gelap)."""
    return (mask == MASK_CLEAN) | (mask == MASK_DARK)


def apply_mask(data, mask):
    """Salinan band dengan piksel tercemar (mask == MASK_BAD) di-set 0 (nodata)."""
    bad = mask == MASK_BAD
    return {b: np.where(bad, 0, a).astype("float32") for b, a in data.items()}


def cloud_stats(scl, inside):
    """Statistik masking dalam AOI: awan, bayangan, kelas gelap, dan piksel yang hilang."""
    n = int(inside.sum())
    pct = lambda m: round(float(100 * m.sum() / n), 3) if n else 0.0
    cloud = np.isin(scl, SCL_CLOUD) & inside
    shadow = (scl == SCL_SHADOW) & inside
    dark = np.isin(scl, SCL_DARK) & inside
    bad = np.isin(scl, SCL_BAD) & inside
    return {
        "AOI_px": n,
        "Awan_pct": pct(cloud),
        "Bayangan_pct": pct(shadow),
        "Gelap_pct": pct(dark),
        "Terbuang_pct": pct(bad),
        "Valid_px": int((inside & ~bad).sum()),
        "Pasti_px": int((inside & ~np.isin(scl, SCL_BAD + SCL_DARK)).sum()),
    }


def check_grid(days, proc_dir, bands=BANDS + ("SCL",)):
    """Tabel grid tiap band tiap tanggal; `sama` True bila semuanya berbagi grid identik.

    Grid identik berarti shape, transform, dan CRS sama, sehingga posisi piksel
    (i, j) di dua tanggal menunjuk ke titik bumi yang sama.
    """
    rows, grids = [], set()
    for day in days:
        for b in bands:
            path = scene_path(proc_dir, day, b)
            if not os.path.exists(path):
                raise FileNotFoundError(f"Band {b} {day} tidak ada: {path}")
            with rasterio.open(path) as src:
                t = src.transform
                rows.append({
                    "Tanggal": day,
                    "Band": b,
                    "Lebar": src.width,
                    "Tinggi": src.height,
                    "CRS": str(src.crs),
                    "Resolusi_x_m": round(t.a, 6),
                    "Resolusi_y_m": round(abs(t.e), 6),
                    "Origin_x_m": round(t.c, 3),
                    "Origin_y_m": round(t.f, 3),
                })
                grids.add((src.width, src.height, tuple(t)[:6], str(src.crs)))
    return rows, len(grids) == 1


def residual_shift(ref, mov, zone, px_m, upsample=100):
    """Pergeseran sisa antara dua band pada grid yang sama (piksel dan meter).

    Memakai korelasi silang fase pada magnitudo gradien Sobel, sehingga beda
    kecerahan musiman tidak mendominasi. `zone` membatasi piksel yang dipakai
    (mis. darat yang stabil di kedua tanggal). Nilai `dx_px`/`dy_px` adalah
    pergeseran yang perlu diterapkan ke `mov` agar sejajar `ref`; tanda positif
    dx = ke kanan, dy = ke bawah.

    Catatan: pada pasangan lintas tahun, nilai ini mencampur kesalahan registrasi
    dengan perubahan garis pantai yang nyata. Laporkan sebagai offset sisa, bukan
    RMSE titik kontrol.
    """
    def grad(a):
        g = np.hypot(ndi.sobel(a, axis=1), ndi.sobel(a, axis=0))
        return np.where(zone, g, 0).astype("float32")

    shift, _, _ = phase_cross_correlation(
        grad(ref), grad(mov), upsample_factor=upsample, normalization="phase"
    )
    dy, dx = float(shift[0]), float(shift[1])
    return {
        "dx_px": dx,
        "dy_px": dy,
        "dx_m": dx * px_m,
        "dy_m": dy * px_m,
        "Magnitudo_m": float(np.hypot(dx, dy) * px_m),
    }


def common_valid(*masks):
    """Irisan beberapa mask `valid` untuk analisis perubahan antar-epoch."""
    out = np.ones_like(masks[0], dtype=bool)
    for m in masks:
        out &= np.asarray(m, dtype=bool)
    return out


def masked_near(mask, target, radius=3):
    """Jumlah piksel tercemar yang berjarak <= radius dari `target` (mis. badan air).

    Dipakai untuk memeriksa apakah masking memotong pita pantai, yang bisa
    membuat garis pantai berlubang.
    """
    bad = mask == MASK_BAD
    near = ndi.binary_dilation(target, ndi.generate_binary_structure(2, 2), iterations=radius)
    return int((bad & near).sum())
