"""Generate original, deterministic projected 3D circuitry for the V3 core.

Run: .venv/Scripts/python.exe ui/generate_holographic_core.py
The transparent PNG layers are deliberately static; QML only transforms them.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter, QPen


SIZE = 1200
CENTER = SIZE / 2
RADIUS = 470
SEED = 318241
DEST = Path(__file__).resolve().parent / "qml" / "assets" / "v3"
PALETTE = [(255, 171, 28), (255, 203, 66), (242, 122, 18), (159, 77, 14)]


def project(p):
    x, y, z = p
    perspective = 2.8 / (2.8 - z * .34)
    return QPointF(CENTER + x * RADIUS * perspective,
                   CENTER + y * RADIUS * perspective)


def point_on_sphere(rng, radius):
    z = rng.uniform(-1, 1)
    a = rng.uniform(0, math.tau)
    d = math.sqrt(1 - z*z) * radius
    return d*math.cos(a), d*math.sin(a), z*radius


def color(rgb, alpha):
    return QColor(*rgb, max(0, min(255, int(alpha))))


def draw_path(painter, points, rgb, strength, width):
    if len(points) < 2:
        return
    for extra, opacity in ((5.0, .08), (2.2, .17), (0, 1)):
        painter.setPen(QPen(color(rgb, strength*opacity), width+extra,
                            Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for start, end in zip(points, points[1:]):
            painter.drawLine(project(start), project(end))


def arc_points(radius, z, start, extent, tilt, count=13):
    points = []
    for i in range(count):
        a = start + extent*i/(count-1)
        x, y = radius*math.cos(a), radius*math.sin(a)
        points.append((x, y*math.cos(tilt)-z*math.sin(tilt),
                       y*math.sin(tilt)+z*math.cos(tilt)))
    return points


def generate_layer(layer, density):
    rng = random.Random(SEED + layer*7919)
    image = QImage(SIZE, SIZE, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    # Each layer mixes front and rear hemisphere geometry. These are 3D points,
    # projected with perspective, then batched into one transparent texture.
    for i in range(int(density * (2250 if layer == 2 else 1650))):
        radius = rng.uniform(.14, .99) if layer < 2 else rng.uniform(.73, 1.04)
        x, y, z = point_on_sphere(rng, radius)
        rgb = rng.choices(PALETTE, [5, 3, 3, 2])[0]
        alpha = rng.randint(95, 255) * (.72 if z < 0 else 1)
        width = rng.choice([.55, .75, 1.05, 1.4])
        kind = rng.randrange(6)
        if kind < 3:
            # Local tangent paths, with ninety-degree turns and disconnected ends.
            scale = rng.uniform(.012, .105)
            dx, dy = rng.uniform(-1, 1)*scale, rng.uniform(-1, 1)*scale
            points = [(x, y, z), (x+dx, y+dy*.28, z+dy*.22)]
            if rng.random() < .7:
                points.append((x+dx+dy*.24, y+dy*.28+dx*.7, z+dy*.22))
            if rng.random() < .32:
                points.append((points[-1][0]+dx*.55, points[-1][1], points[-1][2]+dy*.3))
            draw_path(painter, points, rgb, alpha, width)
        elif kind == 3:
            angle = math.atan2(y, x)
            extent = rng.uniform(.018, .16)*rng.choice([-1, 1])
            draw_path(painter, arc_points(radius, z*.13, angle, extent,
                                          rng.uniform(-1.2, 1.2), 5), rgb, alpha, width)
        elif kind == 4:
            # Short radial spokes link inner networks to the shell.
            inner = rng.uniform(.52, .94)
            draw_path(painter, [(x*inner, y*inner, z*inner), (x, y, z)],
                      rgb, alpha*.75, width)
        else:
            p = project((x, y, z))
            painter.setPen(Qt.NoPen)
            painter.setBrush(color(rgb, alpha))
            size = rng.uniform(.5, 2.8)
            painter.drawEllipse(p, size, size)
    # Larger interrupted mechanical orbits give the center a constructed shape.
    for i in range(int(density * (420 if layer == 1 else 220))):
        radius = rng.uniform(.16, .75) if layer == 1 else rng.uniform(.52, 1.08)
        start = rng.uniform(0, math.tau)
        extent = rng.uniform(.025, .30)
        z = rng.uniform(-.43, .43)
        tilt = rng.uniform(-1.5, 1.5)
        draw_path(painter, arc_points(radius, z, start, extent, tilt),
                  rng.choice(PALETTE), rng.randint(65, 200), rng.uniform(.55, 1.6))
    if layer == 0:
        for i in range(100):
            radius = rng.uniform(.05, .28)
            draw_path(painter, arc_points(radius, rng.uniform(-.12, .12),
                                          rng.uniform(0, math.tau), rng.uniform(.05, .35),
                                          rng.uniform(-1.4, 1.4)),
                      PALETTE[i % 3], rng.randint(110, 240), rng.uniform(.8, 2.2))
        # A bright, off-axis inner machine, intentionally broken into pieces.
        for i in range(int(density * 300)):
            a = rng.uniform(-.9, 1.3)
            radius = rng.uniform(.08, .44)
            z = rng.uniform(-.25, .28)
            draw_path(painter, arc_points(radius, z, a, rng.uniform(.025, .22),
                                          rng.uniform(-1.1, .9), 7),
                      (255, 211, 77), rng.randint(110, 255), rng.uniform(.7, 2.1))
    if layer == 2:
        # The reference has protruding disconnected structures and a broken outline.
        for i in range(int(density * 240)):
            a = rng.uniform(0, math.tau)
            radius = rng.uniform(.88, 1.15)
            z = rng.uniform(-.35, .48)
            extent = rng.uniform(.01, .12)
            draw_path(painter, arc_points(radius, z, a, extent,
                                          rng.uniform(-1.3, 1.3), 5),
                      rng.choice(PALETTE), rng.randint(75, 230), rng.uniform(.6, 1.5))
    painter.end()
    return image


def main():
    QGuiApplication([])
    DEST.mkdir(parents=True, exist_ok=True)
    for quality, density in (("low", .42), ("balanced", 1.0), ("high", 1.55)):
        for layer in range(3):
            original = generate_layer(layer, density)
            target = DEST / f"{quality}_idle_{layer}.png"
            if not original.save(str(target)):
                raise RuntimeError(f"Could not save {target}")
            print(target.relative_to(DEST.parent.parent.parent))
            for state, tint, strength in (("thinking", QColor(160, 55, 25), .58),
                                          ("speaking", QColor(230, 20, 48), .91),
                                          ("approval", QColor(255, 91, 27), .72)):
                variant = original.copy()
                painter = QPainter(variant)
                painter.setCompositionMode(QPainter.CompositionMode_SourceAtop)
                tint.setAlphaF(strength)
                painter.fillRect(variant.rect(), tint)
                painter.end()
                variant.save(str(DEST / f"{quality}_{state}_{layer}.png"))


if __name__ == "__main__":
    main()
