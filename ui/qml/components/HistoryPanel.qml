import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    id: historyPanel
    title: "Archive"
    property string selectedConversationId: ""
    property string selectedConversationTitle: ""
    ColumnLayout {
        anchors.fill: parent; spacing: 10
        TextField { id: search; Layout.fillWidth: true; Layout.preferredHeight: Theme.controlHeight; leftPadding: 12; placeholderText: "SEARCH ARCHIVE"; color: Theme.text; placeholderTextColor: Theme.muted; font.family: Theme.sans; font.pixelSize: Theme.sizeLabel + 1; background: Rectangle { radius: Theme.radius; color: Theme.field; border.color: search.activeFocus ? Theme.accent : Theme.lineStrong } }
        RowLayout {
            Layout.fillWidth: true
            spacing: 8
            UButton { text: "+ NEW"; onClicked: ultron.newConversation(); strong: true; Layout.fillWidth: true }
            UButton { text: "MEMORY"; onClicked: memoryDialog.open(); Layout.fillWidth: true }
        }
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true; spacing: 6; model: ultron.conversations
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: Rectangle {
                required property string conversationId; required property string title; required property string timestamp; required property string preview
                width: ListView.view.width
                height: title.toLowerCase().indexOf(search.text.toLowerCase()) >= 0 || search.text === "" ? 60 : 0
                visible: height > 0; radius: Theme.radius; color: mouse.containsMouse ? Theme.surfaceHigh : Theme.surface; border.color: mouse.containsMouse ? Theme.accentDim : Theme.line
                Text { anchors.left: parent.left; anchors.leftMargin: 12; anchors.top: parent.top; anchors.topMargin: 11; text: title; color: Theme.text; font.family: Theme.sans; font.weight: Font.DemiBold; font.pixelSize: Theme.sizeBody; width: parent.width-80; elide: Text.ElideRight }
                Text { anchors.left: parent.left; anchors.leftMargin: 12; anchors.bottom: parent.bottom; anchors.bottomMargin: 10; text: timestamp + "  //  " + preview; color: Theme.mutedText; font.family: Theme.mono; font.pixelSize: Theme.sizeCaption; width: parent.width-80; elide: Text.ElideRight }
                MouseArea { id: mouse; anchors.left: parent.left; anchors.top: parent.top; anchors.bottom: parent.bottom; anchors.right: actions.left; hoverEnabled: true; onClicked: ultron.selectConversation(parent.conversationId) }
                Row {
                    id: actions; anchors.right: parent.right; anchors.rightMargin: 6; anchors.verticalCenter: parent.verticalCenter; spacing: 0
                    UIconButton { glyph: "edit"; ToolTip.visible: hovered; ToolTip.text: "Rename"; onClicked: { historyPanel.selectedConversationId=conversationId; historyPanel.selectedConversationTitle=title; renameField.text=title; renameDialog.open() } }
                    UIconButton { glyph: "close"; tone: Theme.crimsonHighlight; ToolTip.visible: hovered; ToolTip.text: "Delete"; onClicked: { historyPanel.selectedConversationId=conversationId; deleteDialog.open() } }
                }
            }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 8
            UButton { text: "CLEAR CHATS"; onClicked: clearChatsDialog.open(); tone: Theme.crimsonHighlight; Layout.fillWidth: true; font.pixelSize: Theme.sizeCaption }
            UButton { text: "CLEAR MEMORY"; onClicked: clearMemoryDialog.open(); tone: Theme.crimsonHighlight; Layout.fillWidth: true; font.pixelSize: Theme.sizeCaption }
        }
    }
    MemoryDialog { id: memoryDialog }
    Dialog {
        id: renameDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Rename conversation"
        contentItem: TextField { id: renameField; width: 340; color: Theme.text; background: Rectangle { color: Theme.surfaceHigh; border.color: Theme.accentDim } }
        standardButtons: Dialog.Save|Dialog.Cancel
        onAccepted: ultron.renameConversation(historyPanel.selectedConversationId, renameField.text)
    }
    Dialog { id: deleteDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Delete this conversation?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.deleteConversation(historyPanel.selectedConversationId) }
    Dialog { id: clearChatsDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Clear all conversations?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.clearChats() }
    Dialog { id: clearMemoryDialog; modal: true; anchors.centerIn: Overlay.overlay; title: "Clear legacy memory?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.clearMemory() }
}
