import QtQuick
import QtQuick.Window
import "../components"

Window {
    id: window
    width: 1280; height: 720; visible: true; color: "#050608"
    property real timeline: 0
    property string stateName: timeline < 24 ? "idle" : timeline < 32 ? "thinking" : timeline < 40 ? "listening" : timeline < 54 ? "speaking" : "muted"
    property alias speechLevel: orb.speechLevel
    property alias audioAvailable: orb.audioAvailable
    property alias externalClock: orb.externalClock
    property alias turn: orb.turn
    readonly property real innerAngle: orb.innerAngle
    readonly property real reactorAngle: orb.reactorAngle
    readonly property real energyClock: orb.energyClock
    Text { x: 28; y: 15; text: "CURRENT V3.1"; color: "#b9a88a"; font.pixelSize: 19 }
    Text { x: 665; y: 15; text: "LIVE 3D GEOMETRY  /  " + window.stateName.toUpperCase(); color: "#ffc154"; font.pixelSize: 19 }
    Item {
        x: 0; y: 48; width: 640; height: 640
        HolographicCoreV31 { anchors.centerIn: parent; width: 578; height: 578; coreState: window.stateName; quality: "Balanced" }
    }
    LiveHolographicCore {
        id: orb; objectName: "orb"; x: 640; y: 48; width: 640; height: 640
        coreState: window.stateName; quality: "Balanced"; externalClock: 0
        lockShell: window.timeline < 6
    }
    Rectangle { x: 639; y: 48; width: 1; height: 636; color: "#24211a" }
    Text {
        x: 28; y: 687; color: "#b9a88a"; font.pixelSize: 15
        text: "Equal viewport sizes  |  Existing production animation"
    }
    Text {
        x: 665; y: 687; color: "#f6c571"; font.pixelSize: 15
        text: window.timeline.toFixed(1) + " s  |  " + (window.timeline < 6 ? "SHELL HELD: INTERIOR MOVES" : window.timeline < 24 ? "FULL TURN: " + orb.turn.toFixed(0) + "°" : window.stateName === "speaking" ? "TTS PCM LEVEL: " + orb.audioDrive.toFixed(2) : window.stateName === "muted" ? "MUTED: MOTION AND ENERGY HELD" : "Independent layers + energy flow")
    }
}
