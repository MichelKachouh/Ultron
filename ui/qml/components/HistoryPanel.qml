import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    id: historyPanel
    title: "CONVERSATION ARCHIVE"
    property string selectedConversationId: ""
    property string selectedConversationTitle: ""
    ColumnLayout {
        anchors.fill: parent; spacing: 6
        TextField { id: search; Layout.fillWidth: true; placeholderText: "SEARCH ARCHIVE"; color: Theme.text; placeholderTextColor: Theme.muted; font.family: Theme.mono; background: Rectangle { color: "#0b0e0f"; border.color: Theme.border } }
        RowLayout {
            Layout.fillWidth: true
            Button { text: "+ NEW"; onClicked: ultron.newConversation(); font.family: Theme.mono }
            Button { text: "MEMORY"; onClicked: memoryDialog.open(); font.family: Theme.mono }
            Item { Layout.fillWidth: true }
        }
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 4; model: ultron.conversations
            delegate: Rectangle {
                required property string conversationId; required property string title; required property string timestamp; required property string preview
                width: ListView.view.width
                height: title.toLowerCase().indexOf(search.text.toLowerCase()) >= 0 || search.text === "" ? 54 : 0
                visible: height > 0; color: mouse.containsMouse ? "#1b1c19" : "#101315"; border.color: "#30291f"
                Text { anchors.left: parent.left; anchors.leftMargin: 8; anchors.top: parent.top; anchors.topMargin: 7; text: title; color: Theme.text; font.pixelSize: 11; width: parent.width-72; elide: Text.ElideRight }
                Text { anchors.left: parent.left; anchors.leftMargin: 8; anchors.bottom: parent.bottom; anchors.bottomMargin: 7; text: timestamp + "  //  " + preview; color: Theme.muted; font.family: Theme.mono; font.pixelSize: 8; width: parent.width-76; elide: Text.ElideRight }
                MouseArea { id: mouse; anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.right: actions.left; hoverEnabled: true; onClicked: ultron.selectConversation(parent.conversationId) }
                Row {
                    id: actions; anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; spacing: 2
                    Button { width: 28; height: 28; text: "R"; onClicked: { historyPanel.selectedConversationId=conversationId; historyPanel.selectedConversationTitle=title; renameField.text=title; renameDialog.open() } }
                    Button { width: 28; height: 28; text: "X"; onClicked: { historyPanel.selectedConversationId=conversationId; deleteDialog.open() } }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true
            Button { text: "CLEAR CHATS"; onClicked: clearChatsDialog.open(); font.family: Theme.mono }
            Button { text: "CLEAR MEMORY"; onClicked: clearMemoryDialog.open(); font.family: Theme.mono }
        }
    }
    MemoryDialog { id: memoryDialog }
    Dialog {
        id: renameDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Rename conversation"
        contentItem: TextField { id: renameField; width: 340; color: Theme.text; background: Rectangle { color: Theme.surfaceHigh; border.color: Theme.goldDim } }
        standardButtons: Dialog.Save|Dialog.Cancel
        onAccepted: ultron.renameConversation(historyPanel.selectedConversationId, renameField.text)
    }
    Dialog { id: deleteDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Delete this conversation?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.deleteConversation(historyPanel.selectedConversationId) }
    Dialog { id: clearChatsDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Clear all conversations?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.clearChats() }
    Dialog { id: clearMemoryDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Clear legacy memory?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.clearMemory() }
}
