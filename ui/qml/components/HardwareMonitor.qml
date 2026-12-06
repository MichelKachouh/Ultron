import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "SYSTEM TELEMETRY"
    ListView {
        anchors.fill: parent; spacing: 8; clip: true; model: ultron.telemetry
        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        delegate: Item {
            id: metric
            required property string label; required property string value; required property real percent; required property string accent; required property var samples
            width: ListView.view.width; height: 40
            Text { id: name; text: label; color: accent; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; font.bold: true; font.letterSpacing: 1 }
            Text { anchors.right: parent.right; text: value; color: Theme.text; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; elide: Text.ElideLeft; width: parent.width - name.width - 12; horizontalAlignment: Text.AlignRight }
            Canvas { id: spark; anchors.left: parent.left; anchors.right: parent.right; anchors.top: name.bottom; anchors.topMargin: 3; anchors.bottom: track.top; anchors.bottomMargin: 3; opacity: .6
                onWidthChanged: requestPaint()
                Connections { target: metric; function onSamplesChanged() { spark.requestPaint() } }
                Component.onCompleted: requestPaint()
                onPaint: { var c = getContext("2d"); c.reset(); if (!samples || samples.length < 2) return
                    c.strokeStyle = accent; c.lineWidth = 1; c.beginPath()
                    for (var i = 0; i < samples.length; i++) { var x = i * width / 31; var y = height - Math.min(100, samples[i]) * height / 100; if (i === 0) c.moveTo(x, y); else c.lineTo(x, y) }
                    c.stroke() }
            }
            Rectangle { id: track; anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 3; color: "#1b2123"
                Rectangle { width: parent.width * Math.max(0, Math.min(100, percent)) / 100; height: parent.height; color: accent }
            }
        }
    }
}
