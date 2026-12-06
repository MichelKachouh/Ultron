import QtQuick
import QtQuick.Layouts
import "../theme"

Rectangle {
    id: panel
    property alias title: heading.text
    property string meta: ""
    default property alias contentData: content.data
    color: Theme.surface
    border.color: Theme.line
    border.width: 1
    radius: Theme.radius
    clip: true

    Brackets { anchors.fill: parent; length: 12; tone: Theme.accentDim }
    Rectangle { id: marker; x: Theme.pad; y: 17; width: 6; height: 6; color: Theme.accent }
    Text {
        id: heading
        anchors.left: marker.right; anchors.leftMargin: 9; y: 11
        color: Theme.text; font.family: Theme.display; font.pixelSize: Theme.sizeLabel + 1; font.weight: Font.DemiBold
        font.letterSpacing: 2.2; font.capitalization: Font.AllUppercase
    }
    Text {
        id: metaText
        visible: panel.meta !== "" && panel.width > heading.implicitWidth + metaText.implicitWidth + 80; text: panel.meta
        anchors.right: parent.right; anchors.rightMargin: Theme.pad; y: 13
        color: Theme.mutedText; font.family: Theme.mono; font.pixelSize: Theme.sizeCaption; font.letterSpacing: .6
    }
    Rectangle { anchors.left: parent.left; anchors.right: parent.right; y: 38; height: 1; color: Theme.line }
    Item { id: content; anchors.fill: parent; anchors.leftMargin: Theme.pad; anchors.rightMargin: Theme.pad; anchors.bottomMargin: Theme.pad; anchors.topMargin: 38 + Theme.pad - 2 }
}
