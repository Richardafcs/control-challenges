"""Transcode the MIT Menagerie geometry into the camera's local axes.

Only needed when updating the packed asset. The source arrays are visual
parts. Contact and mass still come from the independent MuJoCo model.
"""

import sys
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation


def build(src, dst):
    doc = ET.parse(Path(__file__).resolve().parents[1] / "assets/piper.xml")
    files = {Path(e.get("file")).stem: e.get("file") for e in doc.findall("asset/mesh")}
    out = {}
    for i, b in enumerate(doc.findall(".//worldbody//body"), 1):
        for g in b.findall("geom[@class='visual']"):
            key = g.get("mesh")
            path = src / files[key]
            mat = g.get("material")
            if path.suffix == ".stl":
                obj = trimesh.load(path, force="mesh")
                obj = trimesh.graph.smooth_shade(obj, angle=np.deg2rad(37))
            else:
                obj = trimesh.load(
                    path, force="mesh", process=False, maintain_order=False, skip_materials=True
                )
            q = np.fromstring(g.get("quat", "1 0 0 0"), sep=" ")
            rot = Rotation.from_quat(np.roll(q, -1)).as_matrix()
            pos = obj.vertices @ rot.T
            n = obj.vertex_normals @ rot.T
            if g.get("pos"):
                pos += np.fromstring(g.get("pos"), sep=" ")
            ix = f"{i}.{key}.{mat}"
            out[ix + ".v"] = np.column_stack((pos, n)).astype("<f4")
            out[ix + ".f"] = np.asarray(obj.faces, "<u4")
    if len(out) != 154:
        raise ValueError("PiPER source changed")
    np.savez_compressed(dst, **out)
    print("Parts", len(out) // 2, "faces", sum(len(a) for k, a in out.items() if k.endswith(".f")))


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
