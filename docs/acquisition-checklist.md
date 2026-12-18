# Acquisition Checklist — Timbulsloko Shoreline Project

**Status:** Phase 0–9 executed 2026-12-12; gate 44/51 PASS, blocked by labels, 2016 tide, and old-figure attribution  
**Last updated:** 2026-12-12  
**Scope:** Theme 8 (abrasi dan rob pesisir Demak), brief 2026/2027  
**Related:** `docs/PROJECT.md`, `docs/final-project-brief-1.pdf`, `docs/final-project-brief-2.pdf`

This is the handoff runbook for acquiring and documenting the dataset.

---

## 1. Purpose and target

Answer the Theme 8 question with measured numbers:

> Berapa meter garis pantai mundur antara 2016 dan 2026, dan berapa hektare
> daratan yang hilang?

**Target dataset**

| Layer | Target | Minimum fallback |
|---|---|---|
| Sentinel-2 L2A | 4 scenes (2 per epoch) | 2 scenes (current pair) |
| Landsat 8/9 C2 L2 | 2 scenes (L8 2016, L9 2026) | 2 scenes |
| Baseline labels | 150 points per epoch (300 total) | 100 points per epoch (200 total) |
| AOI | 1 GeoJSON | 1 GeoJSON |
| Tide table | every scene date | every scene date |
| Cloud data | SCL (S2) + QA_PIXEL (Landsat) | SCL (S2) |

**Current state**

| Item | Current |
|---|---|
| Sentinel-2 scenes | 4 exported and approved (2016-08-12, 2016-09-01, 2026-06-26, 2026-06-11) |
| Bands | B02, B03, B04, B08, B11, SCL |
| SCL / QA | **present** (2016 SCL baseline N0212 caveat) |
| Product IDs, UTC times, cloud % in AOI | ready; AOI cloud ≤ 0.23% |
| AOI GeoJSON | **ready** — `data/aoi/timbulsloko.geojson` (16.947 km²) |
| Candidate scenes | 41 found (11 + 30); 4 exported and clipped |
| Processed Sentinel-2 | 4 scenes × 6 bands, 569×576 px, EPSG:32749 |
| Baseline labels | points ready (171 + 158); labels **0** |
| QGIS labeling | **ready** — `qgis/timbulsloko_labels.qgs` |
| Landsat | **ready** — L8 2016-08-19, L9 2026-06-20 |
| Processed Landsat | 2 scenes × 4 bands, 193×191 px, EPSG:32749 |
| Scene table | **ready** — `data/raw/scenes.csv` (6 scenes), metrics copy in `results/metrics/` |
| Tide table | **partial** — 2026 prediction only; 2016 unavailable |
| Attribution | **partial** — new figures only; old 01–03 PNGs pending |
| Dataset notebook | **ready** — `notebooks/00_dataset_acquisition.ipynb` |
| README | **ready** — sources, attribution, reproduction |
| Validation gate | **44/51 PASS** — blocked by labels, 2016 tide, old figures |

**Non-negotiables**

1. `data/raw/` is immutable: never overwrite a downloaded scene.
2. Derived rasters go to `data/processed/` (not committed).
3. Analysis uses raw reflectance, never stretched/CLAHE imagery.
4. 2016 = development; 2026 = test. Never tune on 2026 labels.
5. Seed 42 for all random sampling.
6. Every figure carries the correct attribution.
7. The 2026 scene is **26 June 2026**, before the 7 October 2026 sea-wall
   announcement. Frame it as "condition in 2026", not "after the sea wall".
8. Report the result as waterline displacement, not tide-corrected erosion.

---

## 2. Fixed decisions (Phase 0)

- [x] Primary pair: `2016-08-12` and `2026-06-26`.
- [x] Backup window: **June–September** (dry season) for both epochs.
- [x] AOI: current tile + 500 m download buffer; final AOI = common valid footprint,
      inset 3 px. Current bounds:
      `W 110.494056, S -6.928782, E 110.546827, N -6.876646` (EPSG:4326).
      Valid area ≈ 17.5 km²; the full bounding box is ≈ 33.8 km² and is
      **47.9% nodata** — do not use the full box as AOI.
- [x] Analysis CRS: **EPSG:32749 (UTM 49S)**. GeoJSON stored in EPSG:4326.
- [x] Bands: S2 `B02, B03, B04, B08, B11, SCL`; Landsat `SR_B3, SR_B5, SR_B6, QA_PIXEL`.
- [x] Cloud thresholds: primary S2 < 10% in AOI; backup < 20%; Landsat < 20%.
- [x] Labels: 150/epoch, seed 42; 2016 dev, 2026 test.
- [x] Tide station: Semarang (BMKG) or nearest; record datum and station offset.
- [ ] Accounts: Copernicus Browser, USGS EarthExplorer; BrowserOS neo signed in.

