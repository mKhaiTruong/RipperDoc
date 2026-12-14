"""Generic cyberware build: params.json -> glb (+ meta.json stats, optional render check).

  blender -b --factory-startup --python assets-pipeline/blender/build_cyberware.py -- \
      assets-pipeline/cyberware/<id>/params.json [--render] [--out path.glb] [--no-meta]

--out      write the glb elsewhere (default: params export.glb, repo-relative)
--render   Cycles-CPU renders + ref comparisons -> assets-pipeline/renders/<id>/
--no-meta  do not touch <params dir>/meta.json (use for experiments / scratch builds)
Prints one line "CYBERWARE_STATS {json}".
"""
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import parts_lib as pl  # noqa: E402


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--out")]
    if not pos:
        raise SystemExit("usage: ... build_cyberware.py -- <params.json> [--render] [--out x.glb] [--no-meta]")
    params_path = os.path.abspath(pos[0])
    with open(params_path, encoding="utf-8") as fh:
        P = json.load(fh)
    out = os.path.abspath(args[args.index("--out") + 1]) if "--out" in args else os.path.join(REPO, P["export"]["glb"])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    b = pl.Build(P)
    pl.build_parts(b)
    pl.finalize(b)
    pl.export_glb(b, out)
    stats = pl.glb_stats(out)
    stats["bbox_gltf"] = {"x": round(b.hi.x - b.lo.x, 4), "y": round(b.hi.z - b.lo.z, 4),
                          "z": round(b.hi.y - b.lo.y, 4)}
    print("CYBERWARE_STATS", json.dumps(stats))

    render_dir = os.path.join(REPO, "assets-pipeline", "renders", P["id"])
    renders = pl.render_check(b, render_dir, REPO) if "--render" in args else None

    if "--no-meta" in args:
        return
    meta_path = os.path.join(os.path.dirname(params_path), "meta.json")
    meta = {}
    if os.path.isfile(meta_path):
        with open(meta_path, encoding="utf-8") as fh:
            meta = json.load(fh)
    rel = lambda p: os.path.relpath(p, REPO).replace("\\", "/")  # noqa: E731
    meta.update({"id": P["id"], "name": P["name"], "organ": P["organ"], "version": P["version"],
                 "glb": rel(out), "script": "assets-pipeline/blender/build_cyberware.py",
                 "params_file": rel(params_path), "stats": stats})
    meta.setdefault("rig", {})["nodes"] = [nd.name for nd in b.nodes]
    dof = b.extra_dof()
    if dof:
        # extra hinge axes per node (applied before the node's own curl about local +X in glTF).
        # glTF local axis = design local axis rotated 180 deg about Z, then Z-up -> Y-up.
        r = lambda v: [round(x, 5) + 0.0 for x in v]  # noqa: E731
        meta["rig"]["curl_axis_gltf"] = [1, 0, 0]
        rng = P.get("lab", {}).get("joint_range_deg", {})
        meta["rig"]["dof"] = [{"joint": j, "node": n, "axis_design_local": r(a),
                               "axis_gltf_local": r((-a.x, a.z, a.y)), "range_deg": rng.get(j)}
                              for j, n, a in dof]
    else:
        meta["rig"].pop("dof", None)
    # design numbers live only in params.json (no duplicate summary that could drift)
    meta["params"] = {"units": "mm before export; export scale = %.6f" % b.scale, "file": rel(params_path)}
    if renders is not None:
        meta["renders"] = renders
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")


main()
