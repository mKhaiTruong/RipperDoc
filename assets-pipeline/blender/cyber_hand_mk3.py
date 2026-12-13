"""RD-H3 "Hexline Grip" -- thin wrapper (kept for old commands/docs).

All design numbers now live in assets-pipeline/cyberware/rd-h3/params.json and the geometry code
in parts_lib.py. This is the same as:
  blender -b --factory-startup --python assets-pipeline/blender/build_cyberware.py -- \
      assets-pipeline/cyberware/rd-h3/params.json [--render]
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PARAMS = os.path.join(HERE, "..", "cyberware", "rd-h3", "params.json")
extra = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sys.argv = [sys.argv[0], "--", os.path.abspath(PARAMS)] + extra
runpy.run_path(os.path.join(HERE, "build_cyberware.py"), run_name="__main__")
