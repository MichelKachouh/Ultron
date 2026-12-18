"""Compile V3.1's seeded spatial paths into static, material-batched instances.

This offline adapter reuses the original generator without changing its output.
No geometry construction or Python callbacks run during animation.
"""
import json
import math
import random
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

from PySide6.QtGui import QQuaternion, QVector3D
try:
    from . import generate_holographic_core_v31 as source
except ImportError:  # Direct CLI execution from ui/.
    import generate_holographic_core_v31 as source

DEST = Path(__file__).resolve().parent / "qml/prototypes/v4_instances"
SCALE = 160


class Geometry:
    def __init__(self):
        self.groups = {name: [] for name in ("bronze", "gold", "orange", "pale", "plates")}
        self.yaw = 0

    def point(self, p):
        x, y, z = p
        a = math.radians(self.yaw)
        return QVector3D((x*math.cos(a)+z*math.sin(a))*SCALE, -y*SCALE,
                         (z*math.cos(a)-x*math.sin(a))*SCALE)

    def add(self, group, position, rotation, scale, intensity=1):
        def vector(v):
            return " ".join(f"{n:.6f}" for n in v.toTuple())
        level = max(20, min(255, round(intensity*255)))
        self.groups[group].append(dict(position=vector(position),
            eulerRotation=vector(rotation), scale=vector(scale),
            color=f"#{level:02x}{level:02x}{level:02x}"))

    def line(self, painter, xyz, rgb=source.GOLD, alpha=160, width=1, glow=False):
        group = {source.GOLD: "gold", source.PALE: "pale", source.ORANGE: "orange",
                 source.BRONZE: "bronze"}.get(rgb, "gold")
        for a, b in zip(xyz, xyz[1:]):
            start, end = self.point(a), self.point(b)
            direction = end-start
            if direction.length() < .001:
                continue
            rotation = QQuaternion.rotationTo(QVector3D(1, 0, 0), direction).toEulerAngles()
            thickness = max(.19, width*SCALE/source.R)
            self.add(group, (start+end)*.5, rotation,
                     QVector3D(direction.length()/100, thickness/100, thickness/100),
                     (alpha/255)*(1.15 if glow else .8))

    def dot(self, painter, x, y, z, size, rgb, alpha, halo=False):
        side = max(.30, size*SCALE/source.R*1.6)/100
        self.add("pale", self.point((x,y,z)), QVector3D(), QVector3D(side,side,side), alpha/255)


class NullPainter:
    """Discard raster-only glows; V4 uses actual HDR bloom instead."""
    def setPen(self, *args): pass
    def setBrush(self, *args): pass
    def drawEllipse(self, *args): pass
    def drawPolygon(self, *args): pass


