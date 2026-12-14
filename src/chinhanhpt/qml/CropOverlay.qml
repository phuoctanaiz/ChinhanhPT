import QtQuick

// Khung cắt đặt trùng lên ảnh. Toạ độ khung tính theo tỉ lệ 0..1 của ảnh.
Item {
    id: overlay

    property real rx: 0
    property real ry: 0
    property real rw: 1
    property real rh: 1
    property real ratio: 0          // rộng/cao theo điểm ảnh, 0 = tự do
    property int imagePixelWidth: 1
    property int imagePixelHeight: 1
    readonly property real minSize: 0.02

    function reset() {
        rx = 0; ry = 0; rw = 1; rh = 1
        applyRatio()
    }

    // Ép khung theo tỉ lệ, giữ tâm và nằm gọn trong ảnh.
    function applyRatio() {
        if (ratio <= 0)
            return
        var k = ratio * imagePixelHeight / imagePixelWidth   // rw/rh cần có
        var cx = rx + rw / 2, cy = ry + rh / 2
        var w = rw, h = rw / k
        if (h > rh) { h = rh; w = h * k }
        if (w > 1) { w = 1; h = w / k }
        if (h > 1) { h = 1; w = h * k }
        rw = w; rh = h
        rx = Math.max(0, Math.min(1 - w, cx - w / 2))
        ry = Math.max(0, Math.min(1 - h, cy - h / 2))
    }

    onRatioChanged: applyRatio()

    readonly property real px: rx * width
    readonly property real py: ry * height
    readonly property real pw: rw * width
    readonly property real ph: rh * height

    // Làm tối phần bị cắt bỏ.
    Rectangle { color: "#99000000"; x: 0; y: 0; width: overlay.width; height: overlay.py }
    Rectangle { color: "#99000000"; x: 0; y: overlay.py + overlay.ph; width: overlay.width; height: overlay.height - y }
    Rectangle { color: "#99000000"; x: 0; y: overlay.py; width: overlay.px; height: overlay.ph }
    Rectangle { color: "#99000000"; x: overlay.px + overlay.pw; y: overlay.py; width: overlay.width - x; height: overlay.ph }

    Rectangle {
        id: frame
        x: overlay.px; y: overlay.py; width: overlay.pw; height: overlay.ph
        color: "transparent"
        border.color: "white"
        border.width: 1

        // Lưới một phần ba.
        Repeater {
            model: 2
            Rectangle { x: frame.width * (index + 1) / 3; width: 1; height: frame.height; color: "#66ffffff" }
        }
        Repeater {
            model: 2
            Rectangle { y: frame.height * (index + 1) / 3; height: 1; width: frame.width; color: "#66ffffff" }
        }

        // Kéo cả khung.
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.SizeAllCursor
            property point start
            property real sx
            property real sy
            onPressed: function(mouse) {
                start = mapToItem(overlay, mouse.x, mouse.y)
                sx = overlay.rx; sy = overlay.ry
            }
            onPositionChanged: function(mouse) {
                var p = mapToItem(overlay, mouse.x, mouse.y)
                overlay.rx = Math.max(0, Math.min(1 - overlay.rw, sx + (p.x - start.x) / overlay.width))
                overlay.ry = Math.max(0, Math.min(1 - overlay.rh, sy + (p.y - start.y) / overlay.height))
            }
        }
    }

    // Bốn góc kéo được. (hx, hy) = góc nào: 0 là trái/trên, 1 là phải/dưới.
    Repeater {
        model: [ { hx: 0, hy: 0 }, { hx: 1, hy: 0 }, { hx: 0, hy: 1 }, { hx: 1, hy: 1 } ]

        delegate: Rectangle {
            required property var modelData
            width: 18; height: 18; radius: 3
            color: "white"
            border.color: "#2563eb"
            border.width: 2
            x: overlay.px + modelData.hx * overlay.pw - width / 2
            y: overlay.py + modelData.hy * overlay.ph - height / 2

            MouseArea {
                anchors.fill: parent
                anchors.margins: -8
                cursorShape: (modelData.hx === modelData.hy) ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor
                onPositionChanged: function(mouse) {
                    var p = mapToItem(overlay, mouse.x, mouse.y)
                    var nx = Math.max(0, Math.min(1, p.x / overlay.width))
                    var ny = Math.max(0, Math.min(1, p.y / overlay.height))
                    // Góc đối diện đứng yên.
                    var ax = modelData.hx === 0 ? overlay.rx + overlay.rw : overlay.rx
                    var ay = modelData.hy === 0 ? overlay.ry + overlay.rh : overlay.ry
                    var w = Math.max(overlay.minSize, Math.abs(ax - nx))
                    var h = Math.max(overlay.minSize, Math.abs(ay - ny))
                    if (overlay.ratio > 0) {
                        var k = overlay.ratio * overlay.imagePixelHeight / overlay.imagePixelWidth
                        if (w / h > k) w = h * k; else h = w / k
                        var maxW = modelData.hx === 0 ? ax : 1 - ax
                        var maxH = modelData.hy === 0 ? ay : 1 - ay
                        if (w > maxW) { w = maxW; h = w / k }
                        if (h > maxH) { h = maxH; w = h * k }
                    } else {
                        w = Math.min(w, modelData.hx === 0 ? ax : 1 - ax)
                        h = Math.min(h, modelData.hy === 0 ? ay : 1 - ay)
                    }
                    overlay.rw = w
                    overlay.rh = h
                    overlay.rx = modelData.hx === 0 ? ax - w : ax
                    overlay.ry = modelData.hy === 0 ? ay - h : ay
                }
            }
        }
    }
}
