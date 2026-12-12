"""Membuat VRT komposit dan proyek QGIS untuk pelabelan titik.

Output:
    qgis/2016_false_color.vrt
    qgis/2026_false_color.vrt
    qgis/timbulsloko_labels.qgs
    data/ground_truth/README.md

Komposit: B08 (NIR) -> R, B04 (merah) -> G, B03 (hijau) -> B.
Jalankan dari root repo:
    uv run python scripts/make_qgis_project.py
"""
import json
import os
from xml.sax.saxutils import escape

import rasterio
from rasterio.crs import CRS
from rasterio.warp import transform_bounds

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROC_S2 = os.path.join(ROOT, "data", "processed", "sentinel2")
GT_DIR = os.path.join(ROOT, "data", "ground_truth")
QGIS_DIR = os.path.join(ROOT, "qgis")
PROJECT = os.path.join(QGIS_DIR, "timbulsloko_labels.qgs")
SCENES = {2016: "2016-08-12", 2026: "2026-06-26"}
BANDS = ("B08", "B04", "B03")  # R, G, B
COLORS = ("Red", "Green", "Blue")


def srs_xml(epsg, indent=4):
    """Blok <spatialrefsys> untuk EPSG tertentu."""
    crs = CRS.from_epsg(epsg)
    desc = {32749: "WGS 84 / UTM zone 49S", 4326: "WGS 84"}.get(epsg, crs.to_string())
    pad = " " * indent
    return (
        f"{pad}<spatialrefsys>\n"
        f"{pad}  <wkt>{escape(crs.to_wkt())}</wkt>\n"
        f"{pad}  <proj4>{escape(crs.to_proj4())}</proj4>\n"
        f"{pad}  <srsid>0</srsid>\n"
        f"{pad}  <srid>{epsg}</srid>\n"
        f"{pad}  <authid>EPSG:{epsg}</authid>\n"
        f"{pad}  <description>{escape(desc)}</description>\n"
        f"{pad}  <projectionacronym>{crs.to_dict().get('proj', '')}</projectionacronym>\n"
        f"{pad}  <ellipsoidacronym>EPSG:7030</ellipsoidacronym>\n"
        f"{pad}  <geographicflag>{str(crs.is_geographic).lower()}</geographicflag>\n"
        f"{pad}</spatialrefsys>"
    )


def vrt_xml(paths, transform, shape):
    """VRT 3 band dari tiga GeoTIFF dengan path relatif ke file VRT."""
    gt = ", ".join(f"{v:.12f}" for v in transform.to_gdal())
    bands = []
    for i, (path, color) in enumerate(zip(paths, COLORS), start=1):
        rel = os.path.relpath(path, QGIS_DIR).replace(os.sep, "/")
        bands.append(
            f'  <VRTRasterBand dataType="Float32" band="{i}">\n'
            f"    <NoDataValue>nan</NoDataValue>\n"
            f"    <ColorInterp>{color}</ColorInterp>\n"
            f"    <SimpleSource>\n"
            f'      <SourceFilename relativeToVRT="1">{escape(rel)}</SourceFilename>\n'
            f"      <SourceBand>1</SourceBand>\n"
            f'      <SrcRect xOff="0" yOff="0" xSize="{shape[1]}" ySize="{shape[0]}"/>\n'
            f'      <DstRect xOff="0" yOff="0" xSize="{shape[1]}" ySize="{shape[0]}"/>\n'
            f"    </SimpleSource>\n"
            f"  </VRTRasterBand>"
        )
    return (
        f'<VRTDataset rasterXSize="{shape[1]}" rasterYSize="{shape[0]}">\n'
        f"  <SRS>EPSG:32749</SRS>\n"
        f"  <GeoTransform>{gt}</GeoTransform>\n"
        + "\n".join(bands)
        + "\n</VRTDataset>\n"
    )


