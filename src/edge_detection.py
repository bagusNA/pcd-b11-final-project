"""Morphological Operation dan Canny Edge Detection (Teknik 6) beserta kontur kandidat."""
import cv2
import numpy as np
from scipy import ndimage as ndi

from src.segmentation import segment


def ellipse(k):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def make_mask(index_img, valid, method="otsu", fixed_t=0.0, stat_valid=None):
    """Mask air dari indeks (Otsu atau fixed threshold), piksel nodata = False.

    `stat_valid` = piksel untuk menghitung Otsu (default `valid`); pakai `certain`
    agar ambang tidak bias oleh kelas SCL gelap, tanpa mengecilkan mask.
    """
    mask, _ = segment(index_img, valid, method, fixed_t, stat_valid=stat_valid)
    return mask


def clean_mask(mask, k_open=3, k_close=5):
    """Opening (buang noise) lalu Closing (tutup celah). Return (opened, closed)."""
    u = mask.astype("uint8")
    opened = cv2.morphologyEx(u, cv2.MORPH_OPEN, ellipse(k_open))
    closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, ellipse(k_close))
    return opened.astype(bool), closed.astype(bool)


def water_masks(index_img, valid, method="otsu", fixed_t=0.0, stat_valid=None,
                k_open=3, k_close=5):
    """Mask air yang siap dipakai untuk geometri: threshold lalu Opening+Closing.

    `stat_valid` hanya dipakai untuk menghitung ambang (pakai `certain`); mask
    tetap mencakup seluruh `valid` agar badan air tidak berlubang.

    Returns
    -------
    tuple
        `(mask_bersih, threshold)`.
    """
    raw, t = segment(index_img, valid, method, fixed_t, stat_valid=stat_valid)
    _, cleaned = clean_mask(raw, k_open, k_close)
    return cleaned, t


def thin_boundary(mask):
    """Batas 1 piksel: piksel air yang bertetangga (4-konektivitas) dengan darat."""
    return mask & ~ndi.binary_erosion(mask, structure=ndi.generate_binary_structure(2, 1))


def interior_zone(valid, margin=3):
    """Zona yang jauh dari nodata, agar tepi citra tidak terhitung sebagai pantai."""
    return ndi.binary_erosion(valid, structure=ellipse(2 * margin + 1).astype(bool))


def gradient_boundary(mask):
    """Morphological Gradient (dilasi - erosi), tebal sekitar 2 piksel."""
    return cv2.morphologyEx(mask.astype("uint8"), cv2.MORPH_GRADIENT, ellipse(3)).astype(bool)


def canny_on_mask(mask, sigma=1.0, low=50, high=150):
    img = cv2.GaussianBlur((mask * 255).astype("uint8"), (0, 0), sigma)
    return cv2.Canny(img, low, high).astype(bool)


def canny_on_index(index_img, valid, sigma=1.0, low=25, high=75):
    """Pembanding: Canny langsung pada citra indeks (diskalakan ke 0-255)."""
    x = np.where(valid, np.clip((index_img + 1) / 2, 0, 1), 0)
    x = cv2.GaussianBlur((x * 255).astype("uint8"), (0, 0), sigma)
    return cv2.Canny(x, low, high).astype(bool)


def edge_stats(edge, min_component=20):
    """Statistik kontinuitas dan noise tepi."""
    n, _, stats, _ = cv2.connectedComponentsWithStats(edge.astype("uint8"), connectivity=8)
    sizes = stats[1:, cv2.CC_STAT_AREA]
    return dict(Piksel_tepi=int(edge.sum()), Komponen=int(n - 1),
                Komponen_kecil=int((sizes < min_component).sum()),
                Rata2_panjang_komponen=round(float(sizes.mean()), 1) if len(sizes) else 0,
                Persen_piksel_di_komponen_terpanjang=round(float(sizes.max() / sizes.sum() * 100), 1) if len(sizes) else 0)


def remove_small(edge, min_size=20):
    """Buang komponen tepi yang lebih kecil dari `min_size` piksel."""
    n, lab, stats, _ = cv2.connectedComponentsWithStats(edge.astype("uint8"), connectivity=8)
    return np.isin(lab, [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= min_size])


def candidate_contours(mask, zone, min_len=60):
    """Kontur kandidat batas air-darat dari mask bersih (titik dekat nodata dibuang)."""
    cnts, _ = cv2.findContours(mask.astype("uint8"), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in cnts:
        pts = c[:, 0, :]
        keep = zone[pts[:, 1], pts[:, 0]]
        if keep.sum() >= min_len:
            out.append(pts[keep])
    return sorted(out, key=len, reverse=True)
