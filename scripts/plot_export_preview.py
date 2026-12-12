"""Quick-look komposit B08/B04/B03 dari scene yang sudah di-clip ke AOI.

Output: results/figures/01_export_preview.png
Jalankan dari root repo:
    uv run python scripts/plot_export_preview.py
"""
import glob
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import rasterio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from plot import add_attribution  # noqa: E402

PROC_DIR = os.path.join(ROOT, "data", "processed", "sentinel2")
FIG_DIR = os.path.join(ROOT, "results", "figures")
SCENES = ["2016-08-12", "2016-09-01", "2026-06-26", "2026-06-11"]


def read(path):
    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.crs


def stretch(a, lo, hi):
    return np.clip((a - lo) / (hi - lo), 0, 1)


def main():
    data = {}
    for day in SCENES:
        bands, transform = {}, None
        for b in ("B03", "B04", "B08"):
            arr, transform, crs = read(os.path.join(PROC_DIR, day, f"{day}_{b}_10m.tif"))
            bands[b] = arr
        valid = bands["B03"] > 0
        scl, _, _ = read(os.path.join(PROC_DIR, day, f"{day}_SCL_10m.tif"))
        cloud = np.isin(scl, [8, 9, 10]) & valid
        cloud_pct = 100 * cloud.sum() / max(valid.sum(), 1)
        data[day] = (bands, valid, transform, crs, cloud_pct)

    lo = {b: np.percentile(np.concatenate([data[d][0][b][data[d][1]] for d in SCENES]), 2)
          for b in ("B03", "B04", "B08")}
    hi = {b: np.percentile(np.concatenate([data[d][0][b][data[d][1]] for d in SCENES]), 98)
          for b in ("B03", "B04", "B08")}

    fig, axes = plt.subplots(2, 2, figsize=(9, 9), layout="constrained")
    for ax, day in zip(axes.ravel(), SCENES):
        bands, valid, transform, crs, cloud_pct = data[day]
        rgb = np.dstack([
            stretch(bands[b], lo[b], hi[b]) for b in ("B08", "B04", "B03")
        ])
        rgb[~valid] = np.nan
        left, top = transform.c, transform.f
        right = left + transform.a * valid.shape[1]
        bottom = top + transform.e * valid.shape[0]
        ax.imshow(rgb, extent=(left, right, bottom, top))
        ax.set_title(f"{day}  ·  awan SCL {cloud_pct:.2f}%", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle("Pratinjau scene Sentinel-2 L2A di AOI Timbulsloko\n"
                 "komposit B08/B04/B03 (NIR/merah/hijau), UTM 49S", fontsize=11)
    add_attribution(fig, ["sentinel2"])
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, "01_export_preview.png")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f"tulis {os.path.relpath(path, ROOT)}")


if __name__ == "__main__":
    main()
