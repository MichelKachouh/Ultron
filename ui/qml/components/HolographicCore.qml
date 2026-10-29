import QtQuick

Item {
    id: wrapper
    property alias coreState: advanced.coreState
    property alias reducedMotion: advanced.reducedMotion
    property alias quality: advanced.quality
    AdvancedHolographicCore { id: advanced; anchors.fill: parent }
}
