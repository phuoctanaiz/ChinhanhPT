import numpy as np
import pytest
from PIL import Image

from chinhanhpt.core.adjust import ADJUSTMENT_NAMES, FILTERS, NEUTRAL, Adjustments, apply_edits


def _gray(level=128, mode="RGB"):
    color = (level, level, level) if mode == "RGB" else (level, level, level, 77)
    return Image.new(mode, (8, 8), color)


def _mean(img):
    return np.asarray(img.convert("RGB"), dtype=np.float32).mean(axis=(0, 1))


def test_neutral_returns_same_image():
    img = _gray()
    assert apply_edits(img, NEUTRAL, "none") is img


def test_with_value_clamps_and_validates():
    adj = NEUTRAL.with_value("brightness", 250)
    assert adj.brightness == 100
    assert NEUTRAL.with_value("sharpness", -40).sharpness == 0
    with pytest.raises(KeyError):
        NEUTRAL.with_value("nope", 1)


@pytest.mark.parametrize("name", ["exposure", "brightness", "highlights", "shadows"])
def test_brightening_sliders_raise_mean(name):
    img = _gray(100) if name != "highlights" else _gray(200)
    out = apply_edits(img, NEUTRAL.with_value(name, 60))
    assert _mean(out).mean() > _mean(img).mean() + 1


def test_contrast_pushes_away_from_middle():
    dark = apply_edits(_gray(80), NEUTRAL.with_value("contrast", 80))
    bright = apply_edits(_gray(180), NEUTRAL.with_value("contrast", 80))
    assert _mean(dark)[0] < 80 and _mean(bright)[0] > 180


def test_saturation_zero_floor_gives_gray():
    img = Image.new("RGB", (4, 4), (200, 50, 50))
    r, g, b = _mean(apply_edits(img, NEUTRAL.with_value("saturation", -100)))
    assert abs(r - g) < 2 and abs(g - b) < 2


def test_warmth_shifts_red_and_blue():
    r, g, b = _mean(apply_edits(_gray(), NEUTRAL.with_value("warmth", 100)))
    assert r > 128 > b


def test_sharpness_runs():
    img = Image.effect_noise((32, 32), 40).convert("RGB")
    out = apply_edits(img, NEUTRAL.with_value("sharpness", 80))
    assert out.size == img.size


@pytest.mark.parametrize("filter_id", list(FILTERS))
def test_every_filter_keeps_size_and_alpha(filter_id):
    img = _gray(mode="RGBA")
    out = apply_edits(img, NEUTRAL, filter_id)
    assert out.size == img.size
    assert out.mode == "RGBA"
    assert out.getpixel((0, 0))[3] == 77


def test_bw_filter_is_gray():
    img = Image.new("RGB", (4, 4), (30, 160, 220))
    r, g, b = _mean(apply_edits(img, NEUTRAL, "bw"))
    assert r == g == b


def test_unknown_filter():
    with pytest.raises(KeyError):
        apply_edits(_gray(), NEUTRAL, "xyz")


def test_all_names_listed():
    assert set(ADJUSTMENT_NAMES) == set(Adjustments().as_dict())
