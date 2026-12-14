"""Chỉnh màu và bộ lọc màu cho ảnh, tính bằng NumPy.

Mọi hàm nhận và trả ảnh Pillow ở chế độ RGB hoặc RGBA; kênh trong suốt giữ nguyên.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace

import numpy as np
from PIL import Image, ImageFilter

# Hệ số độ sáng cảm nhận (Rec. 709).
_LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


@dataclass(frozen=True)
class Adjustments:
    """Các thanh trượt chỉnh màu. Mỗi giá trị từ -100 đến 100, 0 là không đổi
    (riêng độ nét từ 0 đến 100)."""

    exposure: int = 0
    brightness: int = 0
    contrast: int = 0
    highlights: int = 0
    shadows: int = 0
    saturation: int = 0
    warmth: int = 0
    tint: int = 0
    sharpness: int = 0

    def is_neutral(self) -> bool:
        return self == NEUTRAL

    def with_value(self, name: str, value: int) -> "Adjustments":
        if name not in ADJUSTMENT_NAMES:
            raise KeyError(name)
        low = 0 if name == "sharpness" else -100
        return replace(self, **{name: int(max(low, min(100, round(value))))})

    def as_dict(self) -> dict[str, int]:
        return {f.name: getattr(self, f.name) for f in fields(self)}


NEUTRAL = Adjustments()
ADJUSTMENT_NAMES: tuple[str, ...] = tuple(f.name for f in fields(Adjustments))

# Bộ lọc: mã -> tên hiển thị. Thứ tự giữ nguyên trên giao diện.
FILTERS: dict[str, str] = {
    "none": "Gốc",
    "vivid": "Rực rỡ",
    "warm": "Ấm áp",
    "cool": "Mát lạnh",
    "film": "Phim cũ",
    "fade": "Nhạt màu",
    "sepia": "Nâu cổ",
    "bw": "Đen trắng",
    "noir": "Đen trắng đậm",
}


def apply_edits(image: Image.Image, adjustments: Adjustments, filter_id: str = "none") -> Image.Image:
    """Áp bộ lọc rồi các thanh trượt, trả ảnh mới."""
    if filter_id not in FILTERS:
        raise KeyError(filter_id)
    if filter_id == "none" and adjustments.is_neutral():
        return image

    rgb, alpha = _split(image)
    rgb = _apply_filter(rgb, filter_id)
    rgb = _apply_adjustments(rgb, adjustments)
    result = _merge(rgb, alpha)

    if adjustments.sharpness > 0:
        percent = int(adjustments.sharpness * 2.5)
        result = result.filter(ImageFilter.UnsharpMask(radius=2, percent=percent, threshold=2))
    return result


def _split(image: Image.Image) -> tuple[np.ndarray, Image.Image | None]:
    alpha = image.getchannel("A") if image.mode == "RGBA" else None
    rgb = np.asarray(image.convert("RGB"), dtype=np.float32) / 255.0
    return rgb, alpha


def _merge(rgb: np.ndarray, alpha: Image.Image | None) -> Image.Image:
    out = Image.fromarray((np.clip(rgb, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), "RGB")
    if alpha is not None:
        out.putalpha(alpha)
    return out


def _luma(rgb: np.ndarray) -> np.ndarray:
    return rgb @ _LUMA


def _saturate(rgb: np.ndarray, factor: float) -> np.ndarray:
    gray = _luma(rgb)[..., None]
    return gray + (rgb - gray) * factor


def _contrast(rgb: np.ndarray, factor: float, pivot: float = 0.5) -> np.ndarray:
    return (rgb - pivot) * factor + pivot


def _apply_filter(rgb: np.ndarray, filter_id: str) -> np.ndarray:
    if filter_id == "none":
        return rgb
    if filter_id == "vivid":
        return _contrast(_saturate(rgb, 1.35), 1.08)
    if filter_id == "warm":
        return rgb * np.array([1.07, 1.02, 0.90], dtype=np.float32)
    if filter_id == "cool":
        return rgb * np.array([0.92, 1.0, 1.08], dtype=np.float32)
    if filter_id == "film":
        out = _saturate(rgb, 0.8)
        out = out * 0.88 + 0.06  # nâng vùng tối, hạ vùng sáng
        return out * np.array([1.04, 1.0, 0.94], dtype=np.float32)
    if filter_id == "fade":
        return _saturate(rgb, 0.65) * 0.82 + 0.12
    if filter_id == "sepia":
        gray = _luma(rgb)[..., None]
        return gray * np.array([1.07, 0.89, 0.66], dtype=np.float32) + np.array([0.04, 0.03, 0.0], dtype=np.float32)
    if filter_id == "bw":
        return np.repeat(_luma(rgb)[..., None], 3, axis=2)
    if filter_id == "noir":
        gray = np.repeat(_luma(rgb)[..., None], 3, axis=2)
        return _contrast(gray, 1.45)
    raise KeyError(filter_id)


def _apply_adjustments(rgb: np.ndarray, adj: Adjustments) -> np.ndarray:
    if adj.exposure:
        rgb = rgb * (2.0 ** (adj.exposure / 50.0))  # ±2 stop
    if adj.brightness:
        rgb = rgb + adj.brightness / 100.0 * 0.35
    if adj.contrast:
        factor = 1.0 + adj.contrast / 100.0 if adj.contrast < 0 else 1.0 + adj.contrast / 60.0
        rgb = _contrast(rgb, factor)
    if adj.highlights or adj.shadows:
        luma = np.clip(_luma(rgb), 0.0, 1.0)[..., None]
        if adj.highlights:
            weight = np.clip((luma - 0.5) * 2.0, 0.0, 1.0) ** 2
            rgb = rgb + weight * (adj.highlights / 100.0) * 0.4
        if adj.shadows:
            weight = np.clip((0.5 - luma) * 2.0, 0.0, 1.0) ** 2
            rgb = rgb + weight * (adj.shadows / 100.0) * 0.4
    if adj.saturation:
        rgb = _saturate(rgb, 1.0 + adj.saturation / 100.0)
    if adj.warmth or adj.tint:
        w = adj.warmth / 100.0 * 0.12
        t = adj.tint / 100.0 * 0.10
        rgb = rgb * np.array([1.0 + w, 1.0 - t, 1.0 - w], dtype=np.float32)
    return rgb
