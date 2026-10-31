import QtQuick
import QtQuick3D

CustomMaterial {
    property color tint: "#ff9f20"
    property real power: 2
    vertexShader: "v4_shaders/instance.vert"
    fragmentShader: "v4_shaders/circuit.frag"
}
