# PROJECT.md
# Detection of Shoreline Retreat due to Coastal Erosion and Tidal Flooding in the Demak Coastal Area

**Course:** Digital Image Processing
**Project Category:** Remote Sensing Image Analysis
**Study Area:** Timbulsloko Village, Demak Regency, Central Java, Indonesia
**Status:** Implementation in progress. Notebook 01 (preprocessing) and Notebooks 04–06 (water index, segmentation, boundary detection) are available. Evaluation against ground truth is pending water–land masks (see Section 18).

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

The dataset collected so far (the `pcd.zip` package) contains only Sentinel-2 L2A. Landsat 8/9 imagery has not been used.

| Attribute | Year 2016 | Year 2026 |
|---|---|---|
| Sensor / level | Sentinel-2 L2A | Sentinel-2 L2A |
| Acquisition date | 12 August 2016 | 26 June 2026 |
| Bands | B03 (Green), B04 (Red), B08 (NIR), B11 (SWIR1) | B03, B04, B08, B11 |
| Format | Per-band GeoTIFF, float32 reflectance ("Raw" variant) | same |
| Grid size | 585 × 587 pixels | 585 × 587 pixels |
| Coordinate system | EPSG:4326 (degrees) | EPSG:4326 (degrees) |
| Pixel size | about 9.9 m (10 m grid) | about 9.9 m (10 m grid) |
| Valid pixels | 178,916 (52.1%) | 178,916 (52.1%) |
| Nodata pixels | 47.9% (value 0 at the tilted image edges) | 47.9% |
| Water index bands | B03, B08, B11 | B03, B08, B11 |

Data usage notes:

1. Band B11 (SWIR1, originally 20 m) is already on the same grid as B03 and B08, so NDWI and MNDWI are computed on a consistent 10 m grid.
2. Nodata pixels must be excluded from histograms, Otsu threshold determination, edge extraction, and all evaluation metrics. Otherwise, the image border is read as shoreline and accuracy values become overly optimistic.
3. Cloud data (SCL/QA) is not included in the package. Residual cloud checks are done visually in Notebook 01.
4. There is only one image per year. The tidal conditions on the two dates are unknown, so the waterline position difference between 2016 and 2026 cannot be separated from tidal effects (see Section 6.3).
5. Data split: 2016 as development data (parameter selection), 2026 as test data. With only two dates, there is no separate validation data, so this is recorded as a limitation.

### 3.2 Supporting Data

| Data | Source | Purpose |
|---|---|---|
| Reference shoreline data | Manual digitization or BIG (Geospatial Information Agency) | Ground truth |
| High-resolution imagery | Google Earth or other available sources | Visual interpretation |
| Tidal data | BIG or oceanographic sources | Interpretation and waterline position correction |
| Digital Elevation Model (DEM) | Available elevation data | Topographic analysis and inundation indication |
| Study area boundary | BIG or GIS digitization | Create a Region of Interest (ROI) |

### 3.3 Ground Truth

Ground truth is used to evaluate segmentation and shoreline extraction results.

Ground truth sources:

1. Manually annotated water and land masks.
2. Manually digitized shoreline.
3. High-resolution imagery available for a period close to the satellite image acquisition date.
4. GPS field measurements, if available.

Ground truth must be created independently of the algorithm results being tested. If visual digitization is used, the image source, date, scale, and interpretation uncertainty must be recorded.

**Current ground truth status:** the files `GroundTruth_2016.png` and `GroundTruth_2026.png` inside `pcd.zip` are figure images (Original Image, Histogram Stretching, CLAHE) with red lines drawn over the CLAHE panel. These files cannot yet be used to compute IoU, Dice, or F1 because:

1. their image sizes (4245 × 1349 and 5345 × 1833 pixels) differ from the raster (585 × 587 pixels) and they are not georeferenced;
2. they are annotation lines or circles, not binary water–land masks;
3. they cover a three-panel figure, so they are not pixel-aligned with the satellite image.

What is needed: a binary water–land mask per year (white = water, black = land) aligned with the 585 × 587 raster, named `GT_mask_2016.png` and `GT_mask_2026.png`, placed in the `pcd/2016/` and `pcd/2026/` folders. Notebooks 04–06 look for these files automatically.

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

| Stage | Evaluation |
|---|---|
| Cloud Masking | Check for remaining clouds and shadows |
| Geometric Registration | RMSE of control points or tie points |
| Contrast Enhancement | Histogram change, local contrast, and visualization |

### 8.2 Segmentation Evaluation

Ground truth is a manually annotated water and land mask.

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

Ground truth is a manually digitized shoreline.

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

**Implementation note:** Notebooks 04, 05, and 06 are worked on as three separate files according to the table above: `notebooks/04_water_index.ipynb`, `notebooks/05_segmentation.ipynb`, and `notebooks/06_edge_detection.ipynb`. Each notebook can be run independently. The functions used are in `src/water_index.py`, `src/segmentation.py`, `src/edge_detection.py`, and `src/evaluation.py`. Imagery is read from `data/raw/sentinel2/<year>/`, ground truth masks from `data/ground_truth/masks/`, processed outputs are written to `data/processed/` (ndwi, mndwi, segmentation, edges, contours), and figures, maps, and tables to `results/figures`, `results/maps`, and `results/metrics`. Notebooks 01–03 are handled separately by Fauzan.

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
│   └── 10_comparative_analysis.ipynb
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

# 18. Implementation Status and Preliminary Results (Notebooks 04–06)

