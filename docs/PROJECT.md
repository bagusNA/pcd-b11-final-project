# PROJECT.md
# Deteksi Kemunduran Garis Pantai akibat Abrasi dan Rob di Pesisir Demak

**Mata Kuliah:** Pengolahan Citra Digital
**Kategori Proyek:** Analisis Citra Penginderaan Jauh
**Lokasi Penelitian:** Desa Timbulsloko, Kabupaten Demak, Jawa Tengah, Indonesia
**Status:** Perencanaan dan pengembangan metodologi

---

## 1. Informasi Proyek

| Komponen | Keterangan |
|---|---|
| Nama Proyek | Deteksi Kemunduran Garis Pantai akibat Abrasi dan Rob di Pesisir Demak |
| Lokasi | Pesisir Demak, Jawa Tengah |
| Objek Penelitian | Batas antara badan air dan daratan (garis pantai) |
| Dataset | Landsat 8/9 dan Sentinel-2 |
| Format Data | Citra satelit multispektral |
| Bahasa Pemrograman | Python |
| Platform | Google Colab dan Google Earth Engine |
| Metode Indeks Air | NDWI dan MNDWI |
| Metode Segmentasi | Fixed Threshold dan Otsu Threshold |
| Metode Deteksi Batas | Morphological Operation dan Canny Edge Detection |
| Ekstraksi Fitur | Chain Code dan Fourier Descriptor |
| Analisis Perubahan | Perbandingan posisi garis pantai dan transek |

---

## 2. Latar Belakang

Pada 7 Oktober 2026, pemerintah mengumumkan proyek pembangunan tanggul laut Pantura sepanjang 575 kilometer yang diawali dengan penanaman mangrove di Desa Timbulsloko, Kabupaten Demak. Program tersebut merupakan bagian dari pendekatan perlindungan pesisir yang menggabungkan infrastruktur fisik (*grey infrastructure*) dan solusi berbasis alam (*nature-based solution*), seperti penanaman mangrove.

