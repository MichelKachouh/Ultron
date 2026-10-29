import QtQuick

Item {
    id: wrapper
    property alias coreState: advanced.coreState
    property alias reducedMotion: advanced.reducedMotion
    property alias quality: advanced.quality
    HolographicCoreV3 { id: advanced; anchors.fill: parent }
}
