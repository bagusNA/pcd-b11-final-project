# PROJECT.md
# Detection of Shoreline Retreat due to Coastal Erosion and Tidal Flooding in the Demak Coastal Area

**Course:** Digital Image Processing
**Project Category:** Remote Sensing Image Analysis
**Study Area:** Timbulsloko Village, Demak Regency, Central Java, Indonesia
**Status:** Acquisition is complete: four Sentinel-2 scenes, two Landsat scenes, AOI, scene table, and point-label setup. Preprocessing is implemented (cloud/shadow masking, registration–crop check, contrast enhancement); notebooks 04–06 run on the cloud-masked 10 m scenes; notebooks 07–08 implement contour extraction, chain code, Fourier descriptor, and invariance testing; notebooks 09–10 implement waterline change (transects, NSM, EPR) and the comparative analysis with a provisional conclusion, and notebook 11 reruns the whole pipeline end-to-end with a 99/99 parity check against the staged metrics. Labels are prepared but not yet filled, so accuracy metrics are still pending (see Section 18). The remaining work is annotation (point labels or GT masks), not new processing stages.

---

## 1. Project Information

| Component | Description |
|---|---|
| Project Name | Detection of Shoreline Retreat due to Coastal Erosion and Tidal Flooding in the Demak Coastal Area |
| Location | Demak Coast, Central Java |
| Object of Study | Boundary between water bodies and land (shoreline) |
| Dataset | Landsat 8/9 and Sentinel-2 (used so far: Sentinel-2 L2A, 12 Aug 2016 and 26 Jun 2026) |
| Data Format | Multispectral satellite imagery |
| Programming Language | Python |
| Platform | Google Colab and Google Earth Engine |
| Water Index Methods | NDWI and MNDWI |
| Segmentation Methods | Fixed Threshold and Otsu Threshold |
| Boundary Detection Methods | Morphological Operations and Canny Edge Detection |
| Feature Extraction | Chain Code and Fourier Descriptor |
| Change Analysis | Comparison of shoreline position and transects |

---

## 2. Background

On 7 October 2026, the government announced a 575-kilometer sea wall project along the Pantura (the northern coast of Java), starting with mangrove planting in Timbulsloko Village, Demak Regency. The program is part of a coastal protection approach that combines physical infrastructure (*grey infrastructure*) with nature-based solutions, such as mangrove planting.

