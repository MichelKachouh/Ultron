import QtQuick
import QtQuick.Window

Window {
    width: 720; height: 720; visible: true; color: "#050608"
    property alias reducedMotion: orb.reducedMotion
    property alias turn: orb.turn
    property alias collectStats: orb.collectStats
    property alias disableBloom: orb.disableBloom
    readonly property double profileDrawCalls: orb.profileDrawCalls
    readonly property double profileMeshBytes: orb.profileMeshBytes
    readonly property double profileRenderMs: orb.profileRenderMs
    readonly property double profileSyncMs: orb.profileSyncMs
    HolographicCoreV4 { id: orb; objectName: "orb"; anchors.fill: parent }
}