def build(density=1):
    geometry = Geometry()
    painter = NullPainter()
    with patch.object(source, "line", geometry.line), patch.object(source, "dot", geometry.dot):
        source.chassis(painter, random.Random(source.SEED+9173), density)
        source.panels(painter, random.Random(source.SEED+9174), density)
        for yaw, factor, offset in ((0, .30, 0), (90, .22, 3401)):
            geometry.yaw = yaw
            source.circuitry(painter, random.Random(source.SEED+offset), density*.55*factor, False)
            source.circuitry(painter, random.Random(source.SEED+18346+offset), density*factor, True)
        geometry.yaw = 0
        source.silhouette(painter, random.Random(source.SEED+18347), density)
        # Center the energy engine in the volume, rather than on the front surface.
        original_point = geometry.point
        geometry.point = lambda p: original_point((p[0], p[1], p[2]-.40))
        # Reuse the seed and segmented arcs, omitting the old flat radial burst.
        old_line = source.line
        with patch.object(source, "line", lambda painter, xyz, *a, **kw:
                          old_line(painter, xyz, *a, **kw) if len(xyz)>3 else None):
            source.nucleus(painter, random.Random(source.SEED+27519), density)
        geometry.point = original_point
    # Dark irregular backing plates create real occlusion and breathing spaces.
    rng = random.Random(source.SEED)
    for i in range(76):
        a = rng.uniform(0, math.tau)
        radius = rng.uniform(.35,.88)
        geometry.add("plates", geometry.point((math.cos(a)*radius, math.sin(a)*radius,
                     rng.uniform(-.55,.45))), QVector3D(rng.uniform(-40,40),rng.uniform(-55,55),rng.uniform(-25,25)),
                     QVector3D(rng.uniform(.035,.14),rng.uniform(.015,.075),.008))
    # Designed interrupted curved machinery, with backing, edge rails, ribs,
    # and inset circuit tracks. Each panel shares an assembly-local frame.
    for radius, yaw, pitch, start, sweep, width in (
        (.89, -28, 12, -.9, 4.4, .12),
        (.76, 68, -23, .2, 4.7, .16),
        (.97, -53, 62, 1.2, 3.3, .09),
        (.62, 29, -35, -1.2, 3.8, .13),
        (.53, -36, 32, -.4, 4.0, .11),
        (.68, 46, 58, 1.4, 3.4, .075),
        (.39, -18, 20, .3, 4.8, .085)):
        rotation = QQuaternion.fromEulerAngles(pitch, yaw, 0)
        def local(a, r, z):
            v = rotation.rotatedVector(QVector3D(math.cos(a)*r, math.sin(a)*r, z))
            return (v.x(), v.y(), v.z())
        for j in range(64):
            if j % 17 in (0,1,2):
                continue
            a = start+sweep*j/64
            b = a+sweep*.91/64
            # Broad dark band, glowing edges and etched parallel tracks.
            for z, thickness, rgb, alpha in ((0,width*source.R,source.BRONZE,100),
                    (-width*.49,.9,source.GOLD,200),(width*.49,.9,source.GOLD,200),
                    (-width*.22,.45,source.ORANGE,100),(width*.20,.5,source.GOLD,145)):
                if z == 0:
                    p1, p2 = geometry.point(local(a,radius,0)), geometry.point(local(b,radius,0))
                    tangent = p2-p1
                    q = rotation * QQuaternion.fromEulerAngles(0,0,math.degrees((a+b)/2)+90)
                    # Y is inverted by point(); use the corresponding reflected rotation.
                    e = q.toEulerAngles()
                    geometry.add("plates", (p1+p2)*.5, QVector3D(-e.x(),e.y(),-e.z()),
                                 QVector3D(tangent.length()/100,.012,width*SCALE/100))
                else:
                    for surface in (radius+.008, radius-.008):
                        geometry.line(None,[local(a,surface,z),local(b,surface,z)],rgb,alpha,thickness)
            if j%2 == 0:
                for surface in (radius+.008, radius-.008):
                    geometry.line(None,[local(a,surface,-width*.48),local(a,surface,width*.48)],source.GOLD,180,.9)
                    geometry.dot(None,*local(a,surface,width*.48),1.6,source.PALE,230,True)
            for surface in (radius+.008, radius-.008):
                geometry.line(None,[local(a,surface,-width*.34),local((a+b)/2,surface,-width*.34),
                    local((a+b)/2,surface,width*.32),local(b,surface,width*.32)],source.ORANGE,155,.55)
    # Tangential panel banks wrap the volume. Gaps and unequal bank dimensions
    # form distinct assemblies rather than a uniform latitude/longitude cage.
    for bank, (longitude, latitude, rows, columns) in enumerate((
            (-48, 12, 12, 5), (28, -24, 8, 7), (74, 30, 10, 4),
            (-105, -30, 8, 5), (142, 22, 11, 6), (-174, -12, 8, 6),
            (6, 57, 5, 5))):
        radius = .91 + (bank%3)*.035
        for row in range(rows):
            for column in range(columns):
                if (row*7+column*11+bank)%13 in (0,1,2):
                    continue
                lon = math.radians(longitude) + (column-(columns-1)/2)*.075
                lat = math.radians(latitude) + (row-(rows-1)/2)*.071
                normal = QVector3D(math.sin(lon)*math.cos(lat), math.sin(lat), math.cos(lon)*math.cos(lat))
                q = QQuaternion.fromDirection(normal,QVector3D(0,1,0))
                position = normal*(radius*SCALE)
                width = radius*SCALE*.065
                height = radius*SCALE*(.055 if row%4 else .063)
                geometry.add("plates",position,q.toEulerAngles(),QVector3D(width/100,height/100,.009),
                             .35+((row*19+column*13)%17)/26)
                # Unequal protruding bus connectors establish the broken silhouette.
                if column == 0 and row%3 == 0:
                    extension = q.rotatedVector(QVector3D(-width*.8,0,0))
                    geometry.add("bronze",position+extension,q.toEulerAngles(),QVector3D(width*.016,.012,.019),.7)
                if row%3 == 1 and column%2 == 0:
                    node = position + q.rotatedVector(QVector3D(width*.3,height*.3,1))
                    geometry.add("pale",node,q.toEulerAngles(),QVector3D(.009,.009,.009),.92)
    # Unequal segmented radial conduits connect the engine to its outer banks.
    for index, angle in enumerate((-2.8,-1.9,-.55,.3,1.5,2.5)):
        direction = QVector3D(math.cos(angle),math.sin(angle),.18*(index%3-1)).normalized()
        orientation = QQuaternion.rotationTo(QVector3D(1,0,0),direction).toEulerAngles()
        for segment in range(6):
            radius = .23 + segment*.096
            center = direction*(radius*SCALE)+QVector3D(8,3,(index%2-.5)*38)
            geometry.add("plates",center,orientation,QVector3D(.135,.025,.028),.75)
            geometry.add("pale",center+QVector3D(0,0,2.6),orientation,QVector3D(.012,.009,.009),.9)
    # A layered coil engine, retaining a coherent front aperture as it rotates.
    for ring in range(9):
        q = QQuaternion.fromEulerAngles(ring*2-8,ring*3-12,ring*7)
        r = .085+ring*.011
        for j in range(80):
            if j%23 in (0,1,2): continue
            points=[]
            for a in (j*math.tau/80,(j+.92)*math.tau/80):
                v=q.rotatedVector(QVector3D(r*math.cos(a),r*math.sin(a),0))
                points.append((v.x()+.055,v.y()-.018,v.z()))
            geometry.line(None,points,source.PALE if ring%4==0 else source.GOLD,240,2.0)
    return geometry.groups


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    counts = {}
    for preset, density in (("low", .52), ("balanced", 1), ("high", 1.38)):
        groups = build(density)
        counts[preset] = {key: len(value) for key, value in groups.items()}
        for name, entries in groups.items():
            root = ET.Element("InstanceTable")
            for entry in entries:
                ET.SubElement(root, "Instance", entry)
            ET.indent(root)
            ET.ElementTree(root).write(DEST/f"{preset}_{name}.xml", encoding="utf-8", xml_declaration=True)
    (DEST/"manifest.json").write_text(json.dumps(counts, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
