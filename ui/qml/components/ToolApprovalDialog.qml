import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Dialog {
    id: dialog; modal: true; closePolicy: Popup.NoAutoClose
    anchors.centerIn: Overlay.overlay; width: 480
    property var request: ({})
    background: Rectangle { color: "#12100e"; border.color: Theme.crimson; border.width: 2; radius: 2 }
    contentItem: ColumnLayout {
        spacing: 13
        Text { text: "[!] AUTHORIZATION REQUIRED"; color: Theme.accent; font.family: Theme.mono; font.pixelSize: 16; font.bold: true; font.letterSpacing: 1 }
        Rectangle { Layout.fillWidth: true; height: 1; color: Theme.crimson }
        GridLayout { columns: 2; columnSpacing: 18; rowSpacing: 9; Layout.fillWidth: true
            Text { text: "TOOL"; color: Theme.muted; font.family: Theme.mono }
            Text { text: dialog.request.tool || ""; color: Theme.text; font.family: Theme.mono }
            Text { text: "RISK"; color: Theme.muted; font.family: Theme.mono }
            Text { text: (dialog.request.permission || "UNKNOWN").toUpperCase(); color: Theme.accent; font.family: Theme.mono }
            Text { text: "OPERATION"; color: Theme.muted; font.family: Theme.mono }
            Text { text: dialog.request.summary || ""; color: Theme.text; wrapMode: Text.Wrap; Layout.fillWidth: true }
            Text { text: "TARGET"; color: Theme.muted; font.family: Theme.mono }
            Text { text: dialog.request.target || "REDACTED"; color: Theme.text; wrapMode: Text.Wrap; Layout.fillWidth: true }
        }
        Text { text: "Request " + (dialog.request.requestId || ""); color: Theme.muted; font.family: Theme.mono; font.pixelSize: Theme.sizeCaption }
        RowLayout { Layout.fillWidth: true
            UButton { Layout.fillWidth: true; text: "DENY"; onClicked: { ultron.decideApproval(dialog.request.requestId,"deny"); dialog.close() } }
            UButton { Layout.fillWidth: true; text: "APPROVE ONCE"; onClicked: { ultron.decideApproval(dialog.request.requestId,"approve"); dialog.close() } }
        }
    }
}