**Implementer:** Fikhar Riyazul Islam (11240131)
**Files:** `notebooks/04_water_index.ipynb`, `notebooks/05_segmentation.ipynb`, `notebooks/06_edge_detection.ipynb`
**Data:** Sentinel-2 L2A, 12 Aug 2016 and 26 Jun 2026 (see Section 3.1.1)
**Important:** the numbers below are computed directly from the imagery without ground truth. They describe index distributions and segmented area, **not accuracy**. IoU, Dice, Precision, Recall, F1, and Mean Boundary Distance are not filled in yet because they await correct ground truth masks (Section 3.3).

## 18.1 Configuration Used

| Notebook | Technique | Parameters |
|---|---|---|
| 04 | NDWI and MNDWI | NDWI = (B03 − B08)/(B03 + B08); MNDWI = (B03 − B11)/(B03 + B11); nodata pixels excluded |
| 05 | Fixed Threshold | T = 0 as baseline; sweep T from −0.30 to 0.40 (step 0.02); best T determined on 2016 once ground truth is available |
| 05 | Otsu Threshold | computed on valid pixels only |
| 06 | Morphological Operations | elliptical kernel: Opening 3×3, then Closing 5×5; Morphological Gradient 3×3 |
| 06 | Canny | Gaussian σ = 1.0; hysteresis thresholds 50 and 150 on the mask; edge components smaller than 20 pixels are treated as noise |
| 06 | Boundary evaluation | matching tolerance of 1 and 2 pixels (about 10 and 20 m); edges within 3 pixels of nodata areas are removed |
| All | Random seed | 42 |

## 18.2 Preliminary Results from Notebook 04: Water Index Distribution (valid pixels)

| Year | Index | Median | % pixels > 0 | Otsu Threshold | Separability |
|---|---|---|---|---|---|
| 2016 | NDWI | 0.287 | 72.1 | 0.163 | 0.720 |
| 2016 | MNDWI | 0.472 | 79.4 | 0.339 | 0.744 |
| 2026 | NDWI | 0.630 | 76.9 | 0.206 | 0.837 |
| 2026 | MNDWI | 0.828 | 86.9 | 0.423 | 0.811 |

Separability is the ratio of between-class variance from Otsu to total variance (0–1). It only measures how easily the histogram can be split into two classes and does not yet indicate field accuracy. In 2016, MNDWI was slightly higher, while in 2026 NDWI was slightly higher, so the difference is small and not yet sufficient to claim one index is better.

## 18.3 Preliminary Results from Notebook 05: Water Area from Segmentation

| Year | Index | Method | Threshold | Percentage of valid pixels as water | Water area (km²) |
|---|---|---|---|---|---|
| 2016 | NDWI | Fixed | 0.000 | 72.1 | 12.62 |
| 2016 | NDWI | Otsu | 0.163 | 60.2 | 10.55 |
| 2016 | MNDWI | Fixed | 0.000 | 79.4 | 13.90 |
| 2016 | MNDWI | Otsu | 0.339 | 59.4 | 10.41 |
| 2026 | NDWI | Fixed | 0.000 | 76.9 | 13.48 |
| 2026 | NDWI | Otsu | 0.206 | 71.2 | 12.48 |
| 2026 | MNDWI | Fixed | 0.000 | 86.9 | 15.22 |
| 2026 | MNDWI | Otsu | 0.423 | 72.6 | 12.72 |

Observation: water area depends strongly on the threshold (MNDWI 2016 drops from 79.4% to 59.4% between T = 0 and Otsu). The baseline T = 0 is not yet validated and may overestimate water area in mud zones, aquaculture ponds, and inundation areas. The area difference between 2016 and 2026 must not yet be interpreted as erosion or rob, because the tidal conditions on the two dates are unknown.

## 18.4 Preliminary Results from Notebook 06: Edge Characteristics (MNDWI Otsu mask after Opening and Closing)

| Year | Method | Edge pixels | Number of components | Small components (< 20 px) |
|---|---|---|---|---|
| 2016 | Morphological Gradient | 13,472 | 46 | 6 |
| 2016 | 1-pixel thin boundary from mask | 6,741 | 53 | 22 |
| 2016 | Canny on mask | 9,017 | 61 | 16 |
| 2016 | Canny directly on the index image | 24,352 | 742 | 421 |
| 2026 | Morphological Gradient | 12,259 | 56 | 15 |
| 2026 | 1-pixel thin boundary from mask | 6,132 | 57 | 23 |
| 2026 | Canny on mask | 8,067 | 70 | 22 |
| 2026 | Canny directly on the index image | 15,584 | 507 | 331 |

Observation: Canny run directly on the index image produces hundreds of small edge fragments (noise), whereas Canny on the segmentation mask is much cleaner. At this level, edge quality is assessed only from continuity and noise count, not from agreement with the reference shoreline.

## 18.5 Not Yet Filled

| Item | Requirement |
|---|---|
| IoU, Dice, Precision, Recall, F1, Accuracy for segmentation (Section 8.2) | Water–land ground truth masks for 2016 and 2026 |
| Best fixed threshold from the 2016 sweep | 2016 ground truth mask |
| Precision, Recall, F1, Mean Boundary Distance, MAE, RMSE for boundaries (Section 8.3) | Ground truth mask, or digitized shoreline |
| Conclusion on the best index and method (Section 7) | All evaluations above |
| Interpretation of the 2016–2026 change as erosion or rob | Tidal data for the acquisition dates and spatial validation |

---

**Project Status:** Implementation in progress. Notebooks 04–06 have been run on the Sentinel-2 data for 2016 and 2026. Accuracy evaluation awaits ground truth.

**Implementation principle:** Each technique will be implemented, visualized, evaluated, and compared. Accuracy values, invariance test results, erosion rates, and final library versions will only be filled in after the experiments are actually performed.
