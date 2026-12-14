# AGENTS.md

Guidance for AI agents working in this repo. `docs/PROJECT.md` is the full
specification and source of truth; this file only adds operational rules.
If they conflict, PROJECT.md wins.

## Project

Digital Image Processing final project: extract the shoreline from Sentinel-2
L2A imagery (12 Aug 2016 and 26 Jun 2026) at Timbulsloko, Demak, then analyze
shoreline change. Pipeline: NDWI/MNDWI → thresholding → morphology/Canny →
contours → chain code/Fourier → shoreline change.

`PROJECT.md` is English. Code docstrings/comments, notebook markdown, and figure
labels remain Indonesian. Code identifiers are English.

## Setup

- Python 3.14; dependencies via `uv` (`pyproject.toml` + `uv.lock`).
  Add dependencies with `uv add`; never edit `.venv/` by hand.
- `numpy`, `rasterio`, `opencv-python-headless`, `scikit-image`, `scipy`, and
  `pandas` are declared in `pyproject.toml` and installed by `uv sync`.
- No automated tests. Verify changes by running the affected notebook top to
  bottom, checking that CSV/PNG outputs regenerate and the numbers make sense.
  Do not claim something was tested without running it.

```bash
uv sync
uv run jupyter lab
```

## Layout

Follow the stated purpose of the existing directories; add new files inside the
matching folder and avoid new top-level folders unless there is a clear need.

- `src/` — reusable, importable code: raster I/O, indices, segmentation, edge
  detection, metrics. Algorithm logic belongs here; notebooks only orchestrate
  it. A new technique means a reusable module plus a notebook section, not a
  stand-alone root script.
- `notebooks/` — numbered, self-contained notebooks. Notebooks 02–11 are the
  current pipeline and share the bootstrap cell (auto-install, repo-root
  discovery, `sys.path`); preserve that pattern. Notebook 02 runs first and
  writes the cloud-masked bands and three-state mask that 03–09 read; Notebook
  07 writes the arc CSV that 08–09 read; Notebook 10 reads the metric CSVs from
  02–09; Notebook 11 reruns 02–10 end-to-end and writes only `11_*` (never let
  it overwrite the staged `02_*`–`10_*` artifacts); never reintroduce the old
  `pcd.zip` sample as a silent fallback. Notebook 00 documents acquisition;
  notebook 01 is a separate workstream.
- `data/` — `raw/` is immutable source imagery (Git LFS, organized by
  sensor/year); `ground_truth/` holds reference masks; `processed/` holds
  regenerable intermediate rasters and is not committed. Never overwrite
  `raw/`; write derived data under `processed/`.
- `results/` — `figures/`, `maps/`, and `metrics/` for exported artifacts.
  Prefix filenames with the notebook number (e.g. `05_luas_air.csv`); PNGs
  under `results/` use Git LFS.
- `docs/` — `PROJECT.md` is the specification and source of truth, alongside
  the assignment brief. Update it when results or parameters change.
- Root — `pyproject.toml` and `uv.lock` define the environment; `pcd.zip` is an
  ignored data bundle.

## Data and analysis rules (mandatory)

1. **Nodata:** 0 at the tilted image edges (~48% of pixels) and at cloud/shadow
   pixels is not data. Notebook 02 writes a three-state SCL mask: use `certain`
   (no class 2) for histograms, Otsu, threshold sweeps, and index statistics,
   and `valid` for masks, morphology, edges, contours, and every geometric
   metric. Never pass NaN-containing arrays to statistics functions; index with
   the mask first. Image borders are not shoreline: exclude them with
   `interior_zone(valid, margin=3)`.
2. **Indices from raw reflectance:** histogram stretching/CLAHE are
   visualization-only. Never compute NDWI/MNDWI on enhanced imagery.
3. **Fixed split:** 2016 = development (choose thresholds/parameters),
   2026 = test (final evaluation). Never tune on 2026.
4. **No fabricated numbers:** without ground truth, evaluation cells must skip
   with a clear message and leave metrics empty. The numbers in PROJECT.md §18
   are preliminary, not accuracy.
5. **Ground truth:** only a binary `GT_mask_<year>.png` aligned to the 569×576
   raster. `results/figures/GroundTruth_*.png` are three-panel figures, not
   masks; never use them for IoU/Dice/F1.
6. **Waterline, not morphological shoreline:** do not infer erosion or rob
   (tidal flooding) from a single image pair without tide data. Report it as
   "waterline displacement, not tide-corrected".
7. **Seed 42** for `random` and `numpy.random`.
8. **Documented parameters:** every threshold, kernel size, sigma, and
   tolerance you change must be recorded in the notebook's Parameter section;
   if results change, update PROJECT.md too.

## Code conventions

- Boolean masks: `True` = water. Invalid pixels are `False` and must always be
  evaluated together with `valid`.
- Functions in `src/` are small, importable, and only do I/O when the name says
  so (`load_*`, `save_*`). Indonesian docstrings; state units, CRS, and
  assumptions.
- Raster outputs: single-band GeoTIFF via `save_tif` (LZW, profile/CRS
  inherited from the input).
- Paths are relative to the repo root and set in the notebook config cell
  (`PROC_S2`, `CLOUD_DIR`, `GT_DIR`, `PROC`, `FIG_DIR`, `MAP_DIR`, `MET_DIR`).
  Never hardcode absolute paths.
- Notebooks 02–06 keep the 8-part structure: technique explanation,
  justification, theory, implementation, parameters, visualization,
  evaluation, analysis.
- Name result files with the notebook number first (`05_luas_air.csv`,
  `05_sweep_threshold_f1.png`). Figure titles and labels are Indonesian.

## Git

- Use branches and PRs like the repo history; do not
  push directly to `main` unless asked.
- Never commit `.venv/`, `pcd.zip`, `_pcd_tmp/`, `data/processed/`, or notebook
  outputs. Raw TIFFs and `results/**/*.png` use Git LFS; do not remove or
  change the LFS filters.
- Keep commit messages short; Indonesian is fine, English preferred
  (e.g. "Tambah notebook 05: segmentasi").
- If results or numbers change, update `docs/PROJECT.md` (especially §18) so
  the docs do not drift from the code.
