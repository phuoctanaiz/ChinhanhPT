"""Ảnh đang được chỉnh: mở, giữ trong bộ nhớ và lưu ra file.

Module này chỉ dùng Pillow, không phụ thuộc Qt, để test được độc lập.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

# Đuôi file mở được và định dạng Pillow tương ứng khi lưu.
SAVE_FORMATS: dict[str, str] = {
    ".jpg": "JPEG",
    ".jpeg": "JPEG",
    ".png": "PNG",
    ".webp": "WEBP",
    ".bmp": "BMP",
    ".tif": "TIFF",
    ".tiff": "TIFF",
}
OPEN_EXTENSIONS: tuple[str, ...] = tuple(SAVE_FORMATS)

# Định dạng không lưu được kênh trong suốt.
_NO_ALPHA_FORMATS = {"JPEG", "BMP"}


class DocumentError(Exception):
    """Lỗi mở hoặc lưu ảnh, thông báo bằng tiếng Việt để hiện cho người dùng."""


class ImageDocument:
    """Một ảnh đang mở, luôn ở chế độ màu RGB hoặc RGBA."""

    def __init__(self, image: Image.Image, path: Path | None = None) -> None:
        self._image = _normalize_mode(image)
        self.path = path

    @classmethod
    def open(cls, path: str | Path) -> "ImageDocument":
        path = Path(path)
        if path.suffix.lower() not in OPEN_EXTENSIONS:
            raise DocumentError(f"Không hỗ trợ định dạng {path.suffix or '(không có đuôi)'}")
        try:
            with Image.open(path) as img:
                img.load()
                # Xoay ảnh theo EXIF để ảnh điện thoại hiện đúng chiều.
                image = ImageOps.exif_transpose(img)
        except FileNotFoundError as exc:
            raise DocumentError(f"Không tìm thấy file {path.name}") from exc
        except (UnidentifiedImageError, OSError) as exc:
            raise DocumentError(f"Không đọc được ảnh {path.name}") from exc
        return cls(image, path)

    @property
    def image(self) -> Image.Image:
        return self._image

    @property
    def size(self) -> tuple[int, int]:
        return self._image.size

    @property
    def has_alpha(self) -> bool:
        return self._image.mode == "RGBA"

    @property
    def file_name(self) -> str:
        return self.path.name if self.path else "Ảnh chưa lưu"

    def save(self, path: str | Path, quality: int = 95) -> Path:
        path = Path(path)
        fmt = SAVE_FORMATS.get(path.suffix.lower())
        if fmt is None:
            raise DocumentError(f"Không lưu được định dạng {path.suffix or '(không có đuôi)'}")

        image = self._image
        if fmt in _NO_ALPHA_FORMATS and image.mode == "RGBA":
            image = _flatten_on_white(image)

        options: dict = {}
        if fmt in {"JPEG", "WEBP"}:
            options["quality"] = quality
        if fmt == "JPEG":
            options["subsampling"] = 0 if quality >= 90 else 2

        try:
            image.save(path, fmt, **options)
        except OSError as exc:
            raise DocumentError(f"Không lưu được file {path.name}") from exc
        self.path = path
        return path


def _normalize_mode(image: Image.Image) -> Image.Image:
    if image.mode == "RGBA":
        return image
    has_transparency = image.mode in {"LA", "PA"} or "transparency" in image.info
    return image.convert("RGBA" if has_transparency else "RGB")


def _flatten_on_white(image: Image.Image) -> Image.Image:
    background = Image.new("RGB", image.size, (255, 255, 255))
    background.paste(image, mask=image.getchannel("A"))
    return background
