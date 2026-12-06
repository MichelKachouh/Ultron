import QtQuick
import QtQuick.Layouts
import "../theme"

Rectangle {
    property alias title: heading.text
    default property alias contentData: content.data
    color: Theme.surface
    border.color: Theme.border
    border.width: 1
    radius: Theme.radius
    clip: true

    Rectangle { anchors.left: parent.left; anchors.top: parent.top; width: 48; height: 2; color: Theme.gold }
    Text {
        id: heading
        anchors.left: parent.left; anchors.leftMargin: Theme.pad
        anchors.top: parent.top; anchors.topMargin: 12
        color: Theme.gold; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; font.bold: true
        font.letterSpacing: 1.5
    }
    Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.topMargin: 35; height: 1; color: Theme.line }
    Item { id: content; anchors.fill: parent; anchors.leftMargin: Theme.pad; anchors.rightMargin: Theme.pad; anchors.bottomMargin: Theme.pad; anchors.topMargin: 48 }
}
