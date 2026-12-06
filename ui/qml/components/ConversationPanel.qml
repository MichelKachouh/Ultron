import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "ACTIVE CONVERSATION"
    ColumnLayout {
        anchors.fill: parent; spacing: 10
        RowLayout {
            Layout.fillWidth: true
            ColumnLayout { Layout.fillWidth: true; spacing: 1
                Text { text: ultron.conversationTitle; color: Theme.text; font.pixelSize: 17; font.bold: true; elide: Text.ElideRight; Layout.fillWidth: true }
                Text { text: ultron.status; color: ultron.busy ? Theme.gold : Theme.green; font.family: Theme.mono; font.pixelSize: Theme.sizeCaption; font.letterSpacing: 1.5; Layout.topMargin: 2 }
            }
            Rectangle { width: 8; height: 8; radius: 4; color: ultron.busy ? Theme.gold : Theme.green
                SequentialAnimation on opacity { loops: Animation.Infinite; running: ultron.busy && !ultron.reducedMotion; NumberAnimation{to:.25;duration:500} NumberAnimation{to:1;duration:500} }
            }
        }
        ListView {
            id: messagesView; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 10; model: ultron.messages
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            onCountChanged: positionViewAtEnd()
            delegate: Item {
                required property string role; required property string text; required property string timestamp; required property string kind
                width: ListView.view.width; height: bubble.height
                Rectangle {
                    id: bubble; width: Math.min(parent.width*.91, Math.max(messageText.implicitWidth+28, 84)); height: messageText.implicitHeight+36
                    anchors.right: role === "user" ? parent.right : undefined; anchors.left: role === "user" ? undefined : parent.left
                    color: role === "user" ? "#20180f" : "#111719"; border.color: kind === "error" ? Theme.crimson : role === "user" ? Theme.goldDim : "#315057"; radius: 3
                    Text { id: messageText; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 12; text: parent.parent.text || "|"; color: kind === "error" ? "#ef8176" : Theme.text; wrapMode: Text.Wrap; textFormat: Text.MarkdownText; font.pixelSize: Theme.sizeBody; lineHeight: 1.12 }
                    Text { anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.rightMargin: 10; anchors.bottomMargin: 6; text: parent.parent.timestamp; color: Theme.mutedText; font.family: Theme.mono; font.pixelSize: 9 }
                }
            }
            Text { anchors.centerIn: parent; visible: messagesView.count===0; text: "AWAITING DIRECTIVE\nSECURE CHANNEL READY"; horizontalAlignment:Text.AlignHCenter; color:"#59646b"; font.family:Theme.mono; font.pixelSize:Theme.sizeLabel; font.letterSpacing:1.5 }
        }
        TextArea {
            id: composer; Layout.fillWidth: true; Layout.preferredHeight: 84; leftPadding: 12; topPadding: 10; placeholderText: ultron.state === "listening" ? (ultron.voiceTranscript || "LISTENING...") : ultron.busy ? "ULTRON IS PROCESSING..." : "ENTER DIRECTIVE..."; enabled: !ultron.busy
            color: Theme.text; placeholderTextColor: Theme.muted; wrapMode: TextEdit.Wrap; font.family: Theme.mono; font.pixelSize: Theme.sizeBody - 1
            background: Rectangle { radius: Theme.radius; color: Theme.field; border.color: composer.activeFocus ? Theme.gold : Theme.border; border.width: 1 }
            Keys.onPressed: function(event) { if(event.key===Qt.Key_Return && !(event.modifiers & Qt.ShiftModifier)) { if(text.trim()!=="") { ultron.sendMessage(text); text="" } event.accepted=true } }
        }
        UButton { Layout.fillWidth: true; Layout.preferredHeight: 40; text: ultron.busy ? "[STOP]  INTERRUPT OPERATION" : "INTERRUPT STANDBY"; enabled: ultron.busy; onClicked: ultron.interrupt(); tone: Theme.crimsonHighlight; strong: ultron.busy; font.bold: true }
        RowLayout { Layout.fillWidth: true; spacing: 8
            UButton { Layout.fillWidth: true; text: ultron.muted ? "MICROPHONE MUTED" : "MICROPHONE ARMED"; onClicked: ultron.toggleMute(); tone: ultron.muted ? Theme.mutedText : Theme.cyan }
            UButton { Layout.preferredWidth: 96; text: "LISTEN"; enabled: !ultron.muted && !ultron.busy; onClicked: ultron.startListening(); tone: Theme.cyan }
        }
    }
}
