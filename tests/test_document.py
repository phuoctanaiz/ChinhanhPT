from pathlib import Path

import pytest
from PIL import Image

from chinhanhpt.core.document import DocumentError, ImageDocument


def _make(path: Path, mode: str = "RGB", size=(40, 20), color=(200, 30, 30)) -> Path:
    if mode == "RGBA":
        color = (*color, 128)
    Image.new(mode, size, color).save(path)
    return path


def test_open_png(tmp_path):
    doc = ImageDocument.open(_make(tmp_path / "a.png"))
    assert doc.size == (40, 20)
    assert doc.file_name == "a.png"
    assert doc.image.mode == "RGB"


def test_open_applies_exif_rotation(tmp_path):
    img = Image.new("RGB", (40, 20), (0, 0, 255))
    exif = img.getexif()
    exif[0x0112] = 6  # xoay 90 độ
    path = tmp_path / "phone.jpg"
    img.save(path, exif=exif)
    assert ImageDocument.open(path).size == (20, 40)


def test_grayscale_becomes_rgb(tmp_path):
    path = tmp_path / "g.png"
    Image.new("L", (5, 5), 100).save(path)
    assert ImageDocument.open(path).image.mode == "RGB"


def test_rgba_kept(tmp_path):
    doc = ImageDocument.open(_make(tmp_path / "t.png", mode="RGBA"))
    assert doc.has_alpha


def test_unsupported_extension(tmp_path):
    path = tmp_path / "notes.txt"
    path.write_text("hello")
    with pytest.raises(DocumentError, match="Không hỗ trợ"):
        ImageDocument.open(path)


def test_missing_file(tmp_path):
    with pytest.raises(DocumentError, match="Không tìm thấy"):
        ImageDocument.open(tmp_path / "missing.png")


def test_corrupt_file(tmp_path):
    path = tmp_path / "bad.jpg"
    path.write_bytes(b"not an image")
    with pytest.raises(DocumentError, match="Không đọc được"):
        ImageDocument.open(path)


@pytest.mark.parametrize("ext", [".jpg", ".png", ".webp", ".bmp", ".tif"])
def test_save_formats_roundtrip(tmp_path, ext):
    doc = ImageDocument.open(_make(tmp_path / "src.png"))
    out = doc.save(tmp_path / f"out{ext}")
    assert out.exists()
    assert doc.path == out
    assert ImageDocument.open(out).size == (40, 20)


def test_save_rgba_as_jpeg_flattens_on_white(tmp_path):
    doc = ImageDocument(Image.new("RGBA", (4, 4), (0, 0, 0, 0)))
    out = doc.save(tmp_path / "flat.jpg")
    with Image.open(out) as img:
        assert img.mode == "RGB"
        r, g, b = img.getpixel((1, 1))
        assert min(r, g, b) > 245


def test_save_unknown_extension(tmp_path):
    doc = ImageDocument(Image.new("RGB", (2, 2)))
    with pytest.raises(DocumentError, match="Không lưu được"):
        doc.save(tmp_path / "x.gif")