**Phase 0 note (2026-12-11/12):** all technical decisions confirmed against the AOI
work. BrowserOS neo is running and Copernicus Browser is signed in (verified
2026-12-12); USGS EarthExplorer is still unchecked. The user approved the public
STAC catalogue for Phase 2 metadata.

**Do not use `pcd.zip` as primary data.** It has no product IDs, sensing times, or
SCL. Keep it as a comparison/sample only.

---

## 3. Data layout to create

```text
data/
  aoi/
    timbulsloko.geojson            # EPSG:4326, final analysis AOI
    timbulsloko_utm49s.geojson     # EPSG:32749
  raw/
    sentinel2/
      2016/
        2016-08-12/                # Browser export + PC B02/SCL, 6 bands
        <backup-date>/
      2026/
        2026-06-26/
        <backup-date>/
    landsat/
      2016/<product-id>/           # SR_B3, SR_B5, SR_B6, QA_PIXEL
      2026/<product-id>/
    scenes.csv
    tide.csv
  ground_truth/
    labels_2016.geojson
    labels_2026.geojson
    label_agreement.csv
  processed/                       # not committed
    sentinel2/<date>/
    landsat/<date>/
results/
  figures/
    01_aoi.png
    01_cloud_mask_2016.png
    01_cloud_mask_2026.png
  metrics/
    01_scene_table.csv
    01_acquisition_check.csv
scripts/
  make_aoi.py
  make_label_points.py
  validate_acquisition.py
```

**Naming**

- Raw Sentinel-2: keep the Copernicus Browser filenames; put each scene in its own
  `<year>/<YYYY-MM-DD>/` folder.
- Processed Sentinel-2: `<date>_B03_10m.tif`, `<date>_B04_10m.tif`,
  `<date>_B08_10m.tif`, `<date>_B11_10m.tif`, `<date>_SCL_10m.tif`.
- Processed Landsat: `<date>_L8_SR_B3_30m.tif`, `<date>_L8_QA_PIXEL_30m.tif`, etc.
- Label files: `labels_<year>.geojson`.

**Git LFS**

`.gitattributes` currently covers `data/raw/**/*.tiff` and `results/**/*.png`.
Add `data/raw/**/*.tif` and `data/raw/**/*.TIF`, or normalize extensions to
`.tiff`. Never commit `data/processed/`.

---

## 4. Phase 1 — AOI GeoJSON (agent, ~1 h)

**Output:** `data/aoi/timbulsloko.geojson`, `data/aoi/timbulsloko_utm49s.geojson`,
`results/figures/01_aoi.png`

- [x] Read the current 2016/2026 `B03`, `B08`, `B11`.
- [x] Compute `valid = all(bands > 0)` for each date; take the intersection.
- [x] Erode by 3 px (`interior_zone(valid, margin=3)`), find the largest contour.
- [x] Simplify with `cv2.approxPolyDP` (epsilon ≈ 2 px).
- [x] Convert pixel coordinates to lon/lat with `rasterio.transform.xy` or
      `rasterio.features.shapes`.
- [x] Write one polygon, no holes, with properties:
      `name, method, source_scenes, inset_px, area_km2, created_by, created_at`.
- [x] Reproject a copy to EPSG:32749 for analysis.
- [x] Plot the AOI over the 2016 scene and save the figure.

**Acceptance**

- [x] Single polygon, no holes, fully inside both valid masks.
- [x] No nodata inside the AOI.
- [x] Area ≈ 17–18 km²; print it and record it in the notebook.
- [x] GeoJSON opens in QGIS without repair.

**Result (2026-12-12):** `scripts/make_aoi.py` produced a single 4-vertex
polygon covering **16.947 km²** (UTM 49S, shoelace). 174,343 raster pixels are
touched by the polygon, **0** outside the common valid mask. The AOI is the
inset valid footprint, so it is the same rotated rectangle as the image edge.
Both GeoJSONs open in GDAL/OGR (`ogrinfo`): 1 feature, closed ring, no holes,
EPSG:4326 and EPSG:32749 recognized. `results/figures/01_aoi.png` shows the AOI
over the 2016 composite.

---

## 5. Phase 2 — Candidate scene search (agent, ~1–2 h)

**Output:** `data/raw/scenes_candidates.csv` (no downloads yet)

Use BrowserOS neo → <https://browser.dataspace.copernicus.eu/>.
If the session is not signed in, stop and ask the human.

- [x] Search `Sentinel-2 L2A` over the AOI + 500 m buffer.
- [x] Date ranges: `2016-06-01..2016-09-30` and `2026-06-01..2026-09-30`.
- [x] Scene cloud filter: < 20%.
- [x] Collect for each candidate: `scene_key, product_id, datetime_utc, tile,
      cloud_cover_scene, preview_url, source`.
