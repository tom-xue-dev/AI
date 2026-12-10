"""Package registered sprite renders into layered PNG assets and a Ren'Py demo."""
import argparse
import json
import re
from pathlib import Path
from string import Template
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def identifier(value, field):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", value):
        raise ValueError(f"{field} must be a lowercase identifier beginning with a letter")
    return value


def read_sprite(path, size):
    with Image.open(path) as source:
        if source.format != "PNG" or source.size != size:
            raise ValueError(f"{path}: expected a {size[0]}x{size[1]} PNG")
        image = source.convert("RGBA")
    low, high = image.getchannel("A").getextrema()
    if low != 0 or high == 0:
        raise ValueError(f"{path}: expected both visible pixels and real transparency")
    return image


def checked_box(values, size):
    left, top, right, bottom = values
    if not 0 <= left < right <= size[0] or not 0 <= top < bottom <= size[1]:
        raise ValueError(f"{values}: box must be inside the canvas")
    return left, top, right, bottom


def mask_image(size, spec):
    result = Image.new("L", size)
    draw = ImageDraw.Draw(result)
    for shape in spec["shapes"]:
        kind = shape["kind"]
        if kind == "polygon":
            draw.polygon([tuple(point) for point in shape["points"]], fill=255)
        elif kind == "ellipse":
            draw.ellipse(shape["box"], fill=255)
        elif kind == "rectangle":
            draw.rectangle(shape["box"], fill=255)
        else:
            raise ValueError(f"Unknown mask shape: {kind}")
    return result.filter(ImageFilter.GaussianBlur(spec.get("feather", 0)))


def masked_patch(image, mask):
    pixels = np.array(image)
    alpha = np.asarray(mask, dtype=np.float32) / 255
    pixels[:, :, 3] = np.rint(pixels[:, :, 3] * alpha).astype(np.uint8)
    pixels[pixels[:, :, 3] == 0, :3] = 0
    return Image.fromarray(pixels)


def bake_action(base, donor, edit_mask):
    edit = np.asarray(edit_mask, dtype=np.float32) / 255
    patch = masked_patch(donor, edit_mask)

    # With source-over compositing, this keep factor gives the base a final
    # weight of (1 - edit) even where the donor is partly transparent.
    remainder = 1 - np.asarray(patch.getchannel("A"), dtype=np.float32) / 255
    keep = np.divide(1 - edit, remainder, out=np.zeros_like(edit), where=remainder > 0)
    keep_alpha = np.rint(np.clip(keep, 0, 1) * 255).astype(np.uint8)
    keep_mask = Image.new("RGBA", base.size)
    keep_mask.putalpha(Image.fromarray(keep_alpha))

    base_alpha = np.asarray(base.getchannel("A"), dtype=np.float32)
    merged = base.copy()
    merged.putalpha(Image.fromarray(np.rint(base_alpha * (keep_alpha / 255)).astype(np.uint8)))
    merged.alpha_composite(patch)
    if not np.array_equal(np.asarray(merged)[edit == 0], np.asarray(base)[edit == 0]):
        raise RuntimeError("Action compositing changed pixels outside its permitted area")
    return keep_mask, patch, merged


