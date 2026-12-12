"""Mengunduh band SCL asli untuk scene primary/backup dari Planetary Computer.

Kenapa bukan dari Copernicus Browser? Ekspor Analytical Browser hanya memberi
"Scene classification map" berwarna (3 band RGB 0-1), bukan kelas SCL 0-11.
Planetary Computer menyediakan SCL asli dari produk ESA L2A yang sama.

Catatan provenance: untuk 2016, Planetary Computer memakai baseline N0212,
sedangkan reflectance Browser memakai N0500 (reprocessing CDSE). Perbedaan ini
dicatat di scenes.csv; fraksi awan AOI tetap dihitung dari SCL yang diunduh.

Output: data/raw/sentinel2/<year>/<date>/<date>-00_00_<date>-23_59_Sentinel-2_L2A_SCL_20m.tif

Jalankan dari root repo:
    uv run python scripts/fetch_scl.py
"""
import csv
import json
import os
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = os.path.join(ROOT, "data", "raw", "scenes_candidates.csv")
RAW_DIR = os.path.join(ROOT, "data", "raw", "sentinel2")
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS = "https://planetarycomputer.microsoft.com/api/sas/v1/token/sentinel-2-l2a"
COLLECTION = "sentinel-2-l2a"
BBOX = "110.489,-6.934,110.552,-6.872"  # AOI + ~500 m
ROLES = ("primary", "backup")


def scene_key(product_id):
    """Kunci produk tanpa baseline/proses: mission_level_datetime."""
    return "_".join(product_id.split("_")[:3])


def find_item(product_id, tile, day):
    """Cari item PC yang cocok berdasarkan kunci produk dan tile."""
    params = {
        "collections": COLLECTION,
        "bbox": BBOX,
        "datetime": f"{day}T00:00:00Z/{day}T23:59:59Z",
        "limit": 20,
    }
    url = STAC + "?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=90) as resp:
        items = json.load(resp)["features"]
    key = scene_key(product_id)
    for item in items:
        uri = item["properties"].get("s2:product_uri", "")
        if uri.startswith(key) and f"_{tile}_" in uri:
            return item
    raise RuntimeError(f"SCL tidak ditemukan di Planetary Computer: {product_id}")


def download(url, path):
    """Unduh file dengan streaming; jangan menimpa file yang sudah ada."""
    if os.path.exists(path):
        print(f"  lewati (sudah ada) {os.path.relpath(path, ROOT)}")
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".part"
    with urllib.request.urlopen(url, timeout=180) as resp, open(tmp, "wb") as fh:
        while chunk := resp.read(1 << 20):
            fh.write(chunk)
    os.replace(tmp, path)
    print(f"  tulis {os.path.relpath(path, ROOT)}")


def main():
    with open(CANDIDATES, encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["role"] in ROLES]
    if len(rows) != 4:
        raise RuntimeError(f"harus ada 4 scene primary/backup, ditemukan {len(rows)}")

    token = json.load(urllib.request.urlopen(SAS, timeout=60))["token"]
    for r in rows:
        day = r["datetime_utc"][:10]
        year = r["epoch"]
        item = find_item(r["product_id"], r["tile"], day)
        href = item["assets"]["SCL"]["href"] + "?" + token
        dst = os.path.join(
            RAW_DIR, year, day,
            f"{day}-00_00_{day}-23_59_Sentinel-2_L2A_SCL_20m.tif",
        )
        print(f"{r['role']} {day} {item['properties'].get('s2:processing_baseline')}")
        download(href, dst)


if __name__ == "__main__":
    main()
