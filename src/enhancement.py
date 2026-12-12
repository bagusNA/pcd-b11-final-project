"""Peningkatan kualitas citra (Teknik 3): Histogram Stretching dan CLAHE.

Semua fungsi di sini hanya untuk visualisasi. Indeks NDWI/MNDWI wajib dihitung
dari reflektans asli, bukan dari citra hasil stretch/CLAHE, agar nilai indeks
dan ambang tidak berubah karena transformasi kontras.
"""
import cv2
import numpy as np
from scipy import ndimage as ndi

try:  # dipakai sebagai paket (src.enhancement) maupun lewat sys.path 'src'
    from .water_index import stretch
except ImportError:
    from water_index import stretch


def clahe(band, valid, clip=2.0, tile=8):
    """CLAHE pada band reflektans (0-1), hanya piksel valid.

    Band dinormalkan dulu ke 0-255 dengan stretch persentil 2-98, lalu CLAHE
    diterapkan per tile. Return float 0-1; piksel tidak valid = 0.

    Parameter: clip = batas penguatan kontras lokal, tile = ukuran grid (piksel).
    """
    u8 = np.where(valid, np.clip(stretch(band, valid), 0, 1) * 255, 0).astype("uint8")
    out = cv2.createCLAHE(clipLimit=clip, tileGridSize=(tile, tile)).apply(u8)
    return np.where(valid, out / 255.0, 0).astype("float32")


def false_color(data, valid, rgb=("B08", "B04", "B03"), p=(2, 98)):
    """Komposit false-color 0-1 (default NIR-Merah-Hijau) untuk visualisasi.

    Tiap kanal di-stretch persentil `p` dari piksel valid saja; piksel tidak
    valid menjadi NaN agar tampil transparan.
    """
    chans = [stretch(data[b], valid, p) for b in rgb]
    return np.dstack([np.where(valid, c, np.nan) for c in chans])


def contrast_stats(band, zone):
    """Statistik kontras pada piksel `zone` (biasanya piksel bersih).

    Std dan RMS contrast (std/mean) mengukur kontras global; entropi histogram
    256 bin mengukur banyaknya tingkat kecerahan yang terpakai; P1/P99 adalah
    rentang intensitas setelah pemotongan persentil.
    """
    v = band[zone].astype("float64")
    if v.size == 0:
        return dict(Mean=np.nan, Std=np.nan, RMS=np.nan, Entropi=np.nan, P1=np.nan, P99=np.nan)
    hist, _ = np.histogram(np.clip(v, 0, 1), bins=256, range=(0, 1))
    prob = hist / hist.sum()
    prob = prob[prob > 0]
    return dict(
        Mean=float(v.mean()),
        Std=float(v.std()),
        RMS=float(v.std() / v.mean()) if v.mean() else np.nan,
        Entropi=float(-(prob * np.log2(prob)).sum()),
        P1=float(np.percentile(v, 1)),
        P99=float(np.percentile(v, 99)),
    )


def edge_contrast(band, boundary, radius=3):
    """Rata-rata |gradien Sobel| di sekitar `boundary` (visibilitas batas air-darat).

    `boundary` sebaiknya sudah dibatasi ke interior_zone agar tepi nodata tidak
    ikut terhitung sebagai tepi tajam.
    """
    g = np.hypot(ndi.sobel(band, axis=1), ndi.sobel(band, axis=0))
    zone = ndi.binary_dilation(boundary, ndi.generate_binary_structure(2, 2), iterations=radius)
    return dict(Mean=float(g[zone].mean()), P95=float(np.percentile(g[zone], 95)))
