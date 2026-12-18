import QtQuick
import "../theme"

Item {
    id: shell
    property color tint: Theme.gold
    property int detail: 320
    property real phaseOffset: 0
    property real latitudeScale: 0.82
    property real shellOpacity: 0.6
    property bool reverse: false
    property bool animate: true
    property int duration: 32000
    opacity: shellOpacity

    RotationAnimator on rotation {
        from: reverse ? 360 : 0; to: reverse ? 0 : 360
        duration: shell.duration; loops: Animation.Infinite; running: shell.animate
    }

    Canvas {
        id: shellCanvas
        anchors.fill: parent
        renderTarget: Canvas.FramebufferObject
        onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
        Connections { target: shell; function onTintChanged(){ shellCanvas.requestPaint() } function onDetailChanged(){ shellCanvas.requestPaint() } }
        onPaint: {
            var c=getContext("2d"); c.reset()
            var cx=width/2, cy=height/2, r=Math.min(width,height)*.475
            var rgb=shell.tint.toString()
            for(var band=0;band<17;band++){
                var lat=-.94+band*.1175
                var bandR=Math.sqrt(Math.max(0,1-lat*lat))*r
                var y=cy+lat*r*shell.latitudeScale
                var segments=9+(band%5)*3
                for(var s=0;s<segments;s++){
                    var start=(s/segments)*Math.PI*2+band*.29+shell.phaseOffset
                    var span=.06+((s*11+band*5)%13)*.012
                    var depth=.28+.72*(.5+.5*Math.sin(start))
                    c.globalAlpha=.08+depth*.35
                    c.strokeStyle=(s+band)%13===0?"#ffda72":rgb
                    c.lineWidth=(s+band)%17===0?1.5:.55
                    c.save(); c.translate(cx,y); c.scale(1,.12)
                    c.beginPath(); c.arc(0,0,bandR,start,start+span); c.stroke(); c.restore()
                }
            }
            for(var i=0;i<shell.detail;i++){
                var u=(i+.5)/shell.detail
                var lat=1-2*u
                var theta=(i*2.399963+shell.phaseOffset)%(Math.PI*2)
                var radial=Math.sqrt(Math.max(0,1-lat*lat))
                var x=cx+Math.cos(theta)*r*radial
                var y=cy+lat*r*shell.latitudeScale+Math.sin(theta)*r*.045
                var depth=.5+.5*Math.sin(theta)
                var tangent=theta+Math.PI/2
                var length=2+(i*17)%15
                c.globalAlpha=.06+depth*.48
                c.strokeStyle=i%19===0?"#ffda72":rgb
                c.lineWidth=i%31===0?1.6:.52
                c.beginPath(); c.moveTo(x,y)
                c.lineTo(x+Math.cos(tangent)*length,y+Math.sin(tangent)*length*.42)
                if(i%3===0)c.lineTo(x+Math.cos(theta)*length*.7,y+Math.sin(theta)*length*.23)
                if(i%11===0)c.lineTo(x-Math.cos(tangent)*length*.35,y-Math.sin(tangent)*length*.16)
                c.stroke()
                if(i%23===0){c.globalAlpha=.7*depth;c.fillStyle=rgb;c.fillRect(x-1,y-1,2,2)}
            }
        }
    }
}
