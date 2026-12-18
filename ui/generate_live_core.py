"""Batch existing spatial geometry into three independently movable volumes."""
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

try:
    from .generate_holographic_core_v4 import build
except ImportError:
    from generate_holographic_core_v4 import build

DEST = Path(__file__).resolve().parent/"qml/prototypes/live_instances"


def partition(density=1):
    layers = {f"{layer}_{kind}": [] for layer in ("shell","inner","reactor") for kind in ("circuits","plates")}
    for material, entries in build(density).items():
        for entry in entries:
            x,y,z = map(float,entry["position"].split())
            radius = math.sqrt(x*x+y*y+z*z)
            layer = "reactor" if radius<44 else "inner" if radius<119 else "shell"
            kind = "plates" if material=="plates" else "circuits"
            item = dict(entry)
            material_id = {"bronze":0,"gold":1,"orange":2,"pale":3,"plates":4}[material]
            # Phase follows spatial position, so adjacent paths share traveling waves.
            item["custom"] = f"{material_id} {radius/160:.6f} {(x+y+z)/160:.6f} 0"
            layers[f"{layer}_{kind}"].append(item)
    return layers


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    counts={}
    for preset,density in (("low",.52),("balanced",1),("high",1.38)):
        layers=partition(density)
        counts[preset]={name:len(entries) for name,entries in layers.items()}
        for name,entries in layers.items():
            table=ET.Element("InstanceTable")
            for entry in entries: ET.SubElement(table,"Instance",entry)
            ET.indent(table)
            ET.ElementTree(table).write(DEST/f"{preset}_{name}.xml",encoding="utf-8",xml_declaration=True)
    (DEST/"manifest.json").write_text(json.dumps(counts,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(counts,indent=2))


if __name__=="__main__":main()
