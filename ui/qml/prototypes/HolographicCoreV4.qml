import QtQuick
import QtQuick3D
import QtQuick3D.Helpers

// Isolated opt-in component. Production HolographicCore.qml still uses V3.1.
Item {
    id: core
    property string coreState: "idle"
    property string quality: "Balanced"
    property bool reducedMotion: false
    property bool enableAnimation: true
    property bool collectStats: false
    property bool disableBloom: false
    property real turn: 0
    readonly property string preset: quality === "Low" ? "low" : quality === "High" ? "high" : "balanced"
    readonly property double profileDrawCalls: view.renderStats.drawCallCount
    readonly property double profileMeshBytes: view.renderStats.meshDataSize
    readonly property double profileRenderMs: view.renderStats.renderTime
    readonly property double profileSyncMs: view.renderStats.syncTime
    readonly property bool muted: coreState === "muted"
    readonly property bool thinking: coreState === "thinking"
    readonly property bool speaking: coreState === "speaking"
    readonly property color energy: muted ? "#777d85" : speaking ? "#f92435" : thinking ? "#533e74" : "#ff980d"
    readonly property color secondary: muted ? "#60656a" : speaking ? "#a40c19" : thinking ? "#28636a" : "#cc6510"
    readonly property color highlight: muted ? "#a4a8ad" : speaking ? "#ff7963" : thinking ? "#bb7741" : "#ffc14e"
    function emission(c, power) { return Qt.vector3d(c.r*power,c.g*power,c.b*power) }
    NumberAnimation on turn {
        from: 0; to: 360; duration: 44000; loops: Animation.Infinite
        running: core.visible && core.enableAnimation && !core.reducedMotion
    }
    View3D {
        id: view
        anchors.fill: parent
        renderStats.extendedDataCollectionEnabled: core.collectStats
        environment: ExtendedSceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            aoEnabled: true; aoStrength: 48
            tonemapMode: SceneEnvironment.TonemapModeAces
            glowEnabled: !core.disableBloom && !core.muted
            glowBlendMode: ExtendedSceneEnvironment.GlowBlendMode.Additive
            glowLevel: ExtendedSceneEnvironment.GlowLevel.One | ExtendedSceneEnvironment.GlowLevel.Two | ExtendedSceneEnvironment.GlowLevel.Three
            glowStrength: 1; glowIntensity: .45; glowBloom: .03
            glowHDRMinimumValue: 1.1
        }
        camera: PerspectiveCamera { position: Qt.vector3d(0,0,610); fieldOfView: 42 }
        DirectionalLight { eulerRotation: Qt.vector3d(-30,-35,0); brightness: .25; ambientColor: "#322416" }
        PointLight { position: Qt.vector3d(10,0,80); color: core.energy; brightness: .3 }
        Node {
            eulerRotation: Qt.vector3d(0,core.turn,0)
            PrincipledMaterial { id: bronze; baseColor: Qt.darker(core.secondary,3); metalness: .65; roughness: .6
                emissiveFactor: core.emission(core.secondary,.04) }
            PrincipledMaterial { id: gold; baseColor: Qt.darker(core.energy,3)
                emissiveFactor: core.emission(core.energy,.8) }
            PrincipledMaterial { id: orange; baseColor: core.secondary
                emissiveFactor: core.emission(core.secondary,.5) }
            PrincipledMaterial { id: pale; baseColor: Qt.darker(core.highlight,3)
                emissiveFactor: core.emission(core.highlight,core.muted ? .3 : 2.2) }
            PrincipledMaterial { id: dark; baseColor: "#120e09"; metalness: .55; roughness: .58 }
            Model { source: "#Cube"; materials: [bronze]; instancing: FileInstancing { source: "v4_instances/"+core.preset+"_bronze.xml" } }
            Model { source: "#Cube"; materials: [gold]; instancing: FileInstancing { source: "v4_instances/"+core.preset+"_gold.xml" } }
            Model { source: "#Cube"; materials: [orange]; instancing: FileInstancing { source: "v4_instances/"+core.preset+"_orange.xml" } }
            Model { source: "#Cube"; materials: [pale]; instancing: FileInstancing { source: "v4_instances/"+core.preset+"_pale.xml" } }
            Model { source: "#Cube"; materials: [dark]; instancing: FileInstancing { source: "v4_instances/"+core.preset+"_plates.xml" } }
            Model { source: "#Sphere"; position: Qt.vector3d(8.8,2.88,0); scale: Qt.vector3d(.085,.085,.085); materials: [pale] }
        }
    }
}
