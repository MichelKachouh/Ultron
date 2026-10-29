import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "SYSTEM TELEMETRY"
    ListView {
        anchors.fill: parent; spacing: 7; clip: true; model: ultron.telemetry
        delegate: Item {
            required property string label; required property string value; required property real percent; required property string accent
            width: ListView.view.width; height: 39
            Text { text: label; color: accent; font.family: Theme.mono; font.pixelSize: 10; font.bold: true }
            Text { anchors.right: parent.right; text: value; color: Theme.text; font.family: Theme.mono; font.pixelSize: 9 }
            Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 3; color: "#252a2c"
                Rectangle { width: parent.width*Math.max(0,Math.min(100,percent))/100; height: parent.height; color: accent }
            }
        }
    }
}
