import QtQuick
import QtQuick.Window
import "../components"

// Comparison harness only. At 90 degrees the existing flat artwork is edge-on;
// this is not a newly synthesized side view of V3.1.
Window {
    id: window
    width: 720; height: 720; visible: true; color: "#050608"
    property real turn: 0
    property alias reducedMotion: orb.reducedMotion
    HolographicCoreV31 {
        id: orb; objectName: "orb"; anchors.centerIn: parent
        width: 650; height: 650; coreState: "idle"; quality: "Balanced"
        transform: Rotation { origin.x: 325; origin.y: 325; axis: Qt.vector3d(0,1,0); angle: window.turn }
    }
}
