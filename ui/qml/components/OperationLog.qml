import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "LIVE OPERATION LOG"
    property bool paused: false
    ColumnLayout {
        anchors.fill: parent; spacing: 5
        RowLayout {
            Layout.fillWidth: true
            ComboBox { id: categoryFilter; model: ["All","Files","Tools","Network","Memory","System","Security","Errors"]; font.family: Theme.mono; Layout.preferredWidth: 110 }
            TextField { id: filter; Layout.fillWidth: true; placeholderText: "FILTER EVENTS"; color: Theme.text; font.family: Theme.mono; background: Rectangle { color: "#0b0e0f"; border.color: Theme.border } }
            Button { text: paused ? "RESUME" : "PAUSE"; onClicked: paused=!paused; font.family: Theme.mono }
            Button { text: "CLEAR VIEW"; onClicked: ultron.clearVisibleLogs(); font.family: Theme.mono }
        }
        ListView {
            id: logView; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: ultron.logs; spacing: 2
            onCountChanged: if(!paused) positionViewAtEnd()
            delegate: Text {
                required property string timestamp; required property string category; required property string severity; required property string message
                visible: (category === categoryBox || categoryBox === "All") && (message.toLowerCase().indexOf(filter.text.toLowerCase()) >= 0 || filter.text === "")
                property string categoryBox: categoryFilter.currentText
                width: ListView.view.width; height: visible ? 17 : 0
                text: timestamp + "  [" + category.toUpperCase() + "]  " + message
                color: severity === "ERROR" ? "#e25a4d" : severity === "WARN" ? Theme.gold : "#8c9898"
                font.family: Theme.mono; font.pixelSize: 9; elide: Text.ElideRight
            }
        }
    }
}