def raster_layer(layer_id, name, source, bounds, wgs_bounds, extent):
    """XML <maplayer> raster 3 band."""
    return f"""    <maplayer type="raster" hasScaleBasedVisibilityFlag="0" minScale="1e+08" maxScale="0" autoRefreshTime="0" refreshOnNotifyEnabled="0" refreshOnNotifyMessage="" styleCategories="AllStyleCategories">
      <extent>
        <xmin>{bounds[0]:.3f}</xmin>
        <ymin>{bounds[1]:.3f}</ymin>
        <xmax>{bounds[2]:.3f}</xmax>
        <ymax>{bounds[3]:.3f}</ymax>
      </extent>
      <wgs84extent>
        <xmin>{wgs_bounds[0]:.8f}</xmin>
        <ymin>{wgs_bounds[1]:.8f}</ymin>
        <xmax>{wgs_bounds[2]:.8f}</xmax>
        <ymax>{wgs_bounds[3]:.8f}</ymax>
      </wgs84extent>
      <id>{layer_id}</id>
      <datasource>{escape(source)}</datasource>
      <layername>{escape(name)}</layername>
      <srs>
{srs_xml(32749, 8)}
      </srs>
      <provider>gdal</provider>
      <noData>
        <noDataList bandNo="1" useSrcNoData="1"/>
        <noDataList bandNo="2" useSrcNoData="1"/>
        <noDataList bandNo="3" useSrcNoData="1"/>
      </noData>
      <pipe>
        <provider>
          <resampling enabled="false" maxOversampling="2" zoomedInResamplingMethod="nearestNeighbour" zoomedOutResamplingMethod="nearestNeighbour"/>
        </provider>
        <rasterrenderer type="multibandcolor" opacity="1" alphaBand="-1" redBand="1" greenBand="2" blueBand="3">
          <rasterTransparency/>
          <minMaxOrigin>
            <limits>None</limits>
            <extent>WholeRaster</extent>
            <statAccuracy>Estimated</statAccuracy>
            <cumulativeCutLower>0.02</cumulativeCutLower>
            <cumulativeCutUpper>0.98</cumulativeCutUpper>
            <stdDevFactor>2</stdDevFactor>
          </minMaxOrigin>
        </rasterrenderer>
        <brightnesscontrast brightness="0" contrast="0" gamma="1"/>
        <huesaturation colorizeOn="0" colorizeRed="255" colorizeGreen="128" colorizeBlue="128" colorizeStrength="100" grayscaleMode="0" saturation="0"/>
        <rasterresampler maxOversampling="2"/>
        <resamplingStage>resamplingFilter</resamplingStage>
      </pipe>
      <blendMode>0</blendMode>
    </maplayer>"""


def vector_layer(layer_id, name, source, bounds):
    """XML <maplayer> vektor titik dengan marker sederhana."""
    return f"""    <maplayer type="vector" geometry="Point" wkbType="1" hasScaleBasedVisibilityFlag="0" minScale="1e+08" maxScale="0" autoRefreshTime="0" refreshOnNotifyEnabled="0" refreshOnNotifyMessage="" styleCategories="AllStyleCategories">
      <extent>
        <xmin>{bounds[0]:.8f}</xmin>
        <ymin>{bounds[1]:.8f}</ymin>
        <xmax>{bounds[2]:.8f}</xmax>
        <ymax>{bounds[3]:.8f}</ymax>
      </extent>
      <wgs84extent>
        <xmin>{bounds[0]:.8f}</xmin>
        <ymin>{bounds[1]:.8f}</ymin>
        <xmax>{bounds[2]:.8f}</xmax>
        <ymax>{bounds[3]:.8f}</ymax>
      </wgs84extent>
      <id>{layer_id}</id>
      <datasource>{escape(source)}</datasource>
      <layername>{escape(name)}</layername>
      <srs>
{srs_xml(4326, 8)}
      </srs>
      <provider>ogr</provider>
      <vectorLayerType>ogr</vectorLayerType>
      <pipe>
        <provider>
          <resampling enabled="false" maxOversampling="2" zoomedInResamplingMethod="nearestNeighbour" zoomedOutResamplingMethod="nearestNeighbour"/>
        </provider>
        <renderer-v2 forceraster="0" symbollevels="0" type="singleSymbol" enableorderby="0" referencescale="-1">
          <symbols>
            <symbol type="marker" name="0" alpha="1" clip_to_extent="1" force_rhr="0">
              <layer class="SimpleMarker" enabled="1" locked="0" pass="0">
                <Option type="Map">
                  <Option type="QString" name="angle" value="0"/>
                  <Option type="QString" name="cap_style" value="square"/>
                  <Option type="QString" name="color" value="255,255,0,255"/>
                  <Option type="QString" name="horizontal_anchor_point" value="1"/>
                  <Option type="QString" name="joinstyle" value="bevel"/>
                  <Option type="QString" name="name" value="circle"/>
                  <Option type="QString" name="offset" value="0,0"/>
                  <Option type="QString" name="offset_unit" value="MM"/>
                  <Option type="QString" name="outline_color" value="0,0,0,255"/>
                  <Option type="QString" name="outline_style" value="solid"/>
                  <Option type="QString" name="outline_width" value="0.2"/>
                  <Option type="QString" name="outline_width_unit" value="MM"/>
                  <Option type="QString" name="scale_method" value="diameter"/>
                  <Option type="QString" name="size" value="2.5"/>
                  <Option type="QString" name="size_unit" value="MM"/>
                  <Option type="QString" name="vertical_anchor_point" value="1"/>
                </Option>
                <data_defined_properties>
                  <Option type="Map">
                    <Option type="QString" name="name" value=""/>
                    <Option name="properties"/>
                    <Option type="QString" name="type" value="collection"/>
                  </Option>
                </data_defined_properties>
              </layer>
            </symbol>
          </symbols>
          <rotation/>
          <sizescale/>
        </renderer-v2>
        <blendMode>0</blendMode>
      </pipe>
      <blendMode>0</blendMode>
    </maplayer>"""


