import QtQuick
import "../theme"

Item {
    id: core
    property string coreState: "idle"
    property bool reducedMotion: false
    property real phase: 0
    property color activeColor: coreState === "speaking" || coreState === "error" ? Theme.crimson
                                : coreState === "listening" ? Theme.cyan
                                : coreState === "approval" ? "#dd6731"
                                : coreState === "thinking" ? "#b7582d"
                                : coreState === "muted" ? "#737779" : Theme.gold

    NumberAnimation on phase { from: 0; to: 360; duration: 22000; loops: Animation.Infinite; running: !core.reducedMotion }

    Canvas {
        id: hologram
        anchors.fill: parent
        renderTarget: Canvas.FramebufferObject
        onWidthChanged: requestPaint(); onHeightChanged: requestPaint()
        Connections { target: core; function onPhaseChanged() { hologram.requestPaint() } function onActiveColorChanged() { hologram.requestPaint() } }
        onPaint: {
            var ctx = getContext("2d"); ctx.reset()
            var cx = width / 2, cy = height / 2, r = Math.min(width, height) * 0.39
            var rgb = core.activeColor.toString()
            for (var halo=8; halo>0; halo--) {
                ctx.globalAlpha = .018 * (9-halo)
                ctx.fillStyle = rgb
                ctx.beginPath(); ctx.arc(cx,cy,r*(.20+halo*.115),0,Math.PI*2); ctx.fill()
            }

            for (var ring=0; ring<12; ring++) {
                var rr = r * (.22 + ring*.065)
                ctx.lineWidth = ring % 3 === 0 ? 1.6 : .7
                ctx.strokeStyle = rgb; ctx.globalAlpha = .18 + (ring%4)*.055
                var offset = (core.phase * (ring%2 ? 1 : -1) + ring*17) * Math.PI/180
                for (var arc=0; arc<18; arc++) {
                    var a = offset + arc*Math.PI*2/18
                    var span = .08 + ((arc*13+ring*7)%10)/90
                    ctx.beginPath(); ctx.arc(cx,cy,rr,a,a+span); ctx.stroke()
                }
            }

            for (var i=0; i<210; i++) {
                var latitude = -1 + (i%21)/10
                var squash = Math.sqrt(Math.max(0,1-latitude*latitude))
                var angle = ((i*137.508 + core.phase*(i%3===0?.18:-.10))%360)*Math.PI/180
                var x = cx + Math.cos(angle)*r*squash
                var y = cy + latitude*r*.93 + Math.sin(angle)*r*.055
                var len = 3 + (i*7)%17
                ctx.globalAlpha = .18 + (i%9)/18
                ctx.strokeStyle = i%11===0 ? "#f7d58c" : rgb
                ctx.lineWidth = i%17===0 ? 1.7 : .65
                ctx.beginPath(); ctx.moveTo(x,y)
                ctx.lineTo(x+Math.cos(angle+1.57)*len, y+Math.sin(angle+1.57)*len*.45)
                if(i%4===0) ctx.lineTo(x+Math.cos(angle)*len*.55, y+Math.sin(angle)*len*.28)
                ctx.stroke()
                if(i%13===0){ctx.fillStyle=rgb;ctx.globalAlpha=.75;ctx.fillRect(x-1.2,y-1.2,2.4,2.4)}
            }

            for (var spoke=0; spoke<48; spoke++) {
                var sa=(spoke*Math.PI*2/48)+(core.phase*.002)
                var inner=r*(.12+(spoke%5)*.025), outer=r*(.48+(spoke%7)*.045)
                ctx.globalAlpha=.12+(spoke%6)*.025;ctx.strokeStyle=rgb;ctx.lineWidth=.6
                ctx.beginPath();ctx.moveTo(cx+Math.cos(sa)*inner,cy+Math.sin(sa)*inner)
                ctx.lineTo(cx+Math.cos(sa)*outer,cy+Math.sin(sa)*outer);ctx.stroke()
            }
            ctx.globalAlpha=.9;ctx.strokeStyle="#f7c25f";ctx.lineWidth=1.2
            ctx.beginPath();ctx.arc(cx,cy,r*.13,0,Math.PI*2);ctx.stroke()
            ctx.globalAlpha=.35;ctx.fillStyle=rgb;ctx.beginPath();ctx.arc(cx,cy,r*.105,0,Math.PI*2);ctx.fill()
        }
    }

    Repeater {
        model: 8
        Rectangle {
            required property int index
            width: 5; height: 5; radius: 2.5; color: core.activeColor
            x: parent.width/2 + Math.cos((index*45+core.phase*.7)*Math.PI/180)*Math.min(parent.width,parent.height)*.44 - 2
            y: parent.height/2 + Math.sin((index*45+core.phase*.7)*Math.PI/180)*Math.min(parent.width,parent.height)*.44 - 2
            opacity: .35 + (index%3)*.2
        }
    }
}
