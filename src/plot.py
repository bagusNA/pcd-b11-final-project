"""Fungsi bantu visualisasi: atribusi sumber citra pada setiap figur."""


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
