import QtQuick
import QtQuick.Window
import QtQuick3D

Window {
    id: window
    width: 720; height: 720; visible: true; color: "#050608"
    property bool reducedMotion: false
    property string quality: "Balanced"
    property int fragments: quality === "High" ? 220 : quality === "Low" ? 60 : 130
    property int structures: quality === "High" ? 68 : quality === "Low" ? 22 : 44
    property int fragmentOverride: -1
    property int structureOverride: -1
    property int frameOverride: -1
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
            id: body
            eulerRotation: Qt.vector3d(11, window.turn, -8)
            PrincipledMaterial { id: bronze; baseColor: "#583010"; metalness: .6; roughness: .48; emissiveFactor: Qt.vector3d(.15,.07,.005) }
            PrincipledMaterial { id: gold; baseColor: "#bd751c"; metalness: .55; roughness: .34; emissiveFactor: Qt.vector3d(.7,.31,.025) }
            PrincipledMaterial { id: bright; baseColor: "#ffe28a"; metalness: .23; roughness: .25; emissiveFactor: Qt.vector3d(1.0,.72,.21) }

            // Three broken spatial frames echo V3.1's offset mechanisms.
            Repeater3D {
                model: window.frameOverride >= 0 ? window.frameOverride : window.quality === "High" ? 144 : window.quality === "Low" ? 48 : 96
                delegate: Model {
                    required property int index
                    property int frame: Math.floor(index / (window.quality === "High" ? 48 : window.quality === "Low" ? 16 : 32))
                    property int step: index % (window.quality === "High" ? 48 : window.quality === "Low" ? 16 : 32)
                    property real count: window.quality === "High" ? 48 : window.quality === "Low" ? 16 : 32
                    property real a: (step/count * (frame===0 ? 4.5 : frame===1 ? 4.0 : 3.5)) + (frame===0 ? .55 : frame===1 ? 2.3 : -.8)
                    property real r: frame===0 ? 155 : frame===1 ? 125 : 85
                    source: "#Cube"
                    position: Qt.vector3d(Math.cos(a)*r,
                                          Math.sin(a)*r*(frame===1?.84:1.05),
                                          (frame-1)*44 + Math.sin(a)*38)
                    eulerRotation: Qt.vector3d(frame*23, frame*34, a*180/Math.PI+90)
                    scale: Qt.vector3d(.14,.018,.026)
                    materials: frame===2 ? [bright] : [gold]
                }
            }

            // Partial heavy ribs at several depths. Their occlusion genuinely
            // changes as the parent rotates around the vertical axis.
            Repeater3D {
                model: window.structureOverride >= 0 ? window.structureOverride : window.structures
                delegate: Model {
                    required property int index
                    property real a: (index * 137.508) * Math.PI / 180
                    property real radius: 115 + (index % 7) * 10
                    source: "#Cube"
                    position: Qt.vector3d(Math.cos(a)*radius,
                                          Math.sin(a)*radius*.77,
                                          -95 + (index*47)%190)
                    eulerRotation: Qt.vector3d(index*19%60, index*41%180, index*73%180)
                    scale: Qt.vector3d(index%5===0?.12:.035,
                                       index%7===0?.45:.18,
                                       index%4===0?.10:.045)
                    materials: index%6===0 ? [gold] : [bronze]
                }
            }
            // Short filaments are scattered inside the volume as actual 3D
            // bars rather than painted onto a plane.
            Repeater3D {
                model: window.fragmentOverride >= 0 ? window.fragmentOverride : window.fragments
                delegate: Model {
                    required property int index
                    property real u: ((index*73)%251)/251
                    property real v: ((index*137)%263)/263
                    property real a: v*Math.PI*2
                    property real t: Math.acos(2*u-1)
                    property real radius: 45 + (index*31)%145
                    source: "#Cube"
                    position: Qt.vector3d(radius*Math.sin(t)*Math.cos(a),
                                          radius*Math.sin(t)*Math.sin(a),
                                          radius*Math.cos(t))
                    eulerRotation: Qt.vector3d(index*31%180,index*13%180,index*57%180)
                    scale: Qt.vector3d(.008, index%9===0?.28:.10, .008)
                    materials: index%8===0 ? [bright] : [gold]
                }
            }
            Model { source: "#Sphere"; scale: Qt.vector3d(.42,.42,.42)
                materials: PrincipledMaterial { baseColor: "#ffb52e"; emissiveFactor: Qt.vector3d(1.0,.65,.12) }
            }
            Model { source: "#Sphere"; scale: Qt.vector3d(.16,.16,.16)
                materials: PrincipledMaterial { baseColor: "#fff1bd"; emissiveFactor: Qt.vector3d(1.0,.9,.45) }
            }
        }
    }
}