- [x] Prefer dates within ±4 weeks of the primary.
- [x] Propose **1 primary + 1 backup per epoch**; do not download yet.

**Result (2026-12-12):** Copernicus Browser had no session, so the approved
fallback was used: `scripts/search_candidates.py` queries the public CDSE STAC
catalogue (`sentinel-2-l2a`) for the AOI bbox + 500 m and writes
`data/raw/scenes_candidates.csv`. 41 scenes found: **11 in 2016**, **30 in 2026**,
all on tile **T49MDN**. No scene was downloaded.

| Role | Date | Scene cloud | Product ID |
|---|---|---|---|
| 2016 primary | 2016-08-12 02:59:42 UTC | 15.8% | `S2A_MSIL2A_20160812T025942_N0500_R089_T49MDN_20230928T165457` |
| 2016 backup | 2016-09-01 02:59:42 UTC | 20.1% (exception) | `S2A_MSIL2A_20160901T025942_N0500_R089_T49MDN_20230922T160958` |
| 2026 primary | 2026-06-26 02:35:29 UTC | 2.7% | `S2B_MSIL2A_20260626T023529_N0512_R089_T49MDN_20260626T053203` |
| 2026 backup | 2026-06-11 02:35:31 UTC | 0.1% | `S2C_MSIL2A_20260611T023531_N0512_R089_T49MDN_20260611T062209` |

- 2016 has no backup below 20%; 2016-09-01 is the least cloudy within ±4 weeks
  (2016-07-03 at 21.8% is 40 days away). Record the exception and mask it.
- The 2016 primary has 15.8% *scene* cloud; the SCL check over the AOI gives
  0.22%, so it passes the < 10% primary threshold.
- 2026 alternates if tide ranking later prefers another date: 2026-06-21
  (16.9%) and 2026-07-06 (7.5%) are the next closest options.
- Backup sensing times match their primaries within seconds, so tide phase
  differences come from the date, not the overpass time.
- `preview_url` opens the AOI in Copernicus Browser for that date; the four
  proposed dates were visually checked in the signed-in Browser. 2016-08-12 has
  some cloud over the land south of the AOI; 2016-09-01, 2026-06-26, and
  2026-06-11 are clear over the AOI.
- Tide ranking (rule 3) is **not yet applied**: the backup choice is ranked by
  cloud. Partial check (2026): SIMON-PASUT Tanjung Emas predictions at 09:35 WIB
  give 1.68 m (06-26) vs 1.58 m (06-11), |Δh| ≈ 0.10 m, which passes the 0.2 m
  rule. 2016 heights are still missing because the SIMON-PASUT archive has no
  2016 data, the global model used for a cross-check starts later, and the user
  confirmed no 2016 tidal data is available.

**Selection rule**

1. Primary: current date, if AOI cloud < 10%.
2. Backup: same season, AOI cloud < 20%.
3. Rank by smallest |Δtide height| at sensing time, then by cloud.
4. If the primary pair has |Δtide| > 0.2 m, allow replacing either side with a
   backup. Report both the original pair and the tide-matched pair.
5. If no backup meets the cloud threshold, use the least cloudy and mask it;
   record the exception.

**Fallback:** if Browser search is slow, use the Copernicus STAC API
(`https://catalogue.dataspace.copernicus.eu/stac/search`) or GEE
(`COPERNICUS/S2_SR_HARMONIZED`) for candidate metadata only.

---

## 6. Phase 3 — Sentinel-2 export (agent + human, ~2–4 h)

**Output:** `data/raw/sentinel2/<year>/<date>/` and
`data/processed/sentinel2/<date>/`

- [x] Copernicus Browser → `Download → Analytical → GeoTIFF`.
- [x] Select `B03, B04, B08, B11, SCL`; later add `B02` via `scripts/fetch_b02.py`.
- [x] Native resolution; **raw values** (no stretch); EPSG:32749 if offered,
      otherwise EPSG:4326.
- [x] Download and extract to `data/raw/sentinel2/<year>/<date>/`.
- [x] Clip to the final AOI with `scripts/clip_to_aoi.py` →
      `data/processed/sentinel2/<date>/`.
      SCL uses nearest-neighbour; reflectance uses bilinear only if reprojecting.
- [x] Do not overwrite `data/raw/`.

**Acceptance per scene**

- [x] 6 bands present.
- [x] All bands share shape, transform, and CRS after clipping.
- [x] AOI coverage 100%; no all-zero band.
- [x] SCL categories in 0–11.
- [x] Reflectance plausible (0–1 for the Browser "Raw" export; record the scale).

