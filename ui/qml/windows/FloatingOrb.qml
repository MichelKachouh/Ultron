import QtQuick
import QtQuick.Controls
import "../theme"
import "../components"

Window {
    id: orbWindow; width: 260; height: 260; color: "transparent"; flags: Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool; visible: false
    property bool materialized: false
    signal expandRequested()
    function summon() { visible=true; materialized=true; dismiss.restart() }
    function hideOrb() { if(!ultron.busy && Object.keys(ultron.pendingApproval).length===0) { materialized=false; closeTimer.restart() } }
    Timer { id: closeTimer; interval: 350; onTriggered: orbWindow.visible=false }
    Timer { id: dismiss; interval: 8000; onTriggered: orbWindow.hideOrb() }
    Rectangle { anchors.fill: parent; color: "#e607090a"; border.color: Theme.goldDim; radius: width/2; scale: orbWindow.materialized?1:0; opacity: orbWindow.materialized?1:0
        Behavior on scale { NumberAnimation { duration: 350; easing.type: Easing.OutCubic } }
        Behavior on opacity { NumberAnimation { duration: 350 } }
        HolographicCore { active: orbWindow.visible; anchors.fill: parent; anchors.margins: 14; coreState: ultron.state; reducedMotion: ultron.reducedMotion; quality: "Low"; renderer: ultron.graphicsRenderer; speechLevel: ultron.speechActivity; audioAvailable: ultron.speechActivityAvailable }
        MouseArea { anchors.fill: parent; onDoubleClicked: { orbWindow.hideOrb(); orbWindow.expandRequested() } }
    }
}
