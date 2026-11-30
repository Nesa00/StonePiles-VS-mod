winget install Gyan.FFmpeg
py utils/video-convert.py -i media/video/demo.mp4 -o media/video/demo.webp
py utils/video-convert.py -i media/video/demo1.mp4 -o media/video/demo1.webp

py utils/3d.sw.py

# for vintage story mod db
py utils/video-convert.py -i demo.mp4 -o demo.webp -t 3 






# ROCK_SOURCE_SHAPE = Path(r"D:\Vintagestory\assets\survival\shapes\item\stone.json")

# def main():
#     if not SHAPE_FILE.exists():
#         resolved_rock = find_rock_shape(VS_ASSETS_DIR, ROCK_SOURCE_SHAPE)
#         print(f"Using rock shape: {resolved_rock.as_posix()}")
#         build_initial_8_rock_shape(resolved_rock, SHAPE_FILE, PIECE_COUNT)
#         print(f"Created 8-rock starter shape -> {SHAPE_FILE.as_posix()}")

# def find_rock_shape(assets_dir: Path, preferred: Path) -> Path:
#     if preferred.exists():
#         return preferred

#     search_roots = [
#         assets_dir / "shapes/item/stone",
#         assets_dir / "shapes/item",
#         assets_dir / "shapes/block/stone",
#     ]
#     for root in search_roots:
#         if not root.exists():
#             continue
#         for candidate in sorted(root.rglob("*.json")):
#             name = candidate.stem.lower()
#             if "stone" in name or "rock" in name or "flint" in name or "pebble" in name:
#                 return candidate

#     raise FileNotFoundError(
#         f"Could not find a rock/stone shape under {assets_dir / 'shapes'}. "
#         f"Check the exact path inside D:\\Vintagestory\\assets\\survival\\shapes and set ROCK_SOURCE_SHAPE."
#     )





to much simetric:

LAYER_RECIPE = [
    {"model":"rock_1","pos":[2.8,0.05,3.45],"rot":[0,-71,0]},
    {"model":"rock_2","pos":[7.75,0,2.8],"rot":[0,18,0]},
    {"model":"rock_3","pos":[13.05,0.05,2.5],"rot":[0,-65,0]},
    {"model":"rock_4","pos":[12.9,0.05,7.85],"rot":[180,-0.76,180]},
    {"model":"rock_5","pos":[13.55,0.05,12.7],"rot":[180,-81,180]},
    {"model":"rock_6","pos":[8.4,0.05,12.9],"rot":[0,-73,0]},
    {"model":"rock_7","pos":[3.35,0.05,13],"rot":[-1.02,18,0.36]},
    {"model":"rock_8","pos":[2.95,0.05,8.3],"rot":[180,-10.98,180]},
]