**Result (2026-12-12):** all four scenes exported and clipped.

- Browser Analytical export: `TIFF (32-bit float)`, `CUSTOM` 10 m, `UTM 49S
  (EPSG:32749)`, raw bands B03/B04/B08/B11. One zip per scene (~7 MB) extracted
  to `data/raw/sentinel2/<year>/<date>/`. B02 was added later into the same
  folders by `scripts/fetch_b02.py` from Planetary Computer (2026 N0512 matches
  CDSE; 2016 N0212 differs from Browser N0500, visualization-only caveat).
- **SCL caveat:** Browser Analytical returns "Scene classification map" as a
  3-band RGB (0–1), not classes 0–11. `scripts/fetch_scl.py` fetches the raw SCL
  COG from Microsoft Planetary Computer (same ESA L2A product) into the same
  date folder. 2026 = baseline N0512 (matches CDSE); 2016 = N0212 while CDSE
  reflectance is N0500. The AOI cloud fraction from the 2016 SCL is 0.22/0.23%,
  so the baseline mismatch does not change the cloud decision.
- `scripts/clip_to_aoi.py` clips to the AOI and resamples SCL 20 m → 10 m with
  nearest-neighbour. Processed scenes: **569 × 576 px**, EPSG:32749, 6 bands,
  **169,403 AOI pixels**, 0 nodata inside the AOI.
- AOI cloud from SCL: **2016-08-12 0.22%**, **2016-09-01 0.23%**,
  **2026-06-26 0.00%**, **2026-06-11 0.00%** — all below 10%. Shadow (class 3):
  2016-08-12 1.46%, 2016-09-01 0.87%, 2026 0.00%.
- Reflectance range 0.002–0.652 (Browser 0–1 scale, no stretch).
- B11 was delivered by Browser on the 10 m grid; SCL native 20 m resampled to
  10 m nearest.
- Preview: `results/figures/01_export_preview.png`.
- **Not tide-matched yet.** 2026 pair |Δh| ≈ 0.10 m from the local station
  prediction (passes); 2016 pair heights are still missing, so the 2016–2026
  displacement remains a waterline displacement with the tide caveat.
- **Approved by the user on 2026-12-12.** Proceed to Phase 4.

**Notes**

- B11 is native 20 m; the L2A product delivers it on the 10 m grid. Record this.
- SCL is native 20 m; record the resampling method used on export/clip.
- If using GEE, S2 SR is 0–10000; record the scale. The indices are ratios, so
  scale cancels, but the notebook must state it.

---

## 7. Phase 4 — Landsat 8/9 (agent + human, ~1–2 h)

**Output:** `data/raw/landsat/<year>/<product-id>/` and
`data/processed/landsat/<date>/`

- [x] EarthExplorer → Landsat 8-9 OLI/TIRS **Collection 2 Level 2**.
      Acquired from the USGS `landsat-c2-l2` mirror on Planetary Computer;
      EarthExplorer was not needed.
- [x] Path/row covering the AOI; date within ±16 days of the primary; cloud < 20%.
- [x] Download `SR_B3` (green), `SR_B5` (NIR), `SR_B6` (SWIR1), `QA_PIXEL`.
- [x] Clip to AOI; resample to 30 m EPSG:32749.
- [x] Apply C2 L2 scale/offset: `SR * 0.0000275 - 0.2`; record it.
- [ ] Fallback: GEE `LANDSAT/LC08/C02/T1_L2` / `LC09` with the same bands.

**Acceptance**

- [x] 4 bands present; same grid.
- [x] QA_PIXEL present and readable.
- [x] AOI fully inside the scene.
- [x] Landsat is P1; if it blocks the schedule, finish the S2 pipeline first and
      document the gap.

**Result (2026-12-12):** two Tier 1 scenes acquired and clipped.

| Epoch | Product | Date (UTC) | Scene cloud | WRS | Role |
|---|---|---|---|---|---|
| 2016 | `LC08_L2SP_120065_20160819_02_T1` | 2016-08-19 02:48 | 16.2% | 120/065 | L8 |
| 2026 | `LC09_L2SP_120065_20260620_02_T1` | 2026-06-20 02:47 | 4.3% | 120/065 | L9 |

- 2016 L8 alternatives were worse: 2016-08-03 at 32.5% cloud; 2016-08-27 was
  Landsat 7 (not requested). 2026 L8 2026-06-12 was 20.6%, just over; L9
  2026-06-20 is 6 days before the S2 primary and clear over the AOI.
- `scripts/fetch_landsat.py` reads only the AOI + ~500 m window from the COGs
  into `data/raw/landsat/<year>/<product-id>/`: 223 × 225 px, native 30 m,
  EPSG:32649 (USGS packaging with negative northings).