Sumber: [Katadata - Giant Sea Wall Pantura Dimulai dengan Penanaman Mangrove di Demak](https://katadata.co.id/ekonomi-hijau/investasi-hijau/6ac63c3907686/giant-sea-wall-pantura-dimulai-dengan-penanaman-mangrove-di-demak).

Wilayah pesisir Demak menghadapi permasalahan abrasi, banjir rob, sedimentasi, dan perubahan kondisi lingkungan pesisir. Kondisi tersebut dapat menyebabkan perubahan posisi garis pantai serta berkurangnya luas daratan.

Penginderaan jauh menggunakan citra satelit memungkinkan pengamatan perubahan wilayah pesisir secara multitemporal. Citra Landsat 8/9 dan Sentinel-2 menyediakan informasi spektral yang dapat dimanfaatkan untuk membedakan badan air dan daratan.

Proyek ini menerapkan teknik pengolahan citra digital mulai dari pra-pemrosesan, peningkatan kualitas citra, transformasi indeks spektral, segmentasi, deteksi tepi, hingga ekstraksi fitur bentuk kontur.

Hasil pengolahan kemudian digunakan untuk memperoleh representasi garis pantai dan membandingkan perubahan bentuk serta posisinya pada beberapa periode pengamatan.

### 2.1 Problem Statement

Bagaimana menerapkan dan membandingkan teknik pengolahan citra digital pada citra satelit Landsat 8/9 dan Sentinel-2 untuk memperoleh garis pantai secara otomatis serta mengidentifikasi perubahan bentuk dan posisi garis pantai di wilayah pesisir Demak?

Permasalahan teknis yang dikaji:

1. Bagaimana pengaruh preprocessing dan peningkatan kualitas citra terhadap keterlihatan batas air dan daratan?
2. Bagaimana perbedaan hasil NDWI dan MNDWI dalam mengidentifikasi badan air?
3. Bagaimana efektivitas Fixed Threshold dan Otsu Threshold dalam melakukan segmentasi?
4. Bagaimana Morphological Operation dan Canny Edge Detection membantu memperoleh batas garis pantai?
5. Bagaimana Chain Code dan Fourier Descriptor merepresentasikan karakteristik bentuk garis pantai?
6. Bagaimana hasil ekstraksi garis pantai dapat digunakan untuk mengukur perubahan posisi antartahun?

### 2.2 Tujuan Proyek

1. Mengimplementasikan minimal lima teknik pengolahan citra digital dalam satu pipeline.
2. Meningkatkan kualitas citra satelit sebelum proses segmentasi.
3. Membandingkan efektivitas NDWI dan MNDWI.
4. Membandingkan metode thresholding untuk memisahkan badan air dan daratan.
5. Mengekstraksi batas air dan daratan sebagai kontur garis pantai.
6. Mengimplementasikan Chain Code dan Fourier Descriptor sebagai metode ekstraksi fitur.
7. Mengevaluasi hasil setiap tahapan menggunakan data referensi.
8. Menganalisis perubahan posisi garis pantai berdasarkan hasil ekstraksi multitemporal.

### 2.3 Ruang Lingkup

Fokus utama proyek adalah pengolahan citra digital dan ekstraksi garis pantai.

Deteksi abrasi dilakukan melalui analisis perubahan posisi garis pantai pada beberapa waktu pengamatan.

Untuk rob, hasil citra dapat digunakan untuk mengidentifikasi indikasi genangan air pada waktu perekaman. Namun, satu citra optik tidak cukup untuk membuktikan kejadian rob berulang. Interpretasi rob membutuhkan informasi tambahan seperti waktu pasang surut, data ketinggian air, dan elevasi wilayah.

---

## 3. Dataset dan Sumber Data

### 3.1 Dataset Citra Satelit

Dua sumber citra utama yang digunakan:

| Dataset | Resolusi Spektral | Kanal yang Digunakan | Kegunaan |
|---|---|---|---|
| Landsat 8/9 Collection 2 Level-2 | 30 meter | Green, NIR, SWIR1 | Analisis garis pantai multitemporal |
| Sentinel-2 Level-2A | Green dan NIR 10 meter; SWIR1 20 meter | B3, B8, B11 | Ekstraksi garis pantai dengan detail spasial lebih tinggi |

Kanal yang digunakan untuk perhitungan indeks:

**Landsat 8/9:**
- Green: Band 3 (`SR_B3`)
- NIR: Band 5 (`SR_B5`)
- SWIR1: Band 6 (`SR_B6`)

**Sentinel-2:**
- Green: Band 3 (`B3`)
- NIR: Band 8 (`B8`)
- SWIR1: Band 11 (`B11`)

Koleksi data Google Earth Engine:

```python
# Landsat 8
LANDSAT/LC08/C02/T1_L2

# Landsat 9
LANDSAT/LC09/C02/T1_L2

# Sentinel-2 Surface Reflectance Harmonized
COPERNICUS/S2_SR_HARMONIZED
```

Perbedaan resolusi spasial harus diperhatikan. Untuk perbandingan NDWI dan MNDWI pada Sentinel-2, gunakan grid yang konsisten sesuai resolusi kanal yang digunakan. Untuk perbandingan langsung antarsensor, samakan proyeksi dan resolusi analisis, misalnya 30 meter.

### 3.2 Data Pendukung

| Data | Sumber | Kegunaan |
|---|---|---|
| Data garis pantai referensi | Digitasi manual atau BIG | Ground truth |
| Citra resolusi tinggi | Google Earth atau sumber lain yang tersedia | Interpretasi visual |
| Data pasang surut | BIG atau sumber oseanografi | Interpretasi dan koreksi posisi waterline |
| Digital Elevation Model (DEM) | Data elevasi yang tersedia | Analisis topografi dan indikasi genangan |
| Batas wilayah penelitian | BIG atau digitasi GIS | Membuat Region of Interest (ROI) |

### 3.3 Ground Truth

Ground truth digunakan untuk mengevaluasi hasil segmentasi dan ekstraksi garis pantai.

Sumber ground truth:

1. Mask air dan daratan hasil anotasi manual.
2. Garis pantai hasil digitasi manual.
3. Citra resolusi tinggi yang tersedia pada periode yang mendekati tanggal akuisisi citra satelit.
4. Pengukuran lapangan GPS apabila tersedia.

Ground truth harus dibuat secara independen dari hasil algoritma yang diuji. Jika menggunakan digitasi visual, sumber citra, tanggal, skala, dan ketidakpastian interpretasinya perlu dicatat.

---

# 4. Pipeline Pengolahan Citra Digital

Pipeline dirancang mengikuti tiga kelompok teknik yang diwajibkan dalam panduan tugas besar:

1. Preprocessing dan peningkatan kualitas citra.
2. Processing dan transformasi citra.
3. Analisis dan ekstraksi fitur.

Terdapat delapan teknik utama yang akan diimplementasikan dan dianalisis.

## 4.1 Preprocessing dan Peningkatan Kualitas Citra

Tahapan ini bertujuan memperbaiki kualitas data sebelum proses transformasi dan segmentasi.

### Teknik 1 — Cloud and Shadow Masking

**Tujuan:**

Menghilangkan gangguan berupa awan dan bayangan awan yang dapat memengaruhi nilai spektral citra.

**Metode:**

- Landsat: menggunakan QA_PIXEL.
- Sentinel-2: menggunakan Scene Classification Layer (SCL), dengan pilihan cloud probability sebagai data pendukung.

**Proses:**

1. Membaca citra satelit.
2. Mengidentifikasi piksel awan dan bayangan.
3. Membuat cloud mask.
4. Menghilangkan piksel yang terkontaminasi.
5. Menghasilkan citra bebas awan sejauh kualitas data memungkinkan.

**Output:**

Citra satelit yang telah melalui proses masking.

**Analisis:**

Membandingkan citra sebelum dan sesudah masking serta memeriksa apakah piksel awan dan bayangan masih tersisa.

### Teknik 2 — Geometric Registration dan Image Cropping

**Tujuan:**

Memastikan citra memiliki posisi geografis yang konsisten dan hanya mencakup area penelitian.

**Metode:**

- Geometric Registration.
- Region of Interest (ROI) Cropping.

**Proses:**

1. Memeriksa sistem koordinat citra.
2. Memeriksa kesesuaian posisi antarcitra.
3. Melakukan registrasi tambahan apabila ditemukan pergeseran geometrik.
4. Menentukan ROI di wilayah pesisir Demak.
5. Memotong citra berdasarkan ROI.
6. Menyamakan grid, ukuran piksel, dan proyeksi jika diperlukan.

**Output:**

Citra yang memiliki wilayah pengamatan dan referensi spasial konsisten.

**Analisis:**

Membandingkan posisi objek yang sama pada beberapa periode serta menghitung kesalahan registrasi menggunakan titik kontrol atau titik ikat.

### Teknik 3 — Contrast Enhancement

**Tujuan:**

Meningkatkan kontras visual agar perbedaan karakteristik badan air dan daratan lebih mudah diamati.

**Metode yang dibandingkan:**

1. Histogram Stretching.
2. Contrast Limited Adaptive Histogram Equalization (CLAHE).

**Proses:**

1. Membaca citra masukan.
2. Mengubah representasi citra ke format yang sesuai.
3. Menerapkan Histogram Stretching.
4. Menerapkan CLAHE.
5. Membandingkan hasil peningkatan kontras.
6. Menyimpan hasil visualisasi.

**Output:**

Citra dengan peningkatan kontras menggunakan dua metode berbeda.

**Analisis:**

- Perubahan distribusi histogram.
- Perbedaan kontras lokal dan global.
- Keterlihatan batas air dan daratan.
- Potensi munculnya noise akibat peningkatan kontras.

**Catatan:**

Contrast Enhancement digunakan untuk jalur visualisasi. Kanal reflektansi asli tetap digunakan untuk menghitung NDWI dan MNDWI agar transformasi kontras tidak mengubah nilai indeks spektral.

---

## 4.2 Processing dan Transformasi Citra

Tahapan ini bertujuan mengubah citra multispektral menjadi representasi yang lebih mudah digunakan untuk memisahkan badan air dan daratan.

### Teknik 4 — Water Index Transformation

**Tujuan:**

Mengidentifikasi badan air melalui perbedaan karakteristik pantulan spektral.

**Metode yang dibandingkan:**

1. Normalized Difference Water Index (NDWI).
2. Modified Normalized Difference Water Index (MNDWI).

**Rumus NDWI:**

```text
NDWI = (Green - NIR) / (Green + NIR)
```

**Rumus MNDWI:**

```text
MNDWI = (Green - SWIR1) / (Green + SWIR1)
```

**Proses:**

1. Membaca kanal Green, NIR, dan SWIR1.
2. Menghitung NDWI.
3. Menghitung MNDWI.
4. Menghasilkan citra indeks air.
5. Memvisualisasikan hasil menggunakan color map.
6. Membandingkan distribusi nilai indeks.

**Output:**

- Citra NDWI.
- Citra MNDWI.
- Histogram distribusi nilai indeks.

**Analisis:**

- Perbedaan karakteristik air dan daratan.
- Kemampuan membedakan badan air dan area terbangun.
- Pengaruh air keruh dan sedimentasi.
- Kemampuan membedakan area perairan dan vegetasi pesisir.

### Teknik 5 — Thresholding Segmentation

**Tujuan:**

Memisahkan piksel badan air dan daratan berdasarkan nilai indeks air.

**Metode yang dibandingkan:**

1. Fixed Threshold.
2. Otsu Threshold.

Adaptive Threshold dapat ditambahkan sebagai eksperimen tambahan apabila diperlukan.

**Fixed Threshold:**

Menggunakan nilai ambang yang ditentukan berdasarkan pengujian, termasuk nilai 0 sebagai baseline awal yang perlu divalidasi.

Contoh:

```python
water_mask = mndwi > threshold
land_mask = ~water_mask
```

**Otsu Threshold:**

Menggunakan distribusi histogram untuk menentukan nilai ambang secara otomatis.

**Proses:**

1. Menggunakan citra NDWI atau MNDWI.
2. Menentukan threshold manual.
3. Menghasilkan mask air dan daratan.
4. Menerapkan Otsu Threshold.
5. Menghasilkan mask kedua metode.
6. Membandingkan hasil segmentasi.

**Output:**

Mask biner air dan daratan dari masing-masing metode.

**Analisis:**

- Ketepatan pemisahan air dan daratan.
- Jumlah piksel salah klasifikasi.
- Noise pada wilayah pesisir.
- Kemampuan segmentasi pada daerah berlumpur dan bervegetasi.
- Pengaruh perubahan threshold terhadap hasil mask.

### Teknik 6 — Morphological Operation dan Edge Detection

**Tujuan:**

Memperbaiki hasil segmentasi serta memperoleh batas antara badan air dan daratan.

**Metode:**

1. Morphological Opening.
2. Morphological Closing.
3. Canny Edge Detection.

**Proses:**

1. Membaca mask hasil thresholding.
2. Menghilangkan noise menggunakan Morphological Opening.
3. Menutup celah kecil menggunakan Morphological Closing.
4. Menghasilkan batas objek menggunakan Morphological Gradient.
5. Melakukan deteksi tepi menggunakan Canny.
6. Membandingkan hasil batas dari masing-masing pendekatan.

**Output:**

- Mask hasil operasi morfologi.
- Citra tepi Canny.
- Kandidat garis batas air dan daratan.

**Analisis:**

- Kontinuitas garis batas.
- Jumlah noise dan edge yang tidak relevan.
- Kemampuan mempertahankan bentuk garis pantai.
- Perbedaan hasil Canny dan Morphological Gradient.

Canny Edge Detection tidak otomatis menghasilkan garis pantai. Tepi yang diperoleh harus diperiksa dan dikaitkan dengan batas air-daratan dari hasil segmentasi.

---

## 4.3 Analisis dan Ekstraksi Fitur

Tahapan ini bertujuan mengubah hasil deteksi batas menjadi representasi geometris yang dapat dianalisis.

### Teknik 7 — Contour Extraction dan Chain Code

**Tujuan:**

Mengekstraksi garis pantai sebagai kontur dan merepresentasikan arah perubahan bentuknya.

**Metode:**

- Contour Extraction.
- Freeman Chain Code (8-directional).

**Proses:**

1. Membaca mask hasil segmentasi dan perbaikan morfologi.
2. Mengekstraksi kontur menggunakan OpenCV.
3. Memilih kontur yang merepresentasikan batas air dan daratan pada ROI.
4. Mengubah urutan titik kontur menjadi Chain Code.
5. Menampilkan representasi arah kontur.

**Contoh representasi Chain Code:**

```text
       3  2  1
        \ | /
    4 --- P --- 0
        / | \
       5  6  7
```

**Output:**

- Kontur garis pantai.
- Urutan Chain Code.
- Visualisasi arah perubahan kontur.

**Analisis:**

- Bentuk dan arah kontur.
- Perubahan pola garis pantai.
- Tingkat kompleksitas kontur.
- Sensitivitas terhadap noise dan perubahan resolusi.

### Teknik 8 — Fourier Descriptor

**Tujuan:**

Mendeskripsikan bentuk garis pantai melalui representasi frekuensi sehingga karakteristik bentuk kontur dapat dibandingkan.

**Metode:**

Discrete Fourier Transform (DFT) pada representasi koordinat kontur.

**Proses:**

1. Mengambil kontur hasil ekstraksi.
2. Menyiapkan koordinat X dan Y.
3. Melakukan normalisasi posisi dan skala.
4. Menghitung Fourier Descriptor.
5. Memilih sejumlah koefisien frekuensi.
6. Membandingkan deskriptor dari kontur beberapa periode.
7. Memvisualisasikan rekonstruksi kontur dari beberapa tingkat harmonik.

**Output:**

- Fourier Descriptor.
- Grafik koefisien frekuensi.
- Visualisasi hasil rekonstruksi kontur.
- Perbandingan karakteristik bentuk garis pantai.

**Analisis:**

- Perubahan karakteristik bentuk kontur.
- Pengaruh jumlah harmonik terhadap detail bentuk.
- Kestabilan deskriptor terhadap transformasi geometris.
- Perbedaan karakteristik kontur dari beberapa periode pengamatan.

**Catatan teknis:**

Fourier Descriptor klasik umumnya diterapkan pada kontur tertutup. Karena garis pantai merupakan garis terbuka, penelitian perlu menggunakan parameterisasi kurva terbuka atau penutupan kontur yang konsisten pada seluruh periode. Penutupan buatan tidak boleh menciptakan fitur pantai palsu.

---

# 5. Invariansi dan Pengujian Deskriptor

Invariansi digunakan untuk mengetahui kestabilan representasi bentuk ketika objek mengalami transformasi geometris.

### 5.1 Jenis Invariansi

| Invariansi | Pengujian | Tujuan |
|---|---|---|
| Translasi | Menggeser kontur pada sumbu X dan Y | Memeriksa kestabilan bentuk terhadap perubahan posisi |
| Rotasi | Memutar kontur dengan sudut tertentu | Memeriksa kestabilan terhadap perubahan orientasi |
| Skala | Memperbesar dan memperkecil kontur | Memeriksa kestabilan bentuk terhadap ukuran |
| Starting Point | Mengubah titik awal pembacaan kontur | Memeriksa kestabilan urutan representasi |

### 5.2 Implementasi Pengujian

1. Mengambil satu kontur sebagai data referensi.
2. Membuat versi transformasi translasi.
3. Membuat versi transformasi rotasi.
4. Membuat versi transformasi skala.
5. Mengubah titik awal pembacaan kontur.
6. Menghitung Chain Code dan Fourier Descriptor.
7. Membandingkan hasil sebelum dan sesudah transformasi.

### 5.3 Analisis Invariansi

Chain Code secara alami tidak bergantung pada posisi awal koordinat atau translasi. Namun, rotasi memerlukan normalisasi arah, sedangkan perbedaan skala dan resolusi dapat memengaruhi kuantisasi kontur.

Fourier Descriptor dapat dibuat invariant terhadap translasi, rotasi, skala, dan titik awal melalui normalisasi koefisien yang sesuai.

Pengujian dilakukan dengan menghitung selisih atau jarak antardeskriptor setelah transformasi.

**Kriteria evaluasi:**

Semakin kecil perubahan nilai deskriptor setelah transformasi yang relevan, semakin baik kestabilan representasinya.

Invariansi bentuk tidak boleh menghilangkan posisi geografis dan ukuran aktual garis pantai yang dibutuhkan untuk pengukuran abrasi.

---

# 6. Analisis Perubahan Garis Pantai

Bagian ini merupakan penerapan hasil ekstraksi fitur untuk menjawab permasalahan utama proyek.

Setelah garis pantai diperoleh dari beberapa periode citra, dilakukan analisis perubahan posisi.

### 6.1 Overlay Garis Pantai

Garis pantai dari setiap periode pengamatan ditampilkan dalam satu sistem koordinat.

Contoh:

```text
Shoreline 2015
Shoreline 2018
Shoreline 2021
Shoreline 2024
Shoreline 2026
```

Tahun aktual menyesuaikan ketersediaan citra yang memenuhi persyaratan kualitas.

### 6.2 Pengukuran Jarak

Pengukuran dilakukan menggunakan transek yang dibuat tegak lurus terhadap baseline.

Parameter:

- Net Shoreline Movement (NSM).
- End Point Rate (EPR).
- Linear Regression Rate (LRR).

Rumus EPR:

```text
EPR = NSM / Selisih waktu dalam tahun
```

NSM mengukur perpindahan bersih antara dua garis pantai, EPR mengukur laju perubahan antara dua periode, dan LRR menghitung kecenderungan perubahan berdasarkan regresi linear dari beberapa periode.

Interpretasi tanda positif dan negatif harus mengikuti arah transek yang telah ditetapkan.

Untuk pengolahan lanjutan, dapat menggunakan Digital Shoreline Analysis System (DSAS) dari USGS.

Dokumentasi: https://www.usgs.gov/software/digital-shoreline-analysis-system-version-6

### 6.3 Catatan Pengaruh Pasang Surut

Garis pantai yang diekstraksi dari citra optik merupakan waterline pada saat citra direkam, bukan selalu batas morfologi pantai yang tetap.

Perubahan posisi waterline dapat dipengaruhi oleh:

1. Pasang surut.
2. Genangan rob.
3. Sedimentasi.
4. Kekeruhan air.
5. Kemiringan permukaan pantai.
6. Perbedaan waktu akuisisi citra.

Oleh karena itu, hasil perubahan garis pantai perlu diinterpretasikan dengan mempertimbangkan kondisi pasang surut dan ketidakpastian posisi waterline.

Apabila informasi pasang surut dan kemiringan pantai tidak tersedia, hasil pengukuran harus dinyatakan sebagai perubahan posisi waterline yang belum terkoreksi pasang surut.

---

# 7. Analisis Komparatif

Analisis komparatif merupakan salah satu bagian utama tugas besar.

Setiap teknik tidak hanya diimplementasikan, tetapi juga dibandingkan berdasarkan hasil visual, parameter, dan metrik evaluasi.

### 7.1 Eksperimen 1: Perbandingan Peningkatan Kualitas Citra

| Metode | Parameter yang Diamati |
|---|---|
| Citra asli | Kondisi awal dan histogram |
| Histogram Stretching | Rentang intensitas dan kontras global |
| CLAHE | Kontras lokal dan noise |

Pertanyaan analisis:

- Metode mana yang menghasilkan kontras visual lebih baik?
- Apakah batas air dan daratan lebih mudah diamati?
- Apakah peningkatan kontras menimbulkan noise?

### 7.2 Eksperimen 2: Perbandingan Water Index

| Metode | Parameter yang Diamati |
|---|---|
| NDWI | Pemisahan air dan non-air |
| MNDWI | Pemisahan air, daratan, dan area terbangun |

Pertanyaan analisis:

- Indeks mana yang lebih baik memisahkan badan air dan daratan?
- Bagaimana pengaruh sedimentasi dan air keruh?
- Bagaimana hasil indeks pada wilayah vegetasi mangrove?

### 7.3 Eksperimen 3: Perbandingan Thresholding

| Metode | Parameter yang Diamati |
|---|---|
| Fixed Threshold | Pengaruh nilai ambang |
| Otsu Threshold | Pengaruh distribusi histogram |
| Adaptive Threshold (opsional) | Pengaruh kondisi lokal |

Pertanyaan analisis:

- Metode mana yang menghasilkan segmentasi terbaik?
- Apakah threshold otomatis selalu lebih baik?
- Bagaimana perubahan threshold memengaruhi luas area air?

### 7.4 Eksperimen 4: Perbandingan Deteksi Batas

| Metode | Parameter yang Diamati |
|---|---|
| Morphological Gradient | Kontinuitas batas hasil mask |
| Canny Edge Detection | Ketajaman dan jumlah edge |
| Contour Extraction | Kesesuaian kontur dengan batas air-daratan |

Pertanyaan analisis:

- Metode mana yang menghasilkan batas lebih kontinu?
- Apakah masih ditemukan banyak edge yang tidak relevan?
- Metode mana yang paling sesuai untuk ekstraksi garis pantai?

### 7.5 Eksperimen 5: Perbandingan Ekstraksi Fitur

| Metode | Parameter yang Diamati |
|---|---|
| Chain Code | Representasi arah dan urutan kontur |
| Fourier Descriptor | Karakteristik bentuk dan komponen frekuensi |

Pertanyaan analisis:

- Bagaimana perbedaan representasi kedua deskriptor?
- Apakah perubahan bentuk garis pantai dapat dibedakan?
- Bagaimana kestabilan deskriptor terhadap transformasi geometris?

### 7.6 Kontrol Eksperimen

Agar perbandingan adil, gunakan:

1. Area ROI yang sama.
2. Citra dengan kualitas yang layak.
3. Referensi spasial yang sama.
4. Kondisi resolusi yang dikendalikan.
5. Ground truth yang sama untuk setiap metode.
6. Parameter yang didokumentasikan.
7. Data uji yang tidak digunakan dalam pemilihan parameter.

---

# 8. Evaluasi dan Pengukuran Akurasi

Evaluasi dilakukan untuk mengetahui efektivitas setiap tahapan terhadap data referensi.

### 8.1 Evaluasi Preprocessing

| Tahapan | Evaluasi |
|---|---|
| Cloud Masking | Pemeriksaan sisa awan dan bayangan |
| Geometric Registration | RMSE titik kontrol atau tie point |
| Contrast Enhancement | Perubahan histogram, kontras lokal, dan visualisasi |

### 8.2 Evaluasi Segmentasi

Ground truth berupa mask air dan daratan hasil anotasi manual.

Metrik yang digunakan:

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

### 8.3 Evaluasi Deteksi Batas

Ground truth berupa garis pantai hasil digitasi manual.

Metrik:

- Precision.
- Recall.
- F1-score.
- Mean Boundary Distance.
- Mean Absolute Error (MAE).
- Root Mean Square Error (RMSE).

Untuk evaluasi berbasis piksel, tetapkan toleransi jarak pencocokan tepi, misalnya satu atau dua piksel, sesuai resolusi citra. Untuk analisis spasial, gunakan jarak dalam meter.

### 8.4 Evaluasi Ekstraksi Fitur

Evaluasi dilakukan melalui:

- Perbandingan bentuk kontur.
- Visualisasi Chain Code.
- Perbandingan Fourier Descriptor.
- Galat rekonstruksi kontur.
- Selisih deskriptor setelah uji invariansi.

### 8.5 Evaluasi Perubahan Garis Pantai

| Parameter | Fungsi |
|---|---|
| MAE | Rata-rata kesalahan jarak posisi |
| RMSE | Besarnya kesalahan posisi dengan penalti lebih besar pada error tinggi |
| NSM | Perpindahan bersih garis pantai |
| EPR | Laju perubahan antara dua periode |
| LRR | Kecenderungan laju perubahan dari beberapa periode |

### 8.6 Evaluasi Klasifikasi

Proyek utama menggunakan segmentasi biner air dan daratan, bukan model klasifikasi supervised.

Oleh sebab itu, evaluasi klasifikasi menggunakan confusion matrix dan metrik turunannya dapat diterapkan pada hasil label piksel air-daratan sebagai evaluasi segmentasi.

Klasifikasi multikelas, seperti air, daratan, dan mangrove, merupakan pengembangan tambahan apabila tersedia dataset anotasi yang memadai.

---

# 9. Sumber Data Latih dan Pengujian

Metode utama dalam proyek menggunakan pengolahan berbasis indeks dan thresholding, sehingga tidak memerlukan data latih model machine learning.

Data referensi digunakan untuk validasi dan evaluasi.

### 9.1 Sumber Data

| Dataset | Kegunaan |
|---|---|
| Citra Landsat 8/9 | Pengamatan multitemporal |
| Citra Sentinel-2 | Pengamatan detail wilayah pesisir |
| Mask air dan daratan manual | Evaluasi segmentasi |
| Garis pantai digitasi manual | Evaluasi ekstraksi garis pantai |
| Citra resolusi tinggi | Referensi interpretasi |

### 9.2 Pembagian Dataset

| Dataset | Kegunaan |
|---|---|
| Data pengembangan | Penentuan parameter dan pengujian awal |
| Data validasi | Membandingkan dan memilih konfigurasi metode |
| Data uji | Evaluasi akhir |

Pemisahan data dilakukan berdasarkan periode atau lokasi pengamatan untuk menghindari data leakage.

Jika tidak dilakukan pelatihan model, istilah data latih tidak digunakan secara keliru untuk menyebut seluruh citra yang diolah.

---

# 10. Kasus Gagal dan Penyebabnya

### Kasus: Kesalahan Deteksi Garis Pantai di Wilayah Berlumpur Timbulsloko

Wilayah Timbulsloko memiliki karakteristik pesisir berlumpur, vegetasi mangrove, dan genangan air akibat rob.

Kondisi tersebut dapat menyebabkan hasil segmentasi dan ekstraksi garis pantai tidak akurat.

**Penyebab:**

1. Perubahan pasang surut memengaruhi posisi waterline.
2. Genangan rob menyebabkan badan air meluas ke daratan.
3. Air keruh dapat memengaruhi nilai spektral.
4. Vegetasi mangrove memiliki karakteristik spektral yang berbeda dari air terbuka.
5. Piksel campuran di batas air dan daratan.
6. Perbedaan waktu perekaman citra.
7. Resolusi spasial citra yang terbatas.

**Dampak:**

- Garis pantai terdeteksi terlalu jauh ke arah daratan.
- Vegetasi mangrove salah diklasifikasikan.
- Area genangan dianggap sebagai badan air permanen.
- Garis pantai terputus atau tidak kontinu.
- Perubahan waterline salah diinterpretasikan sebagai abrasi.

**Solusi:**

1. Menggunakan citra dengan kondisi pasang surut yang relatif serupa.
2. Membandingkan NDWI dan MNDWI.
3. Membandingkan beberapa nilai threshold.
4. Menggunakan operasi morfologi untuk membersihkan noise.
5. Melakukan pemeriksaan visual terhadap kontur.
6. Menggunakan ground truth dari citra resolusi tinggi.
7. Mencatat ketidakpastian posisi garis pantai.

---

# 11. Struktur Google Colab Notebook

Struktur notebook mengikuti urutan pengerjaan dan luaran yang diminta dosen.

| Notebook | Nama | Isi |
|---|---|---|
| 01 | Introduction & Dataset | Pendahuluan, problem statement, dan dataset |
| 02 | Preprocessing | Cloud Masking, Registration, ROI Cropping |
| 03 | Image Enhancement | Histogram Stretching dan CLAHE |
| 04 | Water Index | Perhitungan NDWI dan MNDWI |
| 05 | Segmentation | Fixed Threshold dan Otsu Threshold |
| 06 | Edge Detection | Morphological Operation dan Canny |
| 07 | Feature Extraction | Contour, Chain Code, dan Fourier Descriptor |
| 08 | Invariance Testing | Pengujian translasi, rotasi, skala, dan starting point |
| 09 | Shoreline Change | Overlay, transek, dan perhitungan perubahan |
| 10 | Comparative Analysis | Perbandingan seluruh teknik, evaluasi, dan kesimpulan |

### Format Implementasi Setiap Teknik

Setiap teknik pengolahan citra wajib mempunyai struktur berikut:

1. **Penjelasan Teknik:** Pengertian dan fungsi teknik.
2. **Justifikasi:** Alasan pemilihan teknik.
3. **Dasar Teori:** Rumus atau konsep algoritma.
4. **Implementasi:** Kode Python.
5. **Parameter:** Konfigurasi yang digunakan.
6. **Visualisasi:** Before-after hasil pengolahan.
7. **Evaluasi:** Pengukuran hasil terhadap data referensi jika relevan.
8. **Analisis:** Interpretasi perubahan dan efektivitas metode.

---

# 12. Struktur Direktori Proyek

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

# 13. Versi Pustaka, Random Seed, dan Repositori

### 13.1 Lingkungan Pengembangan

| Komponen | Konfigurasi |
|---|---|
| Bahasa | Python |
| Platform | Google Colab |
| Pengolahan citra | OpenCV |
| Komputasi numerik | NumPy |
| Analisis citra | Scikit-image |
| Pengolahan raster | Rasterio |
| Pengolahan vektor | GeoPandas dan Shapely |
| Visualisasi | Matplotlib |
| Pengolahan satelit | Google Earth Engine Python API |

Versi pustaka final akan dicatat setelah lingkungan pengembangan ditetapkan.

### 13.2 Random Seed

Seed digunakan untuk menjaga reproduktibilitas eksperimen yang memiliki proses acak.

```python
import random
import numpy as np

SEED = 42

random.seed(SEED)
np.random.seed(SEED)
```

Jika menggunakan model atau pustaka tambahan yang memiliki random generator tersendiri, seed juga harus disesuaikan.

### 13.3 Pencatatan Versi

Gunakan perintah:

```bash
python --version
pip freeze > requirements.txt
```

Versi pustaka dan dependensi harus diperbarui berdasarkan lingkungan eksekusi aktual.

### 13.4 Repositori

```text
https://github.com/[username]/deteksi-abrasi-pesisir-demak
```

URL tersebut merupakan placeholder dan harus diganti dengan repositori aktual.

---

# 14. Luaran yang Diharapkan

Proyek ditargetkan menghasilkan:

1. Citra satelit hasil preprocessing.
2. Citra hasil peningkatan kontras.
3. Citra indeks NDWI dan MNDWI.
4. Mask hasil segmentasi air dan daratan.
5. Hasil deteksi tepi.
6. Kontur garis pantai.
7. Representasi Chain Code.
8. Fourier Descriptor.
9. Hasil pengujian invariansi.
10. Peta garis pantai dari beberapa periode.
11. Visualisasi perubahan posisi garis pantai.
12. Tabel evaluasi dan perbandingan efektivitas teknik.
13. Kesimpulan mengenai teknik yang paling sesuai untuk dataset pesisir Demak.

---

# 15. Format Laporan Tertulis

Laporan akhir mengikuti ketentuan dosen, yaitu PDF sepanjang 4–6 halaman dengan font Nunito Normal ukuran 11 dan spasi tunggal.

Susunan laporan:

1. **Abstrak**
   - Permasalahan.
   - Tujuan penelitian.
   - Metode utama.
   - Hasil utama.

2. **Pendahuluan**
   - Latar belakang.
   - Problem statement.
   - Tujuan.
   - Tinjauan pustaka.

3. **Metodologi**
   - Dataset.
   - Preprocessing.
   - Image Processing dan Transformation.
   - Feature Extraction.
   - Metrik evaluasi.

4. **Hasil dan Pembahasan**
   - Visualisasi before-after.
   - Perbandingan metode.
   - Evaluasi hasil segmentasi.
   - Analisis kontur dan deskriptor.
   - Interpretasi perubahan garis pantai.

5. **Kesimpulan dan Saran**
   - Metode terbaik.
   - Keterbatasan.
   - Pengembangan selanjutnya.

6. **Referensi**
   - 3–5 paper ilmiah terakreditasi nasional atau internasional yang relevan.

---

# 16. Referensi Ilmiah dan Dokumentasi

## 16.1 Referensi Paper

1. **Kelly, J. T., & Gontz, A. M. (2018).** Using GPS-surveyed intertidal zones to determine the validity of shorelines automatically mapped by Landsat water indices. *International Journal of Applied Earth Observation and Geoinformation.*
   https://doi.org/10.1016/j.jag.2017.10.007

   Relevansi: Validasi garis pantai yang diperoleh menggunakan indeks air Landsat dan pengaruh kondisi pasang surut.

2. **Vos, K., Splinter, K. D., Harley, M. D., Simmons, J. A., & Turner, I. L. (2019).** CoastSat: A Google Earth Engine-enabled Python toolkit to extract shorelines from publicly available satellite imagery. *Environmental Modelling & Software, 122*, 104528.
   https://doi.org/10.1016/j.envsoft.2019.104528

   Relevansi: Ekstraksi garis pantai menggunakan Landsat dan Sentinel-2 serta pengolahan citra multitemporal.

3. **Kuhl, F. P., & Giardina, C. R. (1982).** Elliptic Fourier features of a closed contour. *Computer Graphics and Image Processing, 18*, 236–258.
   https://www.sci.utah.edu/~gerig/CS7960-S2010/handouts/Kuhl-Giardina-CGIP1982.pdf

   Relevansi: Representasi kontur menggunakan Fourier Descriptor dan normalisasi bentuk.

4. **Benchmarking satellite-derived shoreline mapping algorithms (2023).** *Communications Earth & Environment.*
   https://www.nature.com/articles/s43247-023-01001-2

   Relevansi: Perbandingan algoritma ekstraksi garis pantai berbasis citra satelit dan sumber ketidakpastian.

5. **Assessing Satellite-Derived Shoreline Detection on a Mesotidal Dissipative Beach (2024).** *Remote Sensing, 16(4), 617.*
   https://doi.org/10.3390/rs16040617

   Relevansi: Pengaruh indeks air, thresholding, filter morfologi, dan kondisi lingkungan terhadap hasil ekstraksi garis pantai.

## 16.2 Dokumentasi Pendukung

- CoastSat: https://github.com/kvos/CoastSat
- USGS DSAS: https://www.usgs.gov/software/digital-shoreline-analysis-system-version-6
- Google Earth Engine: https://earthengine.google.com/
- Google Earth Engine Python API: https://developers.google.com/earth-engine/guides/python_install
- OpenCV: https://opencv.org/
- Scikit-image: https://scikit-image.org/

---

# 17. Batasan Penelitian

1. Hasil ekstraksi garis pantai merupakan waterline pada waktu akuisisi citra dan tidak selalu merepresentasikan batas morfologi pantai yang tetap.
2. Perbedaan resolusi Landsat dan Sentinel-2 dapat memengaruhi detail hasil ekstraksi.
3. Kondisi pasang surut, rob, sedimentasi, dan air keruh dapat memengaruhi hasil segmentasi.
4. Vegetasi mangrove dapat menyebabkan kesalahan identifikasi batas air dan daratan.
5. Fourier Descriptor memerlukan normalisasi dan penanganan kurva terbuka yang konsisten.
6. Pengukuran abrasi memerlukan beberapa periode pengamatan dan validasi spasial.
7. Deteksi genangan rob secara khusus memerlukan data tambahan selain citra optik.
8. Hasil perubahan garis pantai perlu disertai informasi ketidakpastian pengukuran.

---

**Status Proyek:** Perencanaan dan pengembangan metodologi.

**Prinsip pelaksanaan:** Setiap teknik akan diimplementasikan, divisualisasikan, dievaluasi, dan dibandingkan. Nilai akurasi, hasil pengujian invariansi, laju abrasi, dan versi pustaka final hanya akan diisi setelah eksperimen benar-benar dilakukan.