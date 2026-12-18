import QtQuick

Item {
    id: wrapper
    property string coreState: "idle"
    property bool reducedMotion: false
    property string quality: "Balanced"
    property string renderer: "Live 3D"
    property real speechLevel: 0
    property bool audioAvailable: false
    property bool collectStats: false
    property bool active: true
    property bool loadFailed: false
    readonly property bool live: renderer === "Live 3D" && !loadFailed
    readonly property var renderedCore: coreLoader.item
    onRendererChanged: loadFailed = false
    Loader {
        id: coreLoader; anchors.fill: parent; active: wrapper.active
        // URL loading isolates the optional Quick 3D import from the 2D fallback.
        source: wrapper.live ? "../prototypes/LiveHolographicCore.qml" : "HolographicCoreV31.qml"
        onStatusChanged: if (status === Loader.Error && wrapper.live) wrapper.loadFailed = true
        onLoaded: {
            item.coreState = Qt.binding(function() { return wrapper.coreState })
            item.quality = Qt.binding(function() { return wrapper.quality })
            item.reducedMotion = Qt.binding(function() { return wrapper.reducedMotion })
            if (wrapper.live) {
                item.speechLevel = Qt.binding(function() { return wrapper.speechLevel })
                item.audioAvailable = Qt.binding(function() { return wrapper.audioAvailable })
                item.collectStats = Qt.binding(function() { return wrapper.collectStats })
            }
        }
    }
    Text {
        visible: wrapper.loadFailed; anchors.bottom: parent.bottom; anchors.horizontalCenter: parent.horizontalCenter
        color: "#d9b97f"; font.pixelSize: 10; text: "3D unavailable · V3.1 fallback"
    }
}
