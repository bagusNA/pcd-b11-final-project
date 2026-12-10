"""Evaluasi segmentasi dan deteksi batas terhadap ground truth."""
import os

import cv2
import numpy as np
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