def points_bounds(year):
    """BBox WGS84 titik label + padding kecil."""
    fc = json.load(open(os.path.join(GT_DIR, f"labels_{year}.geojson"), encoding="utf-8"))
    lons = [f["geometry"]["coordinates"][0] for f in fc["features"]]
    lats = [f["geometry"]["coordinates"][1] for f in fc["features"]]
    pad = 0.001
    return (min(lons) - pad, min(lats) - pad, max(lons) + pad, max(lats) + pad)


def write_readme():
    """Tulis panduan pelabelan untuk manusia."""
    text = """# Panduan pelabelan titik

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
"""
    path = os.path.join(GT_DIR, "README.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"tulis {os.path.relpath(path, ROOT)}")


def main():
    os.makedirs(QGIS_DIR, exist_ok=True)
    layers = []
    tree = []
    order = []
    bounds_utm = None
    for year, day in SCENES.items():
        band_paths = [os.path.join(PROC_S2, day, f"{day}_{b}_10m.tif") for b in BANDS]
        with rasterio.open(band_paths[0]) as src:
            transform, shape = src.transform, src.shape
            bounds = src.bounds
        vrt_name = f"{year}_false_color.vrt"
        vrt_path = os.path.join(QGIS_DIR, vrt_name)
        with open(vrt_path, "w", encoding="utf-8") as fh:
            fh.write(vrt_xml(band_paths, transform, shape))
        wgs_bounds = transform_bounds("EPSG:32749", "EPSG:4326", *bounds)

        raster_id = f"raster_{year}"
        vector_id = f"labels_{year}"
        layers.append(raster_layer(
            raster_id, f"{year} false color (B08/B04/B03)",
            f"./{vrt_name}", bounds, wgs_bounds, bounds))
        layers.append(vector_layer(
            vector_id, f"labels_{year}",
            f"../data/ground_truth/labels_{year}.geojson",
            points_bounds(year)))
        tree.append(
            f"""    <layer-tree-group checked="Qt::Checked" expanded="1" name="{year}" group="true">
      <customproperties/>
      <layer-tree-layer checked="Qt::Checked" expanded="1" id="{raster_id}" name="{year} false color" providerKey="gdal" source="./{vrt_name}">
        <customproperties/>
      </layer-tree-layer>
      <layer-tree-layer checked="Qt::Checked" expanded="1" id="{vector_id}" name="labels_{year}" providerKey="ogr" source="../data/ground_truth/labels_{year}.geojson">
        <customproperties/>
      </layer-tree-layer>
    </layer-tree-group>"""
        )
        order.extend([raster_id, vector_id])
        bounds_utm = bounds

    left, bottom, right, top = bounds_utm
    pad = 100
    project = f"""<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.40.0" projectname="timbulsloko_labels" saveDateTime="2026-12-12T10:30:00" saveUser="" saveUserFull="">
  <homePath path=""/>
  <title>Timbulsloko shoreline labels</title>
  <autotransaction active="0"/>
  <evaluateDefaultValues active="0"/>
  <trust active="0"/>
  <projectCrs>
{srs_xml(32749, 4)}
  </projectCrs>
  <layer-tree-group>
    <customproperties/>
{os.linesep.join(tree)}
  </layer-tree-group>
  <projectlayers>
{os.linesep.join(layers)}
  </projectlayers>
  <properties>
    <Paths>
      <Absolute type="bool">false</Absolute>
    </Paths>
  </properties>
  <mapcanvas name="theMapCanvas" annotationsVisible="1">
    <units>meters</units>
    <extent>
      <xmin>{left - pad:.3f}</xmin>
      <ymin>{bottom - pad:.3f}</ymin>
      <xmax>{right + pad:.3f}</xmax>
      <ymax>{top + pad:.3f}</ymax>
    </extent>
    <rotation>0</rotation>
    <destinationsrs>
{srs_xml(32749, 6)}
    </destinationsrs>
    <rendermaptile>0</rendermaptile>
  </mapcanvas>
  <legend updateDrawingOrder="true"/>
  <layerorder>
{os.linesep.join(f'    <layer id="{i}"/>' for i in order)}
  </layerorder>
</qgis>
"""
    with open(PROJECT, "w", encoding="utf-8") as fh:
        fh.write(project)
    print(f"tulis {os.path.relpath(PROJECT, ROOT)}")
    write_readme()


if __name__ == "__main__":
    main()
