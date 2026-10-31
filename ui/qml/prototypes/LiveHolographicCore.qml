import QtQuick
import QtQuick3D
import QtQuick3D.Helpers

// Standalone real geometry experiment. No cached image of the orb is used.
Item {
    id: core
    property string coreState: "idle"
    property string quality: "Balanced"
    property bool reducedMotion: false
    property bool enableAnimation: true
    property bool collectStats: false
    property bool lockShell: false
    property bool lockGeometry: false
    property real speechLevel: 0
    property bool audioAvailable: false
    property real externalClock: -1
    property real lastExternalClock: 0
    property real turn: 0
    property real innerAngle: 0
    property real reactorAngle: 0
    property real motionClock: 0
    property real energyClock: 0
    readonly property string preset: quality === "Low" ? "low" : quality === "High" ? "high" : "balanced"
    readonly property bool muted: coreState === "muted"
    readonly property bool thinking: coreState === "thinking"
    readonly property bool listening: coreState === "listening"
    readonly property bool speaking: coreState === "speaking"
    readonly property real audioDrive: speaking && audioAvailable ? Math.max(0,Math.min(1,speechLevel)) : 0
    readonly property color goldColor: muted ? "#777d85" : "#ffac1c"
    readonly property color secondaryColor: muted ? "#60656a" : thinking ? "#96652a" : speaking ? "#d55c12" : "#cc6510"
    readonly property color highlightColor: muted ? "#a4a8ad" : "#ffd174"
    readonly property double profileDrawCalls: view.renderStats.drawCallCount
    readonly property double profileMeshBytes: view.renderStats.meshDataSize
    readonly property double profileRenderMs: view.renderStats.renderTime
    readonly property double profileSyncMs: view.renderStats.syncTime
    property real shellSpeed: thinking ? 26 : listening ? 8 : speaking ? 14 : 20
    property real innerSpeed: thinking ? -64 : listening ? 0 : speaking ? -38 : -24
    property real reactorSpeed: thinking ? 125 : listening ? 15 : speaking ? 65 : 48
    Behavior on shellSpeed { enabled: core.externalClock < 0; NumberAnimation { duration: 350 } }
    Behavior on innerSpeed { enabled: core.externalClock < 0; NumberAnimation { duration: 350 } }
    Behavior on reactorSpeed { enabled: core.externalClock < 0; NumberAnimation { duration: 350 } }
    function advance(dt) {
        if (muted || reducedMotion || !enableAnimation) return
        dt = Math.min(.1,Math.max(0,dt))
        energyClock += dt*(thinking ? 2.3 : listening ? .7 : speaking ? 1.4 : 1)
        if (lockGeometry) return
        motionClock += dt
        if (!lockShell) turn += dt*shellSpeed
        innerAngle += dt*innerSpeed
        reactorAngle += dt*reactorSpeed
    }
    onExternalClockChanged: {
        if (externalClock >= 0) {
            advance(externalClock-lastExternalClock)
            lastExternalClock=externalClock
        }
    }
    FrameAnimation {
        running: core.visible && core.enableAnimation && !core.reducedMotion && !core.muted && core.externalClock < 0
        onTriggered: core.advance(frameTime)
    }
    View3D {
        id: view; anchors.fill: parent
        renderStats.extendedDataCollectionEnabled: core.collectStats
        environment: ExtendedSceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            aoEnabled: true; aoStrength: 48
            tonemapMode: SceneEnvironment.TonemapModeAces
            glowEnabled: !core.muted
            glowBlendMode: ExtendedSceneEnvironment.GlowBlendMode.Additive
            glowLevel: ExtendedSceneEnvironment.GlowLevel.One | ExtendedSceneEnvironment.GlowLevel.Two | ExtendedSceneEnvironment.GlowLevel.Three
            glowStrength: 1; glowIntensity: .65; glowBloom: .02; glowHDRMinimumValue: 1.2
        }
        camera: PerspectiveCamera { position: Qt.vector3d(0,0,570); fieldOfView: 42 }
        DirectionalLight { eulerRotation: Qt.vector3d(-30,-35,0); brightness: 1.4; ambientColor: "#322416" }
        PointLight { position: Qt.vector3d(10,0,80); color: core.goldColor; brightness: 2+core.audioDrive*3 }
        CustomMaterial {
            id: circuits
            property color energy: core.goldColor
            property color secondary: core.secondaryColor
            property color highlight: core.highlightColor
            property real phase: core.energyClock
            property real flowDirection: core.listening ? -1 : 1
            property real dim: core.muted ? .12 : 1
            property real audioLevel: core.audioDrive
            vertexShader: "live_shaders/volume.vert"
            fragmentShader: "live_shaders/flow.frag"
        }
        CustomMaterial {
            id: panels
            property color energy: core.goldColor
            property real phase: core.energyClock
            property real flowDirection: core.listening ? -1 : 1
            property real dim: core.muted ? .18 : 1
            property real audioLevel: core.audioDrive
            vertexShader: "live_shaders/volume.vert"
            fragmentShader: "live_shaders/panel.frag"
        }
        Node {
            eulerRotation.y: core.turn
            Node {
                Model { source: "#Cube"; materials: [circuits]; instancing: FileInstancing { source: "live_instances/"+core.preset+"_shell_circuits.xml" } }
                Model { source: "#Cube"; materials: [panels]; instancing: FileInstancing { source: "live_instances/"+core.preset+"_shell_plates.xml" } }
            }
            Node {
                objectName: "liveInner"
                eulerRotation: Qt.vector3d(Math.sin(core.motionClock*(core.listening ? 2 : .65))*18,core.innerAngle,Math.sin(core.motionClock*.43)*12)
                z: Math.sin(core.motionClock*.9)*12 + core.audioDrive*8
                Model { source: "#Cube"; materials: [circuits]; instancing: FileInstancing { source: "live_instances/"+core.preset+"_inner_circuits.xml" } }
                Model { source: "#Cube"; materials: [panels]; instancing: FileInstancing { source: "live_instances/"+core.preset+"_inner_plates.xml" } }
            }
            Node {
                objectName: "liveReactor"
                eulerRotation: Qt.vector3d(core.reactorAngle*.35,Math.sin(core.motionClock)*22,core.reactorAngle)
                property real pulse: 1 + (core.listening ? .12 : .035)*Math.sin(core.motionClock*(core.listening ? 3 : 1.6)) + core.audioDrive*.4
                scale: Qt.vector3d(pulse,pulse,pulse)
                Model { source: "#Cube"; materials: [circuits]; instancing: FileInstancing { source: "live_instances/"+core.preset+"_reactor_circuits.xml" } }
                Model { source: "#Cube"; materials: [panels]; instancing: FileInstancing { source: "live_instances/"+core.preset+"_reactor_plates.xml" } }
                Model { source: "#Sphere"; scale: Qt.vector3d(.04,.04,.04)
                    materials: PrincipledMaterial { baseColor: core.highlightColor; emissiveFactor: core.muted ? Qt.vector3d(.1,.1,.1) : Qt.vector3d(4+core.audioDrive*5,2+core.audioDrive*3,.5) } }
            }
        }
    }
}
