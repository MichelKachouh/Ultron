import QtQuick

Item {
    id: wrapper
    property alias coreState: advanced.coreState
    property alias reducedMotion: advanced.reducedMotion
    property alias quality: advanced.quality
    HolographicCoreV31 { id: advanced; anchors.fill: parent }
}