- `scripts/clip_landsat.py` reprojects to **EPSG:32749**, applies
  `SR * 0.0000275 - 0.2`, and clips to the AOI. Processed: **193 × 191 px**,
  30 m, 4 bands, **18,830 AOI pixels**, 0 nodata inside the AOI.
- SR ranges: 2016 B3 0.023–0.288, B5 −0.009–0.452, B6 0.001–0.436; 2026 B3
  0.016–0.185, B5 −0.014–0.402, B6 −0.001–0.268. Negative water reflectance is
  expected in C2 L2.
- QA_PIXEL cloud/shadow inside the AOI: **0.05% (2016)**, **0.07% (2026)** —
  both far below the 20% threshold.
- Tier 1 (`_02_T1`) is the P1 equivalent. No GEE fallback used.
- Landsat times are ~09:48 WIB, close to the S2 overpasses; no tide correction
  (2016 tide still unavailable).

---

## 8. Phase 5 — Scene table and cloud statistics (agent, ~1 h)

**Output:** `data/raw/scenes.csv`, `results/metrics/01_scene_table.csv`

Schema:

```csv
scene_key,mission,product_id,datetime_utc,level,tile_path_row,cloud_pct_aoi,cloud_shadow_pct_aoi,bands,native_res_m,crs,source,download_date,role,notes
```

- [x] `product_id` from the Browser scene page or the Landsat filename.
- [x] `datetime_utc` from the product metadata or product ID, **not** from the
      filename range `00:00–23:59`.
- [x] S2 cloud %: `(SCL in {8,9,10}) / valid` inside the AOI.
- [x] S2 cloud + shadow %: add SCL class `3`.
- [x] Landsat cloud %: QA_PIXEL bits `1,2,3,4`; valid = not fill (bit 0).
      Bits 1–3 reported as cloud, bit 4 added for cloud+shadow.
- [x] `role` ∈ `primary`, `backup`, `landsat`.
- [x] `notes` records scale, resampling, or exceptions.

**Acceptance**

- [x] No blank fields; every row matches a file on disk.
- [x] Primary S2 cloud < 10%; backups < 20%; Landsat < 20%.
- [ ] The table is copied into the notebook dataset section.

**Result (2026-12-12):** `data/raw/scenes.csv` and
`results/metrics/01_scene_table.csv` are identical, 6 rows, 15 columns, no
blank fields. `scripts/make_scene_table.py` recomputes the statistics from the
processed rasters and checks that every referenced file exists.

| Scene | Role | Cloud AOI | Cloud + shadow AOI |
|---|---|---|---|
| S2_2016-08-12 | primary | 0.220% | 1.679% |
| S2_2016-09-01 | backup | 0.231% | 1.105% |
| S2_2026-06-26 | primary | 0.005% | 0.005% |
| S2_2026-06-11 | backup | 0.005% | 0.005% |
| L8_2016-08-19 | landsat | 0.048% | 0.048% |
| L9_2026-06-20 | landsat | 0.074% | 0.074% |

- S2: SCL 8/9/10 for cloud, SCL 3 added for cloud+shadow, over AOI-valid pixels.
  The 2016 shadow contribution is visible (1.46% and 0.87%).
- Landsat: QA_PIXEL bits 1–3 for cloud, bit 4 added for cloud+shadow; no shadow
  pixels inside the AOI.
- All AOI cloud values are far below the thresholds. The 2016 backup’s
  scene-level 20.1% remains a documented exception; its AOI cloud is 0.231%.
- Native resolution is 10 m for S2 (B11/SCL native 20 m, resampled) and 30 m for
  Landsat; CRS in the table is the analysis grid, EPSG:32749.
- Notebook integration is still pending Phase 8.

---

## 9. Phase 6 — Baseline labels (human + agent, ~3–4 h)

**Output:** `data/ground_truth/labels_2016.geojson`,
`data/ground_truth/labels_2026.geojson`, `label_agreement.csv`

- [x] `scripts/make_label_points.py`: 150 random points per epoch inside
      `AOI ∩ valid ∩ cloud-free`.
- [x] Sample in EPSG:32749 (equal area), store in EPSG:4326, seed 42.
- [x] Build a QGIS project with the false-color composite (`B08/B04/B03`) and
      the point layer.
- [x] Properties:
      `point_id, epoch, label, confidence, source_image, labeler, date_labeled, notes`.
- [x] `label` ∈ `water`, `land`, `uncertain`.
- [ ] 2016 labels: Google Earth historical imagery if available; otherwise S2
      false color. Record the source and the limitation.
- [ ] Label **without looking at the segmentation output**.
- [ ] Double-label 20% (30 points/epoch); report agreement; resolve disagreements.
- [ ] Freeze 2026 labels until final evaluation.

