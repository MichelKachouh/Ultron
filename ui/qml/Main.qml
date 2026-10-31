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
        height: 46; color: "#090c0d"; border.color: Theme.border
        RowLayout { anchors.fill: parent; anchors.leftMargin: 18; anchors.rightMargin: 18
            Text { text: "U L T R O N"; color: Theme.gold; font.family: Theme.mono; font.pixelSize: 19; font.bold: true; font.letterSpacing: 5 }
            Text { visible: mainWindow.width >= 1400; text: "// PRIVATE INTELLIGENCE COMMAND INTERFACE"; color: Theme.muted; font.family: Theme.mono; font.pixelSize: 9 }
            Item { Layout.fillWidth: true }
            Text { text: new Date().toLocaleTimeString(Qt.locale(), "HH:mm:ss"); color: Theme.text; font.family: Theme.mono; font.pixelSize: 11
                Timer { interval: 1000; running: true; repeat: true; onTriggered: parent.text=new Date().toLocaleTimeString(Qt.locale(),"HH:mm:ss") }
            }
            ComboBox { model:["Low","Balanced","High"]; currentIndex:1; onActivated: ultron.setGraphicsQuality(currentText); font.family:Theme.mono; font.pixelSize:12; Layout.preferredWidth:120 }
            ComboBox { objectName: "rendererSelector"; model:["Live 3D","V3.1"]; currentIndex: ultron.graphicsRenderer === "V3.1" ? 1 : 0; onActivated: ultron.setGraphicsRenderer(currentText); font.family:Theme.mono; font.pixelSize:12; Layout.preferredWidth:110 }
            Button { text: ultron.reducedMotion ? "MOTION: REDUCED" : "MOTION: ACTIVE"; onClicked: ultron.toggleReducedMotion(); font.family: Theme.mono }
            Button { text: "SUMMON CORE"; onClicked: floatingOrb.summon(); font.family: Theme.mono }
        }
    }

    RowLayout {
        anchors.fill: parent; anchors.margins: 10; spacing: 9
        ColumnLayout {
            Layout.preferredWidth: 300; Layout.minimumWidth: 270; Layout.maximumWidth: 340; Layout.fillHeight: true; spacing: 9
            HardwareMonitor { Layout.fillWidth: true; Layout.preferredHeight: Math.max(295, mainWindow.height*.40) }
            HistoryPanel { Layout.fillWidth: true; Layout.fillHeight: true }
        }
        ColumnLayout {
            Layout.fillWidth: true; Layout.minimumWidth: 480; Layout.fillHeight: true; spacing: 9
            Panel {
                title: "ULTRON COGNITIVE CORE  //  VERIFIED ACTIVITY"
                Layout.fillWidth: true; Layout.fillHeight: true
                Item {
                    anchors.fill: parent
                    HolographicCore {
                        objectName: "dashboardCore"; anchors.centerIn: parent
                        active: mainWindow.visible && mainWindow.visibility !== Window.Minimized
                        width: Math.min(parent.width*.76,parent.height*.94); height: width
                        coreState: ultron.state; reducedMotion: ultron.reducedMotion; quality: ultron.graphicsQuality
                        renderer: ultron.graphicsRenderer; speechLevel: ultron.speechActivity; audioAvailable: ultron.speechActivityAvailable
                    }
                    ThinkingNodes { objectName: "activityNodes"; anchors.fill: parent; coreState: ultron.state; activities: ultron.activities }
                    Text { anchors.left: parent.left; anchors.bottom: parent.bottom; text: "VISUALIZATION: EXECUTION CONTEXT ONLY  //  NO PRIVATE REASONING"; color: Theme.muted; font.family: Theme.mono; font.pixelSize: 8 }
                }
            }
            OperationLog { Layout.fillWidth: true; Layout.preferredHeight: Math.max(190, mainWindow.height*.25) }
        }
        ConversationPanel { Layout.preferredWidth: 380; Layout.minimumWidth: 350; Layout.maximumWidth: 430; Layout.fillHeight: true }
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
