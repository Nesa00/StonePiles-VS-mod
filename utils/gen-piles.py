import copy
import json
import math
import re
from pathlib import Path

# --- Paste your new 8-rock recipe here ---
LAYER_RECIPE = [
    {"model":"rock_1","pos":[5.6,0,2.55],"rot":[180,-10,180]},
    {"model":"rock_2","pos":[7.8,0,7.2],"rot":[0,-83.17,0]},
    {"model":"rock_3","pos":[12.1,0.05,2.9],"rot":[180,14,180]},
    {"model":"rock_4","pos":[12.9,0.05,7.55],"rot":[180,-0.76,180]},
    {"model":"rock_5","pos":[13.35,0.05,12.75],"rot":[180,-81,180]},
    {"model":"rock_6","pos":[8.15,0.05,12.85],"rot":[0,-73,0]},
    {"model":"rock_7","pos":[3.25,0.05,13],"rot":[-1.02,18,0.36]},
    {"model":"rock_8","pos":[2.85,0,7.6],"rot":[0,73.98,0]}
]

# --- Multi-layer stacking settings ---
LAYERS = 8                  # 8 layers * 8 rocks = 64 total
LAYER_ROT_STEP = 90.0       # +90 deg rotation per layer around block center (8, y, 8)
LAYER_STEP_Y = 2.0          # Exact height per layer in voxels (8 * 2.0 = 16.0v full block)
MIN_UP_SOLID_HEIGHT = 14.0  # Enable stacking another pile on top once pile reaches this height

VS_ASSETS_DIR = Path("D:/Vintagestory/assets/survival")
ROCK_SHAPE_PATH = VS_ASSETS_DIR / "shapes/item/stone.json"

TARGET_ITEMS = [
    "itemtypes/resource/stone.json",
]
AUTO_INCLUDE_CORALS = True

OUT_MOD_ID = "stonepiles"
OUT_SHAPE_NAME = "stone-pile"
OUT_PATCH_FILENAME = "stone-piles.json"
OUT_SHAPES_DIR = Path(f"assets/{OUT_MOD_ID}/shapes/item")
OUT_PATCHES_DIR = Path(f"assets/{OUT_MOD_ID}/patches")


def load_vs_json(path: Path):
    raw = path.read_text(encoding="utf-8-sig")

    def _sq_to_dq(inner: str) -> str:
        converted = re.sub(
            r'\\(.)|"',
            lambda m: (
                "'" if m.group(1) == "'"
                else f"\\{m.group(1)}" if m.group(1) is not None
                else '\\"'
            ),
            inner,
        )
        return f'"{converted}"'

    token_re = re.compile(
        r'(?P<dstr>"(?:\\.|[^"\\])*")'
        r"|(?P<sstr>'(?:\\.|[^'\\])*')"
        r"|(?P<lcom>//[^\r\n]*)"
        r"|(?P<bcom>/\*[\s\S]*?\*/)"
        r"|(?P<ldot>(?<![A-Za-z0-9_.])[+-]?\.\d+(?:[eE][+-]?\d+)?)"
        r"|(?P<tdot>(?<![A-Za-z0-9_.])-?\d+\.(?=\s*[,}\]]))"
        r"|(?P<lplus>(?<![A-Za-z0-9_.])\+\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)"
    )

    def _replace_token(m: re.Match) -> str:
        kind = m.lastgroup
        if kind == "dstr":
            return m.group(0)
        if kind == "sstr":
            return _sq_to_dq(m.group(0)[1:-1])
        if kind == "lcom":
            return ""
        if kind == "bcom":
            return re.sub(r"[^\r\n]", "", m.group(0))
        if kind == "ldot":
            val = m.group(0).lstrip("+")
            return f"-0.{val[2:]}" if val.startswith("-.") else f"0.{val[1:]}"
        if kind == "tdot":
            return f"{m.group(0)}0"
        if kind == "lplus":
            return m.group(0)[1:]
        return m.group(0)

    text = token_re.sub(_replace_token, raw)
    text = re.sub(
        r'("(?:\\.|[^"\\])*")|([{,]\s*)([A-Za-z_$][A-Za-z0-9_$-]*)(\s*:)',
        lambda m: m.group(1) if m.group(1) is not None else f'{m.group(2)}"{m.group(3)}"{m.group(4)}',
        text,
    )
    text = re.sub(
        r'("(?:\\.|[^"\\])*")|,\s*(?=[}\]])',
        lambda m: m.group(1) if m.group(1) is not None else "",
        text,
    )
    return json.loads(text, strict=False)


def add_game_domain(asset_path: str) -> str:
    cleaned = asset_path.replace("\\", "/")
    return cleaned if ":" in cleaned else f"game:{cleaned}"


def _mat_mul(a, b):
    return [
        [sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)]
        for i in range(4)
    ]


