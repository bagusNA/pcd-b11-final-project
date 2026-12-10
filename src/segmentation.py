"""Thresholding Segmentation (Teknik 5): Fixed Threshold dan Otsu Threshold."""
import numpy as np
from skimage import filters


def otsu_threshold(index_img, valid):
    """Threshold Otsu, dihitung hanya dari piksel valid."""
    return float(filters.threshold_otsu(index_img[valid]))


def segment(index_img, valid, method="fixed", fixed_t=0.0):
    """Segmentasi air/darat. method: 'fixed' atau 'otsu'.

    Return (mask air boolean, threshold dipakai). Piksel nodata = False dan harus
    dikeluarkan dari evaluasi dengan `valid`.
    """
    if method == "otsu":
        t = otsu_threshold(index_img, valid)
    elif method == "fixed":
        t = float(fixed_t)
    else:
        raise ValueError("method harus 'fixed' atau 'otsu'")
    mask = np.zeros(index_img.shape, bool)
    mask[valid] = index_img[valid] > t
    return mask, t


def water_fraction_sweep(index_img, valid, thresholds):
    """Persentase piksel valid sebagai air untuk tiap threshold (untuk kurva sensitivitas)."""
    v = index_img[valid]
    return [(v > t).mean() * 100 for t in thresholds]