Source: [Katadata — Giant Sea Wall Pantura Begins with Mangrove Planting in Demak](https://katadata.co.id/ekonomi-hijau/investasi-hijau/6ac63c3907686/giant-sea-wall-pantura-dimulai-dengan-penanaman-mangrove-di-demak).

The coastal area of Demak faces problems of coastal erosion, tidal flooding, sedimentation, and changes in coastal environmental conditions. These conditions can shift the shoreline position and reduce the land area.

Remote sensing using satellite imagery enables multitemporal observation of coastal change. Landsat 8/9 and Sentinel-2 imagery provide spectral information that can be used to distinguish water bodies from land.

This project applies digital image processing techniques ranging from preprocessing, image quality enhancement, and spectral index transformation to segmentation, edge detection, and contour shape feature extraction.

The processing results are then used to obtain a representation of the shoreline and to compare changes in its shape and position across several observation periods.

### 2.1 Problem Statement

How can digital image processing techniques be applied to and compared on Landsat 8/9 and Sentinel-2 satellite imagery to obtain the shoreline automatically and identify changes in shoreline shape and position in the coastal area of Demak?

Technical problems examined:

1. How do preprocessing and image quality enhancement affect the visibility of the water–land boundary?
2. How do NDWI and MNDWI differ in identifying water bodies?
3. How effective are Fixed Threshold and Otsu Threshold for segmentation?
4. How do Morphological Operations and Canny Edge Detection help obtain the shoreline boundary?
5. How do Chain Code and Fourier Descriptor represent the shape characteristics of the shoreline?
6. How can the extracted shorelines be used to measure interannual position change?

### 2.2 Project Objectives

1. Implement at least five digital image processing techniques in a single pipeline.
2. Improve satellite image quality before segmentation.
3. Compare the effectiveness of NDWI and MNDWI.
4. Compare thresholding methods for separating water bodies and land.
5. Extract the water–land boundary as a shoreline contour.
6. Implement Chain Code and Fourier Descriptor as feature extraction methods.
7. Evaluate the results of each stage using reference data.
8. Analyze shoreline position change based on multitemporal extraction results.

### 2.3 Scope

The main focus of the project is digital image processing and shoreline extraction.

Erosion detection is carried out through analysis of shoreline position change over several observation times.

For rob (tidal flooding), the imagery can be used to identify indications of water inundation at the recording time. However, a single optical image is not sufficient to prove repeated rob events. Interpreting rob requires additional information such as tide times, water level data, and regional elevation.

---

## 3. Dataset and Data Sources

### 3.1 Satellite Imagery Dataset

Two main image sources are used:

| Dataset | Spatial Resolution | Bands Used | Purpose |
|---|---|---|---|
| Landsat 8/9 Collection 2 Level-2 | 30 meters | Green, NIR, SWIR1 | Multitemporal shoreline analysis |
| Sentinel-2 Level-2A | Green and NIR 10 meters; SWIR1 20 meters | B3, B8, B11 | Shoreline extraction with higher spatial detail |

Bands used for index calculation:

**Landsat 8/9:**
- Green: Band 3 (`SR_B3`)
- NIR: Band 5 (`SR_B5`)
- SWIR1: Band 6 (`SR_B6`)

**Sentinel-2:**
- Green: Band 3 (`B3`)
- NIR: Band 8 (`B8`)
- SWIR1: Band 11 (`B11`)

Google Earth Engine data collections:

```python
# Landsat 8
LANDSAT/LC08/C02/T1_L2

# Landsat 9
LANDSAT/LC09/C02/T1_L2

# Sentinel-2 Surface Reflectance Harmonized
COPERNICUS/S2_SR_HARMONIZED
```

Spatial resolution differences must be considered. When comparing NDWI and MNDWI on Sentinel-2, use a consistent grid according to the resolution of the bands used. For direct comparison between sensors, match the projection and analysis resolution, for example 30 meters.

### 3.1.1 Dataset Currently Used

The approved dataset now has two Sentinel-2 L2A dates per epoch and one Landsat
8/9 Collection 2 Level 2 cross-check per epoch. The original `pcd.zip` pair is
kept only as a comparison sample.

| Attribute | Year 2016 | Year 2026 |
|---|---|---|
| Sentinel-2 primary | 2016-08-12 02:59 UTC | 2026-06-26 02:35 UTC |
| Sentinel-2 backup | 2016-09-01 02:59 UTC | 2026-06-11 02:35 UTC |
| Sensor / level | Sentinel-2A L2A | Sentinel-2B / 2C L2A |
| Bands | B03, B04, B08, B11, SCL | same |
| Processed grid | 569 × 576 px, EPSG:32749, 10 m | same |
| AOI cloud (primary / backup) | 0.22% / 0.23% | 0.005% / 0.005% |
| Landsat cross-check | L8 2016-08-19, 30 m | L9 2026-06-20, 30 m |
| Tide at overpass | unavailable | 1.68 / 1.58 m prediction |

The AOI is `data/aoi/timbulsloko.geojson`: one 4-vertex polygon, 16.947 km²,
EPSG:4326, with a UTM 49S copy for analysis. The processed scenes contain
**169,403 AOI pixels**; the rest of each rectangular raster is nodata outside
the rotated AOI.

Data usage notes:

1. The approved exports are in `data/raw/sentinel2/<year>/<date>/`; the flat
   files directly under `data/raw/sentinel2/<year>/` are the old `pcd.zip`
   sample and must not be used as the primary analysis input.
2. Processed scenes are in `data/processed/sentinel2/<date>/`; all five bands
   share a 10 m EPSG:32749 grid. B11 and SCL are native 20 m and were resampled
   to 10 m (B11 by the Browser export, SCL nearest-neighbour during clipping).
3. Nodata pixels (0) must be excluded from histograms, Otsu threshold
   determination, edge extraction, and all evaluation metrics. Image borders
   are not shoreline.
4. SCL is now available. Cloud is SCL classes 8/9/10; cloud shadow is class 3.
   The Browser Analytical export only provided a colorized SCL map, so the raw
   SCL was fetched from Planetary Computer (same ESA L2A product); the 2016 SCL
   is baseline N0212 while the CDSE reflectance is N0500, with <0.25% AOI cloud
   in both 2016 scenes.
5. Two dates per epoch allow water persistence: `water_all_2026` (water in both
   2026 dates) vs `water_any_2026` (water in either), to separate candidate
   permanent loss from temporary rob/tide. The 2016 backup supports the same
   check for the development epoch.
6. The 2026 pair has |Δtide| ≈ 0.10 m at the overpass; the 2016 tide heights are
   unavailable. The 2016–2026 difference is therefore a waterline displacement,
   not tide-corrected erosion.
7. Data split: 2016 is development data, 2026 is test data. Labels are still
   pending, so no accuracy claim has been made.

The scene table is `data/raw/scenes.csv` (copy in
`results/metrics/01_scene_table.csv`). Landsat raw subsets are in
`data/raw/landsat/<year>/<product-id>/` and processed 30 m bands in
`data/processed/landsat/<date>/`; the C2 L2 scale/offset
(`SR × 0.0000275 − 0.2`) has been applied.

### 3.2 Supporting Data

| Data | Source | Purpose |
|---|---|---|
| Reference labels | Point labels in `data/ground_truth/labels_2016.geojson` and `labels_2026.geojson` (150 random + targeted land per epoch) | Accuracy evaluation; labels pending |
| High-resolution imagery | Google Earth historical imagery (2016), Sentinel-2 false color | Visual interpretation during labeling |
| Tidal data | BMKG SIMON-PASUT Tanjung Emas prediction | 2026 only; 2016 unavailable |
| Digital Elevation Model (DEM) | Available elevation data | Topographic analysis and inundation indication |
| Study area boundary | `data/aoi/timbulsloko.geojson` | AOI / ROI |

### 3.3 Ground Truth

Ground truth is used to evaluate segmentation and shoreline extraction results.

Ground truth sources:

1. Manually annotated water and land masks.
2. Manually digitized shoreline.
3. High-resolution imagery available for a period close to the satellite image acquisition date.
4. GPS field measurements, if available.

Ground truth must be created independently of the algorithm results being tested. If visual digitization is used, the image source, date, scale, and interpretation uncertainty must be recorded.

**Current reference status:** the files `GroundTruth_2016.png` and
`GroundTruth_2026.png` inside `pcd.zip` are three-panel figures, not binary
masks; they remain unusable for IoU, Dice, or F1.

The new reference is a **point-label set**:

- 150 random points per epoch inside the AOI, plus targeted land points to keep
  at least 30 land candidates per epoch (2016: 171 points; 2026: 158 points).
- Stored in `data/ground_truth/labels_2016.geojson` and `labels_2026.geojson`
  with fields `point_id, epoch, sample_type, label, confidence, source_image,
  labeler, date_labeled, notes, scl_class, utm_e, utm_n`.
- `label` must be `water`, `land`, or `uncertain`. **Labels are not filled yet.**
- `qgis/timbulsloko_labels.qgs` opens the composites and point layers;
  `data/ground_truth/README.md` holds the labeling rules.

The point labels can be used directly for a confusion matrix and accuracy
metrics, or rasterized if a binary mask is required. Notebooks 04–06 still look
for `GT_mask_2016.png` / `GT_mask_2026.png`; point-label evaluation is not yet
integrated into those notebooks. Labels must be created independently of the
segmentation output.

---

# 4. Digital Image Processing Pipeline

The pipeline is designed according to the three technique groups required by the final project guidelines:

1. Preprocessing and image quality enhancement.
2. Image processing and transformation.
3. Analysis and feature extraction.

Eight main techniques will be implemented and analyzed.

## 4.1 Preprocessing and Image Quality Enhancement

This stage aims to improve data quality before transformation and segmentation.

### Technique 1 — Cloud and Shadow Masking

**Purpose:**

Remove disturbances in the form of clouds and cloud shadows that can affect image spectral values.

**Method:**

- Landsat: use QA_PIXEL.
- Sentinel-2: use the Scene Classification Layer (SCL), with cloud probability as optional supporting data.

**Process:**

1. Read the satellite image.
2. Identify cloud and shadow pixels.
3. Create a cloud mask.
4. Remove contaminated pixels.
5. Produce a cloud-free image as far as data quality allows.

**Output:**

Satellite imagery that has gone through the masking process.

**Analysis:**

Compare images before and after masking and check whether cloud and shadow pixels remain.

**Implementation (Notebook 02):** SCL classes 1, 3, 8, 9, 10 and 11 are masked to nodata. Class 2 (*dark area pixels*) is flagged and excluded from index statistics but kept for geometry, because it covers 17.885% of the 2016 AOI and 0% of both 2026 scenes; masking it would make the 2016 and 2026 footprints differ by 19.6% and punch holes in the 2016 water body. Result: 0.220% cloud + 1.459% shadow masked on 12 Aug 2016 (1.679%, 2,844 px) and 0.005% in both 2026 scenes, identical to `data/raw/scenes.csv`. Only 125 masked pixels fall within 3 px of the 2016 baseline shoreline, so the mask does not cut the coastline. Figures `results/figures/02_cloud_mask_2016.png` and `_2026.png`; table `02_cloud_stats.csv`.

### Technique 2 — Geometric Registration and Image Cropping

**Purpose:**

Ensure images have consistent geographic positions and cover only the study area.

**Method:**

- Geometric Registration.
- Region of Interest (ROI) Cropping.

**Process:**

1. Check the image coordinate system.
2. Check positional consistency between images.
3. Perform additional registration if geometric shifts are found.
4. Define the ROI in the Demak coastal area.
5. Crop the image based on the ROI.
6. Match the grid, pixel size, and projection if necessary.

**Output:**

Images with a consistent observation area and spatial reference.

**Analysis:**

Compare the positions of the same objects across several periods and calculate registration error using control points or tie points.

**Implementation (Notebook 02):** All four scenes share one grid: 569 × 576 px, EPSG:32749, origin 444135.415 / 9239830.656 m, pixel 10.0026 × 10.0011 m (100.036 m²). The AOI crop takes the Browser export from 974 × 1037 to 569 × 576 px, 169,403 AOI pixels, 16.947 km² against the AOI's 16.947 km² (−0.002%). Residual sub-pixel offset from phase cross-correlation on stable land: below 0.01 px for 2016→2026, 0.31 px (3.10 m) within 2016, and 0.04 px (0.36 m) within 2026. No additional registration is needed. These are residual offsets, not a GCP RMSE, because no control points were measured by hand. Tables `02_grid_check.csv`, `02_registration.csv`, `02_aoi_area_check.csv`; figure `02_aoi_crop.png`.

### Technique 3 — Contrast Enhancement

**Purpose:**

Improve visual contrast so that differences between water bodies and land are easier to observe.

**Methods compared:**

1. Histogram Stretching.
2. Contrast Limited Adaptive Histogram Equalization (CLAHE).

**Process:**

1. Read the input image.
2. Convert the image to a suitable representation.
3. Apply Histogram Stretching.
4. Apply CLAHE.
5. Compare the contrast enhancement results.
6. Save the visualization results.

**Output:**

Images with contrast enhancement using two different methods.

**Analysis:**

- Changes in histogram distribution.
- Differences in local and global contrast.
- Visibility of the water–land boundary.
- Potential noise introduced by contrast enhancement.

**Implementation (Notebook 03):** B03 with percentile stretch 2–98 and CLAHE (`clipLimit = 2.0`, `tileGridSize = (8, 8)`). Global entropy rises from 4.62 bit to 7.74 (stretch) and 7.89 (CLAHE) in 2016, and from 4.73 to 7.83 and 7.89 in 2026. Shoreline edge contrast gains 8.97× (stretch) and 11.22× (CLAHE) in 2016, 8.74× and 10.17× in 2026, so CLAHE makes the water–land boundary easiest to observe. CLAHE also amplifies pond-bank texture, which is why it stays on the visualization path. Table `03_enhancement_metrics.csv`; figures `03_enhancement_2016.png`, `03_enhancement_2026.png`, `03_histogram.png`, `03_false_color.png`.

**Note:**

Contrast Enhancement is used for the visualization path. The original reflectance bands remain in use for computing NDWI and MNDWI so that contrast transformations do not change spectral index values.

---

## 4.2 Image Processing and Transformation

This stage aims to transform multispectral imagery into a representation that is easier to use for separating water bodies and land.

### Technique 4 — Water Index Transformation

**Purpose:**

Identify water bodies through differences in spectral reflectance characteristics.

**Methods compared:**

1. Normalized Difference Water Index (NDWI).
2. Modified Normalized Difference Water Index (MNDWI).

**NDWI formula:**

```text
NDWI = (Green - NIR) / (Green + NIR)
```

**MNDWI formula:**

```text
MNDWI = (Green - SWIR1) / (Green + SWIR1)
```

**Process:**

1. Read the Green, NIR, and SWIR1 bands.
2. Compute NDWI.
3. Compute MNDWI.
4. Produce water index images.
5. Visualize the results using a color map.
6. Compare index value distributions.

**Output:**

- NDWI image.
- MNDWI image.
- Histogram of index value distribution.

**Analysis:**

- Differences in water and land characteristics.
- Ability to distinguish water bodies from built-up areas.
- Effect of turbid water and sedimentation.
- Ability to distinguish water areas from coastal vegetation.

### Technique 5 — Thresholding Segmentation

**Purpose:**

Separate water body and land pixels based on water index values.

**Methods compared:**

1. Fixed Threshold.
2. Otsu Threshold.

Adaptive Threshold can be added as an additional experiment if needed.

**Fixed Threshold:**

Uses a threshold value determined through testing, including the value 0 as an initial baseline that must be validated.

Example:

```python
water_mask = mndwi > threshold
land_mask = ~water_mask
```

**Otsu Threshold:**

Uses the histogram distribution to determine the threshold value automatically.

**Process:**

1. Use the NDWI or MNDWI image.
2. Determine the manual threshold.
3. Produce water and land masks.
4. Apply Otsu Threshold.
5. Produce masks for both methods.
6. Compare segmentation results.

**Output:**

Binary water and land masks from each method.

**Analysis:**

- Accuracy of water and land separation.
- Number of misclassified pixels.
- Noise in coastal areas.
- Segmentation performance in muddy and vegetated areas.
- Effect of threshold changes on the mask result.

### Technique 6 — Morphological Operations and Edge Detection

**Purpose:**

Improve segmentation results and obtain the boundary between water bodies and land.

**Methods:**

1. Morphological Opening.
2. Morphological Closing.
3. Canny Edge Detection.

**Process:**

1. Read the thresholding mask.
2. Remove noise using Morphological Opening.
3. Close small gaps using Morphological Closing.
4. Produce object boundaries using Morphological Gradient.
5. Perform edge detection using Canny.
6. Compare the boundary results from each approach.

**Output:**

- Mask after morphological operations.
- Canny edge image.
- Candidate water–land boundary lines.

**Analysis:**

- Continuity of the boundary line.
- Amount of noise and irrelevant edges.
- Ability to preserve shoreline shape.
- Differences between Canny and Morphological Gradient results.

Canny Edge Detection does not automatically produce a shoreline. The obtained edges must be inspected and linked to the water–land boundary from the segmentation result.

---

## 4.3 Analysis and Feature Extraction

This stage aims to transform boundary detection results into geometric representations that can be analyzed.

### Technique 7 — Contour Extraction and Chain Code

**Purpose:**

Extract the shoreline as a contour and represent the direction of its shape change.

**Methods:**

- Contour Extraction.
- Freeman Chain Code (8-directional).

**Process:**

1. Read the mask from segmentation and morphological refinement.
2. Extract contours using OpenCV.
3. Select the contour representing the water–land boundary in the ROI.
4. Convert the contour point sequence into a Chain Code.
5. Display the contour direction representation.

**Chain Code representation example:**

```text
       3  2  1
        \ | /
    4 --- P --- 0
        / | \
       5  6  7
```

**Output:**

- Shoreline contour.
- Chain Code sequence.
- Visualization of contour change direction.

**Analysis:**

- Contour shape and direction.
- Shoreline pattern change.
- Contour complexity level.
- Sensitivity to noise and resolution changes.

### Technique 8 — Fourier Descriptor

**Purpose:**

Describe shoreline shape through a frequency representation so that contour shape characteristics can be compared.

**Method:**

Discrete Fourier Transform (DFT) on the contour coordinate representation.

**Process:**

1. Take the extracted contour.
2. Prepare the X and Y coordinates.
3. Normalize position and scale.
4. Compute the Fourier Descriptor.
5. Select a number of frequency coefficients.
6. Compare descriptors from contours of several periods.
7. Visualize contour reconstruction at several harmonic levels.

**Output:**

- Fourier Descriptor.
- Frequency coefficient plot.
- Contour reconstruction visualization.
- Comparison of shoreline shape characteristics.

**Analysis:**

- Change in contour shape characteristics.
- Effect of the number of harmonics on shape detail.
- Stability of descriptors under geometric transformations.
- Difference in contour characteristics across observation periods.

**Technical note:**

Classical Fourier Descriptors are generally applied to closed contours. Because a shoreline is an open curve, the study needs to use an open-curve parameterization or a consistent contour closure across all periods. Artificial closure must not create false shoreline features.

---

# 5. Invariance and Descriptor Testing

Invariance is used to determine the stability of a shape representation when the object undergoes geometric transformations.

### 5.1 Types of Invariance

| Invariance | Test | Purpose |
|---|---|---|
| Translation | Shift the contour along the X and Y axes | Check shape stability under position change |
| Rotation | Rotate the contour by a certain angle | Check stability under orientation change |
| Scale | Enlarge and shrink the contour | Check shape stability under size change |
| Starting point | Change the starting point of contour traversal | Check stability of the representation sequence |

### 5.2 Implementation of Tests

1. Take one contour as reference data.
2. Create a translated version.
3. Create a rotated version.
4. Create a scaled version.
5. Change the starting point of contour traversal.
6. Compute Chain Code and Fourier Descriptor.
7. Compare results before and after transformation.

### 5.3 Invariance Analysis

Chain Code is naturally independent of the initial coordinate position or translation. However, rotation requires direction normalization, while scale and resolution differences can affect contour quantization.

Fourier Descriptors can be made invariant to translation, rotation, scale, and starting point through appropriate coefficient normalization.

Tests are performed by computing the difference or distance between descriptors after transformation.

**Evaluation criteria:**

The smaller the change in descriptor values after the relevant transformation, the better the representation stability.

Shape invariance must not remove the geographic position and actual size of the shoreline needed for erosion measurement.

---

# 6. Shoreline Change Analysis

This section applies the feature extraction results to answer the project's main problem.

After shorelines are obtained from several image periods, position change analysis is performed.

### 6.1 Shoreline Overlay

The shoreline from each observation period is displayed in one coordinate system.

Example:

```text
Shoreline 2015
Shoreline 2018
Shoreline 2021
Shoreline 2024
Shoreline 2026
```

The actual years follow the availability of imagery that meets quality requirements.

### 6.2 Distance Measurement

Measurements are made using transects drawn perpendicular to a baseline.

Parameters:

- Net Shoreline Movement (NSM).
- End Point Rate (EPR).
- Linear Regression Rate (LRR).

EPR formula:

```text
EPR = NSM / Time difference in years
```

NSM measures the net displacement between two shorelines, EPR measures the rate of change between two periods, and LRR calculates the change trend based on linear regression from several periods.

The interpretation of positive and negative signs must follow the direction of the established transect.

For further processing, the Digital Shoreline Analysis System (DSAS) from USGS can be used.

Documentation: https://www.usgs.gov/software/digital-shoreline-analysis-system-version-6

### 6.3 Note on Tidal Influence

The shoreline extracted from optical imagery is the waterline at the time the image was recorded, not always the fixed morphological boundary of the coast.

Waterline position change can be influenced by:

1. Tides.
2. Rob inundation.
3. Sedimentation.
4. Turbid water.
5. Coastal slope.
6. Differences in image acquisition time.

Therefore, shoreline change results must be interpreted by considering tidal conditions and waterline position uncertainty.

If tidal information and coastal slope are unavailable, measurement results must be stated as waterline position change that has not been tide-corrected.

---

# 7. Comparative Analysis

Comparative analysis is one of the main parts of the final project.

Each technique is not only implemented but also compared based on visual results, parameters, and evaluation metrics.

### 7.1 Experiment 1: Comparison of Image Quality Enhancement

| Method | Observed Parameters |
|---|---|
| Original image | Initial condition and histogram |
| Histogram Stretching | Intensity range and global contrast |
| CLAHE | Local contrast and noise |

Analysis questions:

- Which method produces better visual contrast?
- Is the water–land boundary easier to observe?
- Does contrast enhancement introduce noise?

### 7.2 Experiment 2: Comparison of Water Indices

| Method | Observed Parameters |
|---|---|
| NDWI | Separation of water and non-water |
| MNDWI | Separation of water, land, and built-up areas |

Analysis questions:

- Which index better separates water bodies and land?
- How do sedimentation and turbid water affect the result?
- How do the indices perform in mangrove vegetation areas?

### 7.3 Experiment 3: Comparison of Thresholding

| Method | Observed Parameters |
|---|---|
| Fixed Threshold | Effect of the threshold value |
| Otsu Threshold | Effect of histogram distribution |
| Adaptive Threshold (optional) | Effect of local conditions |

Analysis questions:

- Which method produces the best segmentation?
- Is automatic thresholding always better?
- How does a threshold change affect the water area?

### 7.4 Experiment 4: Comparison of Boundary Detection

| Method | Observed Parameters |
|---|---|
| Morphological Gradient | Boundary continuity from the mask |
| Canny Edge Detection | Edge sharpness and count |
| Contour Extraction | Contour agreement with the water–land boundary |

Analysis questions:

- Which method produces a more continuous boundary?
- Are there still many irrelevant edges?
- Which method is most suitable for shoreline extraction?

### 7.5 Experiment 5: Comparison of Feature Extraction

| Method | Observed Parameters |
|---|---|
| Chain Code | Direction and sequence representation of the contour |
| Fourier Descriptor | Shape characteristics and frequency components |

Analysis questions:

- How do the two descriptor representations differ?
- Can changes in shoreline shape be distinguished?
- How stable are the descriptors under geometric transformations?

### 7.6 Experiment Controls

To ensure a fair comparison, use:

1. The same ROI.
2. Imagery of adequate quality.
3. The same spatial reference.
4. Controlled resolution conditions.
5. The same ground truth for every method.
6. Documented parameters.
7. Test data not used for parameter selection.

---

# 8. Evaluation and Accuracy Measurement

Evaluation is performed to determine the effectiveness of each stage against reference data.

### 8.1 Preprocessing Evaluation

| Stage | Evaluation | Result |
|---|---|---|
| Cloud Masking | Check for remaining clouds and shadows | The SCL mask reproduces `data/raw/scenes.csv` exactly (2016-08-12: 0.220% cloud, 1.679% cloud+shadow; 2016-09-01: 0.231% / 1.105%; both 2026 scenes: 0.005%). No cloud class remains outside the mask. |
| Geometric Registration | RMSE of control points or tie points | No manually measured GCPs. Grid identity is exact (4/4 scenes, 569 × 576, EPSG:32749) and the residual phase-correlation offset is ≤ 0.31 px (≤ 3.10 m), below the ~10 m Sentinel-2 geolocation uncertainty. Reported as a residual offset, not a GCP RMSE. |
| Contrast Enhancement | Histogram change, local contrast, and visualization | Entropy 4.62 → 7.89 bit, std 0.025 → 0.260, shoreline edge contrast 11.2× (2016) and 10.2× (2026) with CLAHE; see `results/metrics/03_enhancement_metrics.csv`. |

### 8.2 Segmentation Evaluation

Ground truth is a manually annotated water and land reference. This project
uses point labels (`data/ground_truth/labels_*.geojson`): 150 random points per
epoch plus targeted land points. The labels are used directly in a confusion
matrix; labels are pending. A binary mask can be rasterized from the points if
needed.

Metrics used:

**Intersection over Union (IoU)**

```text
IoU = TP / (TP + FP + FN)
```

**Dice Coefficient**

```text
Dice = 2TP / (2TP + FP + FN)
```

**Precision**

```text
Precision = TP / (TP + FP)
```

**Recall**

```text
Recall = TP / (TP + FN)
```

**Overall Accuracy**

```text
Accuracy = (TP + TN) / (TP + TN + FP + FN)
```

### 8.3 Boundary Detection Evaluation

Ground truth is a manually digitized shoreline or a shoreline derived from the
labeled points. This is not yet available; boundary evaluation is pending.

Metrics:

- Precision.
- Recall.
- F1-score.
- Mean Boundary Distance.
- Mean Absolute Error (MAE).
- Root Mean Square Error (RMSE).

For pixel-based evaluation, set an edge matching distance tolerance, for example one or two pixels, according to image resolution. For spatial analysis, use distance in meters.

### 8.4 Feature Extraction Evaluation

Evaluation is performed through:

- Contour shape comparison.
- Chain Code visualization.
- Fourier Descriptor comparison.
- Contour reconstruction error.
- Descriptor difference after invariance tests.

### 8.5 Shoreline Change Evaluation

| Parameter | Function |
|---|---|
| MAE | Mean position distance error |
| RMSE | Position error magnitude with a larger penalty for high errors |
| NSM | Net shoreline displacement |
| EPR | Rate of change between two periods |
| LRR | Rate-of-change trend from several periods |

### 8.6 Classification Evaluation

The main project uses binary water and land segmentation, not a supervised classification model.

Therefore, classification evaluation using a confusion matrix and its derived metrics can be applied to the pixel water–land labels as segmentation evaluation.

Multiclass classification, such as water, land, and mangrove, is an additional development if an adequate annotation dataset is available.

---

# 9. Training and Test Data Sources

The main methods in the project use index-based processing and thresholding, so they do not require machine learning training data.

Reference data is used for validation and evaluation.

### 9.1 Data Sources

| Dataset | Purpose |
|---|---|
| Landsat 8/9 imagery | Multitemporal observation |
| Sentinel-2 imagery | Detailed observation of the coastal area |
| Manual water and land mask | Segmentation evaluation |
| Manually digitized shoreline | Shoreline extraction evaluation |
| High-resolution imagery | Interpretation reference |

### 9.2 Dataset Split

| Dataset | Purpose |
|---|---|
| Development data | Parameter selection and initial testing |
| Validation data | Comparing and selecting method configurations |
| Test data | Final evaluation |

Data separation is done by observation period or location to avoid data leakage.

If no model training is performed, the term training data is not used incorrectly to refer to all processed imagery.

---

# 10. Failure Cases and Their Causes

### Case: Shoreline Detection Error in the Muddy Timbulsloko Area

The Timbulsloko area has muddy coastal characteristics, mangrove vegetation, and water inundation due to rob.

These conditions can cause segmentation and shoreline extraction results to be inaccurate.

**Causes:**

1. Tidal changes affect waterline position.
2. Rob inundation causes water bodies to expand landward.
3. Turbid water can affect spectral values.
4. Mangrove vegetation has spectral characteristics different from open water.
5. Mixed pixels at the water–land boundary.
6. Differences in image recording time.
7. Limited spatial resolution of the imagery.

**Impact:**

- The shoreline is detected too far landward.
- Mangrove vegetation is misclassified.
- Inundation areas are treated as permanent water bodies.
- The shoreline is broken or discontinuous.
- Waterline change is misinterpreted as erosion.

**Solutions:**

1. Use imagery with relatively similar tidal conditions.
2. Compare NDWI and MNDWI.
3. Compare several threshold values.
4. Use morphological operations to clean noise.
5. Perform a visual check of the contour.
6. Use ground truth from high-resolution imagery.
7. Record shoreline position uncertainty.

---

# 11. Google Colab Notebook Structure

The notebook structure follows the order of work and outputs required by the lecturer.

| Notebook | Name | Contents |
|---|---|---|
| 01 | Introduction & Dataset | Introduction, problem statement, and dataset |
| 02 | Preprocessing | Cloud Masking, Registration, ROI Cropping |
| 03 | Image Enhancement | Histogram Stretching and CLAHE |
| 04 | Water Index | NDWI and MNDWI computation |
| 05 | Segmentation | Fixed Threshold and Otsu Threshold |
| 06 | Edge Detection | Morphological Operations and Canny |
| 07 | Feature Extraction | Contour, Chain Code, and Fourier Descriptor |
| 08 | Invariance Testing | Translation, rotation, scale, and starting point tests |
| 09 | Shoreline Change | Overlay, transects, and change calculation |
| 10 | Comparative Analysis | Comparison of all techniques, evaluation, and conclusion |

**Implementation note:** Notebooks 02–11 are the current pipeline and are run in order: `notebooks/02_preprocessing.ipynb` (cloud/shadow masking from SCL, registration and AOI crop check) → `notebooks/03_image_enhancement.ipynb` (histogram stretching and CLAHE, visualization only) → `notebooks/04_water_index.ipynb` → `notebooks/05_segmentation.ipynb` → `notebooks/06_edge_detection.ipynb` → `notebooks/07_feature_extraction.ipynb` → `notebooks/08_invariance_testing.ipynb` → `notebooks/09_shoreline_change.ipynb` → `notebooks/10_comparative_analysis.ipynb`. Notebook 11 (`11_full_pipeline.ipynb`) is the end-to-end rerun: it starts from the clipped 10 m bands (`*_10m.tif`) + SCL, repeats 02–10 in one file, and writes only `11_*` outputs with a parity table against 02–09. Notebook 02 writes the cloud-masked bands, so 03–06 can then run independently; Notebook 07 re-extracts ordered shoreline arcs from the clean mask and writes the arc CSV; Notebook 08 reads that CSV; Notebook 09 reads the arc CSV and the masks to build sea/pond components, 50 m transects, NSM/EPR, area change, and sensitivity; Notebook 10 reads the metric CSVs from 02–09 and writes the comparison and evaluation tables. The functions used are in `src/preprocessing.py`, `src/enhancement.py`, `src/water_index.py`, `src/segmentation.py`, `src/edge_detection.py`, `src/contour_extraction.py`, `src/shape_descriptor.py`, `src/shoreline_analysis.py`, and `src/evaluation.py`. Imagery is read from `data/processed/sentinel2/<date>/<date>_<band>_masked_10m.tif`, ground truth masks from `data/ground_truth/masks/`, processed outputs are written to `data/processed/` (cloud_mask, enhanced, ndwi, mndwi, segmentation, edges, contours), and figures, maps, and tables to `results/figures`, `results/maps`, and `results/metrics`. Notebook 00 documents acquisition; notebook 01 is handled separately by Fauzan.

### Implementation Format for Each Technique

Each digital image processing technique must have the following structure:

1. **Technique Explanation:** Definition and function of the technique.
2. **Justification:** Reasons for choosing the technique.
3. **Theoretical Basis:** Formulas or algorithm concepts.
4. **Implementation:** Python code.
5. **Parameters:** Configuration used.
6. **Visualization:** Before–after processing results.
7. **Evaluation:** Measurement of results against reference data where relevant.
8. **Analysis:** Interpretation of changes and method effectiveness.

---

# 12. Project Directory Structure

```text
deteksi-abrasi-pesisir-demak/
│
├── PROJECT.md
├── README.md
├── requirements.txt
│
├── data/
│   ├── raw/
│   │   ├── landsat8/
│   │   ├── landsat9/
│   │   └── sentinel2/
│   │
│   ├── processed/
│   │   ├── cloud_mask/
│   │   ├── enhanced/
│   │   ├── ndwi/
│   │   ├── mndwi/
│   │   ├── segmentation/
│   │   ├── edges/
│   │   └── contours/
│   │
│   └── ground_truth/
│       ├── masks/
│       └── shoreline/
│
├── notebooks/
│   ├── 01_introduction_dataset.ipynb
│   ├── 02_preprocessing.ipynb
│   ├── 03_image_enhancement.ipynb
│   ├── 04_water_index.ipynb
│   ├── 05_segmentation.ipynb
│   ├── 06_edge_detection.ipynb
│   ├── 07_feature_extraction.ipynb
│   ├── 08_invariance_testing.ipynb
│   ├── 09_shoreline_change.ipynb
│   ├── 10_comparative_analysis.ipynb
│   └── 11_full_pipeline.ipynb
│
├── src/
│   ├── preprocessing.py
│   ├── enhancement.py
│   ├── water_index.py
│   ├── segmentation.py
│   ├── edge_detection.py
│   ├── contour_extraction.py
│   ├── shape_descriptor.py
│   ├── shoreline_analysis.py
│   └── evaluation.py
│
├── results/
│   ├── figures/
│   ├── maps/
│   ├── metrics/
│   └── reports/
│
└── docs/
    ├── methodology.md
    └── references.md
```

---

# 13. Library Versions, Random Seed, and Repository

### 13.1 Development Environment

| Component | Configuration |
|---|---|
| Language | Python |
| Platform | Google Colab |
| Image processing | OpenCV |
| Numerical computing | NumPy |
| Image analysis | Scikit-image |
| Raster processing | Rasterio |
| Vector processing | GeoPandas and Shapely |
| Visualization | Matplotlib |
| Satellite processing | Google Earth Engine Python API |

Final library versions will be recorded once the development environment is fixed.

### 13.2 Random Seed

The seed is used to keep experiments with random processes reproducible.

```python
import random
import numpy as np

SEED = 42

random.seed(SEED)
np.random.seed(SEED)
```

If a model or additional library has its own random generator, the seed must also be set accordingly.

### 13.3 Version Recording

Use the command:

```bash
python --version
pip freeze > requirements.txt
```

Library and dependency versions must be updated based on the actual execution environment.

### 13.4 Repository

```text
https://github.com/[username]/deteksi-abrasi-pesisir-demak
```

This URL is a placeholder and must be replaced with the actual repository.

---

# 14. Expected Outputs

The project is targeted to produce:

1. Satellite imagery after preprocessing.
2. Contrast-enhanced images.
3. NDWI and MNDWI index images.
4. Water and land segmentation masks.
5. Edge detection results.
6. Shoreline contours.
7. Chain Code representation.
8. Fourier Descriptor.
9. Invariance test results.
10. Shoreline maps from several periods.
11. Visualization of shoreline position change.
12. Evaluation and technique effectiveness comparison tables.
13. Conclusions regarding the most suitable technique for the Demak coastal dataset.

---

# 15. Written Report Format

The final report follows the lecturer's requirements: a 4–6 page PDF with Nunito Normal font size 11 and single spacing.

Report structure:

1. **Abstract**
   - Problem.
   - Research objectives.
   - Main methods.
   - Main results.

2. **Introduction**
   - Background.
   - Problem statement.
   - Objectives.
   - Literature review.

3. **Methodology**
   - Dataset.
   - Preprocessing.
   - Image Processing and Transformation.
   - Feature Extraction.
   - Evaluation metrics.

4. **Results and Discussion**
   - Before–after visualizations.
   - Method comparison.
   - Segmentation result evaluation.
   - Contour and descriptor analysis.
   - Interpretation of shoreline change.

5. **Conclusion and Recommendations**
   - Best method.
   - Limitations.
   - Future development.

6. **References**
   - 3–5 accredited national or international scientific papers that are relevant.

---

# 16. Scientific References and Documentation

## 16.1 Paper References

1. **Kelly, J. T., & Gontz, A. M. (2018).** Using GPS-surveyed intertidal zones to determine the validity of shorelines automatically mapped by Landsat water indices. *International Journal of Applied Earth Observation and Geoinformation.*
   https://doi.org/10.1016/j.jag.2017.10.007

   Relevance: Validation of shorelines obtained using Landsat water indices and the influence of tidal conditions.

2. **Vos, K., Splinter, K. D., Harley, M. D., Simmons, J. A., & Turner, I. L. (2019).** CoastSat: A Google Earth Engine-enabled Python toolkit to extract shorelines from publicly available satellite imagery. *Environmental Modelling & Software, 122*, 104528.
   https://doi.org/10.1016/j.envsoft.2019.104528

   Relevance: Shoreline extraction using Landsat and Sentinel-2 and multitemporal image processing.

3. **Kuhl, F. P., & Giardina, C. R. (1982).** Elliptic Fourier features of a closed contour. *Computer Graphics and Image Processing, 18*, 236–258.
   https://www.sci.utah.edu/~gerig/CS7960-S2010/handouts/Kuhl-Giardina-CGIP1982.pdf

   Relevance: Contour representation using Fourier Descriptors and shape normalization.

4. **Benchmarking satellite-derived shoreline mapping algorithms (2023).** *Communications Earth & Environment.*
   https://www.nature.com/articles/s43247-023-01001-2

   Relevance: Comparison of satellite image-based shoreline extraction algorithms and sources of uncertainty.

5. **Assessing Satellite-Derived Shoreline Detection on a Mesotidal Dissipative Beach (2024).** *Remote Sensing, 16(4), 617.*
   https://doi.org/10.3390/rs16040617

   Relevance: Effect of water indices, thresholding, morphological filters, and environmental conditions on shoreline extraction results.

## 16.2 Supporting Documentation

- CoastSat: https://github.com/kvos/CoastSat
- USGS DSAS: https://www.usgs.gov/software/digital-shoreline-analysis-system-version-6
- Google Earth Engine: https://earthengine.google.com/
- Google Earth Engine Python API: https://developers.google.com/earth-engine/guides/python_install
- OpenCV: https://opencv.org/
- Scikit-image: https://scikit-image.org/

---

# 17. Research Limitations

1. Shoreline extraction results are the waterline at image acquisition time and do not always represent a fixed morphological coastal boundary.
2. Resolution differences between Landsat and Sentinel-2 can affect extraction detail.
3. Tidal conditions, rob, sedimentation, and turbid water can affect segmentation results.
4. Mangrove vegetation can cause water–land boundary misidentification.
5. Fourier Descriptors require normalization and consistent handling of open curves.
6. Erosion measurement requires several observation periods and spatial validation.
7. Detecting rob inundation specifically requires data beyond optical imagery.
8. Shoreline change results must be accompanied by measurement uncertainty information.

---

# 18. Implementation Status and Preliminary Results (Notebooks 02–11)

**Implementer:** Fikhar Riyazul Islam (11240131)
**Files:** `notebooks/02_preprocessing.ipynb`, `notebooks/03_image_enhancement.ipynb`, `notebooks/04_water_index.ipynb`, `notebooks/05_segmentation.ipynb`, `notebooks/06_edge_detection.ipynb`, `notebooks/07_feature_extraction.ipynb`, `notebooks/08_invariance_testing.ipynb`, `notebooks/09_shoreline_change.ipynb`, `notebooks/10_comparative_analysis.ipynb`, `notebooks/11_full_pipeline.ipynb`
**Data:** Sentinel-2 L2A primary pair, 12 Aug 2016 and 26 Jun 2026, cloud-masked, 569 × 576 px, EPSG:32749. **All numbers below were recomputed on these scenes (2026-12-12); the old 585 × 587 `pcd.zip` sample is no longer used.**
**Important:** the numbers below are computed directly from the imagery without ground truth. They describe index distributions, segmented area, descriptors, and waterline change, **not accuracy**. IoU, Dice, Precision, Recall, F1, and Mean Boundary Distance are not filled in yet because they await correct ground truth masks (Section 3.3).

## 18.0 Dataset and Acquisition Status (2026-12-12)

- **AOI:** `data/aoi/timbulsloko.geojson`, one polygon, 16.947 km²; 169,403
  pixels at 10 m after clipping.
- **Sentinel-2:** four approved scenes (primary + backup per epoch), five bands
  (B03/B04/B08/B11/SCL), 569 × 576 px, EPSG:32749. AOI cloud: 2016 primary
  0.22%, 2016 backup 0.23%, 2026 primary and backup 0.005%.
- **Landsat:** L8 2016-08-19 and L9 2026-06-20, C2 L2 Tier 1, 30 m, EPSG:32749;
  AOI cloud 0.048% and 0.074%.
- **Labels:** 150 random points per epoch plus targeted land points (2016: 171,
  2026: 158); labels are **not filled yet**. QGIS project and rules are ready.
- **Tide:** 2026 prediction (1.68 m vs 1.58 m, |Δh| ≈ 0.10 m); 2016 unavailable.
  No tide-corrected erosion claim.
- **Preprocessing (2026-12-12):** `02_preprocessing.ipynb` masks SCL classes
  1/3/8/9/10/11 to nodata and flags class 2 as *uncertain* (17.885% of the 2016
  AOI, 0% in 2026). Masked bands are in
  `data/processed/sentinel2/<date>/<date>_<band>_masked_10m.tif`, the three-state
  mask in `data/processed/cloud_mask/<date>_cloudmask_10m.tif`, and the
  cross-epoch footprint in `common_valid_2016_2026.tif`. Notebooks 04–09 read these files.
- **Valid pixels after masking:** 2016-08-12 166,559 (certain 136,262);
  2026-06-26 169,395 (certain 169,395). `certain` (no class 2) drives histograms,
  Otsu, and threshold sweeps; the full valid mask drives geometry and area.
- **Grid and registration:** all four scenes share one grid (569 × 576,
  EPSG:32749, origin 444135.415 / 9239830.656 m, pixel 10.0026 × 10.0011 m).
  Residual offset ≤ 0.31 px (≤ 3.10 m); AOI crop 974 × 1037 → 569 × 576 px
  (16.947 km² vs 16.947 km², −0.002%).
- **Enhancement:** CLAHE (`clipLimit 2.0`, tile 8×8) raises shoreline edge
  contrast 11.22× (2016) and 10.17× (2026) versus raw; used for visualization only.

## 18.1 Configuration Used

| Notebook | Technique | Parameters |
|---|---|---|
| 02 | Cloud and shadow masking | SCL 1/3/8/9/10/11 → nodata; SCL 2 flagged, excluded from index statistics but kept for geometry |
| 02 | Registration and crop | phase cross-correlation, 100× upsampling, stable-land zone, interior margin 5 px |
| 03 | Contrast enhancement | percentile stretch 2–98; CLAHE `clipLimit = 2.0`, `tileGridSize = (8, 8)`; visualization only |
| 04 | NDWI and MNDWI | NDWI = (B03 − B08)/(B03 + B08); MNDWI = (B03 − B11)/(B03 + B11); raw reflectance on cloud-masked bands; nodata excluded |
| 05 | Fixed Threshold | T = 0 as baseline; sweep T from −0.30 to 0.40 (step 0.02); best T determined on 2016 once ground truth is available |
| 05 | Otsu Threshold | computed on `certain` pixels only (class 2 excluded); mask applied to all valid pixels |
| 06 | Morphological Operations | elliptical kernel: Opening 3×3, then Closing 5×5; Morphological Gradient 3×3 |
| 06 | Canny | Gaussian σ = 1.0; hysteresis thresholds 50 and 150 on the mask; edge components smaller than 20 pixels are treated as noise |
| 06 | Boundary evaluation | matching tolerance of 1 and 2 pixels (about 10 and 20 m); edges within 3 pixels of nodata areas are removed |
| 07 | Shoreline arcs | all water–land boundary arcs from the MNDWI Otsu mask (opening 3×3, closing 5×5); interior margin 3 px; minimum arc 60 px (≈600 m); north-end start when compatible with water-on-right, otherwise the other endpoint |
| 07 | Chain code | Freeman 8-direction on the raw pixel path; direction histogram, entropy, diagonal share, runs, turn angle, straightness |
| 07 | Fourier Descriptor | open arcs: mirror extension without artificial straight closure; closed arcs: centroid DFT; N = 1024 samples, K = 32 harmonics, smoothing window 9; magnitudes normalized by N × arc length |
| 08 | Invariance tests | translation (+50, +30) px; rotation 90° and 30°; scale 2× and 0.5×; endpoint reversal (open arcs); cyclic start shift 25% (closed arcs); numerical threshold 1e-9 |
| 09 | Sea/pond components | largest water component touching the northern valid edge = sea; other components = ponds (8-connectivity); class of each transect from the water body on the normal side (2.5 px) |
| 09 | Transects | anchors every 5 px (≈50 m) along the 2016 arcs; shore-normal pointing into the water body; nearest 2026 boundary of the same class (KD-tree); `tan ≤ 50 m` quality filter and `dist ≤ 100 m` conservative filter |
| 09 | NSM and EPR | signed offset along the normal; + = water body shrinks (sea: seaward/accretion); EPR = NSM / 9.87 yr (2016-08-12 → 2026-06-26); stable threshold ±10 m (1 px) |
| 09 | LRR | not reported: with two epochs LRR ≡ EPR; requires ≥3 periods |
| 10 | Comparison criteria | entropy and edge gain; Otsu separability; water fraction fixed vs Otsu; edge components and small fragments; FD reconstruction RMSE; invariance distance; NSM sensitivity across three segmentation configs |
| 11 | End-to-end rerun | starts from `*_10m.tif` + SCL, repeats 02–10; parity against 02–09 CSVs at reported precision; writes only `11_*` |
| All | Random seed | 42 |

## 18.2 Preliminary Results from Notebook 04: Water Index Distribution (`certain` pixels)

| Year | Index | Median | % pixels > 0 | Otsu Threshold | Separability |
|---|---|---|---|---|---|
| 2016 | NDWI | 0.414 | 75.0 | 0.126 | 0.759 |
| 2016 | MNDWI | 0.601 | 83.2 | 0.304 | 0.754 |
| 2026 | NDWI | 0.630 | 77.3 | 0.193 | 0.837 |
| 2026 | MNDWI | 0.826 | 86.8 | 0.421 | 0.809 |

Separability is the ratio of between-class variance from Otsu to total variance (0–1). It only measures how easily the histogram can be split into two classes and does not yet indicate field accuracy. In 2016 the two indices are effectively tied (0.759 vs 0.754); in 2026 NDWI is slightly higher (0.837 vs 0.809), so the difference is small and not yet sufficient to claim one index is better. The 2016 medians are higher than in the old sample (NDWI 0.287 → 0.414) because SCL class 2 is now excluded from the statistics, not because the imagery changed.

## 18.3 Preliminary Results from Notebook 05: Water Area from Segmentation

| Year | Index | Method | Threshold | Percentage of valid pixels as water | Water area (km²) |
|---|---|---|---|---|---|
| 2016 | NDWI | Fixed | 0.000 | 72.1 | 12.006 |
| 2016 | NDWI | Otsu | 0.126 | 64.2 | 10.699 |
| 2016 | MNDWI | Fixed | 0.000 | 79.4 | 13.229 |
| 2016 | MNDWI | Otsu | 0.304 | 62.7 | 10.450 |
| 2026 | NDWI | Fixed | 0.000 | 77.3 | 13.101 |
| 2026 | NDWI | Otsu | 0.193 | 72.2 | 12.239 |
| 2026 | MNDWI | Fixed | 0.000 | 86.8 | 14.701 |
| 2026 | MNDWI | Otsu | 0.421 | 72.6 | 12.307 |

Observation: water area depends strongly on the threshold (MNDWI 2016 drops from 79.4% to 62.7% between T = 0 and Otsu). Percentages are relative to the valid footprint (166,559 px in 2016, 169,395 px in 2026); the Otsu threshold itself is computed on `certain` pixels only. The baseline T = 0 is not yet validated and may overestimate water area in mud zones, aquaculture ponds, and inundation areas. The area difference between 2016 and 2026 must not yet be interpreted as erosion or rob, because the tidal conditions on the two dates are unknown.

## 18.4 Preliminary Results from Notebook 06: Edge Characteristics (MNDWI Otsu mask after Opening and Closing)

| Year | Method | Edge pixels | Number of components | Small components (< 20 px) |
|---|---|---|---|---|
| 2016 | Morphological Gradient | 11,605 | 70 | 17 |
| 2016 | 1-pixel thin boundary from mask | 5,860 | 71 | 33 |
| 2016 | Canny on mask | 7,745 | 82 | 28 |
| 2016 | Canny directly on the index image | 22,429 | 805 | 483 |
| 2026 | Morphological Gradient | 11,855 | 49 | 7 |
| 2026 | 1-pixel thin boundary from mask | 5,946 | 51 | 18 |
| 2026 | Canny on mask | 7,719 | 64 | 16 |
| 2026 | Canny directly on the index image | 15,234 | 519 | 328 |

Observation: Canny run directly on the index image produces hundreds of small edge fragments (noise), whereas Canny on the segmentation mask is much cleaner. At this level, edge quality is assessed only from continuity and noise count, not from agreement with the reference shoreline.

## 18.5 Preliminary Results from Notebook 07: Feature Extraction

Notebook 07 works on the clean MNDWI Otsu mask (opening 3×3, closing 5×5, Otsu from `certain` pixels) and extracts **all** water–land boundary arcs in the interior zone, not just the longest contour. All arcs are needed because the mask is fragmented by ponds, dikes, and channels; the longest arc in 2016 and the longest arc in 2026 are not the same coastal reach. Arcs start at the northern endpoint when that direction keeps water on the right; otherwise they start at the other endpoint so water stays on the right. Open arcs (shoreline) and closed arcs (ponds fully inside the zone) are reported separately.

**Arc inventory at `MIN_ARC = 60 px` (≈600 m):**

| Year | Arcs | Open | Closed | Total boundary (km) | Median entropy, open (bit) | Median entropy, closed (bit) | Median FD RMSE, K = 32, open (m) |
|---|---|---|---|---|---|---|---|
| 2016 | 26 | 21 | 5 | 59.70 | 2.55 | 2.80 | 3.89 |
| 2026 | 21 | 10 | 11 | 61.48 | 2.72 | 2.86 | 3.16 |

The total boundary length is nearly equal, but the open/closed split changes (2016: 21/5; 2026: 10/11). This reflects a difference in mask connectivity—more isolated ponds in 2026—not proof that the physical shoreline became ponds. Descriptors are therefore reported by arc type and are not paired one-to-one in this notebook.

**Sensitivity to the minimum arc length:**

| `MIN_ARC` | 2016 arcs / total km | 2026 arcs / total km |
|---|---|---|
| 30 px | 33 / 62.88 | 29 / 65.04 |
| 60 px | 26 / 59.70 | 21 / 61.48 |
| 120 px | 14 / 47.37 | 14 / 54.70 |

At 60 px, about 95% of the total boundary length found at 30 px is retained, while fragments shorter than 600 m are removed. The 60 px value is fixed on the 2016 development data and applied unchanged to 2026.

**Chain code.** The direction distribution is stable between years: Tenggara (17.6% in 2016 vs 18.2% in 2026), Barat laut (15.9% vs 16.0%), and Selatan (14.7% vs 15.1%). The L1 histogram distance is 0.130. Median turning angle is 29–31° and the median diagonal-step share is 47–55%, consistent with a northwest–southeast coast cut by ponds and dikes.

**Fourier reconstruction (median RMSE over arcs, metres):**

| Arc type | Year | K = 8 | K = 16 | K = 32 | K = 32, p90 |
|---|---|---|---|---|---|
| Open | 2016 | 23.17 | 9.73 | 3.89 | 12.35 |
| Open | 2026 | 21.19 | 9.40 | 3.16 | 16.21 |
| Closed | 2016 | 5.51 | 2.63 | 0.92 | 1.26 |
| Closed | 2026 | 9.93 | 4.02 | 1.23 | 2.45 |

The longest open arc reaches 12.3 m (2016) and 11.3 m (2026) at K = 32. K = 16 already gives a median below 10 m, but the 90th percentile remains 30–41 m; K = 32 is the better compromise for a 10 m grid.

**Descriptive 2016–2026 comparison (arcs are not matched one-to-one):**

| Arc type | Median-spectrum cosine | Relative spectrum distance | L1 direction histogram |
|---|---|---|---|
| Open | 0.9954 | 0.1928 | 0.1297 |
| Closed | 0.9959 | 0.4131 | 0.2460 |

The overall shape is similar, while differences sit in higher harmonics and in which arcs are present. These numbers are **not** a shoreline-change measurement; spatial matching and displacement are left to Notebook 09.

**Outputs:** `results/metrics/07_busur.csv`, `07_chain_code.csv`, `07_fd.csv`, `07_rekonstruksi.csv`, `07_sensitivitas_panjang.csv`, `07_histogram_arah.csv`, `07_ringkasan.csv`, `07_perbandingan_2016_2026.csv`; figures `results/maps/07_busur_pantai.png` and `results/figures/07_chain_code_arah.png`, `07_histogram_arah.png`, `07_spektrum_fd.png`, `07_rekonstruksi.png`, `07_error_rekonstruksi.png`; arc point CSV `data/processed/contours/shoreline_arcs_<year>.csv`.

## 18.6 Preliminary Results from Notebook 08: Invariance Testing

Notebook 08 tests all 47 arcs from Notebook 07 (31 open, 16 closed; 282 test rows) under translation, rotation, scale, endpoint reversal, and cyclic start shift.

| Test | Chain code result | Fourier descriptor, relative magnitude distance |
|---|---|---|
| Translation (+50, +30) px | 100% identical codes | median 3.1e-15 (open), 4.8e-15 (closed) |
| Rotation 90° | 100% after a −2 code shift | median 6.1e-15 (open), 1.5e-14 (closed) |
| Rotation 30° | 15° angular error on all 47 arcs | median 1.4e-14 (open), 2.0e-14 (closed) |
| Scale 2× and 0.5× | 100% identical codes | 7e-15 to 2.5e-14 |
| Endpoint reversal (open) | 100% after reversing and adding 4 (mod 8) | median 6.2e-15 |
| Cyclic start shift, 25% (closed) | 100% identical after the cyclic shift | median 2.83e-5, maximum 1.82e-4 |

The Fourier magnitudes are invariant to translation, rotation, scale, and endpoint reversal at the 1e-15–1e-13 level, well below the 1e-9 numerical threshold; the median cosine is 1.000. The small residual for a cyclic start shift of a closed arc (2.8e-5 median) comes from the 1024-point resampling grid starting at a different vertex, not from a shape change. Chain code is exact only when the rotation falls on the 45° direction grid; a 30° rotation loses direction detail, which is the expected quantization limit of an 8-direction code.

These tests verify mathematical properties on the same shape; they are not an accuracy assessment. Invariance to position and scale must not be used to discard the original UTM coordinates needed for erosion measurement.

**Outputs:** `results/metrics/08_invariansi.csv`, `08_ringkasan_invariansi.csv`; figures `results/figures/08_contoh_transformasi.png`, `08_invariansi_chain.png`, `08_invariansi_fd.png`, `08_spektrum_sebelum_sesudah.png`.

## 18.7 Preliminary Results from Notebook 09: Shoreline Change

Notebook 09 measures the waterline change between the 2016 (development) and 2026 (test) scenes. The shoreline is split into the **sea-connected component** and **isolated ponds**; each transect is classified by the water body on its normal side, not by the open/closed flag. Anchors are placed every 5 px (≈50 m) on the 26 arcs of Notebook 07; each anchor is matched to the nearest 2026 boundary of the same class. NSM is the signed offset along the shore normal (+ = water body shrinks; on the sea that means seaward/accretion); EPR = NSM / 9.87 yr. The stable band is ±10 m (1 px).

**Transect inventory and quality at `STEP_PX = 5`:** 985 anchors (700 sea, 285 pond). 22.4% have a tangential offset above 50 m, 21.8% a nearest-boundary distance above 100 m, and 17.3% have NSM exactly 0 (coincident boundaries).

**NSM by class (all anchors → `tan ≤ 50 m` → `tan ≤ 50 m & dist ≤ 100 m`):**

| Class | Filter | n | Median NSM (m) | P10 (m) | P90 (m) | Stable (%) | Water loss (%) | Water gain (%) | Median EPR (m/yr) |
|---|---|---|---|---|---|---|---|---|---|
| Sea | all | 700 | −8.9 | −130.1 | 36.8 | 36.7 | 15.9 | 47.4 | −0.91 |
| Sea | tan | 526 | −7.1 | −83.7 | 17.2 | 46.8 | 12.0 | 41.3 | −0.72 |
| Sea | tan + dist | 470 | −7.1 | −44.7 | 12.1 | 52.3 | 11.1 | 36.6 | −0.72 |
| Pond | all | 285 | 0.0 | −43.2 | 35.9 | 37.2 | 30.2 | 32.6 | 0.00 |
| Pond | tan | 238 | 0.0 | −36.7 | 29.4 | 42.9 | 27.7 | 29.4 | 0.00 |

Sign convention: negative NSM = water gained area (waterline moved landward on the coast); positive = water lost (seaward). The 132 sea anchors with |NSM| > 100 m all have a nearest-boundary distance above 100 m; they cluster in the east and south-west where 2026 ponds join the main water body. The conservative filter therefore isolates the local displacement: median −7.1 m, P10 −44.7 m, P90 +12.1 m, 52.3% stable. The median is below the ±10 m stable band, so the core result is a waterline shift at the grid noise floor, not a detected erosion rate.

**Alongshore split (sea, `tan ≤ 50 m`):** west 366 anchors (median −4.5 m, P10 −76.4 m, P90 +18.4 m, 49.2% stable, 37.7% water gain); east 160 anchors (median −9.7 m, P10 −91.0 m, P90 +0.5 m, 41.2% stable, 49.4% water gain). The east has almost no seaward transects and more water gain.

**Area vs position.** On the 166,551 px common footprint: water 2016 → land 2026 0.971 km² (5.83%); land 2016 → water 2026 2.578 km² (15.47%); net +1.607 km². Total water 10.71 → 12.43 km², the sea-connected component 8.93 → 10.51 km², isolated ponds 1.78 → 1.91 km² (23 → 24 components). The area gain is concentrated in newly connected ponds and cannot be converted into a uniform shoreline rate; the median displacement stays around 7 m.

**Sensitivity (sea, `tan ≤ 50 m`):** MNDWI Otsu n = 526, median −7.1 m, EPR −0.72 m/yr, 46.8% stable, 41.3% water gain; NDWI Otsu n = 579, −8.3 m, −0.84 m/yr, 37.0%, 45.6%; MNDWI T = 0 n = 396, −8.9 m, −0.91 m/yr, 40.7%, 45.5%. The direction is consistent; the median changes by about 2 m, well below the 10 m band. The pond class is not comparable across configurations (the T = 0 mask merges ponds into the sea, leaving 10 anchors after the tan filter).

**Caveats.** The result is a waterline displacement at acquisition time, not a tide-corrected erosion rate: 2016 tide heights are unavailable and 2026 is a prediction (1.68 m vs 1.58 m). LRR is not reported because two epochs make it identical to EPR. Offsets are quantized by the 10 m grid, which produces the comb-like histogram. No accuracy metric is claimed.

**Outputs:** `results/metrics/09_transect.csv`, `09_ringkasan.csv`, `09_sensitivitas.csv`, `09_sektor.csv`, `09_komponen_air.csv`, `09_perubahan_luas.csv`; maps `results/maps/09_overlay_garis_pantai.png`, `09_perubahan_kelas_air.png`; figures `results/figures/09_profil_nsm.png`.

## 18.8 Preliminary Results from Notebook 10: Comparative Analysis

Notebook 10 reads the metric CSVs from Notebooks 02–09 (135 comparison rows) and writes the evaluation status table. No segmentation is recomputed.

| Stage | Comparison | Result |
|---|---|---|
| Enhancement | entropy and edge contrast | CLAHE 7.89 bit, 11.22× (2016) / 10.17× (2026); stretch 7.74/7.83 bit, 8.97×/8.74×; visualization only |
| Water index | Otsu separability | 2016 NDWI 0.759 vs MNDWI 0.754; 2026 NDWI 0.837 vs MNDWI 0.809; difference ≤ 0.028, no decisive winner |
| Threshold | water fraction, fixed T = 0 vs Otsu | fixed exceeds Otsu by 5.1–16.7 percentage points; Otsu thresholds 0.126–0.421; T = 0 not validated |
| Edge detection | components / small fragments | Morph. Gradient 70/49 components, 17/7 fragments; Canny on mask 82/64, 28/16; thin boundary 71/51, 33/18; Canny on index 805/519, 483/328 |
| Contours | arc inventory | 26 → 21 arcs; open 51.51 → 33.82 km; closed 8.19 → 27.67 km |
| Fourier descriptor | reconstruction and invariance | median RMSE K = 32: 3.89/3.16 m open, 0.92/1.23 m closed; K = 16 is 9.4–9.7 m open; FD distance 1e-15–1e-13, 2.8e-5 for closed start shift |
| Chain code | invariance | 100% identical for grid-aligned transforms; 15° error for 30° rotation |
| Shoreline change | NSM sensitivity | median −7.1 to −8.9 m across three segmentation configs; water gain 41–46%; stable 37–47% |

**Evaluation status (13 rows in `10_evaluasi.csv`):** 7 metrics computed, 3 pending labels (segmentation IoU/Dice/P/R/F1/Accuracy; best fixed threshold; boundary MBD/MAE/RMSE), 1 not computable (LRR), 1 unavailable (tide correction), 1 out of scope (multiclass classification).

**Provisional conclusion.** The defensible pipeline is raw reflectance → MNDWI (tied with NDWI on separability, kept for continuity with 05–09) → Otsu → morphological cleanup → mask contour → FD with K = 32, with NSM/EPR measured on the sea class. This ranking is based on proxy metrics only; it is not an accuracy result. The 2016–2026 change is a waterline displacement (median ≈ 7 m landward, tail 45–90 m in the east and south-west), not a tide-corrected erosion rate or proof of repeated rob.

**Outputs:** `results/metrics/10_komparasi.csv`, `10_evaluasi.csv`; figures `results/figures/10_perbandingan_praproses.png`, `10_perbandingan_indeks.png`, `10_perbandingan_tepi.png`, `10_perbandingan_deskriptor.png`, `10_sensitivitas_nsm.png`.

## 18.9 Full Pipeline Rerun (Notebook 11)

`11_full_pipeline.ipynb` starts from the clipped, **unmasked** 10 m bands plus SCL, rebuilds the three-state mask, and reruns preprocessing, enhancement, indices, segmentation, edges, contours/descriptors, invariance, shoreline change, and the comparative summary in one file. It is a reproducibility check and a compact demonstration, not a replacement for 02–10; it writes only `11_*` outputs.

**Parity:** 99/99 checks pass at the precision of the reference CSVs — 02 valid/certain/cloud counts and AOI area; 03 entropy and edge gain; 04 separability and Otsu thresholds; 05 water fraction and area; 06 edge pixels and small components; 07 arc counts, lengths, and K = 32 RMSE; 08 FD relative distances; 09 NSM medians, net area, sea-component area, and sensitivity medians. The parity table is `results/metrics/11_paritas.csv`; any future mismatch is reported as `BEDA` instead of being hidden.

**Outputs:** `results/metrics/11_ringkasan_pipeline.csv` (71 rows), `11_paritas.csv` (99 rows), `11_evaluasi.csv` (13 status rows). Each implementation step now ends with its own figure: `11_praproses_mask.png` (§4.1, three-state mask and the `valid`/`certain` masks), `11_enhancement.png` (§4.2), `11_indeks.png` (§4.3, indices with the Otsu level drawn on the histogram), `11_segmentasi.png` (§4.4, the four index × method combinations), `11_tepi.png` (§4.5, clean mask plus four edge maps), `11_kontur_deskriptor.png` (§4.6, arcs, FD magnitude spectrum, K = 8/16/32 reconstruction), `11_invariansi.png` (§4.7, FD and chain-code invariance per transform), `11_perubahan_pantai.png` (§4.8), and `11_komparasi.png` (§4.9). The accuracy cells still skip: labels remain unfilled, and the result is still an uncorrected waterline displacement, not an erosion rate.

## 18.10 Not Yet Filled

| Item | Requirement |
|---|---|
| IoU, Dice, Precision, Recall, F1, Accuracy for segmentation (Section 8.2) | Point labels in `data/ground_truth/labels_*.geojson`; labels pending |
| Best fixed threshold from the 2016 sweep | 2016 point labels (or a rasterized mask); pending |
| Precision, Recall, F1, Mean Boundary Distance, MAE, RMSE for boundaries (Section 8.3) | Point labels, or a manually digitized shoreline; pending |
| Final conclusion on the best index and method (Section 7) | The provisional ranking in §18.8 is based on proxy metrics; final ranking requires the accuracy metrics above |
| LRR | Requires at least three observation periods; with two epochs LRR ≡ EPR and is not reported |
| Tide correction of the 2016–2026 change | 2016 tide heights unavailable; 2026 prediction only |
| Interpretation of the change as erosion or rob | Needs tide data and labels; currently reported as waterline displacement only |
| Multiclass classification (water/land/mangrove) | Out of scope; requires an annotated dataset |

---

**Project Status:** Acquisition is complete for Sentinel-2 and Landsat.
Preprocessing, the 04–06 re-run on the cloud-masked 10 m scenes, the 07–08
feature-extraction/invariance work, and the 09–10 shoreline-change/comparative
analysis and the Notebook 11 end-to-end rerun are complete. Accuracy evaluation awaits the point labels; no method
is claimed superior on accuracy. The remaining work is annotation, then IoU,
Dice, F1, the best fixed threshold, boundary MBD/MAE/RMSE, and the final
conclusion.

**Implementation principle:** Each technique will be implemented, visualized, evaluated, and compared. Accuracy values, invariance test results, erosion rates, and final library versions will only be filled in after the experiments are actually performed.