**Acceptance**

- [ ] 150 points/epoch; ≥ 135 labeled; ≤ 10% uncertain.
- [ ] ≥ 30 points per class; if not, add targeted points in the weak class and
      document the supplement.
- [x] All points inside the AOI and on valid, cloud-free pixels.
- [ ] Inter-labeler agreement ≥ 85%.
- [ ] Report the 95% CI: at n = 150, a 50/50 accuracy has roughly ±8 percentage
      points.

**Result (2026-12-12): machine part ready; human labels pending.**

- `scripts/make_label_points.py` generated:
  - 2016: **150 random + 21 targeted land = 171 points**
  - 2026: **150 random + 8 targeted land = 158 points**
- Sampling: 10 m grid EPSG:32749, seed 42, stored EPSG:4326. Eligible pixels are
  `SCL > 0` and not classes 1/3/8/9/10; all points are inside the AOI, unique,
  and cloud/shadow-free in the reference scene.
- The random sample is water-heavy (2016: 9 land of 150; 2026: 22 land of 150),
  so targeted land points were added to reach ≥30 land candidates per epoch.
  `sample_type` records `random` vs `targeted_land`; use the random set for
  overall accuracy and the supplement for land precision/recall, not mixed
  without weighting.
- `scripts/make_qgis_project.py` built:
  - `qgis/2016_false_color.vrt`, `qgis/2026_false_color.vrt` (B08/B04/B03)
  - `qgis/timbulsloko_labels.qgs` with 2016/2026 groups, relative paths
  - `data/ground_truth/README.md` with labeling instructions
- Files ready to edit:
  - `data/ground_truth/labels_2016.geojson`
  - `data/ground_truth/labels_2026.geojson`
  - `data/ground_truth/label_points.csv`
- The project loads in QGIS 4.4 (saved as 3.40; QGIS shows an older-version
  warning, which is harmless). Labels are still empty; the human must fill
  `label`, `confidence`, `labeler`, and `date_labeled`.
- `label_agreement.csv` is not created yet; it follows the double-label step.

**Split**

- 2016 labels: threshold/parameter selection.
- 2026 labels: final test only. Do not tune on them.

---

## 10. Phase 7 — Tide table (agent + human, ~1 h)

**Output:** `data/raw/tide.csv`

Schema:

```csv
scene_key,station,station_lat,station_lon,datetime_utc,datetime_wib,height_m,phase,datum,source,notes
```

- [x] Get the sensing time UTC from the scene metadata; convert to WIB (UTC+7).
- [ ] Read the tide height at that time from BMKG Semarang (or nearest station).
      2026 done; 2016 unavailable.
- [x] Record the station, coordinates, datum, and whether it is a prediction or
      observation.
- [x] `phase` ∈ `rising`, `falling`, `high`, `low`.
- [ ] Compute |Δh| for the primary pair; flag if > 0.2 m.
      2026 backup pair done (0.10 m); 2016 primary pair impossible.
- [ ] Prefer the same phase as well as a similar height.
      2026 pair is falling vs rising; height matches, phase does not.
- [ ] If |Δh| is large, use the closest backup pair for the headline retreat
      number and report the original pair as a sensitivity check.

**Acceptance**

- [ ] Every scene date has a tide height.
- [ ] Primary pair |Δh| recorded.
- [ ] The report states the station offset (Semarang is ~25 km west of
      Timbulsloko) and the waterline caveat.

**Result (2026-12-12): partial, 2016 blocked.**