def preview_sheet(bodies, expressions, origin, path):
    tiles = [(name, body, "neutral") for name, body in bodies.items()]
    tiles.extend((name, bodies["idle"], name) for name in expressions if name != "neutral")
    columns = min(4, len(tiles))
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * 305, rows * 330), "#222632")
    draw = ImageDraw.Draw(sheet)
    for index, (label, body, expression) in enumerate(tiles):
        result = body.copy()
        result.alpha_composite(expressions[expression], origin)
        result.thumbnail((295, 300), Image.Resampling.LANCZOS)
        x, y = (index % columns) * 305, (index // columns) * 330
        sheet.paste(result, (x + (305 - result.width) // 2, y + 330 - result.height), result)
        draw.text((x + 12, y + 8), label, fill="white")
    sheet.save(path)


def build(manifest_path, out):
    config = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    sprite_id = identifier(config["id"], "id")
    variant = identifier(config["variant"], "variant")
    character = config["character"]
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", character):
        raise ValueError("character must be a single asset directory name")
    width, height = config["canvas"]
    size = (width, height)
    display_height = int(config["display_height"])
    if not 0 < display_height <= height:
        raise ValueError("display_height must be positive and cannot exceed source height")
    if out.exists():
        raise ValueError(f"{out} already exists; choose a new output directory")

    def source(name):
        return read_sprite(manifest_path.parent / name, size)

    master = source(config["master"])
    face = config["face"]
    face_box = checked_box(face["box"], size)
    origin = face_box[:2]
    face_mask = mask_image(size, face).crop(face_box)
    if not face_mask.getbbox():
        raise ValueError("The face mask is empty inside face.box")

    blank = masked_patch(source(face["blank"]).crop(face_box), face_mask)
    base = master.copy()
    base.alpha_composite(blank, origin)
    expressions = {"neutral": masked_patch(master.crop(face_box), face_mask)}
    expression_labels = [("neutral", face.get("neutral_label", "中性"))]
    for name, spec in face.get("expressions", {}).items():
        identifier(name, "expression")
        if name == "neutral":
            raise ValueError("neutral is reserved for the master expression")
        expressions[name] = masked_patch(source(spec["image"]).crop(face_box), face_mask)
        expression_labels.append((name, spec.get("label", name)))

    relative = f"images/{character}/{variant}"
    prefix = f"{sprite_id}_{variant}"
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent, prefix=".sprite-build-") as staging_dir:
        staging = Path(staging_dir) / "bundle"
        game = staging / "game"
        image_root = game / relative
        for folder in ("body", "expression", "action"):
            (image_root / folder).mkdir(parents=True, exist_ok=True)
        base.save(image_root / "body/idle.png")
        for name, image in expressions.items():
            image.save(image_root / "expression" / f"{name}.png")

        bodies = {"idle": base}
        pose_labels = [("idle", config.get("idle_label", "默认站姿"))]
        protected = [face_box, *(checked_box(box, size) for box in config.get("protected", []))]
        for name, action in config.get("actions", {}).items():
            identifier(name, "action")
            if name == "idle" or name.endswith("_keep"):
                raise ValueError(f"Reserved action name: {name}")
            mask = mask_image(size, action)
            painter = ImageDraw.Draw(mask)
            for left, top, right, bottom in protected:
                painter.rectangle((left, top, right - 1, bottom - 1), fill=0)
            if not mask.getbbox():
                raise ValueError(f"{name}: action mask is empty")
            keep, patch, merged = bake_action(base, source(action["image"]), mask)
            keep.save(image_root / "action" / f"{name}_keep.png", optimize=True)
            patch.save(image_root / "action" / f"{name}.png", optimize=True)
            bodies[name] = merged
            pose_labels.append((name, action.get("label", name)))

        template_path = Path(__file__).resolve().parents[1] / "assets" / "demo.rpy.template"
        script = Template(template_path.read_text(encoding="utf-8")).substitute(
            prefix=prefix, relative=relative, canvas=repr(size), origin=repr(origin),
            zoom=repr(display_height / height), poses=repr(tuple(pose_labels)),
            expressions=repr(tuple(expression_labels)), title=repr(character + " 立绘演示"),
        )
        (game / f"{prefix}_sprite.rpy").write_text(script, encoding="utf-8")
        preview_sheet(bodies, expressions, origin, staging / "preview.png")
        staging.rename(out)
    print(f"{len(bodies)} poses × {len(expressions)} expressions: {out}")
    print(f"Ren'Py label: {prefix}_sprite_demo")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.manifest.resolve(), args.out.resolve())
    except (KeyError, OSError, TypeError, ValueError, RuntimeError) as error:
        parser.exit(2, f"Cannot build sprite: {error}\n")


if __name__ == "__main__":
    main()
