import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Bảng công cụ bên phải: chỉnh màu, bộ lọc, cắt và xoay.
Rectangle {
    id: panel

    property alias currentTab: tabs.currentIndex
    readonly property bool cropping: tabs.currentIndex === 2 && editor.hasImage
    property real cropRatio: 0   // 0 = tự do, ngược lại là rộng/cao

    signal applyCropRequested()
    signal resetCropRequested()

    color: "#232428"

    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        TabBar {
            id: tabs
            Layout.fillWidth: true
            background: Rectangle { color: "#26282c" }
            TabButton { text: "Chỉnh màu" }
            TabButton { text: "Bộ lọc" }
            TabButton { text: "Cắt, xoay" }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: tabs.currentIndex

            // ---- Chỉnh màu ----
            ScrollView {
                id: adjustScroll
                clip: true
                contentWidth: availableWidth

                ColumnLayout {
                    width: adjustScroll.availableWidth
                    spacing: 6

                    Item { Layout.preferredHeight: 6 }

                    Label { text: "Ánh sáng"; font.bold: true; color: "#9fb4ff"; Layout.leftMargin: 14 }
                    ColumnLayout {
                        Layout.leftMargin: 14; Layout.rightMargin: 14
                        AdjustSlider { name: "exposure"; label: "Phơi sáng" }
                        AdjustSlider { name: "brightness"; label: "Độ sáng" }
                        AdjustSlider { name: "contrast"; label: "Tương phản" }
                        AdjustSlider { name: "highlights"; label: "Vùng sáng" }
                        AdjustSlider { name: "shadows"; label: "Vùng tối" }
                    }

                    Label { text: "Màu sắc"; font.bold: true; color: "#9fb4ff"; Layout.leftMargin: 14; Layout.topMargin: 8 }
                    ColumnLayout {
                        Layout.leftMargin: 14; Layout.rightMargin: 14
                        AdjustSlider { name: "saturation"; label: "Bão hòa" }
                        AdjustSlider { name: "warmth"; label: "Nhiệt độ màu" }
                        AdjustSlider { name: "tint"; label: "Sắc xanh/tím" }
                    }

                    Label { text: "Chi tiết"; font.bold: true; color: "#9fb4ff"; Layout.leftMargin: 14; Layout.topMargin: 8 }
                    ColumnLayout {
                        Layout.leftMargin: 14; Layout.rightMargin: 14
                        AdjustSlider { name: "sharpness"; label: "Độ nét"; minimum: 0 }
                    }

                    Button {
                        text: "Đặt lại chỉnh màu"
                        enabled: editor.hasImage
                        Layout.alignment: Qt.AlignHCenter
                        Layout.topMargin: 10
                        Layout.bottomMargin: 14
                        onClicked: editor.resetAdjustments()
                    }
                }
            }

            // ---- Bộ lọc ----
            GridView {
                id: filterGrid
                clip: true
                cellWidth: Math.floor((width - 12) / 2)
                cellHeight: cellWidth + 26
                topMargin: 10
                leftMargin: 6
                rightMargin: 6
                model: editor.filters

                delegate: Item {
                    required property var modelData
                    width: filterGrid.cellWidth
                    height: filterGrid.cellHeight

                    Rectangle {
                        anchors.fill: parent
                        anchors.margins: 5
                        radius: 8
                        color: editor.filterId === modelData.id ? "#2a3a66" : "transparent"
                        border.color: editor.filterId === modelData.id ? "#2563eb" : "#3a3c42"
                        border.width: editor.filterId === modelData.id ? 2 : 1

                        Image {
                            id: thumb
                            anchors.top: parent.top
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.margins: 6
                            height: width
                            fillMode: Image.PreserveAspectCrop
                            cache: false
                            source: editor.hasImage ? "image://doc/thumb/" + modelData.id + "/" + editor.baseRevision : ""
                        }
                        Label {
                            anchors.top: thumb.bottom
                            anchors.topMargin: 3
                            anchors.horizontalCenter: parent.horizontalCenter
                            text: modelData.label
                            font.pixelSize: 12
                        }
                        MouseArea {
                            anchors.fill: parent
                            enabled: editor.hasImage
                            cursorShape: Qt.PointingHandCursor
                            onClicked: editor.setFilter(modelData.id)
                        }
                    }
                }
            }

            // ---- Cắt & xoay ----
            ColumnLayout {
                spacing: 10

                Item { Layout.preferredHeight: 4 }

                Label { text: "Xoay và lật"; font.bold: true; color: "#9fb4ff"; Layout.leftMargin: 14 }
                GridLayout {
                    columns: 2
                    Layout.leftMargin: 14; Layout.rightMargin: 14
                    Layout.fillWidth: true
                    Button { text: "Xoay trái"; Layout.fillWidth: true; enabled: editor.hasImage; onClicked: editor.rotate(-90) }
                    Button { text: "Xoay phải"; Layout.fillWidth: true; enabled: editor.hasImage; onClicked: editor.rotate(90) }
                    Button { text: "Lật ngang"; Layout.fillWidth: true; enabled: editor.hasImage; onClicked: editor.flip(true) }
                    Button { text: "Lật dọc"; Layout.fillWidth: true; enabled: editor.hasImage; onClicked: editor.flip(false) }
                }

                Label { text: "Cắt ảnh"; font.bold: true; color: "#9fb4ff"; Layout.leftMargin: 14; Layout.topMargin: 6 }
                Label {
                    text: "Kéo các góc hoặc kéo khung trên ảnh."
                    color: "#9a9a9a"
                    font.pixelSize: 12
                    wrapMode: Text.WordWrap
                    Layout.leftMargin: 14; Layout.rightMargin: 14
                    Layout.fillWidth: true
                }

                GridLayout {
                    columns: 3
                    Layout.leftMargin: 14; Layout.rightMargin: 14
                    Layout.fillWidth: true

                    Repeater {
                        model: [
                            { label: "Tự do", ratio: 0 },
                            { label: "1:1", ratio: 1 },
                            { label: "4:3", ratio: 4 / 3 },
                            { label: "3:4", ratio: 3 / 4 },
                            { label: "16:9", ratio: 16 / 9 },
                            { label: "9:16", ratio: 9 / 16 }
                        ]
                        delegate: Button {
                            required property var modelData
                            text: modelData.label
                            Layout.fillWidth: true
                            checkable: true
                            checked: Math.abs(panel.cropRatio - modelData.ratio) < 0.001
                            enabled: editor.hasImage
                            onClicked: panel.cropRatio = modelData.ratio
                        }
                    }
                }

                RowLayout {
                    Layout.leftMargin: 14; Layout.rightMargin: 14
                    Layout.fillWidth: true
                    Button {
                        text: "Chọn lại"
                        Layout.fillWidth: true
                        enabled: editor.hasImage
                        onClicked: panel.resetCropRequested()
                    }
                    Button {
                        text: "Áp dụng cắt"
                        highlighted: true
                        Layout.fillWidth: true
                        enabled: editor.hasImage
                        onClicked: panel.applyCropRequested()
                    }
                }

                Item { Layout.fillHeight: true }
            }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: "#34363b" }

        Button {
            text: "Đặt lại tất cả"
            enabled: editor.isModified
            Layout.fillWidth: true
            Layout.margins: 10
            onClicked: editor.resetAll()
        }
    }
}
