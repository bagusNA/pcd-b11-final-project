"""Pratinjau titik label di atas komposit B08/B04/B03.

Output: results/figures/01_label_points.png
Jalankan dari root repo:
    uv run python scripts/plot_label_points.py
"""
import json
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from plot import add_attribution  # noqa: E402

PROC_S2 = os.path.join(ROOT, "data", "processed", "sentinel2")
GT_DIR = os.path.join(ROOT, "data", "ground_truth")
FIG_DIR = os.path.join(ROOT, "results", "figures")
SCENES = {2016: "2016-08-12", 2026: "2026-06-26"}


def read_band(day, band):
    path = os.path.join(PROC_S2, day, f"{day}_{band}_10m.tif")
    with rasterio.open(path) as src:
        return src.read(1), src.transform, src.crs


def stretch(a, lo, hi):
    return np.clip((a - lo) / (hi - lo), 0, 1)


def main():
    data = {}
    for year, day in SCENES.items():
        bands = {}
        for b in ("B03", "B04", "B08"):
            bands[b], transform, crs = read_band(day, b)
        valid = bands["B03"] > 0
        fc = json.load(open(os.path.join(GT_DIR, f"labels_{year}.geojson"), encoding="utf-8"))
        feats = fc["features"]
        lons = [f["geometry"]["coordinates"][0] for f in feats]
        lats = [f["geometry"]["coordinates"][1] for f in feats]
        xs, ys = warp_transform("EPSG:4326", crs, lons, lats)
        types = [f["properties"]["sample_type"] for f in feats]
        data[year] = (bands, valid, transform, crs, xs, ys, types)

    lo = {b: np.percentile(np.concatenate([data[y][0][b][data[y][1]] for y in SCENES]), 2)
          for b in ("B03", "B04", "B08")}
    hi = {b: np.percentile(np.concatenate([data[y][0][b][data[y][1]] for y in SCENES]), 98)
          for b in ("B03", "B04", "B08")}

    fig, axes = plt.subplots(1, 2, figsize=(13, 6.5), layout="constrained")
    for ax, (year, day) in zip(axes, SCENES.items()):
        bands, valid, transform, crs, xs, ys, types = data[year]
        rgb = np.dstack([stretch(bands[b], lo[b], hi[b]) for b in ("B08", "B04", "B03")])
        rgb[~valid] = np.nan
        left, top = transform.c, transform.f
        right = left + transform.a * valid.shape[1]
        bottom = top + transform.e * valid.shape[0]
        ax.imshow(rgb, extent=(left, right, bottom, top))
        for sample, color, label in (("random", "#ffd166", "random"),
                                     ("targeted_land", "#ef476f", "targeted land")):
            sel = [i for i, t in enumerate(types) if t == sample]
            ax.scatter([xs[i] for i in sel], [ys[i] for i in sel], s=16,
                       c=color, edgecolors="black", linewidths=0.3, label=label)
        ax.set_title(f"{year}  ·  {len(xs)} titik", fontsize=10)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.legend(loc="lower left", fontsize=7, framealpha=0.9)
    fig.suptitle("Titik label evaluasi di AOI Timbulsloko\n"
                 "komposit B08/B04/B03, UTM 49S", fontsize=11)
    add_attribution(fig, ["sentinel2"])
    os.makedirs(FIG_DIR, exist_ok=True)
    path = os.path.join(FIG_DIR, "01_label_points.png")
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print(f"tulis {os.path.relpath(path, ROOT)}")


if __name__ == "__main__":
    main()
