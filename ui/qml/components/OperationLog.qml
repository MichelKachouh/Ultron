import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "Operation log"
    meta: "AUDITED EVENTS"
    property bool paused: false
    ColumnLayout {
        anchors.fill: parent; spacing: 10
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            UComboBox { id: categoryFilter; model: ["All","Files","Tools","Network","Memory","System","Security","Errors"]; Layout.preferredWidth: 130 }
            TextField { id: filter; Layout.fillWidth: true; Layout.preferredHeight: Theme.controlHeight; leftPadding: 12; placeholderText: "FILTER EVENTS"; color: Theme.text; placeholderTextColor: Theme.muted; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; background: Rectangle { radius: Theme.radius; color: Theme.field; border.color: filter.activeFocus ? Theme.accent : Theme.lineStrong } }
            UButton { text: paused ? "RESUME" : "PAUSE"; onClicked: paused=!paused; tone: paused ? Theme.cyan : Theme.accent }
            UButton { text: "CLEAR VIEW"; onClicked: ultron.clearVisibleLogs() }
        }
        ListView {
            id: logView; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: ultron.logs; spacing: 0
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            onCountChanged: if(!paused) positionViewAtEnd()
            delegate: Item {
                id: row
                required property string timestamp; required property string category; required property string severity; required property string message
                readonly property bool shown: (category === categoryFilter.currentText || categoryFilter.currentText === "All") && (message.toLowerCase().indexOf(filter.text.toLowerCase()) >= 0 || filter.text === "")
                readonly property color tone: severity === "ERROR" ? Theme.crimsonHighlight : severity === "WARN" ? Theme.amber : Theme.mutedText
                visible: shown; width: ListView.view.width; height: shown ? 24 : 0
                Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: Theme.line }
                Text { id: stamp; x: 0; anchors.verticalCenter: parent.verticalCenter; text: row.timestamp; color: Theme.mutedText; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel }
                Text { id: tag; x: 76; width: 82; anchors.verticalCenter: parent.verticalCenter; text: row.category.toUpperCase(); color: row.severity === "INFO" ? Theme.accentBright : row.tone
                    font.family: Theme.display; font.pixelSize: Theme.sizeCaption; font.weight: Font.DemiBold; font.letterSpacing: 1.2; elide: Text.ElideRight }
                Text { x: 164; width: parent.width - 164; anchors.verticalCenter: parent.verticalCenter; text: row.message; color: row.severity === "INFO" ? Theme.text : row.tone
                    font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; elide: Text.ElideRight }
            }
        }
    }
}
