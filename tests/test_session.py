from PIL import Image

from chinhanhpt.core.session import HISTORY_LIMIT, EditSession


def _session(size=(40, 20)):
    img = Image.new("RGB", size, (10, 20, 30))
    img.putpixel((0, 0), (255, 0, 0))  # đánh dấu góc trên trái
    return EditSession(img)


def test_initial_state():
    s = _session()
    assert not s.can_undo and not s.can_redo and not s.is_modified


def test_rotate_right_and_left():
    s = _session()
    s.rotate(90)
    assert s.state.size == (20, 40)
    assert s.state.base.getpixel((19, 0)) == (255, 0, 0)  # góc trên trái sang trên phải
    s.rotate(-90)
    assert s.state.size == (40, 20)
    assert s.state.base.getpixel((0, 0)) == (255, 0, 0)


def test_flip():
    s = _session()
    s.flip(horizontal=True)
    assert s.state.base.getpixel((39, 0)) == (255, 0, 0)
    s.flip(horizontal=False)
    assert s.state.base.getpixel((39, 19)) == (255, 0, 0)


def test_crop_normalized_box():
    s = _session()
    assert s.crop(0.5, 0.0, 0.5, 0.5)
    assert s.state.size == (20, 10)


def test_crop_rejects_full_or_empty_box():
    s = _session()
    assert not s.crop(0, 0, 1, 1)
    assert not s.crop(0.5, 0.5, 0, 0)
    assert not s.can_undo


def test_undo_redo_and_branching():
    s = _session()
    s.set_adjustment("brightness", 20)
    s.set_filter("bw")
    assert s.state.filter_id == "bw"
    assert s.undo()
    assert s.state.filter_id == "none" and s.state.adjustments.brightness == 20
    assert s.redo()
    assert s.state.filter_id == "bw"
    s.undo()
    s.set_adjustment("contrast", 10)  # nhánh mới xoá phần làm lại
    assert not s.can_redo


def test_same_state_not_pushed():
    s = _session()
    s.set_filter("none")
    s.set_adjustment("brightness", 0)
    assert not s.can_undo


def test_history_limit():
    s = _session()
    for i in range(HISTORY_LIMIT + 10):
        s.set_adjustment("brightness", (i % 90) + 1)
    steps = 0
    while s.undo():
        steps += 1
    assert steps == HISTORY_LIMIT - 1


def test_reset_is_undoable():
    s = _session()
    s.rotate(90)
    s.set_filter("sepia")
    s.reset()
    assert not s.is_modified
    s.undo()
    assert s.state.filter_id == "sepia"


def test_render_applies_edits():
    s = _session()
    s.set_filter("bw")
    r, g, b = s.render().getpixel((5, 5))
    assert r == g == b
