import QtQuick
import QtQuick.Controls
import "../theme"

Button {
    id: control
    property color tone: Theme.accent
    property bool strong: false
    implicitHeight: Theme.controlHeight
    leftPadding: 14; rightPadding: 14
    font.family: Theme.display; font.pixelSize: Theme.sizeLabel; font.weight: Font.DemiBold; font.letterSpacing: 1.4
    contentItem: Text {
        text: control.text; font: control.font; elide: Text.ElideRight
        color: !control.enabled ? "#4a5c6a" : control.strong ? "#05080c" : Qt.lighter(control.tone, 1.2)
        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: Theme.radius
        color: !control.enabled ? "#080c10"
             : control.strong ? (control.down ? Qt.darker(control.tone, 1.25) : control.hovered ? Qt.lighter(control.tone, 1.15) : control.tone)
             : control.down ? Qt.alpha(control.tone, .28)
             : control.hovered ? Qt.alpha(control.tone, .15) : "#0b1117"
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? "#ffffff" : !control.enabled ? "#17222b" : control.strong ? control.tone : Qt.alpha(control.tone, control.hovered ? .85 : .45)
        Behavior on color { ColorAnimation { duration: 120 } }
    }
}
