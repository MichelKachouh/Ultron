import QtQuick

Item {
    id: core
    property string coreState: "idle"
    property string quality: "Balanced"
    property bool reducedMotion: false
    property bool active: visible
    property string preset: quality === "High" ? "high" : quality === "Low" ? "low" : "balanced"
    property string visualState: coreState === "speaking" || coreState === "thinking" || coreState === "approval" ? coreState : "idle"
    property real stateOpacity: coreState === "thinking" ? .82 : 1
    implicitWidth: 500
    implicitHeight: 500

    // Each image is a deterministic projection of original 3D circuitry.
    // Separate cached textures allow independent movement without repainting geometry.
    Item {
        id: rear
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height)
        height: width
        opacity: .63 * core.stateOpacity
        Image { anchors.fill: parent; source: "../assets/v3/" + core.preset + "_idle_2.png"; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true; opacity: core.visualState === "idle" ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 350 } } }
        Image { anchors.fill: parent; source: core.visualState === "idle" ? "" : "../assets/v3/" + core.preset + "_" + core.visualState + "_2.png"; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true; opacity: core.visualState === "idle" ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 350 } } }
        RotationAnimator on rotation { from: -3; to: 3; duration: 42000; loops: Animation.Infinite; running: core.active && !core.reducedMotion }
    }
    Item {
        id: middle
        anchors.fill: rear
        opacity: core.stateOpacity
        Image { anchors.fill: parent; source: "../assets/v3/" + core.preset + "_idle_1.png"; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true; opacity: core.visualState === "idle" ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 350 } } }
        Image { anchors.fill: parent; source: core.visualState === "idle" ? "" : "../assets/v3/" + core.preset + "_" + core.visualState + "_1.png"; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true; opacity: core.visualState === "idle" ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 350 } } }
        RotationAnimator on rotation { from: 2; to: -2; duration: 34000; loops: Animation.Infinite; running: core.active && !core.reducedMotion }
    }
    Item {
        anchors.fill: rear
        opacity: core.stateOpacity
        Image { anchors.fill: parent; source: "../assets/v3/" + core.preset + "_idle_0.png"; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true; opacity: core.visualState === "idle" ? 1 : 0; Behavior on opacity { NumberAnimation { duration: 350 } } }
        Image { anchors.fill: parent; source: core.visualState === "idle" ? "" : "../assets/v3/" + core.preset + "_" + core.visualState + "_0.png"; fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true; opacity: core.visualState === "idle" ? 0 : 1; Behavior on opacity { NumberAnimation { duration: 350 } } }
    }
    Rectangle {
        anchors.centerIn: parent
        width: parent.width * .07
        height: width
        radius: width / 2
        color: "#ffca50"
        opacity: .24
        scale: 1
        SequentialAnimation on scale { loops: Animation.Infinite; running: core.active && !core.reducedMotion
            NumberAnimation { to: 1.12; duration: 1700; easing.type: Easing.InOutSine }
            NumberAnimation { to: .94; duration: 1700; easing.type: Easing.InOutSine }
        }
    }
}
