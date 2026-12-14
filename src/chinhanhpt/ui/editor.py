"""Cầu nối giữa giao diện QML và ảnh đang chỉnh."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Property, QObject, QSize, QUrl, Signal, Slot
from PySide6.QtGui import QImage
from PySide6.QtQuick import QQuickImageProvider

from chinhanhpt.core.document import DocumentError, ImageDocument
from chinhanhpt.ui.qt_image import pil_to_qimage


def _to_path(url_or_path: str) -> Path:
    url = QUrl(url_or_path)
    if url.isLocalFile():
        return Path(url.toLocalFile())
    return Path(url_or_path)


class Editor(QObject):
    """Đối tượng `editor` mà QML dùng để mở, lưu và hiển thị ảnh."""

    documentChanged = Signal()
    errorOccurred = Signal(str)
    messageShown = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._document: ImageDocument | None = None
        self._qimage = QImage()
        self._revision = 0

    # ---- thuộc tính cho QML ----

    def _has_image(self) -> bool:
        return self._document is not None

    def _file_name(self) -> str:
        return self._document.file_name if self._document else ""

    def _image_width(self) -> int:
        return self._document.size[0] if self._document else 0

    def _image_height(self) -> int:
        return self._document.size[1] if self._document else 0

    def _revision_value(self) -> int:
        return self._revision

    def _folder_url(self) -> str:
        if self._document and self._document.path:
            return QUrl.fromLocalFile(str(self._document.path.parent)).toString()
        return ""

    hasImage = Property(bool, _has_image, notify=documentChanged)
    fileName = Property(str, _file_name, notify=documentChanged)
    imageWidth = Property(int, _image_width, notify=documentChanged)
    imageHeight = Property(int, _image_height, notify=documentChanged)
    revision = Property(int, _revision_value, notify=documentChanged)
    folderUrl = Property(str, _folder_url, notify=documentChanged)

    # ---- thao tác ----

    @Slot(str, result=bool)
    def openFile(self, url_or_path: str) -> bool:
        try:
            document = ImageDocument.open(_to_path(url_or_path))
        except DocumentError as exc:
            self.errorOccurred.emit(str(exc))
            return False
        self._set_document(document)
        return True

    @Slot(str, result=bool)
    def saveAs(self, url_or_path: str) -> bool:
        if self._document is None:
            return False
        try:
            path = self._document.save(_to_path(url_or_path))
        except DocumentError as exc:
            self.errorOccurred.emit(str(exc))
            return False
        self.documentChanged.emit()
        self.messageShown.emit(f"Đã lưu {path.name}")
        return True

    @Slot(result=str)
    def suggestedSaveUrl(self) -> str:
        if self._document is None or self._document.path is None:
            return ""
        src = self._document.path
        ext = ".png" if self._document.has_alpha else src.suffix
        target = src.with_name(f"{src.stem}_chinhsua{ext}")
        return QUrl.fromLocalFile(str(target)).toString()

    def current_image(self) -> QImage:
        return self._qimage

    def _set_document(self, document: ImageDocument) -> None:
        self._document = document
        self._qimage = pil_to_qimage(document.image)
        self._revision += 1
        self.documentChanged.emit()


class DocumentImageProvider(QQuickImageProvider):
    """Cấp ảnh hiện tại cho QML qua địa chỉ image://doc/<revision>."""

    def __init__(self, editor: Editor) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._editor = editor

    def requestImage(self, image_id: str, size: QSize, requested_size: QSize) -> QImage:  # noqa: N802
        image = self._editor.current_image()
        if size is not None:
            size.setWidth(image.width())
            size.setHeight(image.height())
        return image
