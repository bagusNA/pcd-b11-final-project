# Timbulsloko Shoreline Change — Digital Image Processing Final Project

Extract the shoreline from Sentinel-2 L2A imagery at Timbulsloko, Demak
(2016 and 2026) and measure waterline displacement. The project follows the
Theme 8 brief on coastal abrasion and tidal flooding (*rob*).

`docs/PROJECT.md` is the specification and source of truth.
`docs/acquisition-checklist.md` is the acquisition runbook and progress log.

## Data

- **Sentinel-2 L2A:** four approved scenes, primary + backup per epoch
  (2016-08-12 + 2016-09-01; 2026-06-26 + 2026-06-11), five bands per scene
  (B03, B04, B08, B11, SCL), 10 m, EPSG:32749.
- **Landsat 8/9 Collection 2 L2:** L8 2016-08-19 and L9 2026-06-20, 30 m,
  EPSG:32749, bands SR_B3, SR_B5, SR_B6, QA_PIXEL.
- **AOI:** `data/aoi/timbulsloko.geojson`, one polygon, 16.947 km².
- **Scene table:** `data/raw/scenes.csv` and
  `results/metrics/01_scene_table.csv`.

## Status

- Acquisition is complete for Sentinel-2 and Landsat; the AOI and scene table
  are ready.
- Point labels are prepared (150 random + targeted land per epoch) but **not
  filled yet**. The QGIS project is `qgis/timbulsloko_labels.qgs`; see
  `data/ground_truth/README.md`.
- Tide is partial: 2026 prediction only, 2016 unavailable. The 2016–2026
  difference is a **waterline displacement, not tide-corrected erosion**.
- Preprocessing (Notebook 02), enhancement (Notebook 03), water indices
  (04), segmentation (05), and edge detection (06) are implemented.
  Notebooks 03–08 read the cloud-masked
  `data/processed/sentinel2/<date>/` bands, so run Notebook 02 first.
- Feature extraction (07: contour, chain code, Fourier descriptor) and
  invariance testing (08) are implemented. Notebooks 09–10 (shoreline change
  and comparative analysis) are next.

## Repository layout

```text
data/
  aoi/            AOI GeoJSON (EPSG:4326 + EPSG:32749)
  raw/            immutable source imagery (Git LFS), scene and tide tables
  processed/      regenerable clipped rasters (not committed)
  ground_truth/   label points, CSV, QGIS instructions
qgis/             QGIS project + false-color VRTs
scripts/          acquisition, clipping, tables, labels, previews
notebooks/        pipeline notebooks (02–08) + dataset/acquisition notebook
results/          figures/ and metrics/ (PNG via Git LFS)
src/              reusable functions (preprocessing, enhancement, indices, segmentation, edges, contours, descriptors, evaluation)
docs/             PROJECT.md, acquisition checklist, briefs
```

## Reproduce

```bash
uv sync
uv pip install rasterio opencv-python-headless scikit-image scipy  # until declared
uv run jupyter lab
```

Acquisition scripts, in order:

```bash
uv run python scripts/make_aoi.py
uv run python scripts/search_candidates.py
uv run python scripts/fetch_scl.py
uv run python scripts/clip_to_aoi.py
uv run python scripts/fetch_landsat.py
uv run python scripts/clip_landsat.py
uv run python scripts/make_scene_table.py
uv run python scripts/make_label_points.py
uv run python scripts/make_qgis_project.py
```

Previews: `scripts/plot_export_preview.py`, `scripts/plot_label_points.py`.
The dataset notebook is `notebooks/00_dataset_acquisition.ipynb`.

Analysis pipeline, in order:

1. `notebooks/02_preprocessing.ipynb` — SCL cloud/shadow masking, registration
   and AOI crop check → writes masked bands and the three-state mask. **Run first.**
2. `notebooks/03_image_enhancement.ipynb` — histogram stretching and CLAHE
   (visualization only).
3. `notebooks/04_water_index.ipynb` — NDWI and MNDWI.
4. `notebooks/05_segmentation.ipynb` — fixed and Otsu thresholds.
5. `notebooks/06_edge_detection.ipynb` — morphology, Canny, candidate contours.
6. `notebooks/07_feature_extraction.ipynb` — all water–land boundary arcs,
   Freeman chain code, and Fourier descriptor → writes
   `data/processed/contours/shoreline_arcs_<year>.csv`.
7. `notebooks/08_invariance_testing.ipynb` — translation, rotation, scale,
   endpoint, and start-point tests for both descriptors.

Raw imagery and exported PNGs use Git LFS. Do not commit `data/processed/`.

## Attribution

- Contains modified Copernicus Sentinel data 2016/2026.
- Landsat imagery courtesy of the U.S. Geological Survey.
- Raw SCL via Microsoft Planetary Computer (ESA L2A product).
- If OpenStreetMap layers appear in a figure: © OpenStreetMap contributors.

## Caveats

- Nodata is 0 outside the AOI; use a valid mask and exclude image borders.
- 2016 tide heights are unavailable, so the shoreline change is not
  tide-corrected. Do not report it as erosion without that caveat.
- Point labels are pending; no IoU, Dice, F1, or accuracy claim has been made.
- The 2026 scene is 26 June 2026, before the 7 October 2026 sea-wall
  announcement.
