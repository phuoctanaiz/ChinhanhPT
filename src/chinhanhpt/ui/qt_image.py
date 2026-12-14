"""Chuyển ảnh Pillow sang QImage để hiện trên giao diện."""

from __future__ import annotations

from PIL import Image
from PySide6.QtGui import QImage


def pil_to_qimage(image: Image.Image) -> QImage:
    if image.mode == "RGBA":
        fmt, channels = QImage.Format.Format_RGBA8888, 4
    else:
        image = image.convert("RGB")
        fmt, channels = QImage.Format.Format_RGB888, 3
    width, height = image.size
    data = image.tobytes()
    # copy() để QImage tự giữ dữ liệu, không trỏ vào bytes sắp bị giải phóng.
    return QImage(data, width, height, width * channels, fmt).copy()
