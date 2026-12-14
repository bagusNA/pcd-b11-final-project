"""Analisis perubahan garis pantai (Teknik 9): komponen air, transect, NSM, dan EPR.

Konvensi yang dipakai di seluruh modul:

- Mask air boolean, `True` = air. Piksel tidak valid (nodata/awan) harus `False`
  dan selalu dievaluasi bersama `valid`.
- Koordinat piksel `(x, y) = (kolom, baris)`, y bertambah ke selatan. Konversi
  ke UTM memakai `pixel_to_utm` (titik pusat piksel).
- Normal transect mengarah **ke dalam badan air** (aturan air di kanan dari
  Notebook 07). Offset `nsm_m` positif berarti batas 2026 bergeser ke dalam
  badan air, yaitu badan air **menyusut**. Pada busur yang terhubung ke laut,
  positif berarti garis pantai bergerak ke laut (akresi); pada kolam, positif
  berarti kolam mengecil.
- Ambang `stable_m` dipakai apa adanya: `|nsm_m| <= stable_m` = stabil.

Tidak ada I/O di modul ini; notebook menulis CSV dan gambar.
"""
import numpy as np
import pandas as pd
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

from src.contour_extraction import (
    assign_ids,
    boundary_arcs,
    orient_arc,
    pixel_to_utm,
)
from src.edge_detection import water_masks

CLASSES = ("laut", "kolam")
KATEGORI = ("air menyusut", "stabil", "air bertambah")


def water_components(water):
    """Label komponen air 8-konektivitas.

    Return `(label, jumlah_komponen, ukuran)`; `ukuran[k-1]` = jumlah piksel
    komponen dengan label `k`.
    """
    water = np.asarray(water, dtype=bool)
    lab, n = ndi.label(water, structure=np.ones((3, 3), dtype=bool))
    sizes = np.bincount(lab.ravel(), minlength=n + 1)[1:]
    return lab, int(n), sizes


def sea_component(water, valid, north_frac=0.05):
    """Komponen air yang mewakili laut: yang menyentuh tepi utara zona valid.

    Tepi utara diambil dari kotak pembatas `valid` (AOI miring, jadi bukan
    baris 0). Bila tidak ada komponen yang menyentuh tepi utara, dipakai
    komponen terbesar. Komponen lain dianggap kolam/tambak terpisah.
    """
    water = np.asarray(water, dtype=bool)
    valid = np.asarray(valid, dtype=bool)
    lab, n, sizes = water_components(water)
    if n == 0:
        return np.zeros_like(water)

    rows = np.flatnonzero(valid.any(axis=1))
    if rows.size == 0:
        return np.zeros_like(water)
    r0, r1 = int(rows.min()), int(rows.max())
    band = max(1, int(round(north_frac * (r1 - r0 + 1))))
    ids = np.unique(lab[r0:r0 + band][valid[r0:r0 + band]])
    ids = ids[ids > 0]
    if ids.size == 0:
        ids = np.arange(1, n + 1)
    return lab == int(ids[np.argmax(sizes[ids - 1])])


def component_boundary(mask):
    """Batas 1 piksel: piksel mask yang tidak dikelilingi penuh oleh mask.

    Tepi citra dianggap bukan batas (`border_value=1`), sehingga bingkai AOI
    tidak ikut menjadi garis pantai.
    """
    mask = np.asarray(mask, dtype=bool)
    er = ndi.binary_erosion(mask, structure=np.ones((3, 3), dtype=bool),
                            border_value=1)
    return mask & ~er


def boundary_points(mask):
    """Koordinat `(x, y)` piksel batas komponen, bentuk (N, 2) float."""
    ys, xs = np.nonzero(component_boundary(mask))
    return np.c_[xs, ys].astype(float)


