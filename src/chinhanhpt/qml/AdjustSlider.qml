import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Một thanh trượt chỉnh màu. Bấm đúp để đưa về 0.
ColumnLayout {
    id: root

    property string name
    property string label
    property int minimum: -100
    readonly property int current: editor.adjustments[name] !== undefined ? editor.adjustments[name] : 0

    spacing: 0
    Layout.fillWidth: true

    RowLayout {
        Layout.fillWidth: true
        Label {
            text: root.label
            color: "#d0d0d0"
            font.pixelSize: 13
        }
        Item { Layout.fillWidth: true }
        Label {
            text: Math.round(slider.value)
            color: Math.round(slider.value) === 0 ? "#7a7a7a" : "#e6e6e6"
            font.pixelSize: 12
        }
    }

    Slider {
        id: slider
        Layout.fillWidth: true
        from: root.minimum
        to: 100
        stepSize: 1
        value: root.current
        enabled: editor.hasImage

        onMoved: {
            if (pressed)
                editor.previewAdjustment(root.name, value)
            else
                editor.commitAdjustment(root.name, value)
        }
        onPressedChanged: {
            if (!pressed)
                editor.commitAdjustment(root.name, value)
        }

        TapHandler {
            onDoubleTapped: editor.commitAdjustment(root.name, 0)
        }
    }
}
