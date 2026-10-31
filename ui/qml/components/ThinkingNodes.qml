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
            width:expanded?160:112;height:expanded?43:25
            Canvas { id:path;anchors.fill:parent
                Connections{target:node;function onActiveChanged(){path.requestPaint()}}
                onPaint:{var c=getContext("2d");c.reset();c.strokeStyle=node.active?Theme.gold:"#263038";c.globalAlpha=node.active?.85:.45;c.lineWidth=node.active?1.2:.65;c.beginPath();c.moveTo(width/2,height/2);c.lineTo(width/2-Math.cos(node.angle)*74,height/2-Math.sin(node.angle)*58);c.stroke();if(node.active){c.fillStyle=Theme.goldBright;c.fillRect(width/2-Math.cos(node.angle)*37-1,height/2-Math.sin(node.angle)*29-1,2,2)}}
            }
            Rectangle { anchors.centerIn:parent;width:parent.width;height:parent.height;color:node.active?"#261b10":"#090d10";border.color:node.active?Theme.gold:"#303940";radius:1
                Rectangle{width:3;height:parent.height-6;anchors.left:parent.left;anchors.leftMargin:3;anchors.verticalCenter:parent.verticalCenter;color:node.active?Theme.gold:Theme.muted;opacity:node.active?1:.35}
                Text{anchors.horizontalCenter:parent.horizontalCenter;anchors.top:parent.top;anchors.topMargin:node.expanded?6:7;text:node.category.label;color:node.active?Theme.goldBright:Theme.muted;font.family:Theme.mono;font.pixelSize:8;font.bold:node.active;font.letterSpacing:1}
                Text{visible:node.expanded;anchors.horizontalCenter:parent.horizontalCenter;anchors.bottom:parent.bottom;anchors.bottomMargin:6;text:node.active?"ACTIVE / VERIFIED":node.category.detail;color:node.active?Theme.gold:"#59616a";font.family:Theme.mono;font.pixelSize:6}
                MouseArea{anchors.fill:parent;onClicked:node.expanded=!node.expanded}
            }
        }
    }
}
