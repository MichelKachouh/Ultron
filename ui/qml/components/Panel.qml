import QtQuick
import QtQuick.Layouts
import "../theme"

Rectangle {
    property alias title: heading.text
    default property alias contentData: content.data
    color: Theme.surface
    border.color: Theme.border
    border.width: 1
    radius: 2
    clip: true

    Rectangle { anchors.left: parent.left; anchors.top: parent.top; width: 48; height: 2; color: Theme.gold }
    Text {
        id: heading
        anchors.left: parent.left; anchors.leftMargin: 12
        anchors.top: parent.top; anchors.topMargin: 9
        color: Theme.gold; font.family: Theme.mono; font.pixelSize: 11; font.bold: true
        font.letterSpacing: 1.5
    }
    Item { id: content; anchors.fill: parent; anchors.topMargin: 31; anchors.margins: 8 }
}
