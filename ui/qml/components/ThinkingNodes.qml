import QtQuick
import "../theme"

Item {
    id: nodes
    property string coreState: "idle"
    property var labels: ["GEMINI NETWORK", "LOCAL TOOLS", "MEMORY", "FILES", "DATABASES", "APPLICATIONS"]
    Repeater {
        model: nodes.labels.length
        Item {
            required property int index
            property real angle: (index*60-90)*Math.PI/180
            property bool active: (index===0 && (nodes.coreState==="thinking" || nodes.coreState==="speaking")) || (index===1 && (nodes.coreState==="tool" || nodes.coreState==="approval"))
            x: parent.width/2 + Math.cos(angle)*parent.width*.42 - width/2
            y: parent.height/2 + Math.sin(angle)*parent.height*.40 - height/2
            width: 116; height: 28
            Canvas { anchors.fill: parent; onPaint: { var c=getContext("2d");c.reset();c.strokeStyle=active?Theme.gold:"#343b3d";c.globalAlpha=active?.8:.4;c.beginPath();c.moveTo(width/2,height/2);c.lineTo(width/2-Math.cos(angle)*62,height/2-Math.sin(angle)*50);c.stroke() } }
            Rectangle { anchors.centerIn: parent; width: parent.width; height: 24; color: active?"#342313":"#0d1112"; border.color: active?Theme.gold:"#3b4142"; radius: 1
                Rectangle { width: 4; height: 4; radius: 2; anchors.left: parent.left; anchors.leftMargin: 6; anchors.verticalCenter: parent.verticalCenter; color: active?Theme.gold:Theme.muted }
                Text { anchors.centerIn: parent; text: nodes.labels[index]; color: active?Theme.text:Theme.muted; font.family: Theme.mono; font.pixelSize: 8; font.letterSpacing: .8 }
            }
        }
    }
}
