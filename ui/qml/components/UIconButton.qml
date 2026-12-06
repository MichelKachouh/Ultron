import QtQuick
import QtQuick.Controls
import "../theme"

Button {
    id: control
    property string glyph: "close"   // "close" | "edit"
    property color tone: Theme.mutedText
    implicitWidth: 28; implicitHeight: 28
    contentItem: Canvas {
        id: art
        onPaint: {
            var c = getContext("2d"); c.reset()
            c.strokeStyle = control.hovered || control.visualFocus ? Theme.accentBright : control.tone
            c.lineWidth = 1.6; c.lineCap = "round"; c.lineJoin = "round"
            var w = width, h = height, m = 9
            c.beginPath()
            if (control.glyph === "close") {
                c.moveTo(w/2-m/2, h/2-m/2); c.lineTo(w/2+m/2, h/2+m/2)
                c.moveTo(w/2+m/2, h/2-m/2); c.lineTo(w/2-m/2, h/2+m/2)
            } else {
                c.moveTo(w/2-5, h/2+5); c.lineTo(w/2-5, h/2+2); c.lineTo(w/2+3, h/2-6); c.lineTo(w/2+6, h/2-3); c.lineTo(w/2-2, h/2+5); c.closePath()
            }
            c.stroke()
        }
        Connections { target: control; function onHoveredChanged() { art.requestPaint() } function onVisualFocusChanged() { art.requestPaint() } }
    }
    background: Rectangle {
        radius: Theme.radius
        color: control.down ? "#2a2214" : control.hovered ? "#1a1812" : "transparent"
        border.width: control.visualFocus ? 2 : 0; border.color: Theme.accentBright
    }
}
