import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs
import QtQuick.Layouts

ApplicationWindow {
    id: window

    width: 1280
    height: 800
    minimumWidth: 720
    minimumHeight: 480
    visible: true
    title: editor.hasImage ? editor.fileName + " – ChinhanhPT" : "ChinhanhPT"
    color: palette.window

    // Bảng màu tối dùng chung.
    palette.window: "#1e1f22"
    palette.base: "#2b2d31"
    palette.button: "#2f3136"
    palette.text: "#e6e6e6"
    palette.windowText: "#e6e6e6"
    palette.buttonText: "#e6e6e6"
    palette.highlight: "#2563eb"
    palette.highlightedText: "#ffffff"
    palette.mid: "#3a3c42"

    readonly property real minZoom: 0.02
    readonly property real maxZoom: 32
    property real zoom: 1
    property bool fitMode: true

    function fitZoom() {
        if (!editor.hasImage)
            return 1
        var z = Math.min(viewer.width / editor.imageWidth, viewer.height / editor.imageHeight)
        return Math.min(z, 1)
    }

    function setZoom(newZoom, centerX, centerY) {
        newZoom = Math.max(minZoom, Math.min(maxZoom, newZoom))
        fitMode = false
        var cx = centerX === undefined ? viewer.contentX + viewer.width / 2 : centerX
        var cy = centerY === undefined ? viewer.contentY + viewer.height / 2 : centerY
        var factor = newZoom / zoom
        var oldX = viewer.contentX
        var oldY = viewer.contentY
        zoom = newZoom
        // Giữ nguyên điểm (cx, cy) dưới con trỏ sau khi đổi tỉ lệ.
        viewer.contentX = clamp(cx * factor - (cx - oldX), 0, viewer.contentWidth - viewer.width)
        viewer.contentY = clamp(cy * factor - (cy - oldY), 0, viewer.contentHeight - viewer.height)
    }

    function clamp(value, low, high) {
        return Math.max(low, Math.min(value, Math.max(low, high)))
    }

    function applyFit() {
        fitMode = true
        zoom = fitZoom()
        viewer.contentX = 0
        viewer.contentY = 0
    }

    function openImage(url) {
        if (editor.openFile(url))
            applyFit()
    }

    Connections {
        target: editor
        function onErrorOccurred(message) {
            errorDialog.text = message
            errorDialog.open()
        }
        function onMessageShown(message) {
            statusMessage.text = message
            statusTimer.restart()
        }
    }

    // ---- Phím tắt ----
    Shortcut { sequences: [StandardKey.Open]; onActivated: openDialog.open() }
    Shortcut { sequences: ["Ctrl+Shift+S", StandardKey.SaveAs]; enabled: editor.hasImage; onActivated: window.openSaveDialog() }
    Shortcut { sequence: "Ctrl+0"; enabled: editor.hasImage; onActivated: window.applyFit() }
    Shortcut { sequence: "Ctrl+1"; enabled: editor.hasImage; onActivated: window.setZoom(1) }
    Shortcut { sequences: [StandardKey.ZoomIn, "Ctrl+="]; enabled: editor.hasImage; onActivated: window.setZoom(window.zoom * 1.25) }
    Shortcut { sequences: [StandardKey.ZoomOut]; enabled: editor.hasImage; onActivated: window.setZoom(window.zoom / 1.25) }

    function openSaveDialog() {
        var suggested = editor.suggestedSaveUrl()
        if (suggested !== "")
            saveDialog.selectedFile = suggested
        saveDialog.open()
    }

    // ---- Thanh công cụ ----
    header: ToolBar {
        background: Rectangle { color: "#26282c" }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 8
            anchors.rightMargin: 8
            spacing: 4

            Label {
                text: "ChinhanhPT"
                font.bold: true
                font.pixelSize: 15
                Layout.rightMargin: 12
            }
            ToolButton {
                text: "Mở ảnh"
                onClicked: openDialog.open()
                ToolTip.visible: hovered
                ToolTip.text: "Mở ảnh (Ctrl+O)"
            }
            ToolButton {
                text: "Lưu thành…"
                enabled: editor.hasImage
                onClicked: window.openSaveDialog()
                ToolTip.visible: hovered
                ToolTip.text: "Lưu ảnh ra file mới (Ctrl+Shift+S)"
            }

            Item { Layout.fillWidth: true }

            ToolButton {
                text: "−"
                enabled: editor.hasImage
                onClicked: window.setZoom(window.zoom / 1.25)
                ToolTip.visible: hovered
                ToolTip.text: "Thu nhỏ (Ctrl+-)"
            }
            Label {
                text: editor.hasImage ? Math.round(window.zoom * 100) + "%" : ""
                horizontalAlignment: Text.AlignHCenter
                Layout.preferredWidth: 56
            }
            ToolButton {
                text: "+"
                enabled: editor.hasImage
                onClicked: window.setZoom(window.zoom * 1.25)
                ToolTip.visible: hovered
                ToolTip.text: "Phóng to (Ctrl++)"
            }
            ToolButton {
                text: "Vừa khung"
                enabled: editor.hasImage
                checkable: true
                checked: window.fitMode
                onClicked: window.applyFit()
                ToolTip.visible: hovered
                ToolTip.text: "Hiện trọn ảnh (Ctrl+0)"
            }
            ToolButton {
                text: "100%"
                enabled: editor.hasImage
                onClicked: window.setZoom(1)
                ToolTip.visible: hovered
                ToolTip.text: "Kích thước thật (Ctrl+1)"
            }
        }
    }

    // ---- Vùng xem ảnh ----
    Rectangle {
        anchors.fill: parent
        color: "#18191c"

        Flickable {
            id: viewer
            anchors.fill: parent
            clip: true
            visible: editor.hasImage
            contentWidth: editor.imageWidth * window.zoom
            contentHeight: editor.imageHeight * window.zoom
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.horizontal: ScrollBar { policy: ScrollBar.AsNeeded }
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

            onWidthChanged: if (window.fitMode) window.zoom = window.fitZoom()
            onHeightChanged: if (window.fitMode) window.zoom = window.fitZoom()

            Item {
                width: Math.max(viewer.contentWidth, viewer.width)
                height: Math.max(viewer.contentHeight, viewer.height)

                Image {
                    id: photo
                    anchors.centerIn: parent
                    width: editor.imageWidth * window.zoom
                    height: editor.imageHeight * window.zoom
                    source: editor.hasImage ? "image://doc/" + editor.revision : ""
                    cache: false
                    asynchronous: false
                    smooth: true
                    mipmap: window.zoom < 1
                    fillMode: Image.Stretch
                }
            }

            // Lăn chuột để phóng to/thu nhỏ quanh con trỏ.
            WheelHandler {
                acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
                onWheel: function(event) {
                    var step = event.angleDelta.y > 0 ? 1.15 : 1 / 1.15
                    window.setZoom(window.zoom * step,
                                   viewer.contentX + point.position.x,
                                   viewer.contentY + point.position.y)
                }
            }
        }

        Column {
            anchors.centerIn: parent
            spacing: 14
            visible: !editor.hasImage

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Kéo thả ảnh vào đây"
                font.pixelSize: 22
                color: "#c9c9c9"
            }
            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "hoặc"
                color: "#8a8a8a"
            }
            Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "Mở ảnh từ máy"
                highlighted: true
                onClicked: openDialog.open()
            }
            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: "JPG, PNG, WebP, BMP, TIFF"
                color: "#8a8a8a"
                font.pixelSize: 12
            }
        }

        DropArea {
            id: dropArea
            anchors.fill: parent
            keys: ["text/uri-list"]
            onDropped: function(drop) {
                if (drop.hasUrls && drop.urls.length > 0) {
                    window.openImage(drop.urls[0].toString())
                    drop.accept()
                }
            }
        }

        Rectangle {
            anchors.fill: parent
            anchors.margins: 12
            visible: dropArea.containsDrag
            color: "#202563eb"
            border.color: "#2563eb"
            border.width: 2
            radius: 12
        }
    }

    // ---- Thanh trạng thái ----
    footer: ToolBar {
        height: 28
        background: Rectangle { color: "#26282c" }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 10
            anchors.rightMargin: 10

            Label {
                text: editor.hasImage ? editor.fileName + "   ·   " + editor.imageWidth + " × " + editor.imageHeight + " px" : "Chưa mở ảnh"
                color: "#b5b5b5"
                font.pixelSize: 12
            }
            Item { Layout.fillWidth: true }
            Label {
                id: statusMessage
                color: "#7dd3a0"
                font.pixelSize: 12
            }
            Label {
                text: "v" + appVersion
                color: "#6f6f6f"
                font.pixelSize: 12
                Layout.leftMargin: 12
            }
        }
    }

    Timer {
        id: statusTimer
        interval: 4000
        onTriggered: statusMessage.text = ""
    }

    // ---- Hộp thoại ----
    FileDialog {
        id: openDialog
        title: "Mở ảnh"
        fileMode: FileDialog.OpenFile
        currentFolder: editor.folderUrl
        nameFilters: ["Ảnh (*.jpg *.jpeg *.png *.webp *.bmp *.tif *.tiff)", "Tất cả file (*)"]
        onAccepted: window.openImage(selectedFile.toString())
    }

    FileDialog {
        id: saveDialog
        title: "Lưu ảnh"
        fileMode: FileDialog.SaveFile
        currentFolder: editor.folderUrl
        nameFilters: ["JPEG (*.jpg)", "PNG (*.png)", "WebP (*.webp)", "BMP (*.bmp)", "TIFF (*.tif)"]
        onAccepted: editor.saveAs(selectedFile.toString())
    }

    MessageDialog {
        id: errorDialog
        title: "Có lỗi"
        buttons: MessageDialog.Ok
    }
}
