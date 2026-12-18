import QtQuick
import QtQuick.Window
import QtQuick3D

Window {
    id: window
    width: 720; height: 720; visible: true; color: "#050608"
    property bool reducedMotion: false
    property bool disableAo: false
    property bool disableMsaa: false
    property bool enableAnimation: true
    property bool collectStats: false
    readonly property double profileDrawCalls: view.renderStats.drawCallCount
    readonly property double profileMeshBytes: view.renderStats.meshDataSize
    readonly property double profileRenderMs: view.renderStats.renderTime
    readonly property double profileSyncMs: view.renderStats.syncTime
    property real turn: 0
    NumberAnimation on turn {
        from: 0; to: 360; duration: 44000; loops: Animation.Infinite
        running: window.enableAnimation && !window.reducedMotion && window.visible
    }
    View3D {
        id: view
        renderStats.extendedDataCollectionEnabled: window.collectStats
        anchors.fill: parent
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: window.disableMsaa ? SceneEnvironment.NoAA : SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            aoEnabled: !window.disableAo
            aoStrength: 48
        }
        camera: PerspectiveCamera { position: Qt.vector3d(0, 0, 610); fieldOfView: 42 }
        DirectionalLight { eulerRotation.x: -30; eulerRotation.y: -35; brightness: 1.3; ambientColor: "#3c210b" }
        PointLight { position: Qt.vector3d(0, 20, 180); brightness: 34; color: "#ffb52e" }
        Node {
            eulerRotation: Qt.vector3d(11, window.turn, -8)
            PrincipledMaterial { id: bronze; baseColor: "#583010"; metalness: .6; roughness: .48; emissiveFactor: Qt.vector3d(.15,.07,.005) }
            PrincipledMaterial { id: gold; baseColor: "#bd751c"; metalness: .55; roughness: .34; emissiveFactor: Qt.vector3d(.7,.31,.025) }
            PrincipledMaterial { id: bright; baseColor: "#ffe28a"; metalness: .23; roughness: .25; emissiveFactor: Qt.vector3d(1.0,.72,.21) }

            Model { source: "#Cube"; materials: [gold]; instancing: FileInstancing { source: "quick3d_instances/frames_gold.xml" } }
            Model { source: "#Cube"; materials: [bright]; instancing: FileInstancing { source: "quick3d_instances/frames_bright.xml" } }
            Model { source: "#Cube"; materials: [bronze]; instancing: FileInstancing { source: "quick3d_instances/structures_bronze.xml" } }
            Model { source: "#Cube"; materials: [gold]; instancing: FileInstancing { source: "quick3d_instances/structures_gold.xml" } }
            Model { source: "#Cube"; materials: [gold]; instancing: FileInstancing { source: "quick3d_instances/fragments_gold.xml" } }
            Model { source: "#Cube"; materials: [bright]; instancing: FileInstancing { source: "quick3d_instances/fragments_bright.xml" } }
            Model { source: "#Sphere"; scale: Qt.vector3d(.42,.42,.42)
                materials: PrincipledMaterial { baseColor: "#ffb52e"; emissiveFactor: Qt.vector3d(1.0,.65,.12) } }
            Model { source: "#Sphere"; scale: Qt.vector3d(.16,.16,.16)
                materials: PrincipledMaterial { baseColor: "#fff1bd"; emissiveFactor: Qt.vector3d(1.0,.9,.45) } }
        }
    }
}
