import QtQuick
import QtQuick.Window
import "../components"

Window {
    width: 720; height: 720; visible: true; color: "#050608"
    HolographicCoreV3 {
        objectName: "orb"; anchors.centerIn: parent
        width: 650; height: 650
        coreState: "idle"; quality: "Balanced"
    }
}
