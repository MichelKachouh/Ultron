import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "ACTIVE CONVERSATION"
    ColumnLayout {
        anchors.fill: parent; spacing: 8
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout { Layout.fillWidth: true; spacing: 1
                Text { text: ultron.conversationTitle; color: Theme.text; font.pixelSize: 15; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
                Text { text: ultron.status; color: ultron.busy ? Theme.gold : Theme.green; font.family: Theme.mono; font.pixelSize: 9; font.letterSpacing: 1 }
            }
            Rectangle { width: 8; height: 8; radius: 4; color: ultron.busy ? Theme.gold : Theme.green
                SequentialAnimation on opacity { loops: Animation.Infinite; running: ultron.busy && !ultron.reducedMotion; NumberAnimation{to:.25;duration:500} NumberAnimation{to:1;duration:500} }
            }
        }
        ListView {
            id: messagesView; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 9; model: ultron.messages
            onCountChanged: positionViewAtEnd()
            delegate: Item {
                required property string role; required property string text; required property string timestamp; required property string kind
                width: ListView.view.width; height: bubble.height
                Rectangle {
                    id: bubble; width: Math.min(parent.width*.91, messageText.implicitWidth+28); height: messageText.implicitHeight+27
                    anchors.right: role === "user" ? parent.right : undefined; anchors.left: role === "user" ? undefined : parent.left
                    color: role === "user" ? "#20180f" : "#111719"; border.color: kind === "error" ? Theme.crimson : role === "user" ? Theme.goldDim : "#315057"; radius: 3
                    Text { id: messageText; anchors.fill: parent; anchors.margins: 11; text: parent.parent.text || "|"; color: kind === "error" ? "#ef8176" : Theme.text; wrapMode: Text.Wrap; textFormat: Text.MarkdownText; font.pixelSize: 12 }
                    Text { anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 4; text: parent.parent.timestamp; color: Theme.muted; font.family: Theme.mono; font.pixelSize: 7 }
                }
            }
            Text { anchors.centerIn: parent; visible: messagesView.count===0; text: "AWAITING DIRECTIVE\nSECURE CHANNEL READY"; horizontalAlignment:Text.AlignHCenter; color:"#3f494f"; font.family:Theme.mono; font.pixelSize:10; font.letterSpacing:1.5 }
        }
        TextArea {
            id: composer; Layout.fillWidth: true; Layout.preferredHeight: 80; placeholderText: ultron.state === "listening" ? (ultron.voiceTranscript || "LISTENING...") : ultron.busy ? "ULTRON IS PROCESSING..." : "ENTER DIRECTIVE..."; enabled: !ultron.busy
            color: Theme.text; placeholderTextColor: Theme.muted; wrapMode: TextEdit.Wrap; font.family: Theme.mono; font.pixelSize: 11
            background: Rectangle { color: "#0a0d0e"; border.color: composer.activeFocus ? Theme.gold : Theme.border; border.width: 1 }
            Keys.onPressed: function(event) { if(event.key===Qt.Key_Return && !(event.modifiers & Qt.ShiftModifier)) { if(text.trim()!=="") { ultron.sendMessage(text); text="" } event.accepted=true } }
        }
        Button { Layout.fillWidth: true; Layout.preferredHeight: 45; text: ultron.busy ? "[STOP]  INTERRUPT OPERATION" : "INTERRUPT STANDBY"; enabled: ultron.busy; onClicked: ultron.interrupt(); font.family: Theme.mono; font.bold: true
            background: Rectangle { color: parent.enabled ? "#7f2423" : "#2c2423"; border.color: Theme.crimson; radius: 2 }
            contentItem: Text { text: parent.text; color: "#f3d5cf"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font: parent.font }
        }
        RowLayout { Layout.fillWidth: true
        Button { Layout.fillWidth: true; Layout.preferredHeight: 35; text: ultron.muted ? "MICROPHONE MUTED" : "MICROPHONE ARMED"; onClicked: ultron.toggleMute(); font.family: Theme.mono
            background: Rectangle { color: "#141718"; border.color: ultron.muted ? Theme.muted : Theme.cyan }
            contentItem: Text { text: parent.text; color: ultron.muted ? Theme.muted : Theme.cyan; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font: parent.font }
        }
        Button { Layout.preferredWidth: 90; Layout.preferredHeight: 35; text: "LISTEN"; enabled: !ultron.muted && !ultron.busy; onClicked: ultron.startListening(); font.family: Theme.mono
            background: Rectangle { color: "#141718"; border.color: parent.enabled ? Theme.cyan : Theme.muted }
            contentItem: Text { text: parent.text; color: parent.enabled ? Theme.cyan : Theme.muted; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font: parent.font }
        }
        }
    }
}
