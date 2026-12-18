import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Dialog {
    id: memoryDialog; modal: true; anchors.centerIn: Overlay.overlay; width: 720; height: 560; title: "LEGACY MEMORY INSPECTOR"
    background: Rectangle { color: Theme.surface; border.color: Theme.accentDim }
    contentItem: ColumnLayout {
        Text { text: "Validated Phase 1/2 conversation memory. Changes are written atomically."; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true; model: ultron.memories; spacing: 5
            delegate: Rectangle {
                required property int index; required property string role; required property string text
                width: ListView.view.width; height: 70; color: "#0b0e0f"; border.color: "#34302a"
                Text { anchors.left: parent.left; anchors.leftMargin: 8; anchors.top: parent.top; anchors.topMargin: 6; text: role.toUpperCase()+"  #"+index; color: Theme.accent; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel }
                Text { anchors.left: parent.left; anchors.right: actions.left; anchors.margins: 8; anchors.bottom: parent.bottom; anchors.bottomMargin: 8; text: parent.text; color: Theme.text; elide: Text.ElideRight; maximumLineCount: 2; wrapMode: Text.Wrap }
                Row { id: actions; anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; spacing: 3
                    UButton { text: "EDIT"; onClicked: { editIndex=index; editField.text=parent.parent.text; editDialog.open() } }
                    UButton { text: "DELETE"; onClicked: { deleteIndex=index; deleteConfirm.open() } }
                }
            }
        }
        UButton { text: "CLOSE"; Layout.alignment: Qt.AlignRight; onClicked: memoryDialog.close() }
    }
    property int deleteIndex: -1
    property int editIndex: -1
    Dialog { id: deleteConfirm; modal: true; anchors.centerIn: parent; title: "Delete this memory entry?"; standardButtons: Dialog.Yes|Dialog.No; onAccepted: ultron.deleteMemory(memoryDialog.deleteIndex) }
    Dialog {
        id: editDialog; modal: true; anchors.centerIn: parent; width: 520; title: "Edit memory entry"
        contentItem: TextArea { id: editField; width: 480; height: 180; wrapMode: TextEdit.Wrap; color: Theme.text; background: Rectangle { color: "#0a0d0e"; border.color: Theme.accentDim } }
        standardButtons: Dialog.Save|Dialog.Cancel
        onAccepted: ultron.editMemory(memoryDialog.editIndex, editField.text)
    }
}
