"""Mencari kandidat scene Sentinel-2 L2A lewat STAC Copernicus (metadata saja).

Output: data/raw/scenes_candidates.csv
Tidak mengunduh scene; hanya mengumpulkan product ID, waktu sensing, dan
cloud cover scene. Peringkat tide menyusul di Phase 7 (belum ada tabel pasut).

Jalankan dari root repo:
    uv run python scripts/search_candidates.py
"""
import csv
import json
import os
import urllib.parse
import urllib.request
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AOI_PATH = os.path.join(ROOT, "data", "aoi", "timbulsloko.geojson")
OUT_PATH = os.path.join(ROOT, "data", "raw", "scenes_candidates.csv")
STAC = "https://catalogue.dataspace.copernicus.eu/stac/search"
COLLECTION = "sentinel-2-l2a"
SEASONS = {2016: ("2016-06-01", "2016-09-30"), 2026: ("2026-06-01", "2026-09-30")}
PRIMARY = {2016: "2016-08-12", 2026: "2026-06-26"}
CLOUD_MAX = 20.0       # cloud cover scene (%) untuk kandidat backup
CLOUD_PRIMARY = 10.0   # target cloud cover AOI (%) untuk primary
NEAR_DAYS = 28         # preferensi +/- 4 minggu dari primary


def aoi_bbox(buffer_deg=0.0045):
    """BBox AOI (W, S, E, N) + buffer ~500 m, dari GeoJSON."""
    with open(AOI_PATH, encoding="utf-8") as fh:
        coords = json.load(fh)["features"][0]["geometry"]["coordinates"][0]
    xs = [p[0] for p in coords]
    ys = [p[1] for p in coords]
    return (min(xs) - buffer_deg, min(ys) - buffer_deg,
            max(xs) + buffer_deg, max(ys) + buffer_deg)


def stac_items(start, end, bbox):
    """Ambil semua item STAC untuk rentang tanggal, ikuti pagination."""
    params = {
        "collections": COLLECTION,
        "bbox": ",".join(f"{v:.6f}" for v in bbox),
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        "limit": 100,
    }
    url = STAC + "?" + urllib.parse.urlencode(params)
    items = []
    while url:
        with urllib.request.urlopen(url, timeout=90) as resp:
            data = json.load(resp)
        items += data["features"]
        nxt = [ln for ln in data.get("links", []) if ln.get("rel") == "next"]
        url = nxt[0]["href"] if nxt else None
    return items


def to_row(item, epoch):
    props = item["properties"]
    day = props["datetime"][:10]
    days = (date.fromisoformat(day) - date.fromisoformat(PRIMARY[epoch])).days
    tile = props.get("grid:code", "").replace("MGRS-", "")
    tile = tile if tile.startswith("T") else "T" + tile
    return {
        "epoch": epoch,
        "scene_key": f"S2_{day}",
        "product_id": item["id"],
        "datetime_utc": props["datetime"],
        "tile": tile,
        "platform": props.get("platform", ""),
        "relative_orbit": props.get("sat:relative_orbit", ""),
        "processing_baseline": props.get("processing:version", ""),
        "cloud_cover_scene": round(props["eo:cloud_cover"], 1),
        "cloud_ok": props["eo:cloud_cover"] < CLOUD_MAX,
        "days_from_primary": days,
        "role": "candidate",
        "preview_url": "",
        "source": "CDSE STAC",
        "product_uuid": props["_private"]["product_uuid"],
        "notes": "",
    }


def pick_primary(rows):
    """Primary = tanggal yang sudah ditetapkan, scene paling bersih pada tanggal itu."""
    for epoch, day in PRIMARY.items():
        same = [r for r in rows if r["epoch"] == epoch and r["datetime_utc"].startswith(day)]
        if not same:
            raise RuntimeError(f"Primary {day} tidak ditemukan di STAC")
        best = min(same, key=lambda r: r["cloud_cover_scene"])
        best["role"] = "primary"
        if best["cloud_cover_scene"] >= CLOUD_PRIMARY:
            best["notes"] = (
                f"cloud scene {best['cloud_cover_scene']:.1f}% >= {CLOUD_PRIMARY:g}% "
                "target primary; AOI cloud harus dicek dari SCL"
            )


def pick_backup(rows):
    """Backup: <= 4 minggu dari primary, cloud < 20%; bila tidak ada, paling bersih."""
    for epoch, day in PRIMARY.items():
        primary = date.fromisoformat(day)
        near = [
            r for r in rows
            if r["epoch"] == epoch and r["role"] == "candidate"
            and abs((date.fromisoformat(r["datetime_utc"][:10]) - primary).days) <= NEAR_DAYS
        ]
        ok = [r for r in near if r["cloud_ok"]]
        pool = ok or near
        if not pool:
            raise RuntimeError(f"Tidak ada kandidat backup untuk {epoch}")
        best = min(pool, key=lambda r: (r["cloud_cover_scene"],
                                        abs(r["days_from_primary"])))
        best["role"] = "backup"
        if not best["cloud_ok"]:
            best["notes"] = (
                f"pengecualian: cloud scene {best['cloud_cover_scene']:.1f}% >= "
                f"{CLOUD_MAX:g}%; tidak ada backup yang lolos, pakai yang paling bersih"
            )


def main():
    bbox = aoi_bbox()
    lat = round((bbox[1] + bbox[3]) / 2, 4)
    lon = round((bbox[0] + bbox[2]) / 2, 4)
    rows = []
    for epoch, (start, end) in SEASONS.items():
        items = stac_items(start, end, bbox)
        rows += [to_row(i, epoch) for i in items]
        print(f"{epoch}: {len(items)} scene di STAC")

    pick_primary(rows)
    pick_backup(rows)
    for r in rows:
        day = r["datetime_utc"][:10]
        r["preview_url"] = (
            f"https://browser.dataspace.copernicus.eu/?zoom=13&lat={lat}&lng={lon}"
            f"&datasetId=S2_L2A_CDAS&fromTime={day}T00:00:00.000Z"
            f"&toTime={day}T23:59:59.999Z&dateMode=SINGLE"
        )

    cols = ["scene_key", "epoch", "product_id", "datetime_utc", "tile", "platform",
            "relative_orbit", "processing_baseline", "cloud_cover_scene", "cloud_ok",
            "days_from_primary", "role", "preview_url", "source", "product_uuid", "notes"]
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=cols)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: (r["epoch"], r["datetime_utc"])))

    print(f"tulis {os.path.relpath(OUT_PATH, ROOT)} ({len(rows)} baris)")
    for r in rows:
        if r["role"] in ("primary", "backup"):
            print(f"  {r['role']:7s} {r['scene_key']}  {r['datetime_utc']}  "
                  f"cloud {r['cloud_cover_scene']:.1f}%  {r['product_id']}")


if __name__ == "__main__":
    main()
