import pytest
from PIL import Image
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication

from chinhanhpt.ui.editor import Editor
from chinhanhpt.ui.qt_image import pil_to_qimage


@pytest.fixture(scope="module")
def qapp():
    return QGuiApplication.instance() or QGuiApplication([])


def test_pil_to_qimage_rgb(qapp):
    q = pil_to_qimage(Image.new("RGB", (3, 2), (10, 20, 30)))
    assert (q.width(), q.height()) == (3, 2)
    c = q.pixelColor(2, 1)
    assert (c.red(), c.green(), c.blue()) == (10, 20, 30)


def test_pil_to_qimage_rgba(qapp):
    q = pil_to_qimage(Image.new("RGBA", (3, 2), (10, 20, 30, 40)))
    assert q.pixelColor(0, 0).alpha() == 40


def test_editor_open_and_save(qapp, tmp_path):
    src = tmp_path / "photo.png"
    Image.new("RGB", (30, 10), (1, 2, 3)).save(src)
    editor = Editor()
    changes = []
    editor.documentChanged.connect(lambda: changes.append(1))

    assert editor.openFile(QUrl.fromLocalFile(str(src)).toString())
    assert editor.hasImage
    assert (editor.imageWidth, editor.imageHeight) == (30, 10)
    assert editor.fileName == "photo.png"
    assert editor.revision == 1
    assert changes
    assert editor.suggestedSaveUrl().endswith("photo_chinhsua.png")

    out = tmp_path / "out.jpg"
    assert editor.saveAs(str(out))
    assert out.exists()


def test_editor_reports_error(qapp, tmp_path):
    editor = Editor()
    errors = []
    editor.errorOccurred.connect(errors.append)
    assert not editor.openFile(str(tmp_path / "nope.png"))
    assert errors and "Không tìm thấy" in errors[0]
    assert not editor.hasImage


def test_main_window_loads(qapp, tmp_path):
    from chinhanhpt.app import create_engine

    src = tmp_path / "photo.png"
    Image.new("RGB", (64, 48), (90, 120, 200)).save(src)
    editor = Editor()
    engine = create_engine(editor)
    roots = engine.rootObjects()
    assert roots, "Main.qml không tải được"
    window = roots[0]
    assert window.property("title") == "ChinhanhPT"
    editor.openFile(str(src))
    qapp.processEvents()
    assert window.property("title") == "photo.png – ChinhanhPT"
    window.close()


def test_editor_editing_flow(qapp, tmp_path):
    src = tmp_path / "photo.png"
    Image.new("RGB", (30, 10), (100, 100, 100)).save(src)
    editor = Editor()
    editor.openFile(str(src))
    first = editor.revision

    editor.previewAdjustment("brightness", 50)
    assert not editor.canUndo  # đang kéo, chưa ghi lịch sử
    editor.commitAdjustment("brightness", 50)
    assert editor.canUndo and editor.isModified
    assert editor.adjustments["brightness"] == 50
    assert editor.revision > first

    editor.rotate(90)
    assert (editor.imageWidth, editor.imageHeight) == (10, 30)
    editor.setFilter("sepia")
    assert editor.filterId == "sepia"
    assert not editor.thumbnail("bw").isNull()

    assert editor.crop(0, 0, 1, 0.5)
    assert (editor.imageWidth, editor.imageHeight) == (10, 15)

    out = tmp_path / "out.png"
    assert editor.saveAs(str(out))
    saved = Image.open(out)
    assert saved.size == (10, 15)
    r, g, b = saved.convert("RGB").getpixel((5, 5))
    assert r > b  # màu nâu cổ

    editor.undo()
    assert (editor.imageWidth, editor.imageHeight) == (10, 30)
    editor.resetAll()
    assert not editor.isModified
    assert (editor.imageWidth, editor.imageHeight) == (30, 10)
