import QtQuick
import QtQuick.Window

Window {
    id: window
    width: 720; height: 720; visible: true; color: "#050608"
    property alias collectStats: orb.collectStats
    property alias reducedMotion: orb.reducedMotion
    property alias turn: orb.turn
    property alias lockShell: orb.lockShell
    property alias lockGeometry: orb.lockGeometry
    property alias speechLevel: orb.speechLevel
    property alias audioAvailable: orb.audioAvailable
    property bool showHelp: false
    signal speechRequested()
    readonly property double profileDrawCalls: orb.profileDrawCalls
    readonly property double profileMeshBytes: orb.profileMeshBytes
    readonly property double profileRenderMs: orb.profileRenderMs
    readonly property double profileSyncMs: orb.profileSyncMs
    LiveHolographicCore { id: orb; objectName: "orb"; anchors.fill: parent }
    Shortcut { sequence: "1"; onActivated: orb.coreState = "idle" }
    Shortcut { sequence: "2"; onActivated: orb.coreState = "thinking" }
    Shortcut { sequence: "3"; onActivated: orb.coreState = "listening" }
    Shortcut { sequence: "4"; onActivated: window.speechRequested() }
    Shortcut { sequence: "5"; onActivated: orb.coreState = "muted" }
    Shortcut { sequence: "Space"; onActivated: orb.lockShell = !orb.lockShell }
    Text {
        visible: window.showHelp; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottomMargin: 12; color: "#d9b97f"; font.pixelSize: 12
        text: "1 Idle  2 Thinking  3 Listening  4 Speak  5 Mute  |  Space: hold shell  |  " + orb.coreState
    }
}
