"""Build isometric game assets from generator scripts.

Usage (with the pip 'bpy' module or Blender's own Python):

    python tools/blender/build_asset.py                       # every asset in assets.json
    python tools/blender/build_asset.py brick_building_a       # selected assets
    python tools/blender/build_asset.py --list

    blender -b -P tools/blender/build_asset.py -- brick_building_a

Output goes to game/assets/<category>/<name>/ (see iso/render.py for the channels).
"""
import argparse
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from iso import render  # noqa: E402


def load_catalog():
    with open(os.path.join(HERE, "assets.json")) as f:
        return json.load(f)


def build_one(name, spec, beauty=False):
    t0 = time.time()
    render.reset_scene()
    gen = importlib.import_module("assets." + spec["generator"])
    meta = gen.build(spec.get("params", {}))
    meta["name"] = name
    out = os.path.join(ROOT, "game", "assets", spec["category"], name)
    render.render_asset(out, meta, casts_shadow=spec.get("casts_shadow", True))
    if beauty:
        render.render_beauty(os.path.join(ROOT, "docs", "renders", f"{name}_beauty.png"))
    print(f"[iso] {name}: {meta['size_px'][0]}x{meta['size_px'][1]} px, "
          f"{time.time() - t0:.0f}s -> {os.path.relpath(out, ROOT)}", flush=True)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--beauty", action="store_true", help="also render a lit Cycles reference")
    args = ap.parse_args(argv)
    catalog = load_catalog()
    if args.list:
        for k, v in catalog.items():
            print(f"{k:28s} {v['generator']}")
        return
    for name in args.names or list(catalog):
        build_one(name, catalog[name], args.beauty)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(argv)