def _mat_translate(dx, dy, dz):
    return [
        [1.0, 0.0, 0.0, dx],
        [0.0, 1.0, 0.0, dy],
        [0.0, 0.0, 1.0, dz],
        [0.0, 0.0, 0.0, 1.0],
    ]


def _mat_rotate_xyz(rx_deg, ry_deg, rz_deg):
    rx, ry, rz = math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    mx = [[1.0, 0.0, 0.0, 0.0], [0.0, cx, -sx, 0.0], [0.0, sx, cx, 0.0], [0.0, 0.0, 0.0, 1.0]]
    my = [[cy, 0.0, sy, 0.0], [0.0, 1.0, 0.0, 0.0], [-sy, 0.0, cy, 0.0], [0.0, 0.0, 0.0, 1.0]]
    mz = [[cz, -sz, 0.0, 0.0], [sz, cz, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
    return _mat_mul(mx, _mat_mul(my, mz))


def _decompose_xyz(m):
    sy = max(-1.0, min(1.0, m[0][2]))
    ry = math.asin(sy)
    cy = math.cos(ry)

    if abs(cy) > 1e-6:
        rx = math.atan2(-m[1][2], m[2][2])
        rz = math.atan2(-m[0][1], m[0][0])
    else:
        rx = math.atan2(m[2][1], m[1][1])
        rz = 0.0

    return (
        round(math.degrees(rx), 3),
        round(math.degrees(ry), 3),
        round(math.degrees(rz), 3),
    )


def _transform_pt(m, x, y, z):
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def rotate_pose_around_block_center(pos, rot, yaw_deg):
    px, py, pz = pos
    rx, ry, rz = rot

    r_layer = _mat_rotate_xyz(0.0, yaw_deg, 0.0)
    dx, _, dz = _transform_pt(r_layer, px - 8.0, 0.0, pz - 8.0)
    new_pos = [round(8.0 + dx, 3), round(py, 3), round(8.0 + dz, 3)]

    r_rock = _mat_rotate_xyz(rx, ry, rz)
    new_rot = list(_decompose_xyz(_mat_mul(r_layer, r_rock)))
    return new_pos, new_rot


def collect_rotated_points(elements, parent_mat=None):
    if parent_mat is None:
        parent_mat = _mat_translate(0.0, 0.0, 0.0)

    pts = []
    for el in elements:
        ef = el.get("from", [0.0, 0.0, 0.0])
        et = el.get("to", [0.0, 0.0, 0.0])
        origin = el.get("rotationOrigin", [0.0, 0.0, 0.0])
        rx = float(el.get("rotationX", 0.0))
        ry = float(el.get("rotationY", 0.0))
        rz = float(el.get("rotationZ", 0.0))

        rot_mat = _mat_mul(
            _mat_translate(origin[0], origin[1], origin[2]),
            _mat_mul(_mat_rotate_xyz(rx, ry, rz), _mat_translate(-origin[0], -origin[1], -origin[2])),
        )
        el_mat = _mat_mul(parent_mat, rot_mat)

        has_size = any(abs(et[i] - ef[i]) > 1e-6 for i in range(3))
        faces = el.get("faces", {})
        has_visible_face = any(f.get("enabled", True) for f in faces.values())

        if has_size and has_visible_face:
            for x in (ef[0], et[0]):
                for y in (ef[1], et[1]):
                    for z in (ef[2], et[2]):
                        pts.append(_transform_pt(el_mat, x, y, z))

        if "children" in el:
            child_mat = _mat_mul(el_mat, _mat_translate(ef[0], ef[1], ef[2]))
            pts.extend(collect_rotated_points(el["children"], child_mat))

    return pts


def flatten_elements(elements, offset=(0.0, 0.0, 0.0)):
    flat = []
    for el in elements:
        ox, oy, oz = offset
        ef = el.get("from", [0.0, 0.0, 0.0])
        et = el.get("to", [0.0, 0.0, 0.0])
        abs_from = [ef[0] + ox, ef[1] + oy, ef[2] + oz]
        abs_to = [et[0] + ox, et[1] + oy, et[2] + oz]

        has_size = any(abs(abs_to[i] - abs_from[i]) > 1e-6 for i in range(3))
        faces = el.get("faces", {})
        has_visible_face = any(f.get("enabled", True) for f in faces.values())

        if has_size and has_visible_face:
            box = copy.deepcopy(el)
            box.pop("children", None)
            box.pop("renderPass", None)
            box["from"] = abs_from
            box["to"] = abs_to
            flat.append(box)

        if "children" in el:
            flat.extend(flatten_elements(el["children"], tuple(abs_from)))
    return flat


def detect_item_texture_key(item_data: dict) -> tuple[str, str]:
    if isinstance(item_data.get("textures"), dict) and item_data["textures"]:
        key = next(iter(item_data["textures"].keys()))
        val = item_data["textures"][key]
        base = val.get("base") if isinstance(val, dict) else None
        return key, add_game_domain(base) if base else "game:block/stone/rock/granite1"

    tbt = item_data.get("texturesByType")
    if isinstance(tbt, dict) and tbt:
        first_tex_dict = tbt.get("*") or next(iter(tbt.values()))
        if isinstance(first_tex_dict, dict) and first_tex_dict:
            key = next(iter(first_tex_dict.keys()))
            val = first_tex_dict[key]
            base = val.get("base") if isinstance(val, dict) else None
            return key, add_game_domain(base) if base else "game:block/stone/rock/granite1"

    return "rock", "game:block/stone/rock/granite1"


def merge_ground_storable(behaviors: list | None, props: dict) -> list:
    result = []
    replaced = False
    for b in behaviors or []:
        if isinstance(b, dict) and b.get("name") == "GroundStorable":
            result.append({"name": "GroundStorable", "properties": props})
            replaced = True
        else:
            result.append(copy.deepcopy(b))
    if not replaced:
        result.append({"name": "GroundStorable", "properties": props})
    return result


def build_rock_anchor(piece_idx: int, pos, rot, flat_boxes, cx, base_y, cz, tex_key: str):
    px, py, pz = pos
    rx, ry, rz = rot

    children = []
    for b_idx, box in enumerate(flat_boxes):
        clone = copy.deepcopy(box)
        clone["name"] = f"r{piece_idx}_{box.get('name', f'rock_{b_idx}')}"
        clone["from"] = [
            round(box["from"][0] - cx, 3),
            round(box["from"][1] - base_y, 3),
            round(box["from"][2] - cz, 3),
        ]
        clone["to"] = [
            round(box["to"][0] - cx, 3),
            round(box["to"][1] - base_y, 3),
            round(box["to"][2] - cz, 3),
        ]
        for face in clone.get("faces", {}).values():
            if face.get("enabled", True):
                face["texture"] = f"#{tex_key}"
        children.append(clone)

    anchor = {
        "name": f"r{piece_idx}_anchor",
        "from": [px, py, pz],
        "to": [px, py, pz],
        "rotationOrigin": [px, py, pz],
        "children": children,
    }
    if abs(rx) > 1e-4:
        anchor["rotationX"] = rx
    if abs(ry) > 1e-4:
        anchor["rotationY"] = ry
    if abs(rz) > 1e-4:
        anchor["rotationZ"] = rz
    return anchor


def write_pile_shape(shape_name: str, src: dict, flat_boxes: list, cx: float, base_y: float, cz: float,
                     base_min_y: float, tex_key: str, fallback_tex: str) -> tuple[Path, int, float]:
    elements = []
    piece_idx = 0
    for layer_idx in range(LAYERS):
        yaw = (layer_idx * LAYER_ROT_STEP) % 360.0
        y_offset = layer_idx * LAYER_STEP_Y

        for entry in LAYER_RECIPE:
            piece_idx += 1
            rot_pos, rot_angles = rotate_pose_around_block_center(entry["pos"], entry["rot"], yaw)
            rot_pos[1] = round((rot_pos[1] - base_min_y) + y_offset, 3)

            elements.append(
                build_rock_anchor(piece_idx, rot_pos, rot_angles, flat_boxes, cx, base_y, cz, tex_key)
            )

    all_pts = collect_rotated_points(elements)
    total_height = round(max(p[1] for p in all_pts) - min(p[1] for p in all_pts), 3)
    safe_fallback = re.sub(r"\{[^}]+\}", "granite", fallback_tex)

    OUT_SHAPES_DIR.mkdir(parents=True, exist_ok=True)
    shape_out = OUT_SHAPES_DIR / f"{shape_name}.json"
    shape_out.write_text(
        json.dumps(
            {
                "editor": {"allAngles": True, "singleTexture": False},
                "textureWidth": src.get("textureWidth", 16),
                "textureHeight": src.get("textureHeight", 16),
                "textures": {tex_key: safe_fallback},
                "elements": elements,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return shape_out, len(elements), total_height


def build_patch_ops_for_item(rel_path: str, item_data: dict, shape_name: str,
                             total_pieces: int, total_height: float, elems_per_rock: int) -> list:
    per_layer = len(LAYER_RECIPE)
    step_y2 = round(min(1.0, LAYER_STEP_Y / 16.0), 4)
    cb_scale = round(1.0 / per_layer, 5)

    props = {
        "layout": "Stacking",
        "ctrlKey": False,
        "stackingModel": f"{OUT_MOD_ID}:item/{shape_name}",
        "upSolid": total_height >= MIN_UP_SOLID_HEIGHT,
        "modelItemsToStackSizeRatio": float(elems_per_rock),
        "stackingCapacity": total_pieces,
        "transferQuantity": 1,
        "bulkTransferQuantity": per_layer,
        "collisionBox": {"x1": 0, "y1": 0, "z1": 0, "x2": 1, "y2": step_y2, "z2": 1},
        "cbScaleYByLayer": cb_scale,
    }

    patch_ops = []
    if "behaviorsByType" in item_data:
        for key, existing in item_data["behaviorsByType"].items():
            patch_ops.append({
                "file": f"game:{rel_path}",
                "op": "replace",
                "path": f"/behaviorsByType/{key}",
                "value": merge_ground_storable(existing, props),
            })
    elif "behaviors" in item_data:
        patch_ops.append({
            "file": f"game:{rel_path}",
            "op": "replace",
            "path": "/behaviors",
            "value": merge_ground_storable(item_data.get("behaviors"), props),
        })
    else:
        patch_ops.append({
            "file": f"game:{rel_path}",
            "op": "add",
            "path": "/behaviors",
            "value": [{"name": "GroundStorable", "properties": props}],
        })
    return patch_ops


def discover_coral_items() -> list[str]:
    found = []
    itemtypes_dir = VS_ASSETS_DIR / "itemtypes"
    if itemtypes_dir.exists():
        for p in sorted(itemtypes_dir.rglob("*coral*.json")):
            found.append(p.relative_to(VS_ASSETS_DIR).as_posix())
    return found


def main():
    if not ROCK_SHAPE_PATH.exists():
        raise FileNotFoundError(f"Rock shape not found: {ROCK_SHAPE_PATH}")

    src = load_vs_json(ROCK_SHAPE_PATH)
    flat_boxes = flatten_elements(src.get("elements", []))
    if not flat_boxes:
        raise ValueError(f"No visible geometry found in {ROCK_SHAPE_PATH}")

    min_x = min(min(b["from"][0], b["to"][0]) for b in flat_boxes)
    max_x = max(max(b["from"][0], b["to"][0]) for b in flat_boxes)
    min_y = min(min(b["from"][1], b["to"][1]) for b in flat_boxes)
    min_z = min(min(b["from"][2], b["to"][2]) for b in flat_boxes)
    max_z = max(max(b["from"][2], b["to"][2]) for b in flat_boxes)

    cx = (min_x + max_x) / 2.0
    cz = (min_z + max_z) / 2.0
    base_y = min_y

    base_anchors = [
        build_rock_anchor(i + 1, entry["pos"], entry["rot"], flat_boxes, cx, base_y, cz, "rock")
        for i, entry in enumerate(LAYER_RECIPE)
    ]
    base_pts = collect_rotated_points(base_anchors)
    base_min_y = min(p[1] for p in base_pts)

    items_to_patch = list(TARGET_ITEMS)
    if AUTO_INCLUDE_CORALS:
        for coral_rel in discover_coral_items():
            if coral_rel not in items_to_patch:
                items_to_patch.append(coral_rel)

    OUT_PATCHES_DIR.mkdir(parents=True, exist_ok=True)
    # Remove any old separate patch files so they don't duplicate or conflict
    for old_patch in OUT_PATCHES_DIR.glob("*.json"):
        old_patch.unlink()

    elems_per_rock = 1 + len(flat_boxes)
    generated_shapes_by_key: dict[str, tuple[str, int, float]] = {}
    all_patch_ops = []

    for rel_path in items_to_patch:
        item_data = load_vs_json(VS_ASSETS_DIR / rel_path)
        tex_key, fallback_tex = detect_item_texture_key(item_data)
        stem = Path(rel_path).stem

        if tex_key not in generated_shapes_by_key:
            shape_name = OUT_SHAPE_NAME if stem == "stone" else f"{stem}-pile"
            shape_out, total_pieces, total_height = write_pile_shape(
                shape_name, src, flat_boxes, cx, base_y, cz, base_min_y, tex_key, fallback_tex
            )
            generated_shapes_by_key[tex_key] = (shape_name, total_pieces, total_height)
            print(f"[SHAPE] {shape_out.as_posix()} (texture key: '#{tex_key}', {total_pieces} rocks, height={total_height}v)")

        shape_name, total_pieces, total_height = generated_shapes_by_key[tex_key]
        ops = build_patch_ops_for_item(rel_path, item_data, shape_name, total_pieces, total_height, elems_per_rock)
        all_patch_ops.extend(ops)
        print(f"[MERGED] {rel_path} -> {len(ops)} op(s) using '#{tex_key}'")

    merged_patch_out = OUT_PATCHES_DIR / OUT_PATCH_FILENAME
    merged_patch_out.write_text(json.dumps(all_patch_ops, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {len(all_patch_ops)} total patch ops -> {merged_patch_out.as_posix()}")


if __name__ == "__main__":
    main()