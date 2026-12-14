"""Chain Code (Freeman 8 arah) dan Fourier Descriptor untuk kontur pantai.

Chain Code memakai arah per langkah antara dua titik kontur. Fourier
Descriptor di sini dirancang untuk **kurva terbuka** (garis pantai): koordinat
dikurangi garis lurus antara kedua ujung (chord) sebelum FFT, sehingga tidak
ada garis khayalan yang menutup pantai. Kurva tertutup (batas kolam) memakai
DFT koordinat terhadap titik pusat.

Kode arah (koordinat piksel, y ke bawah)::

        3  2  1
         \\ | /
    4 --- P --- 0
         / | \\
        5  6  7

    0 timur, 1 timur laut, 2 utara, 3 barat laut,
    4 barat, 5 barat daya, 6 selatan, 7 tenggara.
"""
import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter1d

from src.contour_extraction import arc_length_px, resample_arc

# Vektor langkah untuk tiap kode (dx, dy) pada koordinat citra.
STEPS = np.array([[1, 0], [1, -1], [0, -1], [-1, -1],
                  [-1, 0], [-1, 1], [0, 1], [1, 1]], dtype=float)
DIR_NAMES = ("Timur", "Timur laut", "Utara", "Barat laut",
             "Barat", "Barat daya", "Selatan", "Tenggara")

# Uji invariansi: (nama, argumen transform_arc, jenis perbandingan chain code)
# 'exact' = transformasi sejajar grid 10 m, kode arah tidak berubah.
# 'rot'   = rotasi bukan kelipatan 45 derajat, dibandingkan lewat galat sudut.
TRANSFORMS = (
    ("Translasi (+50,+30)", dict(translate=(50, 30)), "exact"),
    ("Rotasi 90°", dict(rotate_deg=90), "rot"),
    ("Rotasi 30°", dict(rotate_deg=30), "rot"),
    ("Skala 2×", dict(scale=2.0), "exact"),
    ("Skala 0.5×", dict(scale=0.5), "exact"),
)


def wrap_deg(angle):
    """Bungkus sudut (derajat) ke rentang [-180, 180)."""
    return (np.asarray(angle, dtype=float) + 180.0) % 360.0 - 180.0


def step_angles(pts, closed=False):
    """Sudut tiap langkah (derajat, 0 = timur, 90 = utara) pada koordinat citra."""
    p = np.asarray(pts, dtype=float)
    d = np.diff(p, axis=0)
    if closed:
        d = np.vstack([d, p[0] - p[-1]])
    mag = np.hypot(d[:, 0], d[:, 1])
    if np.any(mag == 0):
        raise ValueError("Ada langkah nol; chain code tidak terdefinisi.")
    return np.degrees(np.arctan2(-d[:, 1], d[:, 0])) % 360.0


def freeman_codes(pts, closed=False, return_angles=False):
    """Kode Freeman 8 arah untuk busur terurut.

    Sudut tiap langkah dibulatkan ke kelipatan 45 derajat terdekat. Untuk
    kontur piksel 8-konektivitas, hasilnya sama dengan kode langkah asli.
    Bila `return_angles=True`, kembalikan (kode, sudut sebelum kuantisasi).
    """
    ang = step_angles(pts, closed=closed)
    codes = (np.round(ang / 45.0).astype(int) % 8)
    if return_angles:
        return codes, ang
    return codes


def code_angles(codes):
    """Sudut tengah tiap kode (derajat) setelah kuantisasi 45 derajat."""
    return np.asarray(codes, dtype=float) * 45.0


