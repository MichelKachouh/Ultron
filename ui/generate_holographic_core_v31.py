"""Build seeded spatial circuitry overlays for the V3.1 hologram asset."""

from __future__ import annotations

import math
import random
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen, QPolygonF, QRadialGradient

SIZE = 1200
C = SIZE / 2
R = 445
SEED = 7189301
OUT = Path(__file__).resolve().parent / "qml" / "assets" / "v31"
GOLD = (255, 187, 45)
PALE = (255, 227, 116)
ORANGE = (238, 117, 17)
BRONZE = (111, 59, 13)


def rgba(rgb, alpha):
    return QColor(*rgb, max(0, min(255, int(alpha))))


def proj(x, y, z):
    # Camera projection of points in a sphere, front z positive.
    k = 2.7 / (2.7 - z * .48)
    return QPointF(C + x*R*k, C + y*R*k)


def line(painter, xyz, rgb=GOLD, alpha=160, width=1.0, glow=False):
    if len(xyz) < 2:
        return
    pts = [proj(*p) for p in xyz]
    strokes = ((12, .028), (5, .08), (2, .18), (0, 1)) if glow else ((0, 1),)
    for spread, strength in strokes:
        painter.setPen(QPen(rgba(rgb, alpha*strength), width+spread,
                            Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for a, b in zip(pts, pts[1:]):
            painter.drawLine(a, b)


def ellipse_arc(rx, ry, z, tilt, start, end, count=36, cx=0, cy=0):
    points = []
    for i in range(count):
        a = start + (end-start)*i/(count-1)
        x = cx + rx*math.cos(a)
        yy = ry*math.sin(a)
        points.append((x, cy + yy*math.cos(tilt), z + yy*math.sin(tilt)))
    return points


def dot(p, x, y, z, size, rgb, alpha, halo=False):
    q = proj(x, y, z)
    p.setPen(Qt.NoPen)
    if halo:
        g = QRadialGradient(q, size*7)
        g.setColorAt(0, rgba(rgb, alpha*.32))
        g.setColorAt(1, rgba(rgb, 0))
        p.setBrush(g)
        p.drawEllipse(q, size*7, size*7)
    p.setBrush(rgba(rgb, alpha))
    p.drawEllipse(q, size, size)


def chassis(p, rng, quality):
    # Large, individually placed partial mechanisms. These dominate over the
    # fine filaments and create asymmetric opaque and transparent masses.
    machinery = [
        (-.46, -.16, .47, .66, -.35, -.65, 1.55),
        (.29, .14, .51, .43, .28, -.95, .86),
        (-.12, .06, .71, .64, -.12, 1.72, 4.29),
        (.14, -.03, .88, .55, .18, 3.72, 5.87),
        (-.34, .31, .31, .51, .56, 2.31, 5.51),
        (.42, -.35, .38, .59, -.62, .35, 2.92),
    ]
    for n, (cx, cy, rx, ry, tilt, a0, a1) in enumerate(machinery):
        z = (-.32 if n < 2 else .08 if n < 4 else .37)
        for side in range(3):
            rr = 1 + side*.026
            pts = ellipse_arc(rx*rr, ry*rr, z+side*.018, tilt, a0, a1, 72, cx, cy)
            line(p, pts, BRONZE if side == 0 else GOLD if side == 1 else PALE,
                 190 if side == 1 else 82, 5.3 if side == 0 else 1.5 if side == 1 else .65,
                 side == 1)
        for j in range(int(quality*(27 if n in (0, 2, 3) else 16))):
            a = a0 + (a1-a0)*(j+.35)/(int(quality*(27 if n in (0, 2, 3) else 16))+.5)
            if rng.random() < .25:
                continue
            points = ellipse_arc(rx, ry, z, tilt, a, a+.016, 2, cx, cy)
            v = points[0]
            w = (v[0]*.87+cx*.13, v[1]*.87+cy*.13, v[2]+.025)
            line(p, [v, w], GOLD, rng.randint(95, 190), 1.0)
            if j % 6 == 0:
                dot(p, *v, 1.45, PALE, 200, True)
    # Heavy interrupted annular frames. Near and far arcs overlap, with ribs
    # and dark backing to suggest assembled machinery rather than globe lines.
    frames = [(.77,.66,-.23,-.27,2.32,4.76),
              (.69,.75,.16,.31,-1.10,1.05),
              (.92,.64,.33,-.13,3.82,5.68),
              (.49,.82,.39,.56,1.12,3.44)]
    for n,(rx,ry,z,tilt,a0,a1) in enumerate(frames):
        outer = ellipse_arc(rx,ry,z,tilt,a0,a1,88)
        inner = ellipse_arc(rx-.034,ry-.044,z-.025,tilt,a0,a1,88)
        line(p,outer,BRONZE,184,8.0,True)
        line(p,outer,GOLD,195,1.6,True)
        line(p,inner,ORANGE,105,1.05)
        for j in range(42):
            a=a0+(a1-a0)*j/42
            if rng.random()<.18: continue
            v=ellipse_arc(rx,ry,z,tilt,a,a+.001,2)[0]
            w=ellipse_arc(rx-.045,ry-.055,z-.015,tilt,a,a+.001,2)[0]
            line(p,[v,w],PALE if j%9==0 else BRONZE,180 if j%9==0 else 100,.85)
            if j%7==0: dot(p,*v,1.8,PALE,210,True)
    # A tall open lattice on the left and a broad broken support on the right.
    for x0,y0,z0,w,h in [(-.54,-.33,.31,.19,.78),(.43,-.42,-.08,.21,.65),
                         (-.17,-.61,.10,.24,.30)]:
        for offset in (0,w):
            line(p,[(x0+offset,y0,z0),(x0+offset,y0+h,z0+.12)],
                 BRONZE,180,5.4)
            line(p,[(x0+offset,y0,z0),(x0+offset,y0+h,z0+.12)],
                 GOLD,150,1.15,True)
        for j in range(18):
            if j%5==0: continue
            yy=y0+h*j/18
            line(p,[(x0,yy,z0),(x0+w,yy+.012,z0+.035)],
                 GOLD if j%4 else PALE,105 if j%4 else 195,.7)
            if j%3==0:
                line(p,[(x0+w*.20,yy,z0+.012),(x0+w*.20,yy+h*.035,z0+.018)],
                     ORANGE,130,.8)
    # Segmented radial trusses connect distant frames to the central engine.
    for a in (-2.72,-2.04,-1.26,-.32,.49,1.33,2.35,3.53,4.79):
        r0=.19+rng.uniform(0,.08); r1=rng.uniform(.60,.96)
        v=(r0*math.cos(a),r0*math.sin(a),.38)
        m=(r1*.62*math.cos(a),r1*.62*math.sin(a),.19)
        w=(r1*math.cos(a),r1*math.sin(a),-.05)
        line(p,[v,m,w],BRONZE,170,5.2)
        line(p,[v,m,w],GOLD,115,1.15,True)
        dot(p,*m,2.0,PALE,190,True)
    # Offset structural bridge across the bright nucleus.
    for y in (-.16, -.11, -.055, .04, .105):
        line(p, [(-.61, y, .16), (-.17, y, .17), (.04, y-.025, .19),
                 (.36, y-.025, .22), (.59, y+.03, .25)],
             ORANGE if y < 0 else GOLD, 95 if y < 0 else 160, .9, y == .04)


def panels(p, rng, quality):
    # Translucent bronze plate fragments occlude the rear network in patches.
    for i in range(int(quality*105)):
        angle = rng.uniform(0, math.tau)
        radius = rng.uniform(.20, .91)
        x = math.cos(angle)*radius
        y = math.sin(angle)*radius*.91
        z = rng.uniform(-.37, .49)
        dx = rng.uniform(.025, .105)
        dy = rng.uniform(.012, .072)
        if i % 3 == 0:
            polygon = QPolygonF([proj(x,y,z), proj(x+dx,y-.004,z),
                                 proj(x+dx*.83,y+dy,z+.015), proj(x,y+dy,z+.012)])
            p.setPen(Qt.NoPen)
            p.setBrush(rgba((17, 11, 6), rng.randint(25, 78)))
            p.drawPolygon(polygon)
        line(p, [(x,y,z), (x+dx,y-.004,z), (x+dx*.83,y+dy,z+.015)],
             BRONZE if i%4 else GOLD, rng.randint(75, 170), .7)
        if i % 5 == 0:
            line(p, [(x+.006,y+dy*.45,z), (x+dx*.72,y+dy*.45,z)],
                 PALE, 110, .5)


def circuitry(p, rng, quality, foreground):
    # Networks live in several uneven spatial clusters instead of uniformly
    # coating a globe. Linked elbows and nodes have common destinations.
    clusters = [(-.58,-.13,.28,.35), (.43,-.29,.30,.33),
                (-.30,.48,.35,.27), (.42,.41,.24,.34), (.06,-.59,.29,.31)]
    count = int(quality*(1660 if foreground else 1340))
    for i in range(count):
        cx, cy, sx, sy = rng.choice(clusters)
        x = cx + rng.gauss(0,sx)
        y = cy + rng.gauss(0,sy)
        if x*x+y*y > 1.21:
            continue
        z = rng.uniform(.04,.63) if foreground else rng.uniform(-.66,.05)
        dx = rng.choice((-1,1))*rng.uniform(.013,.085)
        dy = rng.choice((-1,1))*rng.uniform(.008,.072)
        alpha = rng.randint(55,220) * (1 if foreground else .67)
        rgb = rng.choices((GOLD,PALE,ORANGE,BRONZE),(5,2,3,3))[0]
        line(p, [(x,y,z),(x+dx,y,z+dx*.27),(x+dx,y+dy,z+dx*.27)],
             rgb, alpha, rng.choice((.55,.7,1.0,1.4)), i%17==0)
        if i%11 == 0:
            dot(p,x+dx,y+dy,z, rng.uniform(.6,1.45), PALE, alpha, i%33==0)
    for i in range(int(quality*(165 if foreground else 95))):
        cx,cy,sx,sy = rng.choice(clusters)
        x,y = cx+rng.gauss(0,sx),cy+rng.gauss(0,sy)
        z = rng.uniform(.22,.74) if foreground else rng.uniform(-.76,-.11)
        dot(p,x,y,z,rng.uniform(.4,1.5),PALE if i%5==0 else ORANGE,
            rng.randint(80,235),i%18==0)


def nucleus(p, rng, quality):
    cx, cy = .055, -.018
    center = proj(cx,cy,.52)
    glow = QRadialGradient(center, R*.27)
    glow.setColorAt(0, rgba(PALE, 205))
    glow.setColorAt(.11, rgba(GOLD, 105))
    glow.setColorAt(.48, rgba(ORANGE, 26))
    glow.setColorAt(1, rgba(ORANGE, 0))
    p.setPen(Qt.NoPen); p.setBrush(glow); p.drawEllipse(center,R*.27,R*.27)
    for rx,ry,z,a0,a1,tilt in [(.11,.09,.54,0,math.tau,-.28),
                              (.18,.13,.49,-.75,2.69,.54),
                              (.24,.21,.36,.32,4.68,-.36),
                              (.30,.26,.29,1.42,5.28,.17)]:
        segments = int(quality*22)
        for j in range(segments):
            if rng.random()<.24:
                continue
            a=a0+(a1-a0)*j/segments
            b=a0+(a1-a0)*(j+.62)/segments
            line(p,ellipse_arc(rx,ry,z,tilt,a,b,8,cx,cy),
                 PALE if rx<.2 else GOLD,rng.randint(120,240),
                 2.3 if rx<.2 else 1.2, j%5==0)
    for i in range(int(quality*120)):
        a=rng.uniform(0,math.tau)
        r0=rng.uniform(.025,.11); r1=rng.uniform(.14,.40)
        line(p,[(cx+r0*math.cos(a),cy+r0*math.sin(a),.55),
                (cx+r1*math.cos(a),cy+r1*math.sin(a),.27)],
             PALE if i%7==0 else GOLD,rng.randint(30,155),.55,i%19==0)
    # Unequal energy tendrils produce strong local light without a flat halo.
    for a0,a1,r in [(-2.8,-.11,.49),(-1.91,.31,.35),(.84,2.29,.43)]:
        line(p,ellipse_arc(r,r*.55,.42,-.26,a0,a1,35,cx,cy),
             PALE,210,1.8,True)
    dot(p,cx,cy,.66,8.0,PALE,255,True)


def silhouette(p,rng,quality):
    # Pronounced but discontinuous protrusions, particularly at lower left.
    for i in range(int(quality*95)):
        a=rng.uniform(0,math.tau)
        radius=rng.uniform(.89,1.20)
        x,y=radius*math.cos(a),radius*math.sin(a)
        z=rng.uniform(-.4,.53)
        length=rng.uniform(.025,.12)
        points=[(x,y,z),(x+length*math.sin(a),y-length*math.cos(a),z+.03)]
        if i%3==0:
            points.append((points[-1][0]+length*.47,points[-1][1]+length*.2,z+.09))
        line(p,points,ORANGE if i%4 else GOLD,rng.randint(50,190),.75,i%12==0)


def render(layer,quality):
    rng=random.Random(SEED+layer*9173)
    img=QImage(SIZE,SIZE,QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p=QPainter(img);p.setRenderHint(QPainter.Antialiasing)
    if layer==0:
        circuitry(p,rng,quality*.55,False)
        panels(p,rng,quality*.45)
    elif layer==1:
        chassis(p,rng,quality)
        panels(p,rng,quality)
    elif layer==2:
        circuitry(p,rng,quality,True)
        silhouette(p,rng,quality)
    else:
        nucleus(p,rng,quality)
    p.end()
    return img


def main():
    QGuiApplication([])
    OUT.mkdir(parents=True,exist_ok=True)
    for preset,density in (("low",.52),("balanced",1),("high",1.38)):
        render(2,density).save(str(OUT/f"{preset}_circuit_overlay.png"))


if __name__=="__main__":
    main()
