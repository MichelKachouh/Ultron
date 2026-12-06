pragma Singleton
import QtQuick

QtObject {
    // --- Core-state accent: the interface tints itself from the real core state.
    property string coreState: "idle"
    readonly property color stateTarget: coreState === "muted" ? "#7d8a96"
        : (coreState === "thinking" || coreState === "tool") ? "#358bff"
        : (coreState === "speaking" || coreState === "error") ? "#f52337"
        : coreState === "listening" ? "#2ab9d2"
        : coreState === "approval" ? "#ff693b" : "#ffac1c"
    property color accent: stateTarget
    Behavior on accent { ColorAnimation { duration: 260; easing.type: Easing.OutCubic } }
    readonly property color accentBright: Qt.lighter(accent, 1.28)
    readonly property color accentDim: Qt.darker(accent, 2.1)
    readonly property color accentWash: Qt.alpha(accent, .12)

    // --- Ink and surfaces (cool, blue-black)
    readonly property color background: "#04070b"
    readonly property color surface: "#080d12"
    readonly property color surfaceHigh: "#0e151c"
    readonly property color field: "#060a0e"
    readonly property color line: "#15212b"
    readonly property color lineStrong: "#26384a"
    readonly property color text: "#d3e2ec"
    readonly property color mutedText: "#8499a9"
    readonly property color muted: "#6f8494"

    // --- Fixed hues (state meaning, data series)
    readonly property color crimson: "#b71532"
    readonly property color crimsonHighlight: "#ff3650"
    readonly property color cyan: "#2ab9d2"
    readonly property color green: "#5fc38a"
    readonly property color amber: "#ffac1c"

    // --- Legacy core palette (used by the 2D core renderers; do not retune)
    readonly property color gold: "#ffb52e"
    readonly property color goldBright: "#ffda72"
    readonly property color goldDim: "#8d5a20"
    readonly property color bronze: "#75420f"
    readonly property color border: "#5c4426"

    // --- Type
    readonly property string display: "Bahnschrift"
    readonly property string mono: "Cascadia Mono"
    readonly property string sans: "Segoe UI Variable Text"

    // --- Scale (px): caption / label / body / title
    readonly property int gap: 12
    readonly property int pad: 16
    readonly property int radius: 2
    readonly property int sizeCaption: 11
    readonly property int sizeLabel: 12
    readonly property int sizeBody: 14
    readonly property int sizeTitle: 18
    readonly property int controlHeight: 34
}