def chain_stats(codes, length_m=None, straightness=None):
    """Statistik arah, kontinuitas, dan kompleksitas chain code."""
    c = np.asarray(codes, dtype=int)
    n = int(len(c))
    if n == 0:
        return dict(n_kode=0)
    counts = np.bincount(c, minlength=8).astype(float)
    freq = counts / counts.sum()
    nz = freq[freq > 0]
    entropi = float(-(nz * np.log2(nz)).sum())
    dominant = int(np.argmax(counts))
    runs = int(np.sum(np.diff(c) != 0) + 1)
    delta = (np.diff(c) + 4) % 8 - 4          # perubahan arah -4..3
    out = dict(
        n_kode=n,
        entropi_bit=round(entropi, 3),
        arah_dominan=DIR_NAMES[dominant],
        persen_dominan=round(float(freq[dominant] * 100), 1),
        persen_diagonal=round(float(freq[[1, 3, 5, 7]].sum() * 100), 1),
        jumlah_run=runs,
        rata_run=round(n / runs, 2),
        rata_belok_deg=round(float(np.abs(delta).mean() * 45.0), 1) if len(delta) else 0.0,
        persen_belok=round(float((delta != 0).mean() * 100), 1) if len(delta) else 0.0,
        counts=counts,
    )
    if length_m is not None:
        out["panjang_m"] = round(float(length_m), 1)
    if straightness is not None:
        out["kelurusan"] = round(float(straightness), 4)
    return out


def _smooth(q, size, closed):
    if size is None or size <= 1:
        return q
    mode = "wrap" if closed else "nearest"
    return np.c_[uniform_filter1d(q[:, 0], size=size, mode=mode),
                 uniform_filter1d(q[:, 1], size=size, mode=mode)]


