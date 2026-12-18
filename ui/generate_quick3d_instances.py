"""Generate exact Balanced prototype transforms as Qt FileInstancing XML."""

import math
import xml.etree.ElementTree as ET
from pathlib import Path

DEST = Path(__file__).resolve().parent / "qml/prototypes/quick3d_instances"


def vec(*values):
    return " ".join(f"{value:.6f}" for value in values)


def append(groups, material, kind, position, rotation, scale):
    groups.setdefault(f"{kind}_{material}", []).append({
        "position": vec(*position),
        "eulerRotation": vec(*rotation),
        "scale": vec(*scale),
    })


def main():
    groups = {}
    for index in range(96):
        frame, step = divmod(index, 32)
        a = step/32 * (4.5 if frame == 0 else 4.0 if frame == 1 else 3.5)
        a += .55 if frame == 0 else 2.3 if frame == 1 else -.8
        r = 155 if frame == 0 else 125 if frame == 1 else 85
        append(groups, "bright" if frame == 2 else "gold", "frames",
               (math.cos(a)*r, math.sin(a)*r*(.84 if frame == 1 else 1.05),
                (frame-1)*44+math.sin(a)*38),
               (frame*23, frame*34, a*180/math.pi+90), (.14,.018,.026))
    for index in range(44):
        a = index*137.508*math.pi/180
        radius = 115+(index%7)*10
        append(groups, "gold" if index%6 == 0 else "bronze", "structures",
               (math.cos(a)*radius, math.sin(a)*radius*.77, -95+(index*47)%190),
               (index*19%60,index*41%180,index*73%180),
               (.12 if index%5==0 else .035,
                .45 if index%7==0 else .18,
                .10 if index%4==0 else .045))
    for index in range(130):
        u=((index*73)%251)/251
        v=((index*137)%263)/263
        a=v*math.tau
        t=math.acos(2*u-1)
        radius=45+(index*31)%145
        append(groups, "bright" if index%8 == 0 else "gold", "fragments",
               (radius*math.sin(t)*math.cos(a), radius*math.sin(t)*math.sin(a),
                radius*math.cos(t)),
               (index*31%180,index*13%180,index*57%180),
               (.008,.28 if index%9==0 else .10,.008))
    DEST.mkdir(parents=True, exist_ok=True)
    for name, entries in groups.items():
        table = ET.Element("InstanceTable")
        for entry in entries:
            ET.SubElement(table, "Instance", entry)
        ET.ElementTree(table).write(DEST/f"{name}.xml", encoding="utf-8", xml_declaration=True)
        print(f"{name}: {len(entries)}")


if __name__ == "__main__":
    main()
