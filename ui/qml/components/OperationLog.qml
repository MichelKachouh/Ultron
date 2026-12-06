import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "LIVE OPERATION LOG"
    property bool paused: false
    ColumnLayout {
        anchors.fill: parent; spacing: 10
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            UComboBox { id: categoryFilter; model: ["All","Files","Tools","Network","Memory","System","Security","Errors"]; Layout.preferredWidth: 130 }
            TextField { id: filter; Layout.fillWidth: true; Layout.preferredHeight: Theme.controlHeight; leftPadding: 12; placeholderText: "FILTER EVENTS"; color: Theme.text; placeholderTextColor: Theme.muted; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; background: Rectangle { radius: Theme.radius; color: Theme.field; border.color: filter.activeFocus ? Theme.gold : Theme.border } }
            UButton { text: paused ? "RESUME" : "PAUSE"; onClicked: paused=!paused; tone: paused ? Theme.cyan : Theme.gold }
            UButton { text: "CLEAR VIEW"; onClicked: ultron.clearVisibleLogs() }
        }
        ListView {
            id: logView; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: ultron.logs; spacing: 2
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            onCountChanged: if(!paused) positionViewAtEnd()
            delegate: Text {
                required property string timestamp; required property string category; required property string severity; required property string message
                visible: (category === categoryBox || categoryBox === "All") && (message.toLowerCase().indexOf(filter.text.toLowerCase()) >= 0 || filter.text === "")
                property string categoryBox: categoryFilter.currentText
                width: ListView.view.width; height: visible ? 20 : 0
                text: timestamp + "  [" + category.toUpperCase() + "]  " + message
                color: severity === "ERROR" ? "#e25a4d" : severity === "WARN" ? Theme.gold : Theme.mutedText
                font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; elide: Text.ElideRight
            }
        }
    }
}
