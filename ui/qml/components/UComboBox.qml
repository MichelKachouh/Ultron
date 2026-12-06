import QtQuick
import QtQuick.Controls
import "../theme"

ComboBox {
    id: control
    implicitHeight: Theme.controlHeight
    font.family: Theme.display; font.pixelSize: Theme.sizeLabel + 1; font.letterSpacing: .8
    leftPadding: 12; rightPadding: 30
    contentItem: Text {
        text: control.displayText; font: control.font; color: Theme.text; elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
    }
    indicator: Canvas {
        id: arrow
        x: control.width - 22; y: (control.height - 6) / 2; width: 10; height: 6
        onPaint: { var c = getContext("2d"); c.reset(); c.fillStyle = control.hovered ? Theme.accentBright : Theme.accent
            c.beginPath(); c.moveTo(0, 0); c.lineTo(10, 0); c.lineTo(5, 6); c.closePath(); c.fill() }
        Connections { target: control; function onHoveredChanged() { arrow.requestPaint() } }
        Connections { target: Theme; function onAccentChanged() { arrow.requestPaint() } }
    }
    background: Rectangle {
        radius: Theme.radius; color: control.hovered ? "#161b1e" : "#0f1315"
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? Theme.accentBright : control.hovered ? Theme.accentDim : Theme.lineStrong
    }
    delegate: ItemDelegate {
        id: row
        required property var modelData
        required property int index
        width: control.width; height: 30
        contentItem: Text { text: row.modelData; font: control.font; color: row.highlighted ? Theme.accentBright : Theme.text; verticalAlignment: Text.AlignVCenter }
        background: Rectangle { color: row.highlighted ? "#241b0e" : "transparent" }
        highlighted: control.highlightedIndex === index
    }
    popup: Popup {
        y: control.height + 2; width: control.width; padding: 2
        implicitHeight: Math.min(contentItem.implicitHeight + 4, 300)
        contentItem: ListView { clip: true; implicitHeight: contentHeight; model: control.popup.visible ? control.delegateModel : null; currentIndex: control.highlightedIndex }
        background: Rectangle { color: "#0d1114"; border.color: Theme.accentDim; radius: Theme.radius }
    }
}
