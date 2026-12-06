import QtQuick
import QtQuick.Controls
import "../theme"

Button {
    id: control
    property color tone: Theme.gold
    property bool strong: false
    implicitHeight: Theme.controlHeight
    leftPadding: 14; rightPadding: 14
    font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; font.letterSpacing: 1
    contentItem: Text {
        text: control.text; font: control.font; elide: Text.ElideRight
        color: !control.enabled ? "#4b555b" : control.strong ? "#fff4dc" : control.tone
        horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
    }
    background: Rectangle {
        radius: Theme.radius
        color: !control.enabled ? "#0c0f10"
             : control.down ? Qt.alpha(control.tone, .34)
             : control.hovered ? Qt.alpha(control.tone, control.strong ? .46 : .18)
             : control.strong ? Qt.alpha(control.tone, .32) : "#0f1315"
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? Theme.goldBright : !control.enabled ? "#1f2629" : Qt.alpha(control.tone, control.hovered ? .9 : .5)
        Behavior on color { ColorAnimation { duration: 110 } }
    }
}
