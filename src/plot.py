"""Fungsi bantu visualisasi: atribusi sumber citra, penyimpanan figur,
dan overlay perubahan kelas air."""
import matplotlib.pyplot as plt
import numpy as np


def add_attribution(fig, sensors):
    """Tulis atribusi sumber data di pojok kanan bawah figur.

    sensors: iterable berisi "sentinel2" dan/atau "landsat".
    """
    if isinstance(sensors, str):
        sensors = [sensors]
    lines = []
    if "sentinel2" in sensors:
        lines.append("Contains modified Copernicus Sentinel data 2016/2026")
    if "landsat" in sensors:
        lines.append("Landsat imagery courtesy of the U.S. Geological Survey")
    if not lines:
        return
    fig.text(0.99, 0.005, "\n".join(lines), ha="right", va="bottom",
             fontsize=6, color="0.4")


def save_figure(fig, path, sensors=("sentinel2",), dpi=200, show=True):
    """Tulis atribusi, rapatkan tata letak, simpan figur ke `path`, lalu tutup.

    `show=True` menampilkan figur inline di notebook sebelum ditutup (jadi
    keluaran sel tetap memuat gambar); `sensors=None` untuk figur tanpa citra
    satelit.
    """
    if sensors:
        add_attribution(fig, sensors)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    if show:
        plt.show()
    plt.close(fig)


def water_change_rgba(water_a, water_b, valid):
    """Overlay RGBA perubahan kelas air antara dua tahun.

    Biru = air di kedua tahun, merah = air hanya pada `water_a` (air menyusut),
    hijau = air hanya pada `water_b` (air bertambah); piksel di luar `valid`
    transparan agar nodata tidak terbaca sebagai darat.
    """
    a = np.asarray(water_a, dtype=bool)
    b = np.asarray(water_b, dtype=bool)
    img = np.zeros((*a.shape, 4))
    img[a & b] = [0.15, 0.35, 0.85, 0.35]
    img[a & ~b] = [0.85, 0.20, 0.15, 0.45]
    img[~a & b] = [0.10, 0.75, 0.35, 0.45]
    img[~np.asarray(valid, dtype=bool)] = 0
    return img
