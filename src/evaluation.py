"""Evaluasi segmentasi dan deteksi batas terhadap ground truth,
termasuk pemeriksaan paritas terhadap CSV acuan notebook lain.
"""
import os

import cv2
import numpy as np
import pandas as pd
from scipy import ndimage as ndi


def load_gt_mask(gt_dir, year, shape):
    """Muat mask ground truth air-darat: <gt_dir>/GT_mask_<year>.png (putih=air, hitam=darat).

    Ukuran gambar bebas, di-resize (nearest) ke `shape` raster. Return None bila belum ada.
    """
    for ext in ("png", "tif", "tiff"):
        p = os.path.join(gt_dir, f"GT_mask_{year}.{ext}")
        if os.path.exists(p):
            img = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
            img = cv2.resize(img, (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST)
            return img > 127
    return None


def seg_metrics(pred, gt, valid):
    """Metrik segmentasi biner (True=air), hanya pada piksel valid."""
    p, g = pred[valid], gt[valid]
    TP = int(np.sum(p & g)); FP = int(np.sum(p & ~g))
    FN = int(np.sum(~p & g)); TN = int(np.sum(~p & ~g))
    div = lambda a, b: a / b if b else 0.0
    prec, rec = div(TP, TP + FP), div(TP, TP + FN)
    return dict(TP=TP, FP=FP, FN=FN, TN=TN, Precision=prec, Recall=rec,
                F1=div(2 * prec * rec, prec + rec), IoU=div(TP, TP + FP + FN),
                Dice=div(2 * TP, 2 * TP + FP + FN), Accuracy=div(TP + TN, TP + TN + FP + FN))


def boundary_eval(pred_edge, gt_edge, px_m, tol):
    """Evaluasi batas dengan toleransi `tol` piksel.

    Precision: porsi tepi prediksi <= tol dari tepi referensi. Recall: kebalikannya.
    Jarak (m): Mean Boundary Distance, MAE, RMSE. Karena jarak tidak bertanda,
    MAE sama dengan Mean Boundary Distance.
    """
    if pred_edge.sum() == 0 or gt_edge.sum() == 0:
        return dict(Precision=0, Recall=0, F1=0, MBD_m=np.nan, MAE_m=np.nan, RMSE_m=np.nan)
    d_to_gt = ndi.distance_transform_edt(~gt_edge)[pred_edge]
    d_to_pred = ndi.distance_transform_edt(~pred_edge)[gt_edge]
    prec, rec = (d_to_gt <= tol).mean(), (d_to_pred <= tol).mean()
    sym = np.concatenate([d_to_gt, d_to_pred]) * px_m
    return dict(Precision=prec, Recall=rec,
                F1=(2 * prec * rec / (prec + rec)) if prec + rec else 0,
                MBD_m=sym.mean(), MAE_m=np.abs(sym).mean(), RMSE_m=np.sqrt((sym ** 2).mean()))


def compare(tahap, label, got, ref, ndigits=None, rel=None):
    """Satu baris pemeriksaan paritas: nilai pipeline vs nilai CSV acuan.

    `ndigits` = presisi yang dilaporkan CSV acuan (perbandingan setelah
    pembulatan); `rel` = toleransi relatif untuk nilai yang tidak dibulatkan.
    Salah satu wajib diisi.

    Returns
    -------
    dict
        `Tahap`, `Metrik`, `Pipeline`, `Acuan`, `Selisih`, `Status` (OK/BEDA).
    """
    g, r = float(got), float(ref)
    if ndigits is not None:
        ok = round(g, int(ndigits)) == round(r, int(ndigits))
    elif rel is not None:
        ok = abs(g - r) <= rel * abs(r) + 1e-18
    else:
        raise ValueError("isi ndigits atau rel")
    return dict(Tahap=tahap, Metrik=label, Pipeline=g, Acuan=r,
                Selisih=g - r, Status="OK" if ok else "BEDA")


def compare_tables(tahap, got, ref, keys, columns):
    """Bandingkan tabel hasil pipeline dengan CSV acuan notebook lain.

    Baris dicocokkan lewat `keys` yang dibandingkan sebagai teks, sehingga
    `Tahun` bertipe int (CSV lama) dan str (pipeline ini) tetap cocok.

    Parameters
    ----------
    got, ref : pandas.DataFrame
        Tabel pipeline dan tabel acuan.
    keys : iterable of str
        Kolom kunci yang harus ada di kedua tabel dan unik di `ref`.
    columns : iterable of tuple
        `(label, kolom, ndigits)` bila nama kolom sama,
        `(label, kolom_got, kolom_ref, ndigits)` bila berbeda, atau
        `(label, kolom_got, kolom_ref, ndigits, rel)` untuk toleransi relatif
        (isi `ndigits` = None).

    Returns
    -------
    list of dict
        Baris siap untuk `pd.DataFrame(...)`; lihat `compare`.
    """
    keys = list(keys)
    left, right = got.copy(), ref.copy()
    for k in keys:
        left[k] = left[k].astype(str)
        right[k] = right[k].astype(str)
    merged = left.merge(right, on=keys, how="left", suffixes=("", "_acuan"),
                        validate="many_to_one")

    rows = []
    for spec in columns:
        label = spec[0]
        if len(spec) == 3:
            gcol = rcol = spec[1]
            ndigits, rel = spec[2], None
        elif len(spec) == 4:
            gcol, rcol, ndigits = spec[1], spec[2], spec[3]
            rel = None
        else:
            gcol, rcol, ndigits, rel = spec[1], spec[2], spec[3], spec[4]
        if rcol == gcol and f"{gcol}_acuan" in merged.columns:
            rcol = f"{gcol}_acuan"
        for _, row in merged.iterrows():
            kunci = " ".join(str(row[k]) for k in keys)
            rows.append(compare(tahap, f"{label} {kunci}".strip(),
                                row[gcol], row[rcol], ndigits=ndigits, rel=rel))
    return rows
