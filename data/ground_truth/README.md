# Panduan pelabelan titik

Titik dibuat oleh `scripts/make_label_points.py` (seed 42). Setiap epoch punya
150 titik acak di dalam AOI pada piksel valid dan bebas awan/bayangan, ditambah
titik land terarah agar jumlah titik land cukup untuk precision/recall.

| Epoch | File | Titik acak | Supplement land | Total |
|---|---|---|---|---|
| 2016 | `labels_2016.geojson` | 150 | 21 | 171 |
| 2026 | `labels_2026.geojson` | 150 | 8 | 158 |

## Membuka proyek

1. Buka QGIS.
2. `Project → Open` → `qgis/timbulsloko_labels.qgs`.
   Jika `data/processed/` belum ada, jalankan
   `uv run python scripts/clip_to_aoi.py` lebih dulu.
3. Aktifkan satu group saja: **2016** atau **2026**. Tiap group berisi komposit
   B08/B04/B03 dan layer titiknya.
4. QGIS mungkin menampilkan peringatan “saved with an older version”; aman.
   Simpan ulang sebagai `.qgz` bila mau.

Komposit B08/B04/B03: vegetasi tampak merah, air gelap/biru, permukaan terbangun
sian. Ini hanya untuk visualisasi; jangan mengubah nilai raster.

## Melabeli

1. Klik kanan layer `labels_2016` atau `labels_2026` → **Toggle Editing**.
2. Buka **Attribute Table** (atau Identify Features) dan isi:
   - `label`: `water`, `land`, atau `uncertain`.
   - `confidence`: `high`, `medium`, atau `low`.
   - `labeler`: nama/initials.
   - `date_labeled`: `YYYY-MM-DD`.
   - `notes`: alasan bila `uncertain`.
3. **Jangan** mengubah `point_id`, `sample_type`, `scl_class`, `utm_e`, `utm_n`,
   atau geometri. Hanya atribut label yang diisi.
4. Simpan (Ctrl/Cmd+S), lalu matikan editing.

Aktifkan label `point_id` bila perlu: layer → **Properties → Labels →
Single Labels → Value = point_id**.

## Aturan label

- `water`: air jelas (laut, tambak, sungai, sawah tergenang).
- `land`: darat jelas (vegetasi, bangunan, tanah terbuka, tanggul).
- `uncertain`: awan/haze/bayangan, piksel campuran, atau ambigu.
- Label **tanpa melihat hasil segmentasi** (NDWI/MNDWI, mask, kontur). Gunakan
  citra asli/komposit saja.
- 2016: gunakan Google Earth historical imagery bila tersedia; kalau tidak,
  komposit S2. Catat sumber dan keterbatasannya di `notes`.
- 2026: gunakan komposit S2. Label 2026 **dibekukan** sampai evaluasi akhir;
  jangan dipakai untuk memilih threshold/parameter.

## Random vs targeted

- `sample_type=random`: 150 titik acak per epoch. Pakai untuk overall accuracy
  dan confidence interval.
- `sample_type=targeted_land`: tambahan titik land untuk memastikan ≥30 titik
  land per epoch. Pakai untuk precision/recall kelas land; jangan campur ke
  overall accuracy tanpa pembobotan.

## Double-label

Setelah label pertama selesai, 20% titik `random` (30 per epoch) dilabeli ulang
oleh orang kedua. Agreement dan resolusi konflik dicatat di
`data/ground_truth/label_agreement.csv` (belum dibuat). Titik yang berbeda
didiskusikan; label final disimpan di file yang sama.

## Batasan

Titik 2016 hanya bisa diverifikasi pada citra resolusi S2 (10 m) kecuali Google
Earth historical imagery tersedia. Ini keterbatasan sumber, bukan alasan untuk
mengubah label. Tulis di `notes` bila sumbernya S2.
