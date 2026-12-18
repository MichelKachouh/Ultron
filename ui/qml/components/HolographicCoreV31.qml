import QtQuick

Item {
    id: core
    property string coreState: "idle"
    property string quality: "Balanced"
    property bool reducedMotion: false
    property string preset: quality === "High" ? "high" : quality === "Low" ? "low" : "balanced"
    property string visualState: coreState === "speaking" || coreState === "thinking" || coreState === "muted" || coreState === "approval" ? coreState : "idle"
    property bool animating: visible && !reducedMotion
    implicitWidth: 500
    implicitHeight: 500

    Item {
        id: volume
        anchors.centerIn: parent
        width: Math.min(core.width, core.height)
        height: width
        Image {
            anchors.fill: parent
            source: "../assets/v31/orb_" + core.preset + "_idle.png"
            fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true
            opacity: core.visualState === "idle" ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 420 } }
        }
        Image {
            anchors.fill: parent
            source: core.visualState === "idle" ? "" : "../assets/v31/orb_" + core.preset + "_" + core.visualState + ".png"
            fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true
            opacity: core.visualState === "idle" ? 0 : 1
            Behavior on opacity { NumberAnimation { duration: 420 } }
        }
        RotationAnimator on rotation {
            from: -1.1; to: 1.1; duration: 48000; loops: Animation.Infinite
            running: core.animating
        }
    }
    // A faint independent circuit plane provides motion parallax while the
    // dense volume and its selective illumination remain readable at rest.
    Image {
        anchors.centerIn: parent
        width: Math.min(core.width, core.height)
        height: width
        source: "../assets/v31/" + core.preset + "_circuit_overlay.png"
        fillMode: Image.PreserveAspectFit; smooth: true; asynchronous: true
        opacity: core.visualState === "muted" ? .035 : .10
        RotationAnimator on rotation {
            from: 1.1; to: -1.1; duration: 36000; loops: Animation.Infinite
            running: core.animating
        }
    }
}
