import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "Active conversation"
    meta: ultron.busy ? "PROCESSING" : "STANDBY"
    ColumnLayout {
        anchors.fill: parent; spacing: 12
        RowLayout {
            Layout.fillWidth: true; spacing: 10
            ColumnLayout { Layout.fillWidth: true; spacing: 2
                Text { text: ultron.conversationTitle; color: Theme.text; font.family: Theme.display; font.pixelSize: Theme.sizeTitle; font.weight: Font.DemiBold; elide: Text.ElideRight; Layout.fillWidth: true }
                Text { text: ultron.status; color: ultron.busy ? Theme.accentBright : Theme.green; font.family: Theme.mono; font.pixelSize: Theme.sizeCaption; font.letterSpacing: .8; elide: Text.ElideRight; Layout.fillWidth: true }
            }
            Rectangle { width: 9; height: 9; radius: 5; color: ultron.busy ? Theme.accent : Theme.green
                SequentialAnimation on opacity { loops: Animation.Infinite; running: ultron.busy && !ultron.reducedMotion; NumberAnimation{to:.25;duration:500} NumberAnimation{to:1;duration:500} }
            }
        }
        ListView {
            id: messagesView; Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 14; model: ultron.messages
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            onCountChanged: positionViewAtEnd()
            delegate: Item {
                id: entry
                required property string role; required property string text; required property string timestamp; required property string kind
                readonly property bool mine: role === "user"
                width: ListView.view.width; height: column.height
                Column {
                    id: column
                    anchors.right: entry.mine ? parent.right : undefined; anchors.left: entry.mine ? undefined : parent.left
                    width: Math.min(parent.width * .92, Math.max(messageText.implicitWidth + 28, 120)); spacing: 5
                    Row { spacing: 8; layoutDirection: entry.mine ? Qt.RightToLeft : Qt.LeftToRight; width: parent.width
                        Text { text: entry.mine ? "YOU" : entry.kind === "error" ? "SYSTEM FAULT" : "ULTRON"; color: entry.kind === "error" ? Theme.crimsonHighlight : entry.mine ? Theme.mutedText : Theme.accentBright
                            font.family: Theme.display; font.pixelSize: Theme.sizeCaption; font.weight: Font.DemiBold; font.letterSpacing: 1.8 }
                        Text { text: entry.timestamp; color: Theme.mutedText; font.family: Theme.mono; font.pixelSize: Theme.sizeCaption - 1 }
                    }
                    Rectangle {
                        width: parent.width; height: messageText.implicitHeight + 22; radius: Theme.radius
                        color: entry.mine ? Theme.surfaceHigh : "transparent"
                        border.color: entry.kind === "error" ? Theme.crimson : entry.mine ? Theme.lineStrong : Theme.line
                        Text { id: messageText; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.margins: 11
                            text: entry.text || "|"; color: entry.kind === "error" ? "#ff8f86" : Theme.text; wrapMode: Text.Wrap; textFormat: Text.MarkdownText
                            font.family: Theme.sans; font.pixelSize: Theme.sizeBody; lineHeight: 1.18 }
                    }
                }
            }
            ColumnLayout { anchors.centerIn: parent; visible: messagesView.count === 0; spacing: 6
                Text { Layout.alignment: Qt.AlignHCenter; text: "AWAITING DIRECTIVE"; color: Theme.mutedText; font.family: Theme.display; font.pixelSize: Theme.sizeBody; font.weight: Font.DemiBold; font.letterSpacing: 3 }
                Text { Layout.alignment: Qt.AlignHCenter; text: "Type below or press LISTEN to speak"; color: Theme.muted; font.family: Theme.sans; font.pixelSize: Theme.sizeLabel }
            }
        }
        Rectangle {
            Layout.fillWidth: true; Layout.preferredHeight: 92; radius: Theme.radius; color: Theme.field
            border.color: composer.activeFocus ? Theme.accent : Theme.lineStrong; border.width: composer.activeFocus ? 2 : 1
            TextArea {
                id: composer; anchors.fill: parent; anchors.rightMargin: 52; leftPadding: 12; topPadding: 10
                placeholderText: ultron.state === "listening" ? (ultron.voiceTranscript || "LISTENING...") : ultron.busy ? "ULTRON IS PROCESSING..." : "Enter directive"
                enabled: !ultron.busy; color: Theme.text; placeholderTextColor: Theme.muted; wrapMode: TextEdit.Wrap
                font.family: Theme.sans; font.pixelSize: Theme.sizeBody; background: null
                Keys.onPressed: function(event) { if(event.key===Qt.Key_Return && !(event.modifiers & Qt.ShiftModifier)) { if(text.trim()!=="") { ultron.sendMessage(text); text="" } event.accepted=true } }
            }
            UButton { anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 8; width: 64; height: 34; strong: true; leftPadding: 0; rightPadding: 0
                enabled: !ultron.busy && composer.text.trim() !== ""; text: "SEND"
                onClicked: { ultron.sendMessage(composer.text); composer.text = "" } }
        }
        UButton { Layout.fillWidth: true; Layout.preferredHeight: 40; text: ultron.busy ? "STOP  //  INTERRUPT OPERATION" : "INTERRUPT STANDBY"; enabled: ultron.busy; onClicked: ultron.interrupt(); tone: Theme.crimsonHighlight; strong: ultron.busy }
        RowLayout { Layout.fillWidth: true; spacing: 8
            UButton { Layout.fillWidth: true; text: ultron.muted ? "MICROPHONE MUTED" : "MICROPHONE ARMED"; onClicked: ultron.toggleMute(); tone: ultron.muted ? Theme.mutedText : Theme.cyan }
            UButton { Layout.preferredWidth: 104; text: "LISTEN"; enabled: !ultron.muted && !ultron.busy; onClicked: ultron.startListening(); tone: Theme.cyan }
        }
    }
}
