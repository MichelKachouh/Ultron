"""Create state and quality variants from the original transparent volume art."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QImage, QPainter

ASSETS = Path(__file__).resolve().parent / "qml" / "assets" / "v31"
SIZES = {"low": 600, "balanced": 900, "high": 1254}
TINTS = {
    "thinking": (QColor(147, 99, 105), .82, QPainter.CompositionMode_Multiply),
    "speaking": (QColor(255, 82, 122), 1.0, QPainter.CompositionMode_Multiply),
    "muted": (QColor(130, 137, 146), .72, QPainter.CompositionMode_SourceAtop),
    "approval": (QColor(255, 139, 79), .88, QPainter.CompositionMode_Multiply),
}


def main():
    QGuiApplication([])
    source = QImage(str(ASSETS / "volumetric_master.png"))
    if source.isNull() or not source.hasAlphaChannel():
        raise RuntimeError("Missing transparent volumetric_master.png")
    for preset, side in SIZES.items():
        base = source.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if not base.save(str(ASSETS / f"orb_{preset}_idle.png")):
            raise RuntimeError("Could not save idle asset")
        for state, (tint, alpha, mode) in TINTS.items():
            variant = base.copy()
            if state == "muted":
                # Preserve each pixel's brightness and transparency while
                # removing its amber hue; a flat gray wash loses depth.
                for y in range(variant.height()):
                    for x in range(variant.width()):
                        original = base.pixelColor(x, y)
                        if original.alpha() == 0:
                            continue
                        light = int(.24*original.red() + .67*original.green() + .09*original.blue())
                        variant.setPixelColor(x, y, QColor(light, light, light, original.alpha()))
            else:
                painter = QPainter(variant)
                painter.setCompositionMode(mode)
                tint.setAlphaF(alpha)
                painter.fillRect(variant.rect(), tint)
                painter.setCompositionMode(QPainter.CompositionMode_DestinationIn)
                painter.drawImage(0, 0, base)
                painter.end()
            variant.save(str(ASSETS / f"orb_{preset}_{state}.png"))


if __name__ == "__main__":
    main()
