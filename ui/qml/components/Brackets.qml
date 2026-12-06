import QtQuick
import "../theme"

// Instrument-panel corner ticks. Purely a frame; carries no state of its own.
Canvas {
    id: root
    property int length: 10
    property color tone: Theme.accentDim
    property real weight: 1.5
    onToneChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onPaint: {
        var c = getContext("2d"); c.reset()
        c.strokeStyle = tone; c.lineWidth = weight; c.lineCap = "butt"
        var w = width, h = height, l = length, o = weight / 2
        c.beginPath()
        c.moveTo(o, l); c.lineTo(o, o); c.lineTo(l, o)
        c.moveTo(w - l, o); c.lineTo(w - o, o); c.lineTo(w - o, l)
        c.moveTo(o, h - l); c.lineTo(o, h - o); c.lineTo(l, h - o)
        c.moveTo(w - l, h - o); c.lineTo(w - o, h - o); c.lineTo(w - o, h - l)
        c.stroke()
    }
}
