"""Write Godot import settings (.import files) for every asset texture.

Colour-like channels are stored GPU-compressed (BC7) with mipmaps, which cuts video
memory to about a quarter and keeps zoomed-out sprites smooth. Data channels must
stay exact: height (16 bit split over two bytes) and material (window ids) are
stored lossless without mipmaps, otherwise heights and window ids would be garbled.

Godot keeps these settings and fills in the rest on the next import.

    python tools/godot/import_settings.py            # all assets
"""
import glob
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GAME = os.path.join(ROOT, "game")

EXACT = {"height.png", "material.png"}

TEMPLATE = """[remap]

importer="texture"
type="CompressedTexture2D"

[deps]

source_file="{src}"

[params]

compress/mode={mode}
compress/high_quality={hq}
compress/lossy_quality=0.7
compress/hdr_compression=1
compress/normal_map=2
compress/channel_pack=0
mipmaps/generate={mips}
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/fix_alpha_border={fix}
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
"""


def main():
    n = 0
    for png in sorted(glob.glob(os.path.join(GAME, "assets", "**", "*.png"), recursive=True)):
        name = os.path.basename(png)
        exact = name in EXACT
        res = "res://" + os.path.relpath(png, GAME).replace(os.sep, "/")
        text = TEMPLATE.format(src=res, mode=0 if exact else 2, hq="false" if exact else "true",
                               mips="false" if exact else "true",
                               fix="false" if exact else "true")
        path = png + ".import"
        if os.path.exists(path):
            with open(path) as f:
                old = f.read()
            if "[params]" in old and old.split("[params]")[1] == text.split("[params]")[1]:
                continue
            if "path=" in old:
                # Godot already imported it: keep its remap/uid, only replace the params
                text = old.split("[params]")[0] + "[params]" + text.split("[params]")[1]
        with open(path, "w") as f:
            f.write(text)
        n += 1
    print(f"wrote {n} .import files")


if __name__ == "__main__":
    main()