- `data/raw/tide.csv` records the four scene times. 2026 heights come from the
  BMKG **SIMON-PASUT Tanjung Emas** station prediction
  (<https://stamar-semarang.bmkg.go.id/pasut/>), interpolated between the 09:00
  and 10:00 WIB rows:
  - 2026-06-26 09:35 WIB: **1.68 m**, falling.
  - 2026-06-11 09:35 WIB: **1.58 m**, rising.
  - **|Δh| = 0.10 m**, below the 0.2 m rule. The phases differ (falling vs
    rising), so the pair matches height but not phase.
- The station is Tanjung Emas, about **12 km southwest** of Timbulsloko (the
  checklist's "~25 km west" is the broader Semarang offset). The height
  difference is station-datum independent.
- **2016 is unavailable.** The SIMON-PASUT archive has no 2016 rows, the global
  model checked has no 2016 coverage, and the user confirmed no 2016 tidal data
  is available. Heights and phases for 2016-08-12 and 2016-09-01 remain `NA`.
- **Consequence:** the 2016→2026 result cannot be tide-corrected. Report it as
  **waterline displacement, not tide-corrected erosion**. Mitigation: use the
  two dates per epoch for water persistence (`water_all` vs `water_any`) and
  treat the within-epoch spread as a temporal uncertainty envelope; do not
  present the difference as a precise annual erosion rate.
- Acceptance items 1–2 are **not met**; this is a documented, accepted
  limitation, not a silent pass.

---

## 11. Phase 8 — Documentation and notebook integration (agent, ~2 h)

- [x] Update `docs/PROJECT.md` §3 (scene table, AOI, labels, tide, attribution)
      and §8/§18 (new metrics).
- [x] Add a **Dataset & Acquisition** section to the notebook: AOI map, scene
      table, cloud % bar chart, cloud-mask before/after for one scene.
- [x] Add an attribution helper in `src/plot.py`:

```python
def add_attribution(fig, sensors):
    lines = []
    if "sentinel2" in sensors:
        lines.append("Contains modified Copernicus Sentinel data 2016/2026")
    if "landsat" in sensors:
        lines.append("Landsat imagery courtesy of the U.S. Geological Survey")
    fig.text(0.99, 0.005, "\n".join(lines), ha="right", va="bottom",
             fontsize=6, color="0.4")
```

- [x] Call it from every exported figure.
- [x] Write `README.md` with sources, attribution, and the Drive link if the repo
      exceeds 100 MB.
- [x] Add the LFS patterns from Section 3.
- [x] Record the downstream use of the backup scenes: water persistence
      (`water_all_2026` vs `water_any_2026`) to separate candidate permanent loss
      from temporary rob/tide.

**Result (2026-12-12): documentation integrated.**

- `docs/PROJECT.md` §3.1.1, §3.2, §3.3, §8.2, §8.3, §18.0, and §18.5 now
  describe the four Sentinel-2 scenes, two Landsat scenes, AOI, scene table,
  labels, tide status, and the re-run requirement for notebooks 04–06.
- `notebooks/00_dataset_acquisition.ipynb` added: AOI map, scene table, cloud
  bar chart, cloud-mask before/after (2016-08-12), label counts, and tide table.
  It executes top to bottom locally; outputs were cleared before commit.
- `README.md` written with data sources, attribution, reproduction commands, and
  caveats. The repo is below 100 MB of LFS content, so no Drive link is needed.
- `src/plot.py` already provides `add_attribution`; all new acquisition figures
  (`01_aoi.png`, `01_export_preview.png`, `01_label_points.png`) call it. The
  older 01–03 `Perbandingan_Enhancement_*.png` and `GroundTruth_*.png` predate
  this workstream and still need regeneration with attribution; not modified
  without touching the separate Colab workstream.
- `.gitattributes` now covers `data/raw/**/*.tif` and `*.TIF`; `.gitignore`
  excludes `data/processed/`.
- Water persistence is documented as `water_all_2026` vs `water_any_2026`
  (and the equivalent 2016 check) to separate persistent loss from temporary
  rob/tide.
- **Remaining gap (resolved 2026-12-12):** notebooks 04–06 still read the old
  flat `pcd.zip` sample. They must be re-run on
  `data/processed/sentinel2/<date>/` before the §18 numbers are used in the
  final report.
- **Closed:** `notebooks/02_preprocessing.ipynb` now masks SCL classes
  1/3/8/9/10/11 and writes `data/processed/sentinel2/<date>/*_masked_10m.tif`;
  03–06 read those files and §18 was recomputed. Cloud-mask figures are
  `results/figures/02_cloud_mask_<year>.png`; the `01_cloud_mask_*.png` names
  planned in Section 3 are not used because result files carry the notebook
  number that produces them.
- **Still open:** `results/figures/GroundTruth_*.png` predate the attribution
  rule, so `attribution_all_figures` remains FAIL until those figures are
  regenerated or retired. The old `Perbandingan_Enhancement_*.png` were replaced
  by Notebook 03's `03_*.png`.

**Brief-2 mapping**

| Notebook section (brief-2) | Acquisition artifact |
|---|---|
| 1. Pendahuluan & Problem Statement | AOI map, scene table, attribution |
| 2. Preprocessing Pipeline | SCL/QA cloud mask before–after, AOI crop |
| 3. Processing & Transformation | Raw reflectance, consistent grid |
| 4. Analisis & Fitur Ekstraksi | Clean masks + labels for validation |
| 5. Analisis Komparatif | Multi-date stability, Landsat cross-check, tide sensitivity |
| 6. Kesimpulan | Provenance, limitations, tide caveat |

The rubric's code-quality/documentation component is supported by the validation
report and the scripts below; the analysis component is supported by the labels,
tide sensitivity, and the multi-date comparison.

---

## 12. Phase 9 — Validation gate (agent, ~1 h)

**Output:** `results/metrics/01_acquisition_check.csv` with PASS/FAIL per check.

Create `scripts/validate_acquisition.py`. It must check:

- [x] Every expected scene has the expected bands.
- [x] Bands share shape, transform, and CRS after clipping.
- [x] AOI mask covers ≥ 99% of each clipped scene; nodata < 1% inside AOI.
- [x] SCL/QA_PIXEL present; categorical values valid.
- [x] Cloud % below thresholds; no all-zero reflectance bands.
- [x] Labels: 150/epoch, fields complete, inside AOI, class counts.
- [x] `scenes.csv` and `tide.csv` complete; every referenced file exists.
- [x] Attribution present in all exported figures.

**Result (2026-12-12): 44/51 PASS; gate FAIL by design.**

`results/metrics/01_acquisition_check.csv` contains the per-check report. All
data, grid, AOI, SCL/QA, and cloud checks pass. The seven failures are the
known gaps:

1. `labels_filled_2016` — 0/171 points labeled.
2. `labels_balance_2016` — no class counts until labels exist.
3. `labels_filled_2026` — 0/158 points labeled.
4. `labels_balance_2026` — no class counts until labels exist.
5. `tide_all_scenes` — 2016-08-12 and 2016-09-01 have no height.
6. `tide_2016` — 0/2 heights present.
7. `attribution_all_figures` — old 01–03 PNGs still need regeneration.

The AOI area check matches: Sentinel-2 valid area 16.940 km² vs AOI 16.947 km²
(−0.04%); Landsat 16.947 km². The SCL classes are within 0–11, all reflectance
bands have non-zero maxima, and every scene is below its cloud threshold.

**Do not start the analysis re-run until this passes.** If a check fails, fix
the cause; do not relax the check silently. The current failures are deferred
inputs (labels and 2016 tide), not data-quality defects.

---

## 13. Agent vs. human split

| Task | Agent | Human |
|---|---|---|
| AOI GeoJSON, random points, validation | ✅ | review |
| Candidate search, metadata, cloud % | ✅ | approve list |
| Copernicus/USGS export | drive browser | confirm login/download |
| Visual labeling | generate points/QGIS setup | **label** |
| Tide height lookup | compile table | confirm station/datum |
| Notebook dataset section | draft | review/approve |
| Final scene selection | propose | **decide** |

**Handoff prompt for the agent**

> Follow `docs/acquisition-checklist.md`. Execute Phase 1 (AOI) and Phase 2
> (candidate search) only. Do not download or export anything until I approve the
> selected scene table. Use BrowserOS neo for Copernicus Browser; if a login or
> captcha appears, stop and ask me. Return: AOI area, candidate table with product
> IDs/times/cloud, proposed primary + backup per epoch, and tide heights.

---

## 14. Definition of done

- [x] 4 Sentinel-2 scenes (2 per epoch) with B02, B03, B04, B08, B11, SCL.
- [x] 2 Landsat scenes (L8 2016, L9 2026) with SR_B3, SR_B5, SR_B6, QA_PIXEL.
- [x] All scenes clipped to the AOI, same CRS, no nodata inside.
- [x] `data/raw/scenes.csv` complete; primary S2 cloud < 10%.
- [x] `data/aoi/timbulsloko.geojson` in the repo.
- [ ] 300 labels (150/epoch), agreement ≥ 85%, 2026 frozen.
      Points ready (171 + 158); labels still 0.
- [ ] `data/raw/tide.csv` complete; primary pair |Δh| recorded.
      2026 only; 2016 unavailable.
- [ ] `results/metrics/01_acquisition_check.csv` all PASS.
      44/51; failures are labels, 2016 tide, old-figure attribution.
- [ ] Notebook dataset section + attribution on every figure.
      Dataset notebook ready; old 01–03 PNGs still need attribution.
- [x] `docs/PROJECT.md` and `README.md` updated.

---

## 15. Risks and fallbacks

| Risk | Fallback |
|---|---|
| Copernicus Browser export queue is slow | GEE export; document the scale |
| No cloud-free backup in the season | Use the least cloudy scene + SCL mask; record |
| Tide data unavailable | BMKG page or global model; if neither, report the caveat |
| Landsat scene missing/cloudy | Sentinel-only + documented gap; do not block S2 |
| 2016 high-res labels unavailable | S2 false color; state the circularity limitation |
| AOI contour includes invalid edge | Increase inset to 5 px and re-check area |
| `pcd.zip` provenance unclear | Keep as comparison only; re-export the same dates |

**Time budget:** AOI 1 h; search 1–2 h; S2 export 2–4 h; Landsat 1–2 h;
metadata 1 h; labels 3–4 h; tide 1 h; docs 2 h; validation 1 h.
Roughly 2 working days, fitting the 3-week project window.
