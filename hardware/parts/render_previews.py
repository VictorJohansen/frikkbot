# /// script
# requires-python = "==3.11.*"
# dependencies = ["bpy==4.5.3", "numpy==1.26.4", "Pillow==13.0.0"]
# ///
"""Render catalog thumbnails from model-tagged STL exports (millimetres).

    uv run --script hardware/parts/render_previews.py path/to/stls
    uv run --script hardware/parts/render_previews.py path/to/stls --tag STR-EXT-001

Pass additional directories to override individual meshes with detailed standalone
references. Each mesh retains its catalogue tag as its filename. STL contains
geometry only: colors below are illustrative finishes, shared across part types.
"""

import argparse
import csv
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image


PARTS = Path(__file__).resolve().parent
WIDTH, HEIGHT = 240, 144


def studio():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 12
    scene.cycles.seed = 0
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_x = WIDTH * 2
    scene.render.resolution_y = HEIGHT * 2
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"

    scene.world = bpy.data.worlds.new("Diffuse studio light")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.72
    for location, power, size in [((-2, -3, 4), 245, 4), ((3, -1, 2), 110, 3), ((0, 3, 3), 190, 2)]:
        bpy.ops.object.light_add(type="AREA", location=location)
        light = bpy.context.object
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size

    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.type = "ORTHO"
    return scene


def finish(part):
    tag = part["model_tag"]
    description = f"{part['part']} {part['specification']}".lower()
    # Linear RGB, metallic and roughness. STL exports contain no materials.
    if tag == "ELE-LGT-001":
        return (0.025, 0.028, 0.033), 0.0, 0.57
    if part["how_to_obtain"] == "Print":
        return (0.047, 0.052, 0.058), 0.0, 0.68
    if "black bengalack" in description or "painted black" in description:
        return (0.048, 0.048, 0.049), 0.0, 0.44
    if "plywood" in description:
        return (0.54, 0.34, 0.17), 0.0, 0.71
    if tag.startswith(("FST-", "STR-EXT-", "STR-BRK-", "TRN-PUL-")) or "steel" in description or "aluminium" in description:
        return (0.47, 0.51, 0.54), 0.68, 0.38
    if tag.startswith(("TRN-BLT-", "WIR-CHN-")):
        return (0.068, 0.074, 0.079), 0.0, 0.66
    return (0.29, 0.34, 0.37), 0.12, 0.48


def frame(scene, obj, tag):
    points = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", points)
    points = points.reshape(-1, 3)
    lower, upper = points.min(axis=0), points.max(axis=0)
    extent = upper - lower
    if not np.isfinite(extent).all() or max(extent) <= 0:
        raise ValueError("Mesh has invalid bounds")

    # Lay long rails across the page and turn thin sheets toward the camera.
    # Preserve CAD up/front on parts that have no dominant long or flat axis.
    axes = sorted(range(3), key=lambda a: -extent[a])
    long_axis, middle_axis, short_axis = axes
    up = 2
    if extent[middle_axis] > 1.8 * extent[short_axis]:
        up = short_axis
    elif extent[long_axis] > 1.8 * extent[middle_axis] and long_axis == up:
        up = 1
    right = next(axis for axis in axes if axis != up)
    rotation = np.eye(3)[[right, next(axis for axis in axes if axis not in (right, up)), up]]
    if np.linalg.det(rotation) < 0:
        rotation[1] *= -1
    view = Vector((1.25, -2.1, 1.5)).normalized()
    if tag == "SEN-LIM-001":
        # Its terminals extend down and the lever extends up in the source CAD.
        rotation = np.eye(3)
        view = Vector((0.75, -3, 0.7)).normalized()
    elif tag == "ELE-LGT-001":
        # Its mounting surface is local +Z. Show the emitting ring on the underside.
        rotation = np.diag((1, -1, -1))
    elif tag == "SEN-CAM-002":
        # The enclosure sits diagonally in the exported assembly coordinates.
        diagonal = np.sqrt(0.5)
        rotation = np.array([[-diagonal, diagonal, 0], [diagonal, diagonal, 0], [0, 0, -1]])
        view = Vector((0.75, -3, 0.65)).normalized()
    scale = max(extent)
    offset = -(rotation @ ((lower + upper) * 0.5)) / scale
    obj.matrix_world = Matrix.Translation(Vector(offset)) @ Matrix(rotation / scale).to_4x4()

    direction = (-view).to_track_quat("-Z", "Y")
    camera_axes = np.asarray(direction.to_matrix())[:, :2]
    projected = points @ ((rotation.T @ camera_axes) / scale) + offset @ camera_axes
    minimum, maximum = projected.min(axis=0), projected.max(axis=0)
    center = camera_axes @ ((minimum + maximum) * 0.5)
    span_x, span_y = maximum - minimum
    scene.camera.location = Vector(center) + view * 3
    scene.camera.rotation_euler = direction.to_euler()
    scene.camera.data.ortho_scale = 1.12 * max(span_x, span_y * WIDTH / HEIGHT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directories", type=Path, nargs="+", help="Directories of TAG.stl files; last match wins")
    parser.add_argument("--tag", action="append", help="Render only this model tag (repeatable)")
    parser.add_argument("--output", type=Path, default=PARTS / "previews")
    args = parser.parse_args()
    with (PARTS / "parts-list.csv").open(encoding="utf-8", newline="") as source:
        parts = {row["model_tag"]: row for row in csv.DictReader(source)}
    inputs = {}
    for directory in args.directories:
        if not directory.is_dir():
            parser.error(f"Missing mesh directory: {directory}")
        inputs.update({path.stem: path for path in directory.glob("*.stl") if path.stem in parts})
    tags = sorted(set(args.tag or inputs))
    if not tags or set(tags) - inputs.keys():
        parser.error(f"No catalog mesh found for {sorted(set(tags) - inputs.keys()) or args.directories}")
    args.output.mkdir(parents=True, exist_ok=True)
    scene = studio()
    material = bpy.data.materials.new("Catalog finish")
    material.use_nodes = True
    shader = material.node_tree.nodes["Principled BSDF"]
    with tempfile.TemporaryDirectory(dir=args.output) as temp:
        frame_png = Path(temp) / "frame.png"
        scene.render.filepath = str(frame_png)
        for tag in tags:
            bpy.ops.wm.stl_import(filepath=str(inputs[tag].resolve()))
            obj = bpy.context.object
            mesh = obj.data
            frame(scene, obj, tag)
            color, metallic, roughness = finish(parts[tag])
            shader.inputs["Base Color"].default_value = (*color, 1)
            shader.inputs["Metallic"].default_value = metallic
            shader.inputs["Roughness"].default_value = roughness
            mesh.materials.append(material)
            if tag == "ELE-LGT-001":
                # Only the annular diffuser reaches the lowest plane in the native model.
                emitter = material.copy()
                emitter.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.86, 0.88, 0.9, 1)
                mesh.materials.append(emitter)
                bottom = min(v.co.z for v in mesh.vertices)
                for face in mesh.polygons:
                    if abs(face.center.z - bottom) < 1e-4:
                        face.material_index = 1
            bpy.ops.render.render(write_still=True)
            # Downsample alpha and discard Blender's render timestamps.
            with Image.open(frame_png) as image:
                thumb = image.convert("RGBA").resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)
                thumb.info.clear()
                out = Path(temp) / f"{tag}.png"
                thumb.save(out, optimize=True)
                out.replace(args.output / out.name)
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)


if __name__ == "__main__":
    main()
