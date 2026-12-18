import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "theme"
import "components"
import "windows"

ApplicationWindow {
    id: mainWindow; objectName: "mainDashboard"; visible: true; width: 1500; height: 900; minimumWidth: 1180; minimumHeight: 720
    title: "ULTRON // COMMAND INTERFACE"; color: Theme.background

    header: Rectangle {
        height: 56; color: Theme.background
        Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 1; color: Theme.lineStrong }
        Rectangle { anchors.left: parent.left; anchors.bottom: parent.bottom; width: 220; height: 2; color: Theme.accent }
        RowLayout { anchors.fill: parent; anchors.leftMargin: 22; anchors.rightMargin: 22; spacing: 10
            Text { text: "ULTRON"; color: Theme.text; font.family: Theme.display; font.pixelSize: 22; font.weight: Font.DemiBold; font.letterSpacing: 8 }
            Rectangle { Layout.leftMargin: 14; Layout.preferredHeight: 26; Layout.preferredWidth: stateRow.width + 24; radius: 13; color: Theme.accentWash; border.color: Theme.accentDim
                Row { id: stateRow; anchors.centerIn: parent; spacing: 8
                    Rectangle { width: 8; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: Theme.accent }
                    Text { objectName: "stateReadout"; text: ultron.state.toUpperCase(); color: Theme.accentBright; font.family: Theme.display; font.pixelSize: Theme.sizeLabel; font.weight: Font.DemiBold; font.letterSpacing: 2 }
                }
            }
            Text { visible: mainWindow.width >= 1400; text: "PRIVATE INTELLIGENCE COMMAND INTERFACE"; color: Theme.mutedText; font.family: Theme.display; font.pixelSize: Theme.sizeCaption; font.letterSpacing: 2; Layout.leftMargin: 10 }
            Item { Layout.fillWidth: true }
            Text { text: new Date().toLocaleTimeString(Qt.locale(), "HH:mm:ss"); color: Theme.text; font.family: Theme.mono; font.pixelSize: 14; Layout.rightMargin: 10
                Timer { interval: 1000; running: true; repeat: true; onTriggered: parent.text=new Date().toLocaleTimeString(Qt.locale(),"HH:mm:ss") }
            }
            UComboBox { model:["Low","Balanced","High"]; currentIndex:1; onActivated: ultron.setGraphicsQuality(currentText); Layout.preferredWidth:128 }
            UComboBox { objectName: "rendererSelector"; model:["Live 3D","V3.1"]; currentIndex: ultron.graphicsRenderer === "V3.1" ? 1 : 0; onActivated: ultron.setGraphicsRenderer(currentText); Layout.preferredWidth:118 }
            UButton { text: ultron.reducedMotion ? "MOTION: REDUCED" : "MOTION: ACTIVE"; onClicked: ultron.toggleReducedMotion(); tone: ultron.reducedMotion ? Theme.mutedText : Theme.accent }
            UButton { text: "SUMMON CORE"; onClicked: floatingOrb.summon(); strong: true }
        }
    }

    Binding { target: Theme; property: "coreState"; value: ultron.state }

    RowLayout {
        anchors.fill: parent; anchors.margins: Theme.gap; spacing: Theme.gap
        ColumnLayout {
            Layout.preferredWidth: 320; Layout.minimumWidth: 280; Layout.maximumWidth: 360; Layout.fillHeight: true; spacing: Theme.gap
            HardwareMonitor { Layout.fillWidth: true; Layout.preferredHeight: Math.max(340, mainWindow.height*.38) }
            HistoryPanel { Layout.fillWidth: true; Layout.fillHeight: true }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 440; Layout.fillHeight: true; spacing: Theme.gap
            Panel {
                title: "Cognitive core"
                meta: "EXECUTION CONTEXT ONLY  /  NO PRIVATE REASONING"
                Layout.fillWidth: true; Layout.fillHeight: true
                Item {
                    anchors.fill: parent
                    HolographicCore {
                        objectName: "dashboardCore"; anchors.centerIn: parent; anchors.verticalCenterOffset: -14
                        active: mainWindow.visible && mainWindow.visibility !== Window.Minimized
                        width: Math.min(parent.width*.76,(parent.height-40)*.94); height: width
                        coreState: ultron.state; reducedMotion: ultron.reducedMotion; quality: ultron.graphicsQuality
                        renderer: ultron.graphicsRenderer; speechLevel: ultron.speechActivity; audioAvailable: ultron.speechActivityAvailable
                    }
                    ThinkingNodes { objectName: "activityNodes"; anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top; anchors.bottom: readout.top; anchors.bottomMargin: 4; coreState: ultron.state; activities: ultron.activities }
                    Row { id: readout; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; spacing: 14
                        Text { text: ultron.state.toUpperCase(); color: Theme.accentBright; font.family: Theme.display; font.pixelSize: 15; font.weight: Font.DemiBold; font.letterSpacing: 5 }
                        Text { text: ultron.status; color: Theme.mutedText; font.family: Theme.mono; font.pixelSize: Theme.sizeLabel; anchors.baseline: parent.children[0].baseline }
                    }
                }
            }
            OperationLog { Layout.fillWidth: true; Layout.preferredHeight: Math.max(200, mainWindow.height*.26) }
        }
        ConversationPanel { Layout.preferredWidth: 410; Layout.minimumWidth: 340; Layout.maximumWidth: 460; Layout.fillHeight: true }
    }

    ToolApprovalDialog {
        id: approvalDialog
        request: ultron.pendingApproval
        onRequestChanged: { if(request && request.requestId) open(); else close() }
    }
    FloatingOrb { id: floatingOrb; onExpandRequested: { mainWindow.show(); mainWindow.raise(); mainWindow.requestActivate() } }
    Connections { target: ultron; function onFloatingOrbRequested(){ floatingOrb.summon() } }
    Shortcut { sequence: "Ctrl+Shift+U"; onActivated: floatingOrb.summon() }
}
