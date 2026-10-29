import QtQuick
import "../theme"

Item {
    id: core
    property string coreState: "idle"
    property bool reducedMotion: false
    property string quality: "Balanced"
    property int detail: quality==="High"?720:quality==="Low"?220:440
    property int particles: quality==="High"?110:quality==="Low"?28:64
    property color stateColor: coreState==="error"||coreState==="speaking"?Theme.crimsonHighlight
                               :coreState==="listening"?Theme.cyan
                               :coreState==="approval"?"#ff693b"
                               :coreState==="thinking"?"#b71532":Theme.gold
    property color secondaryColor: coreState==="thinking"?Theme.crimson:Theme.goldBright
    property bool motion: !reducedMotion

    Rectangle { anchors.centerIn: parent; width: parent.width*.82; height: width; radius: width/2; color: "transparent"; border.width: 1; border.color: Qt.rgba(core.stateColor.r,core.stateColor.g,core.stateColor.b,.08) }

    Repeater {
        model: 9
        Rectangle {
            required property int index
            anchors.centerIn: parent
            width: parent.width*(.12+index*.055); height: width; radius: width/2
            color: core.stateColor; opacity: .025+(8-index)*.008
        }
    }
    Rectangle {
        id: nucleus; anchors.centerIn: parent; width: parent.width*.115; height: width; radius: width/2
        color: core.stateColor; opacity: .82
        scale: 1
        SequentialAnimation on scale { loops: Animation.Infinite; running: core.motion
            NumberAnimation{to:1.12;duration:1100;easing.type:Easing.InOutSine}
            NumberAnimation{to:.96;duration:1100;easing.type:Easing.InOutSine}
        }
        Rectangle { anchors.centerIn: parent; width: parent.width*.58; height: width; radius: width/2; color: Theme.goldBright; opacity: .9 }
        Rectangle { anchors.centerIn: parent; width: 5; height: 5; radius: 3; color: "#fff4cf" }
    }

    CircuitShell { anchors.centerIn: parent; width: parent.width*.76; height: width; tint: core.stateColor; detail: core.detail; shellOpacity:.62; animate:core.motion; duration:38000 }
    CircuitShell { anchors.centerIn: parent; width: parent.width*.64; height: width; tint: core.secondaryColor; detail: Math.round(core.detail*.62); shellOpacity:.42; latitudeScale:.68; reverse:true; animate:core.motion; duration:25000; rotation:23 }
    CircuitShell { anchors.centerIn: parent; width: parent.width*.90; height: width; tint: Theme.bronze; detail: Math.round(core.detail*.35); shellOpacity:.30; latitudeScale:.92; animate:core.motion; duration:52000; rotation:-17 }

    Item {
        anchors.centerIn: parent; width: parent.width*.92; height: width
        RotationAnimator on rotation { from:0;to:360;duration:30000;loops:Animation.Infinite;running:core.motion }
        Repeater { model: 5
            Rectangle {
                required property int index
                anchors.centerIn: parent; width: parent.width*(.58+index*.075); height: width*(.10+index*.012)
                radius: height/2; color:"transparent"; border.width:index%2?1:.6
                border.color:index===2?core.secondaryColor:core.stateColor; opacity:.12+index*.055
                rotation:index%2?18:-12
            }
        }
    }

    Item {
        id: fragments; anchors.fill: parent
        RotationAnimator on rotation { from:360;to:0;duration:44000;loops:Animation.Infinite;running:core.motion }
        Repeater {
            model: core.particles
            Rectangle {
                required property int index
                property real angle:(index*137.508)%360
                property real distance:parent.width*(.24+((index*29)%100)/420)
                x:parent.width/2+Math.cos(angle*Math.PI/180)*distance-width/2
                y:parent.height/2+Math.sin(angle*Math.PI/180)*distance*.82-height/2
                width:index%9===0?5:1.5; height:index%7===0?1:2.5; radius:.5
                color:index%13===0?core.secondaryColor:core.stateColor
                opacity:.08+(index%8)*.07
            }
        }
    }

    Canvas {
        id: filaments; anchors.fill: parent; opacity:.55
        onWidthChanged:requestPaint();onHeightChanged:requestPaint()
        Connections {target:core;function onStateColorChanged(){filaments.requestPaint()}}
        onPaint:{
            var c=getContext("2d");c.reset();var cx=width/2,cy=height/2,r=Math.min(width,height)*.36
            c.strokeStyle=core.stateColor;c.lineWidth=.55
            for(var i=0;i<84;i++){
                var a=i*Math.PI*2/84;var inner=r*(.18+(i%6)*.035);var outer=r*(.68+(i%7)*.045)
                c.globalAlpha=.05+(i%9)*.025;c.beginPath();c.moveTo(cx+Math.cos(a)*inner,cy+Math.sin(a)*inner)
                var bend=a+(i%2?.10:-.10);c.quadraticCurveTo(cx+Math.cos(bend)*r*.52,cy+Math.sin(bend)*r*.40,cx+Math.cos(a)*outer,cy+Math.sin(a)*outer*.86);c.stroke()
            }
        }
    }
}
