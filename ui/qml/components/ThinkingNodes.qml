import QtQuick
import "../theme"

Item {
    id: nodes
    property string coreState: "idle"
    property var activities: ({})
    property var categories: [
        {key:"gemini",label:"GEMINI",detail:"REMOTE MODEL CHANNEL"},
        {key:"domains",label:"DOMAINS",detail:"AUTHORIZED NETWORK TARGETS"},
        {key:"tools",label:"TOOLS",detail:"REGISTERED EXECUTION"},
        {key:"applications",label:"APPLICATIONS",detail:"NO APP CONTROL"},
        {key:"memory",label:"MEMORY",detail:"VALIDATED LOCAL CONTEXT"},
        {key:"databases",label:"DATABASES",detail:"NO ACTIVE CONNECTION"},
        {key:"files",label:"FILES",detail:"AUTHORIZED FILE EVENTS"},
        {key:"folders",label:"FOLDERS",detail:"AUTHORIZED PATH EVENTS"}
    ]
    Repeater {
        model: nodes.categories.length
        Item {
            id: node
            required property int index
            property var category:nodes.categories[index]
            property real angle:(index*45-90)*Math.PI/180
            property bool active:Boolean(nodes.activities[category.key])
            property bool expanded:false
            objectName: "activityNode_" + category.key
            x:parent.width/2+Math.cos(angle)*Math.min(parent.width*.43,(parent.width-width)/2-8)-width/2
            y:parent.height/2+Math.sin(angle)*Math.min(parent.height*.42,(parent.height-height)/2-8)-height/2
            width:expanded?176:124;height:expanded?46:28
            Canvas { id:path;anchors.fill:parent
                Connections{target:node;function onActiveChanged(){path.requestPaint()}}
                onPaint:{var c=getContext("2d");c.reset();c.strokeStyle=node.active?Theme.accent:Theme.lineStrong;c.globalAlpha=node.active?.85:.45;c.lineWidth=node.active?1.2:.65;c.beginPath();c.moveTo(width/2,height/2);c.lineTo(width/2-Math.cos(node.angle)*74,height/2-Math.sin(node.angle)*58);c.stroke();if(node.active){c.fillStyle=Theme.accentBright;c.fillRect(width/2-Math.cos(node.angle)*37-1,height/2-Math.sin(node.angle)*29-1,2,2)}}
            }
            Rectangle { anchors.centerIn:parent;width:parent.width;height:parent.height;color:node.active?Theme.accentWash:Theme.surface;border.color:node.active?Theme.accent:Theme.lineStrong;radius:Theme.radius
                Text{anchors.horizontalCenter:parent.horizontalCenter;anchors.top:parent.top;anchors.topMargin:node.expanded?6:8;text:node.category.label;color:node.active?Theme.accentBright:Theme.mutedText;font.family:Theme.display;font.pixelSize:11;font.weight:Font.DemiBold;font.letterSpacing:1.6}
                Text{visible:node.expanded;anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:6;text:node.active?"ACTIVE / VERIFIED":node.category.detail;color:node.active?Theme.accent:"#7a838b";font.family:Theme.display;font.pixelSize:10}
                MouseArea{anchors.fill:parent;onClicked:node.expanded=!node.expanded}
            }
        }
    }
}