def fd_open_arc(pts, n=1024, k=32, smooth=9):
    """Fourier Descriptor kurva terbuka dengan ekstensi cermin.

    Garis pantai adalah kurva terbuka, sehingga DFT langsung akan melihat
    lompatan buatan dari ujung akhir ke ujung awal. Di sini kurva dicerminkan
    (maju lalu mundur), bukan ditutup dengan garis lurus, menjadi loop
    periodik. Setengah pertama loop adalah garis pantai asli; setengah
    kedua hanya bayangannya. Cara ini menjaga bentuk asli, tidak menambah
    garis pantai palsu, dan membuat magnitudo DFT invarian terhadap
    pembalikan titik awal.

    Langkah: resample jarak sama -> haluskan -> cermin -> kurangi rerata ->
    FFT. Koefisien yang disimpan |F_j| / (n_loop * L), j = 1..k.
    """
    q = _smooth(resample_arc(pts, n, closed=False), smooth, closed=False)
    z = q[:, 0] + 1j * q[:, 1]
    loop = np.r_[z, z[-2:0:-1]]           # maju lalu mundur, tanpa duplikat ujung
    mean = loop.mean()
    loop = loop - mean
    F = np.fft.fft(loop)
    L = arc_length_px(q, closed=False)
    kk = min(int(k), len(loop) // 2 - 1)
    mag = np.abs(F[1:kk + 1]) / (len(loop) * L) if L > 0 else np.full(kk, np.nan)
    return dict(closed=False, n=n, k=kk, F=F, chord=None, mean=mean,
                q=q, L_px=float(L), smooth=int(smooth),
                rms_radius_px=float(np.sqrt(np.mean(np.sum((q - q.mean(0)) ** 2, axis=1)))),
                mag=mag)


def fd_closed_arc(pts, n=1024, k=32, smooth=9):
    """Fourier Descriptor kurva tertutup: DFT koordinat terhadap titik pusat.

    Koefisien dinormalisasi |F_j| / (n * L) dengan L = keliling, sehingga
    invarian translasi, rotasi, skala, dan pergeseran titik awal.
    """
    q = _smooth(resample_arc(pts, n, closed=True), smooth, closed=True)
    mean = q.mean(axis=0)
    z = (q - mean)[:, 0] + 1j * (q - mean)[:, 1]
    F = np.fft.fft(z)
    L = arc_length_px(q, closed=True)
    kk = min(int(k), n // 2 - 1)
    mag = np.abs(F[1:kk + 1]) / (n * L) if L > 0 else np.full(kk, np.nan)
    return dict(closed=True, n=n, k=kk, F=F, chord=None, mean=mean,
                q=q, L_px=float(L), smooth=int(smooth),
                rms_radius_px=float(np.sqrt(np.mean(np.sum((q - mean) ** 2, axis=1)))),
                mag=mag)


def fd_descriptor(pts, closed=False, n=1024, k=32, smooth=9):
    """Pilih deskriptor terbuka/tertutup sesuai jenis busur."""
    if closed:
        return fd_closed_arc(pts, n=n, k=k, smooth=smooth)
    return fd_open_arc(pts, n=n, k=k, smooth=smooth)


def fd_reconstruct(desc, harmonics):
    """Rekonstruksi kontur dari `harmonics` harmonik pertama.

    Untuk busur terbuka, rekonstruksi loop cermin diambil setengah pertamanya
    agar sebanding dengan garis pantai asli.
    """
    nloop = len(desc["F"])
    h = int(min(max(int(harmonics), 0), nloop // 2 - 1))
    FF = np.zeros_like(desc["F"])
    if h > 0:
        FF[:h + 1] = desc["F"][:h + 1]
        FF[-h:] = desc["F"][-h:]
    else:
        FF[0] = desc["F"][0]
    zr = np.fft.ifft(FF)
    if desc["closed"]:
        rec = np.c_[zr.real, zr.imag] + np.asarray(desc["mean"], dtype=float)
    else:
        zr = zr + complex(desc["mean"])
        rec = np.c_[zr.real, zr.imag][:desc["n"]]
    return rec


def fd_reconstruction_error(desc, harmonics, px_m=1.0):
    """RMSE rekonstruksi terhadap busur hasil resampling (piksel dan meter)."""
    rec = fd_reconstruct(desc, harmonics)
    d = rec - desc["q"]
    rmse_px = float(np.sqrt(np.mean(np.sum(d ** 2, axis=1))))
    return dict(K=int(harmonics), rmse_px=rmse_px, rmse_m=rmse_px * px_m)


def fd_energy_share(desc, harmonics):
    """Porsi energi harmonik 1..h terhadap energi harmonik positif."""
    half = len(desc["F"]) // 2
    h = int(min(max(int(harmonics), 0), half - 1))
    pos = np.abs(desc["F"][1:half]) ** 2
    total = float(pos.sum())
    if total == 0:
        return 0.0
    return float(pos[:h].sum() / total)


def fd_distance(a, b):
    """Bandingkan dua descriptor dari vektor magnitudo ternormalisasi."""
    va, vb = np.asarray(a["mag"], float), np.asarray(b["mag"], float)
    m = min(len(va), len(vb))
    va, vb = va[:m], vb[:m]
    ok = np.isfinite(va) & np.isfinite(vb)
    va, vb = va[ok], vb[ok]
    if len(va) == 0:
        return dict(L2=np.nan, Relatif=np.nan, Cosinus=np.nan, Maks=np.nan)
    diff = va - vb
    l2 = float(np.linalg.norm(diff))
    na, nb = float(np.linalg.norm(va)), float(np.linalg.norm(vb))
    return dict(
        L2=l2,
        Relatif=float(l2 / na) if na > 0 else np.nan,
        Cosinus=float(va @ vb / (na * nb)) if na > 0 and nb > 0 else np.nan,
        Maks=float(np.max(np.abs(diff))),
    )


def transform_arc(pts, translate=(0.0, 0.0), rotate_deg=0.0, scale=1.0,
                  center=None, reverse=False):
    """Terapkan translasi, rotasi, skala, dan/atau pembalikan arah pada busur.

    Rotasi memakai koordinat citra (x ke kanan, y ke bawah); sudut positif
    memutar searah jarum jam pada tampilan gambar. `center` default titik
    tengah busur.
    """
    p = np.asarray(pts, dtype=float).copy()
    c = p.mean(axis=0) if center is None else np.asarray(center, dtype=float)
    th = np.radians(float(rotate_deg))
    ca, sa = np.cos(th), np.sin(th)
    x, y = p[:, 0] - c[0], p[:, 1] - c[1]
    xr, yr = ca * x - sa * y, sa * x + ca * y
    p = np.c_[xr, yr] * float(scale) + c
    p = p + np.asarray(translate, dtype=float)
    if reverse:
        p = p[::-1].copy()
    return p


def reversed_codes(codes):
    """Kode untuk traversal terbalik: urutan dibalik dan arah diputar 180 derajat."""
    return (np.asarray(codes, dtype=int)[::-1] + 4) % 8


def shifted_codes(codes, shift):
    """Geser titik awal kontur tertutup sebanyak `shift` langkah."""
    c = np.asarray(codes, dtype=int)
    m = int(shift) % len(c)
    return np.r_[c[m:], c[:m]]


def invariance_suite(arcs_by_year, descriptors, codes, transforms=TRANSFORMS,
                     n=1024, k=32, smooth=9):
    """Uji invariansi chain code dan Fourier descriptor terhadap transformasi busur.

    Setiap busur diuji translasi, rotasi 90°/30°, skala 2×/0,5×, lalu
    pembalikan arah (busur terbuka) atau geser titik awal 25% (busur tertutup).
    Karena descriptor sudah dinormalisasi panjang busur, jarak relatif FD harus
    mendekati nol bila invarian.

    Parameters
    ----------
    arcs_by_year : dict of {str: list of dict}
        Busur per tahun, keluaran `build_shoreline_arcs`.
    descriptors : dict of {str: dict}
        `{tahun: {arc_id: descriptor}}` dari `fd_descriptor`.
    codes : dict of {str: dict}
        `{tahun: {arc_id: kode}}` dari `freeman_codes`.
    transforms : iterable of (nama, kwargs, jenis)
        `kwargs` diteruskan ke `transform_arc`; `jenis` = 'exact' atau 'rot'.

    Returns
    -------
    pandas.DataFrame
        Satu baris per (busur, uji). `Chain_identik_persen` NaN untuk rotasi
        yang tidak sejajar grid; `FD_relatif` dari `fd_distance`.
    """
    rows = []
    for year, arcs in arcs_by_year.items():
        for a in arcs:
            aid, closed = a["arc_id"], bool(a["closed"])
            d0, c0 = descriptors[year][aid], codes[year][aid]
            for name, kw, kind in transforms:
                pts = transform_arc(a["pts"], **kw)
                d1 = fd_descriptor(pts, closed=closed, n=n, k=k, smooth=smooth)
                c1 = freeman_codes(pts, closed=closed)
                if kind == "exact":
                    ident, err = float(np.mean(c0 == c1)) * 100, np.nan
                else:
                    deg = float(kw["rotate_deg"])
                    shift = int(round(-deg / 45.0)) % 8
                    err = float(np.mean(np.abs(wrap_deg(code_angles(c1)
                                                        - (code_angles(c0) - deg)))))
                    aligned = abs(deg / 45.0 - round(deg / 45.0)) < 1e-9
                    ident = (float(np.mean(((c0 + shift) % 8) == c1)) * 100
                             if aligned else np.nan)
                dist = fd_distance(d0, d1)
                rows.append(dict(Tahun=year, arc_id=aid, closed=closed, Uji=name,
                                 Chain_identik_persen=ident, Chain_galat_sudut_deg=err,
                                 FD_relatif=dist["Relatif"], FD_cosinus=dist["Cosinus"]))

            if closed:
                m = len(c0) // 4
                pts = np.roll(a["pts"], -m, axis=0)
                cs = freeman_codes(pts, closed=True)
                dist = fd_distance(d0, fd_descriptor(pts, closed=True, n=n, k=k, smooth=smooth))
                rows.append(dict(Tahun=year, arc_id=aid, closed=True, Uji="Geser titik awal 25%",
                                 Chain_identik_persen=float(np.mean(cs == shifted_codes(c0, m))) * 100,
                                 Chain_galat_sudut_deg=np.nan,
                                 FD_relatif=dist["Relatif"], FD_cosinus=dist["Cosinus"]))
            else:
                pts = transform_arc(a["pts"], reverse=True)
                ct = freeman_codes(pts, closed=False)
                dist = fd_distance(d0, fd_descriptor(pts, closed=False, n=n, k=k, smooth=smooth))
                rows.append(dict(Tahun=year, arc_id=aid, closed=False, Uji="Balik arah",
                                 Chain_identik_persen=float(np.mean(ct == reversed_codes(c0))) * 100,
                                 Chain_galat_sudut_deg=np.nan,
                                 FD_relatif=dist["Relatif"], FD_cosinus=dist["Cosinus"]))
    return pd.DataFrame(rows)
