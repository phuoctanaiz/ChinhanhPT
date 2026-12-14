"""Cầu nối giữa giao diện QML và phiên chỉnh ảnh."""

from __future__ import annotations

from pathlib import Path

from PIL import Image
from PySide6.QtCore import Property, QObject, QSize, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from chinhanhpt.core.adjust import FILTERS, NEUTRAL, Adjustments, apply_edits
from chinhanhpt.core.document import DocumentError, ImageDocument
from chinhanhpt.core.session import EditSession
from chinhanhpt.ui.qt_image import pil_to_qimage

# Ảnh xem trước được thu nhỏ về cạnh dài này để kéo thanh trượt mượt.
PREVIEW_MAX_SIDE = 2048
THUMB_MAX_SIDE = 160


def _to_path(url_or_path: str) -> Path:
    url = QUrl(url_or_path)
    if url.isLocalFile():
        return Path(url.toLocalFile())
    return Path(url_or_path)


def _shrink(image: Image.Image, max_side: int) -> Image.Image:
    if max(image.size) <= max_side:
        return image
    copy = image.copy()
    copy.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return copy


class Editor(QObject):
    """Đối tượng `editor` mà QML dùng để mở, chỉnh, xem và lưu ảnh."""

    documentChanged = Signal()
    stateChanged = Signal()
    imageChanged = Signal()
    errorOccurred = Signal(str)
    messageShown = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._document: ImageDocument | None = None
        self._session: EditSession | None = None
        self._live: Adjustments | None = None  # thông số đang kéo, chưa ghi lịch sử
        self._preview_source: Image.Image | None = None
        self._preview_base: Image.Image | None = None
        self._thumb_base: Image.Image | None = None
        self._thumbs: dict[str, QImage] = {}
        self._qimage = QImage()
        self._before = QImage()
        self._revision = 0
        self._base_revision = 0

        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(15)
        self._render_timer.timeout.connect(self._render)

    # ---- thuộc tính cho QML ----

    def _has_image(self) -> bool:
        return self._session is not None

    def _file_name(self) -> str:
        return self._document.file_name if self._document else ""

    def _folder_url(self) -> str:
        if self._document and self._document.path:
            return QUrl.fromLocalFile(str(self._document.path.parent)).toString()
        return ""

    def _image_width(self) -> int:
        return self._session.state.size[0] if self._session else 0

    def _image_height(self) -> int:
        return self._session.state.size[1] if self._session else 0

    def _get_revision(self) -> int:
        return self._revision

    def _get_base_revision(self) -> int:
        return self._base_revision

    def _can_undo(self) -> bool:
        return bool(self._session and self._session.can_undo)

    def _can_redo(self) -> bool:
        return bool(self._session and self._session.can_redo)

    def _is_modified(self) -> bool:
        return bool(self._session and self._session.is_modified)

    def _adjustments(self) -> dict:
        adj = self._live or (self._session.state.adjustments if self._session else NEUTRAL)
        return adj.as_dict()

    def _filter_id(self) -> str:
        return self._session.state.filter_id if self._session else "none"

    def _filters(self) -> list:
        return [{"id": key, "label": label} for key, label in FILTERS.items()]

    hasImage = Property(bool, _has_image, notify=documentChanged)
    fileName = Property(str, _file_name, notify=documentChanged)
    folderUrl = Property(str, _folder_url, notify=documentChanged)
    imageWidth = Property(int, _image_width, notify=stateChanged)
    imageHeight = Property(int, _image_height, notify=stateChanged)
    revision = Property(int, _get_revision, notify=imageChanged)
    baseRevision = Property(int, _get_base_revision, notify=stateChanged)
    canUndo = Property(bool, _can_undo, notify=stateChanged)
    canRedo = Property(bool, _can_redo, notify=stateChanged)
    isModified = Property(bool, _is_modified, notify=stateChanged)
    adjustments = Property("QVariantMap", _adjustments, notify=stateChanged)
    filterId = Property(str, _filter_id, notify=stateChanged)
    filters = Property("QVariantList", _filters, constant=True)

    # ---- mở và lưu ----

    @Slot(str, result=bool)
    def openFile(self, url_or_path: str) -> bool:
        try:
            document = ImageDocument.open(_to_path(url_or_path))
        except DocumentError as exc:
            self.errorOccurred.emit(str(exc))
            return False
        self._document = document
        self._session = EditSession(document.image)
        self._live = None
        # Chuẩn bị ảnh trước khi báo cho QML để không hiện ảnh rỗng.
        self._refresh_bases()
        self._render()
        self.documentChanged.emit()
        self.stateChanged.emit()
        return True

    @Slot(str, result=bool)
    def saveAs(self, url_or_path: str) -> bool:
        if self._session is None or self._document is None:
            return False
        try:
            output = ImageDocument(self._session.render(), self._document.path)
            path = output.save(_to_path(url_or_path))
        except DocumentError as exc:
            self.errorOccurred.emit(str(exc))
            return False
        self._document.path = path
        self.documentChanged.emit()
        self.messageShown.emit(f"Đã lưu {path.name}")
        return True

    @Slot(result=str)
    def suggestedSaveUrl(self) -> str:
        if self._document is None or self._document.path is None or self._session is None:
            return ""
        src = self._document.path
        ext = ".png" if self._session.state.base.mode == "RGBA" else src.suffix
        stem = src.stem if src.stem.endswith("_chinhsua") else f"{src.stem}_chinhsua"
        return QUrl.fromLocalFile(str(src.with_name(f"{stem}{ext}"))).toString()

    # ---- chỉnh sửa ----

    @Slot(str, float)
    def previewAdjustment(self, name: str, value: float) -> None:
        """Xem trước khi đang kéo thanh trượt, chưa ghi vào lịch sử."""
        if self._session is None:
            return
        base = self._live or self._session.state.adjustments
        self._live = base.with_value(name, int(round(value)))
        self._render_timer.start()

    @Slot(str, float)
    def commitAdjustment(self, name: str, value: float) -> None:
        if self._session is None:
            return
        self._live = None
        self._session.set_adjustment(name, int(round(value)))
        self._state_updated()

    @Slot(str)
    def setFilter(self, filter_id: str) -> None:
        if self._session is None or filter_id not in FILTERS:
            return
        self._session.set_filter(filter_id)
        self._state_updated()

    @Slot(int)
    def rotate(self, degrees: int) -> None:
        if self._session is None:
            return
        self._session.rotate(degrees)
        self._state_updated()

    @Slot(bool)
    def flip(self, horizontal: bool) -> None:
        if self._session is None:
            return
        self._session.flip(horizontal)
        self._state_updated()

    @Slot(float, float, float, float, result=bool)
    def crop(self, x: float, y: float, w: float, h: float) -> bool:
        if self._session is None:
            return False
        changed = self._session.crop(x, y, w, h)
        if changed:
            self._state_updated()
        return changed

    @Slot()
    def resetAdjustments(self) -> None:
        if self._session is None:
            return
        self._live = None
        self._session.set_adjustments(NEUTRAL)
        self._state_updated()

    @Slot()
    def resetAll(self) -> None:
        if self._session is None:
            return
        self._live = None
        self._session.reset()
        self._state_updated()

    @Slot()
    def undo(self) -> None:
        if self._session and self._session.undo():
            self._live = None
            self._state_updated()

    @Slot()
    def redo(self) -> None:
        if self._session and self._session.redo():
            self._live = None
            self._state_updated()

    # ---- ảnh cho QML ----

    def current_image(self) -> QImage:
        return self._qimage

    def before_image(self) -> QImage:
        return self._before

    def thumbnail(self, filter_id: str) -> QImage:
        if self._thumb_base is None or filter_id not in FILTERS:
            return QImage()
        if filter_id not in self._thumbs:
            self._thumbs[filter_id] = pil_to_qimage(apply_edits(self._thumb_base, NEUTRAL, filter_id))
        return self._thumbs[filter_id]

    def _state_updated(self) -> None:
        self._refresh_bases()
        self.stateChanged.emit()
        self._render_timer.stop()
        self._render()

    def _refresh_bases(self) -> None:
        assert self._session is not None
        base = self._session.state.base
        if self._preview_source is base:
            return
        self._preview_source = base
        self._preview_base = _shrink(base, PREVIEW_MAX_SIDE)
        self._thumb_base = _shrink(self._preview_base, THUMB_MAX_SIDE)
        self._thumbs.clear()
        self._before = pil_to_qimage(self._preview_base)
        self._base_revision += 1

    def _render(self) -> None:
        if self._session is None or self._preview_base is None:
            return
        state = self._session.state
        adjustments = self._live or state.adjustments
        image = apply_edits(self._preview_base, adjustments, state.filter_id)
        self._qimage = pil_to_qimage(image)
        self._revision += 1
        self.imageChanged.emit()


class DocumentImageProvider(QQuickImageProvider):
    """Cấp ảnh cho QML:

    - image://doc/edited/<n>: ảnh sau khi chỉnh
    - image://doc/before/<n>: ảnh chưa chỉnh màu, để so sánh
    - image://doc/thumb/<bộ lọc>/<n>: ảnh nhỏ xem trước bộ lọc
    """

    def __init__(self, editor: Editor) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._editor = editor

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:  # noqa: N802
        parts = image_id.split("/")
        kind = parts[0]
        if kind == "before":
            image = self._editor.before_image()
        elif kind == "thumb" and len(parts) >= 2:
            image = self._editor.thumbnail(parts[1])
        else:
            image = self._editor.current_image()
        if size is not None:
            size.setWidth(image.width())
            size.setHeight(image.height())
        return image
