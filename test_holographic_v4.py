import math
import unittest

from PySide6.QtGui import QQuaternion, QVector3D
from ui.generate_holographic_core_v4 import Geometry, build, source


class V4GeometryTests(unittest.TestCase):
    def test_segments_reconstruct_endpoints_in_three_dimensions(self):
        geometry = Geometry()
        start, end = (-.3,.4,-.5), (.6,-.2,.7)
        geometry.line(None, [start,end])
        entry = geometry.groups["gold"][0]
        vector = lambda key: QVector3D(*map(float,entry[key].split()))
        center, scale = vector("position"), vector("scale")
        offset = QQuaternion.fromEulerAngles(*vector("eulerRotation").toTuple()).rotatedVector(QVector3D(scale.x()*50,0,0))
        self.assertLess((center-offset-geometry.point(start)).length(), .001)
        self.assertLess((center+offset-geometry.point(end)).length(), .001)

    def test_seeded_compilation_preserves_original_generator(self):
        original_line, original_dot = source.line, source.dot
        first = build(.1)
        self.assertIs(source.line, original_line)
        self.assertIs(source.dot, original_dot)
        self.assertEqual(first,build(.1))
        for entries in first.values():
            self.assertTrue(entries)
            for entry in entries:
                self.assertTrue(all(math.isfinite(float(v)) for key in ("position","eulerRotation","scale") for v in entry[key].split()))
                self.assertTrue(all(float(v)>0 for v in entry["scale"].split()))


if __name__ == "__main__":
    unittest.main()
