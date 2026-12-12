"""Ekstraksi kontur garis pantai (Teknik 7): busur batas air-darat terurut.

Mask air dari segmentasi diubah menjadi busur batas yang terurut, bukan
kumpulan piksel tepi. Setiap busur dipotong pada zona interior (jauh dari
nodata) sehingga tepi citra miring tidak dihitung sebagai pantai.

Istilah:
    busur terbuka (open)  : ujung-ujungnya berhenti di zona nodata; garis
                            pantai sebenarnya.
    busur tertutup (closed): seluruh kontur berada di dalam zona interior,
                            misalnya batas kolam/tambak yang utuh.

Koordinat piksel memakai (x, y) = (kolom, baris). Konversi ke UTM memakai
transform raster dan titik pusat piksel (+0.5).
"""
import cv2
import numpy as np

from src.edge_detection import interior_zone


def _runs(keep):
    """Indeks awal-akhir (end eksklusif) deret True yang bersambung."""
    runs, start = [], None
    for i, k in enumerate(keep):
        if k and start is None:
            start = i
        elif not k and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(keep)))
    return runs


def arc_length_px(pts, closed=False):
    """Panjang busur dalam piksel; busur tertutup menyertakan langkah penutup."""
    p = np.asarray(pts, dtype=float)
    if len(p) < 2:
        return 0.0
    d = np.diff(p, axis=0)
    total = float(np.hypot(d[:, 0], d[:, 1]).sum())
    if closed:
        total += float(np.hypot(*(p[0] - p[-1])))
    return total


def boundary_arcs(water, valid, min_len=60, margin=3):
    """Semua busur batas air-darat di zona interior, terurut mengikuti kontur.

    Parameters
    ----------
    water : ndarray bool
        True = air. Piksel tidak valid harus sudah False.
    valid : ndarray bool
        Piksel yang boleh dipakai untuk geometri (bukan nodata/awan).
    min_len : int
        Panjang minimum busur dalam piksel (60 px = 600 m pada grid 10 m).
    margin : int
        Jarak (piksel) dari nodata yang dibuang, lewat `interior_zone`.

    Returns
    -------
    list of dict
        Setiap dict: `pts` (N, 2) int (x, y), `closed` (bool),
        `contour_id` (int), `length_px` (float).
        Kontur yang terpotong zona dan bersambung di awal/akhir kontur
        digabung kembali supaya urutannya tetap benar.
    """
    water = np.asarray(water, dtype=bool)
    valid = np.asarray(valid, dtype=bool)
    zone = interior_zone(valid, margin)
    contours, _ = cv2.findContours(
        water.astype("uint8"), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE
    )

    out = []
    for ci, c in enumerate(contours):
        pts = c[:, 0, :].astype(np.int32)
        if len(pts) < min_len:
            continue
        keep = zone[pts[:, 1], pts[:, 0]]

        if keep.all():
            out.append(dict(pts=pts, closed=True, contour_id=ci,
                            length_px=arc_length_px(pts, closed=True)))
            continue

        runs = _runs(keep)
        if not runs:
            continue

        # Kontur adalah loop tertutup. Bila awal dan akhir sama-sama di zona,
        # kedua potongan itu bersambung di seam dan harus digabung.
        if len(runs) > 1 and keep[0] and keep[-1]:
            s_last, e_last = runs[-1]
            s_first, e_first = runs[0]
            wrapped = np.vstack([pts[s_last:e_last], pts[s_first:e_first]])
            pieces = [wrapped] + [pts[s:e] for s, e in runs[1:-1]]
        else:
            pieces = [pts[s:e] for s, e in runs]

        for p in pieces:
            if len(p) >= min_len:
                out.append(dict(pts=p, closed=False, contour_id=ci,
                                length_px=arc_length_px(p, closed=False)))
    return out


def _sample_water(water, x, y):
    """Nilai air di piksel terdekat; False bila di luar citra."""
    h, w = water.shape
    ix, iy = int(round(float(x))), int(round(float(y)))
    if 0 <= iy < h and 0 <= ix < w:
        return bool(water[iy, ix])
    return False


def _water_on_right(pts, water, closed=False):
    """True bila badan air berada di sisi kanan arah traversal busur.

    Sisi kanan dihitung pada koordinat citra (x ke kanan, y ke bawah):
    untuk vektor tangent (tx, ty), normal kanan = (-ty, tx). Beberapa titik
    sampel dipakai agar satu piksel tepi yang keliru tidak membalik arah.
    """
    n = len(pts)
    votes_right = votes_left = 0
    fracs = (0.1, 0.3, 0.5, 0.7)
    for f in fracs:
        i = int(round(f * (n - 1)))
        i = min(max(i, 1), n - 1)
        a = pts[max(i - 2, 0)]
        b = pts[min(i + 2, n - 1)]
        tx, ty = float(b[0] - a[0]), float(b[1] - a[1])
        norm = np.hypot(tx, ty)
        if norm == 0:
            continue
        nx, ny = -ty / norm, tx / norm
        px, py = float(pts[i][0]), float(pts[i][1])
        seen = [_sample_water(water, px + d * nx, py + d * ny) for d in (2, 4)]
        opposite = [_sample_water(water, px - d * nx, py - d * ny) for d in (2, 4)]
        right = sum(seen)
        left = sum(opposite)
        if right > left:
            votes_right += 1
        elif left > right:
            votes_left += 1
    return votes_right >= votes_left


