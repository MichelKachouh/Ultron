import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "System telemetry"
    meta: "LIVE"
    ListView {
        anchors.fill: parent; spacing: 10; clip: true; model: ultron.telemetry
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: Item {
            id: metric
            required property string label; required property string value; required property real percent; required property string accent; required property var samples
            readonly property bool available: value !== "Unavailable"
            readonly property bool gauge: label !== "UPTIME"
            readonly property int segments: 32
            width: ListView.view.width; height: 38
            Text { id: name; text: label; color: metric.available ? Theme.text : Theme.mutedText; font.family: Theme.display; font.pixelSize: Theme.sizeLabel; font.weight: Font.DemiBold; font.letterSpacing: 1.6 }
            Text { anchors.right: parent.right; text: value; color: metric.available ? Theme.text : Theme.mutedText; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel
                elide: Text.ElideLeft; width: parent.width - name.width - 12; horizontalAlignment: Text.AlignRight }
            Row {
                visible: metric.gauge
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 10; spacing: 2
                Repeater {
                    model: metric.segments
                    Rectangle {
                        required property int index
                        width: (parent.width - (metric.segments - 1) * 2) / metric.segments; height: parent.height
                        readonly property bool lit: metric.available && index < Math.round(Math.max(0, Math.min(100, metric.percent)) * metric.segments / 100)
                        color: lit ? (index > metric.segments * .85 ? Theme.crimsonHighlight : metric.accent) : "#0f1820"
                    }
                }
            }
        }
    }
}
