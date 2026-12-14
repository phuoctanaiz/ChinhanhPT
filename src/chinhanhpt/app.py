"""Khởi động ChinhanhPT."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QTimer, QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from chinhanhpt import __version__
from chinhanhpt.ui.editor import DocumentImageProvider, Editor

QML_DIR = Path(__file__).resolve().parent / "qml"


def _parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ChinhanhPT")
    parser.add_argument("image", nargs="?", help="Ảnh cần mở khi khởi động")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Mở cửa sổ rồi tự thoát, dùng để kiểm tra bản build",
    )
    return parser.parse_args(argv)


def create_engine(editor: Editor) -> QQmlApplicationEngine:
    engine = QQmlApplicationEngine()
    engine.addImageProvider("doc", DocumentImageProvider(editor))
    engine.rootContext().setContextProperty("editor", editor)
    engine.rootContext().setContextProperty("appVersion", __version__)
    engine.load(QUrl.fromLocalFile(str(QML_DIR / "Main.qml")))
    return engine


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)

    QQuickStyle.setStyle("Basic")
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("ChinhanhPT")
    app.setOrganizationName("ChinhanhPT")
    app.setApplicationVersion(__version__)
    icon_path = QML_DIR / "icons" / "app.svg"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    editor = Editor()
    engine = create_engine(editor)
    if not engine.rootObjects():
        print("Không tải được giao diện", file=sys.stderr)
        return 1

    if args.image:
        editor.openFile(args.image)

    if args.smoke_test:
        QTimer.singleShot(1500, app.quit)

    exit_code = app.exec()
    # Hủy giao diện trước `editor` để QML không đọc phải đối tượng đã bị xóa.
    del engine
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