def orient_arc(arc, water):
    """Seragamkan arah traversal dan titik awal busur.

    Aturan:
    - Busur terbuka: mulai dari ujung utara (baris terkecil) bila memungkinkan.
      Bila arah utara->selatan membuat air di kiri, busur dibalik supaya air
      tetap di kanan; titik awal lalu menjadi ujung selatan. Dengan begitu
      arah traversal konsisten secara fisik (air di kanan) dan deterministik.
    - Busur tertutup: mulai dari titik paling utara, lalu bila perlu balik
      arah tanpa memindahkan titik awal.

    Return salinan dict dengan `pts` baru dan `water_on_right` (bool).
    """
    pts = np.asarray(arc["pts"], dtype=np.int32)
    closed = bool(arc["closed"])

    if closed:
        start = int(np.lexsort((pts[:, 0], pts[:, 1]))[0])
        pts = np.roll(pts, -start, axis=0)
        right = _water_on_right(pts, water, closed=True)
        if not right:
            pts = np.vstack([pts[:1], pts[:0:-1]])
            right = True
    else:
        # Titik awal kandidat: ujung utara (baris terkecil, lalu kolom terkecil).
        if (pts[0, 1], pts[0, 0]) > (pts[-1, 1], pts[-1, 0]):
            pts = pts[::-1].copy()
        right = _water_on_right(pts, water, closed=False)
        if not right:
            pts = pts[::-1].copy()
            right = _water_on_right(pts, water, closed=False)

    out = dict(arc)
    out["pts"] = pts
    out["water_on_right"] = bool(right)
    out["length_px"] = arc_length_px(pts, closed=closed)
    return out


def assign_ids(arcs):
    """Urutkan busur dari yang terpanjang dan beri `arc_id` 1..N."""
    out = sorted(arcs, key=lambda a: a["length_px"], reverse=True)
    for i, a in enumerate(out, 1):
        a["arc_id"] = i
    return out


def resample_arc(pts, n, closed=False):
    """Resample busur menjadi `n` titik berjarak sama sepanjang busur.

    Busur tertutup memakai titik awal yang sama pada akhir interpolasi dan
    membuang duplikatnya, sehingga `n` titik tetap unik.
    """
    p = np.asarray(pts, dtype=float)
    if closed:
        p = np.vstack([p, p[0]])
    d = np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if d[-1] == 0:
        return np.repeat(p[:1], n, axis=0)
    s = np.linspace(0.0, d[-1], n, endpoint=not closed)
    x = np.interp(s, d, p[:, 0])
    y = np.interp(s, d, p[:, 1])
    return np.c_[x, y]


def pixel_to_utm(pts, profile):
    """Konversi (x, y) piksel ke (easting, northing) UTM pada pusat piksel."""
    t = profile["transform"]
    p = np.asarray(pts, dtype=float)
    xc, yc = p[:, 0] + 0.5, p[:, 1] + 0.5
    east = t.c + t.a * xc + t.b * yc
    north = t.f + t.d * xc + t.e * yc
    return np.c_[east, north]


def arc_metadata(arc, profile, year=None, px_m=None):
    """Ringkasan geometri satu busur: panjang, kelurusan, azimuth, ujung UTM."""
    pts = np.asarray(arc["pts"], dtype=float)
    closed = bool(arc["closed"])
    if px_m is None:
        t = profile["transform"]
        px_m = float(np.sqrt(abs(t.a * t.e)))
    length_px = arc_length_px(pts, closed=closed)
    utm = pixel_to_utm(pts, profile)
    if closed:
        # Busur tertutup tidak punya ujung bebas: chord/azimuth tidak bermakna.
        chord_px = np.nan
        azimuth = np.nan
    else:
        chord_px = float(np.hypot(*(pts[-1] - pts[0])))
        chord_utm = utm[-1] - utm[0]
        azimuth = float(np.degrees(np.arctan2(chord_utm[0], chord_utm[1])) % 360.0)
    return dict(
        Tahun=year,
        arc_id=arc.get("arc_id"),
        closed=closed,
        contour_id=arc.get("contour_id"),
        n_piksel=int(len(pts)),
        panjang_px=round(float(length_px), 2),
        panjang_m=round(float(length_px * px_m), 1),
        chord_m=round(float(chord_px * px_m), 1) if np.isfinite(chord_px) else np.nan,
        kelurusan=round(float(chord_px / length_px), 4) if np.isfinite(chord_px) and length_px else np.nan,
        azimuth_deg=round(azimuth, 1) if np.isfinite(azimuth) else np.nan,
        water_on_right=bool(arc.get("water_on_right", False)),
        x_awal_m=round(float(utm[0, 0]), 1),
        y_awal_m=round(float(utm[0, 1]), 1),
        x_akhir_m=round(float(utm[-1, 0]), 1),
        y_akhir_m=round(float(utm[-1, 1]), 1),
        x_tengah_m=round(float(utm[:, 0].mean()), 1),
        y_tengah_m=round(float(utm[:, 1].mean()), 1),
    )


def arcs_to_rows(year, arcs, profile):
    """Baris panjang (long format) untuk menyimpan semua titik busur ke CSV."""
    rows = []
    for a in arcs:
        utm = pixel_to_utm(a["pts"], profile)
        for k, ((x, y), (e, n)) in enumerate(zip(a["pts"], utm)):
            rows.append(dict(Tahun=year, arc_id=a["arc_id"], closed=bool(a["closed"]),
                             urutan=k, x_px=int(x), y_px=int(y),
                             x_utm_m=round(float(e), 3), y_utm_m=round(float(n), 3)))
    return rows