def _sample(mask, x, y):
    """Nilai mask di piksel terdekat; `False` bila di luar citra."""
    h, w = mask.shape
    ix, iy = int(round(float(x))), int(round(float(y)))
    if 0 <= ix < w and 0 <= iy < h:
        return bool(mask[iy, ix])
    return False


def arc_anchors(arc, water, step_px=5, offset_px=2.5):
    """Titik acuan tiap `step_px` piksel busur + normal menuju air.

    Normal awal = normal kanan traversal (aturan air di kanan). Arah dibalik
    bila sampel di sisi itu bukan air tetapi sisi seberangnya air. Titik acuan
    yang kedua sisinya bukan air dibuang.

    Return `(titik (N, 2), normal (N, 2))`; `step_px = 5` pada grid 10 m
    berarti jarak acuan sekitar 50 m (71 m bila langkahnya diagonal).
    """
    p = np.asarray(arc["pts"], dtype=float)
    if len(p) < 3:
        return np.empty((0, 2)), np.empty((0, 2))

    idx = np.arange(0, len(p), int(step_px))
    pts, nrm = [], []
    for i in idx:
        a = p[max(i - 2, 0)]
        b = p[min(i + 2, len(p) - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        norm = float(np.hypot(tx, ty))
        if norm == 0:
            continue
        nx, ny = -ty / norm, tx / norm
        x, y = p[i]
        inside = _sample(water, x + offset_px * nx, y + offset_px * ny)
        opposite = _sample(water, x - offset_px * nx, y - offset_px * ny)
        if not inside and opposite:
            nx, ny = -nx, -ny
            inside = True
        if not inside:
            continue
        pts.append((x, y))
        nrm.append((nx, ny))
    return np.asarray(pts, dtype=float), np.asarray(nrm, dtype=float)


def anchor_class(anchors, normals, sea, offset_px=2.5):
    """Kelas badan air per titik acuan: 'laut' atau 'kolam'.

    Ditentukan dari komponen air di sisi normal (2.5 piksel dari titik acuan),
    bukan dari flag `closed` busur: busur tertutup bisa mengelilingi daratan di
    dalam laut, dan busur terbuka bisa menjadi tepi kolam.
    """
    out = np.empty(len(anchors), dtype=object)
    for i, ((x, y), (nx, ny)) in enumerate(zip(anchors, normals)):
        out[i] = "laut" if _sample(sea, x + offset_px * nx, y + offset_px * ny) else "kolam"
    return out.astype(str)


def nearest_offset(anchors, normals, target_pts, px_m):
    """Offset tegak lurus ke titik batas target terdekat (KD-tree).

    Parameters
    ----------
    anchors, normals : ndarray (N, 2)
        Titik acuan dan normal satuan menuju badan air.
    target_pts : ndarray (M, 2)
        Piksel batas badan air tahun target, kelas yang sama.
    px_m : float
        Ukuran piksel (m) untuk konversi jarak.

    Returns
    -------
    dict
        `nsm_m` positif = batas target bergeser ke dalam badan air (air
        menyusut). `tan_m` = komponen tangensial |delta x normal|, dipakai
        sebagai saringan kualitas karena titik terdekat bisa berasal dari cabang
        batas lain. `dist_m` = jarak Euclidean.
    """
    if len(anchors) == 0 or len(target_pts) == 0:
        empty = np.full(len(anchors), np.nan)
        return dict(nsm_m=empty, tan_m=empty.copy(), dist_m=empty.copy())

    tree = cKDTree(np.asarray(target_pts, dtype=float))
    dist, idx = tree.query(np.asarray(anchors, dtype=float))
    delta = np.asarray(target_pts, dtype=float)[idx] - np.asarray(anchors, dtype=float)
    n = np.asarray(normals, dtype=float)
    s = np.einsum("ij,ij->i", delta, n)
    tan = np.abs(delta[:, 0] * n[:, 1] - delta[:, 1] * n[:, 0])
    return dict(nsm_m=s * px_m, tan_m=tan * px_m, dist_m=dist * px_m)


def change_category(nsm_m, stable_m=10.0):
    """Kategori netral per offset: 'air menyusut', 'stabil', 'air bertambah'.

    `|nsm_m| <= stable_m` termasuk stabil. Label sengaja netral; tafsir
    abrasi/rob dilakukan di analisis, bukan di nama kategori.
    """
    s = np.asarray(nsm_m, dtype=float)
    out = np.full(s.shape, "stabil", dtype=object)
    out[s > stable_m] = "air menyusut"
    out[s < -stable_m] = "air bertambah"
    return out.astype(str)


def shoreline_change(arcs, water, sea, targets, profile, px_m, dt_years,
                     year, target_year, step_px=5, stable_m=10.0):
    """Tabel transect perubahan waterline antara dua tahun.

    Setiap titik acuan pada busur tahun acuan dipasangkan dengan titik batas
    tahun target **pada kelas badan air yang sama** (laut vs kolam). Offset
    diukur pada arah normal, bukan jarak Euclidean, sehingga tanda menunjukkan
    arah pergeseran.

    Parameters
    ----------
    arcs : list of dict
        Busur tahun acuan (keluaran `build_shoreline_arcs`).
    water, sea : ndarray bool
        Mask air dan komponen laut tahun acuan.
    targets : dict
        `{'laut': titik batas tahun target, 'kolam': titik batas tahun target}`.
    profile : dict
        Profil rasterio tahun acuan (untuk konversi UTM).
    px_m : float
        Ukuran piksel (m).
    dt_years : float
        Selang waktu (tahun desimal) antara kedua tanggal.
    year, target_year : str
        Label tahun untuk kolom CSV.

    Returns
    -------
    pandas.DataFrame
        Satu baris per titik acuan; `nsm_m` dan `epr_m_per_tahun` mengikuti
        konvensi tanda modul ini.
    """
    rows = []
    tid = 0
    for a in arcs:
        anchors, normals = arc_anchors(a, water, step_px=step_px)
        if len(anchors) == 0:
            continue
        cls = anchor_class(anchors, normals, sea)
        utm = pixel_to_utm(anchors, profile)

        nsm = np.full(len(anchors), np.nan)
        tan = np.full(len(anchors), np.nan)
        dist = np.full(len(anchors), np.nan)
        for c in CLASSES:
            m = cls == c
            if m.any():
                off = nearest_offset(anchors[m], normals[m], targets[c], px_m)
                nsm[m] = off["nsm_m"]
                tan[m] = off["tan_m"]
                dist[m] = off["dist_m"]

        epr = nsm / dt_years
        cat = change_category(nsm, stable_m)
        for i in range(len(anchors)):
            tid += 1
            rows.append(dict(
                Tahun=year, Tahun_target=target_year,
                transect_id=tid, arc_id=a.get("arc_id"),
                closed=bool(a["closed"]), kelas=cls[i],
                x_px=float(anchors[i, 0]), y_px=float(anchors[i, 1]),
                x_utm_m=round(float(utm[i, 0]), 1),
                y_utm_m=round(float(utm[i, 1]), 1),
                azimuth_normal_deg=round(float(np.degrees(np.arctan2(
                    normals[i, 0], -normals[i, 1])) % 360.0), 1),
                nsm_m=round(float(nsm[i]), 1),
                epr_m_per_tahun=round(float(epr[i]), 2),
                tan_m=round(float(tan[i]), 1),
                dist_m=round(float(dist[i]), 1),
                kategori=cat[i]))
    return pd.DataFrame(rows)


def summarize_change(df, stable_m=10.0, tan_max_m=50.0, dist_max_m=100.0):
    """Statistik NSM per saringan kualitas dan per kelas badan air.

    Tiga saringan dilaporkan:

    - `semua`: seluruh titik acuan (laporan utama).
    - `tan <= tan_max_m`: membuang titik yang titik batas terdekatnya berasal
      dari cabang batas lain (komponen tangensial besar).
    - `tan <= tan_max_m & dist <= dist_max_m`: saringan konservatif; jarak besar
      berarti batas 2026 terdekat bukan pergeseran lokal, melainkan perubahan
      konektivitas badan air.

    Persentase kategori dihitung dari jumlah titik pada baris tersebut.
    """
    rows = []
    subsets = [
        ("semua", df),
        (f"tan <= {tan_max_m:.0f} m", df[df["tan_m"] <= tan_max_m]),
        (f"tan <= {tan_max_m:.0f} m & dist <= {dist_max_m:.0f} m",
         df[(df["tan_m"] <= tan_max_m) & (df["dist_m"] <= dist_max_m)]),
    ]
    for label, d in subsets:
        if len(d) == 0:
            continue
        groups = [(c, d[d["kelas"] == c]) for c in CLASSES]
        groups.append(("semua kelas", d))
        for kelas, g in groups:
            if len(g) == 0:
                continue
            n = len(g)
            rows.append(dict(
                Saringan=label, Kelas=kelas, Jumlah=n,
                Median_nsm_m=round(float(g["nsm_m"].median()), 1),
                P10_nsm_m=round(float(g["nsm_m"].quantile(0.10)), 1),
                P90_nsm_m=round(float(g["nsm_m"].quantile(0.90)), 1),
                Rata2_nsm_m=round(float(g["nsm_m"].mean()), 1),
                Median_epr_m_per_tahun=round(float(g["epr_m_per_tahun"].median()), 2),
                Persen_stabil=round(float((g["kategori"] == "stabil").mean() * 100), 1),
                Persen_menyusut=round(float((g["kategori"] == "air menyusut").mean() * 100), 1),
                Persen_bertambah=round(float((g["kategori"] == "air bertambah").mean() * 100), 1)))
    return pd.DataFrame(rows)


def change_analysis(dev, test, dev_year, test_year, dt_years, *, min_arc=60, margin=3,
                    step_px=5, stable_m=10.0, tan_max_m=50.0, dist_max_m=100.0):
    """Perubahan waterline lengkap dari dua scene yang sudah tersegmentasi.

    Pembungkus `build_shoreline_arcs` -> `shoreline_change` -> `summarize_change`
    supaya jalur utama dan uji sensitivitas memakai aturan yang sama.

    Parameters
    ----------
    dev, test : dict
        Scene tahun acuan dan tahun target; kunci wajib `water`, `sea`,
        `valid`, `profile`, dan `px` (ukuran piksel, m).
    dt_years : float
        Selang waktu (tahun desimal) untuk EPR.

    Returns
    -------
    dict
        `transects` (tabel per titik acuan), `summary` (statistik per saringan
        x kelas), dan `targets` (titik batas tahun target per kelas).
    """
    arcs = build_shoreline_arcs(dev["water"], dev["valid"], min_arc, margin)
    targets = {
        "laut": boundary_points(test["sea"]),
        "kolam": boundary_points(test["water"] & ~test["sea"]),
    }
    transects = shoreline_change(arcs, dev["water"], dev["sea"], targets,
                                 dev["profile"], dev["px"], dt_years,
                                 dev_year, test_year,
                                 step_px=step_px, stable_m=stable_m)
    summary = summarize_change(transects, stable_m, tan_max_m, dist_max_m)
    return dict(transects=transects, summary=summary, targets=targets)


def sensitivity_analysis(scenes, configs, dev_year, test_year, dt_years, *,
                         k_open=3, k_close=5, **kwargs):
    """Ulangi `change_analysis` untuk beberapa konfigurasi segmentasi.

    Parameters
    ----------
    scenes : dict of {str: dict}
        Scene per tahun dengan kunci `index`, `valid`, `certain`, `profile`,
        dan `px` (lihat `load_scene` + `compute_indices`).
    configs : iterable of (nama, kunci_indeks, metode, ambang_fixed)
        Mis. `('MNDWI Otsu', 'mndwi', 'otsu', 0.0)`.
    kwargs :
        Diteruskan ke `change_analysis` (`min_arc`, `margin`, `step_px`,
        `stable_m`, `tan_max_m`, `dist_max_m`).

    Returns
    -------
    pandas.DataFrame
        Gabungan tabel `summarize_change` dengan kolom `Konfigurasi`.
    """
    out = []
    for name, ix, method, fixed_t in configs:
        pair = {}
        for year in (dev_year, test_year):
            s = scenes[year]
            water, _ = water_masks(s["index"][ix], s["valid"], method, fixed_t,
                                   stat_valid=s["certain"], k_open=k_open,
                                   k_close=k_close)
            pair[year] = dict(water=water, sea=sea_component(water, s["valid"]),
                              valid=s["valid"], profile=s["profile"], px=s["px"])
        summary = change_analysis(pair[dev_year], pair[test_year], dev_year,
                                  test_year, dt_years, **kwargs)["summary"]
        summary.insert(0, "Konfigurasi", name)
        out.append(summary)
    return pd.concat(out, ignore_index=True)


def alongshore_distance(df):
    """Posisi tiap transect sepanjang arah utama tren pantai (m).

    Sumbu diambil dari komponen utama (SVD) sebaran koordinat UTM titik acuan,
    jadi tidak bergantung pada orientasi UTM. Hasilnya dipakai untuk memplot
    profil NSM sepanjang pantai.
    """
    p = df[["x_utm_m", "y_utm_m"]].to_numpy(dtype=float)
    center = p.mean(axis=0)
    axis = np.linalg.svd(p - center, full_matrices=False)[2][0]
    return (p - center) @ axis


def change_area(water_a, water_b, valid, px_m2):
    """Luas perubahan kelas air/darat pada footprint valid bersama.

    Parameters
    ----------
    water_a, water_b : ndarray bool
        Mask air tahun acuan dan tahun target.
    valid : ndarray bool
        Footprint bersama (mis. `valid_2016 & valid_2026`).
    px_m2 : float
        Luas satu piksel (m²).

    Returns
    -------
    dict
        Luas air→darat dan darat→air (km²), net, dan persentase terhadap
        piksel valid. Angka ini mengukur perubahan kelas, bukan perpindahan
        garis pantai.
    """
    v = np.asarray(valid, dtype=bool)
    a = np.asarray(water_a, dtype=bool) & v
    b = np.asarray(water_b, dtype=bool) & v
    n = int(v.sum())
    km2 = lambda m: float((m & v).sum()) * px_m2 / 1e6
    a2l, l2w = km2(a & ~b), km2(b & ~a)
    return dict(
        Piksel_valid=n,
        Air_ke_darat_km2=round(a2l, 3),
        Darat_ke_air_km2=round(l2w, 3),
        Net_km2=round(l2w - a2l, 3),
        Persen_air_ke_darat=round(100.0 * a2l * 1e6 / px_m2 / n, 2) if n else np.nan,
        Persen_darat_ke_air=round(100.0 * l2w * 1e6 / px_m2 / n, 2) if n else np.nan)


def component_area_km2(mask, px_m2):
    """Luas piksel `True` dalam km²."""
    return float(np.asarray(mask, dtype=bool).sum()) * px_m2 / 1e6


def build_shoreline_arcs(water, valid, min_len=60, margin=3):
    """Busur batas air–darat teratur dengan orientasi air di kanan dan `arc_id`.

    Pembungkus `boundary_arcs`, `orient_arc`, dan `assign_ids` dari modul
    kontur supaya Notebook 09 dan uji sensitivitas memakai aturan yang sama
    dengan Notebook 07.
    """
    arcs = [orient_arc(a, water) for a in boundary_arcs(water, valid, min_len, margin)]
    return assign_ids(arcs)
