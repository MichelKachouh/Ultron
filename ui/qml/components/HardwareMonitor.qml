import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../theme"

Panel {
    title: "SYSTEM TELEMETRY"
    ListView {
        anchors.fill: parent; spacing: 7; clip: true; model: ultron.telemetry
        delegate: Item {
            id: metric
            required property string label; required property string value; required property real percent; required property string accent; required property var samples
            width: ListView.view.width; height: 39
            Text { text: label; color: accent; font.family: Theme.mono; font.pixelSize: 10; font.bold: true }
            Text { anchors.right: parent.right; text: value; color: Theme.text; font.family: Theme.mono; font.pixelSize: 9 }
            Rectangle { anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom; height: 3; color: "#252a2c"
                Rectangle { width: parent.width*Math.max(0,Math.min(100,percent))/100; height: parent.height; color: accent }
            }
            Canvas { id:spark; anchors.right:parent.right; anchors.bottom:parent.bottom; anchors.bottomMargin:5; width:92;height:18; opacity:.55
                Connections{target:metric;function onSamplesChanged(){spark.requestPaint()}}
                Component.onCompleted:requestPaint()
                onPaint:{var c=getContext("2d");c.reset();if(!samples||samples.length<2)return;c.strokeStyle=accent;c.lineWidth=1;c.beginPath();for(var i=0;i<samples.length;i++){var x=i*width/31;var y=height-Math.min(100,samples[i])*height/100;if(i===0)c.moveTo(x,y);else c.lineTo(x,y)}c.stroke()}
            }
        }
    }
}
