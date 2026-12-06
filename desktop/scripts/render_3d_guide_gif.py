"""Generates keycap textures + renders a realistic 3D keyboard & monitor guide GIF in Blender 5.3 EEVEE."""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
SCRATCH_DIR = Path(__file__).resolve().parent.parent / "build" / "gif_frames"


def prepare_key_textures() -> None:
    """Renders crisp keycap top textures using PyQt6 before launching Blender."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QColor, QFont, QImage, QPainter, QPen
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication(sys.argv)
    tex_dir = SCRATCH_DIR / "tex"
    tex_dir.mkdir(parents=True, exist_ok=True)

    keys = [
        ("key_rctrl.png", "Ctrl", "ימני", "#132030", "#14D8C4"),
        ("key_left.png", "←", "", "#132030", "#3898FF"),
        ("key_up.png", "↑", "", "#1E2530", "#DCE4F0"),
        ("key_down.png", "↓", "", "#1E2530", "#DCE4F0"),
        ("key_right.png", "→", "", "#1E2530", "#DCE4F0"),
        ("key_enter.png", "Enter", "", "#1E2530", "#9FB0C7"),
        ("key_shift.png", "Shift", "", "#1E2530", "#9FB0C7"),
        ("key_alt.png", "Alt", "", "#1E2530", "#9FB0C7"),
        ("key_blank.png", "", "", "#1E2530", "#9FB0C7"),
    ]
    for fname, main_t, sub_t, bg_hex, fg_hex in keys:
        img = QImage(256, 256, QImage.Format.Format_RGBA8888)
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        p.fillRect(0, 0, 256, 256, QColor(bg_hex))

        p.setPen(QPen(QColor(255, 255, 255, 26), 4))
        p.drawRoundedRect(QRectF(16, 16, 224, 224), 28, 28)

        p.setPen(QColor(fg_hex))
        if sub_t:
            p.setFont(QFont("Segoe UI", 54, QFont.Weight.Bold))
            p.drawText(QRectF(10, 32, 236, 114), Qt.AlignmentFlag.AlignCenter, main_t)
            p.setFont(QFont("Segoe UI", 34, QFont.Weight.Bold))
            p.drawText(QRectF(10, 140, 236, 76), Qt.AlignmentFlag.AlignCenter, sub_t)
        elif main_t:
            sz = 86 if len(main_t) == 1 else 44
            p.setFont(QFont("Segoe UI", sz, QFont.Weight.Bold))
            p.drawText(QRectF(10, 10, 236, 236), Qt.AlignmentFlag.AlignCenter, main_t)
        p.end()
        img.save(str(tex_dir / fname))


BLENDER_SCRIPT = r'''
import bpy
import math
import os
from pathlib import Path

assets_dir = Path(os.environ["LST_ASSETS_DIR"])
frames_dir = Path(os.environ["LST_FRAMES_DIR"])
test_only = os.environ.get("LST_TEST_ONLY", "0") == "1"
tex_dir = frames_dir / "tex"

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

engines = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x = 780
scene.render.resolution_y = 480
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 8

# Cool light-gray Apple studio environment
world = bpy.data.worlds.new("StudioWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.84, 0.87, 0.91, 1.0)
bg.inputs["Strength"].default_value = 0.55

def add_area_light(name, loc, rot_deg, energy, size, color=(1, 1, 1)):
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.size = size
    ldata.color = color
    lobj = bpy.data.objects.new(name, ldata)
    scene.collection.objects.link(lobj)
    lobj.location = loc
    lobj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    return lobj

add_area_light("KeyLight", (1.2, -1.5, 2.2), (40, 12, 22), 55.0, 2.2, (1.0, 0.99, 0.98))
add_area_light("FillLight", (-1.4, -1.2, 1.6), (48, -24, -22), 36.0, 2.4, (0.86, 0.94, 1.0))

target_empty = bpy.data.objects.new("CamTarget", None)
target_empty.location = (0.02, 0.02, 0.25)
scene.collection.objects.link(target_empty)

cam_data = bpy.data.cameras.new("Camera")
cam_data.lens = 35.0
cam_obj = bpy.data.objects.new("Camera", cam_data)
scene.collection.objects.link(cam_obj)
cam_obj.location = (0.04, -1.48, 0.86)
track = cam_obj.constraints.new(type="TRACK_TO")
track.target = target_empty
track.track_axis = "TRACK_NEGATIVE_Z"
track.up_axis = "UP_Y"
scene.camera = cam_obj

# Soft light cool-gray matte desk
bpy.ops.mesh.primitive_plane_add(size=12.0, location=(0, 0, 0))
desk = bpy.context.active_object
mat_desk = bpy.data.materials.new("DeskMat")
mat_desk.use_nodes = True
bsdf = mat_desk.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value = (0.79, 0.83, 0.88, 1.0)
bsdf.inputs["Roughness"].default_value = 0.52
desk.data.materials.append(mat_desk)

def make_beveled_box(name, size_xyz, loc, bevel_w=0.008):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size_xyz[0], size_xyz[1], size_xyz[2])
    bpy.ops.object.transform_apply(scale=True)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = bevel_w
    bev.segments = 3
    return obj

# -------------------- MONITOR --------------------
mon_w, mon_h = 0.92, 0.53
mon_z = 0.40
mon_y = 0.27
mon_tilt = math.radians(-5)

mat_alu = bpy.data.materials.new("Aluminum")
mat_alu.use_nodes = True
absdf = mat_alu.node_tree.nodes["Principled BSDF"]
absdf.inputs["Base Color"].default_value = (0.72, 0.76, 0.81, 1.0)
absdf.inputs["Metallic"].default_value = 0.85
absdf.inputs["Roughness"].default_value = 0.28

stand_neck = make_beveled_box("StandNeck", (0.12, 0.020, 0.20), (0.0, 0.31, 0.10), 0.004)
stand_foot = make_beveled_box("StandFoot", (0.30, 0.15, 0.012), (0.0, 0.27, 0.006), 0.004)
stand_neck.data.materials.append(mat_alu)
stand_foot.data.materials.append(mat_alu)

mon_frame = make_beveled_box("MonitorBody", (mon_w, 0.024, mon_h), (0.0, mon_y, mon_z), 0.012)
mon_frame.rotation_euler = (mon_tilt, 0, 0)
mat_bezel = bpy.data.materials.new("BezelMat")
mat_bezel.use_nodes = True
bbsdf = mat_bezel.node_tree.nodes["Principled BSDF"]
bbsdf.inputs["Base Color"].default_value = (0.06, 0.08, 0.12, 1.0)
bbsdf.inputs["Roughness"].default_value = 0.28
mon_frame.data.materials.append(mat_bezel)

# Colorful Glowing Border Rim (Turquoise -> Electric Blue)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, mon_y - 0.013, mon_z))
border_plane = bpy.context.active_object
border_plane.name = "GlowBorder"
border_plane.scale = (mon_w - 0.002, mon_h - 0.002, 1.0)
border_plane.rotation_euler = (math.radians(90) + mon_tilt, 0, 0)

mat_border = bpy.data.materials.new("BorderGlowMat")
mat_border.use_nodes = True
bn = mat_border.node_tree.nodes
bl = mat_border.node_tree.links
bn.clear()
out_b = bn.new("ShaderNodeOutputMaterial")
mix_sh = bn.new("ShaderNodeMixShader")
mix_sh.inputs["Fac"].default_value = 0.0
transp = bn.new("ShaderNodeBsdfTransparent")
em_b = bn.new("ShaderNodeEmission")
em_b.inputs["Strength"].default_value = 2.8

mix_col = bn.new("ShaderNodeMix")
mix_col.data_type = "RGBA"
mix_col.inputs["A"].default_value = (0.03, 0.86, 0.76, 1.0)
mix_col.inputs["B"].default_value = (0.14, 0.48, 1.0, 1.0)
tc = bn.new("ShaderNodeTexCoord")
grad = bn.new("ShaderNodeTexGradient")
grad.gradient_type = "LINEAR"
bl.new(tc.outputs["Generated"], grad.inputs["Vector"])
bl.new(grad.outputs["Fac"], mix_col.inputs["Factor"])
bl.new(mix_col.outputs["Result"], em_b.inputs["Color"])
bl.new(transp.outputs["BSDF"], mix_sh.inputs[1])
bl.new(em_b.outputs["Emission"], mix_sh.inputs[2])
bl.new(mix_sh.outputs["Shader"], out_b.inputs["Surface"])
border_plane.data.materials.append(mat_border)

# Screen Display Plane
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, mon_y - 0.0155, mon_z))
scr_plane = bpy.context.active_object
scr_plane.name = "ScreenDisplay"
scr_plane.scale = (mon_w - 0.044, mon_h - 0.044, 1.0)
scr_plane.rotation_euler = (math.radians(90) + mon_tilt, 0, 0)

mat_scr = bpy.data.materials.new("ScreenMat")
mat_scr.use_nodes = True
sn = mat_scr.node_tree.nodes
sl = mat_scr.node_tree.links
sn.clear()
out_s = sn.new("ShaderNodeOutputMaterial")
em_s = sn.new("ShaderNodeEmission")
em_s.inputs["Strength"].default_value = 0.96
mix_scr = sn.new("ShaderNodeMix")
mix_scr.data_type = "RGBA"
mix_scr.inputs["Factor"].default_value = 0.0

tex_en = sn.new("ShaderNodeTexImage")
tex_en.image = bpy.data.images.load(str(assets_dir / "screen_en.png"))
tex_he = sn.new("ShaderNodeTexImage")
tex_he.image = bpy.data.images.load(str(assets_dir / "screen_he.png"))
sl.new(tex_en.outputs["Color"], mix_scr.inputs["A"])
sl.new(tex_he.outputs["Color"], mix_scr.inputs["B"])
sl.new(mix_scr.outputs["Result"], em_s.inputs["Color"])
sl.new(em_s.outputs["Emission"], out_s.inputs["Surface"])
scr_plane.data.materials.append(mat_scr)

# -------------------- REALISTIC 3D KEYBOARD --------------------
kb_y = -0.22
kb_z = 0.042
kb_tilt = math.radians(6)
kb_base = make_beveled_box("KeyboardChassis", (0.86, 0.34, 0.026), (0.0, kb_y, kb_z), 0.010)
kb_base.rotation_euler = (kb_tilt, 0, 0)
kb_base.data.materials.append(mat_alu)

kb_well = make_beveled_box("KeyboardWell", (0.81, 0.29, 0.008), (0.0, kb_y, kb_z + 0.011), 0.003)
kb_well.rotation_euler = (kb_tilt, 0, 0)
kb_well.data.materials.append(mat_bezel)

mat_key_body = bpy.data.materials.new("KeyBodyMat")
mat_key_body.use_nodes = True
kbsdf = mat_key_body.node_tree.nodes["Principled BSDF"]
kbsdf.inputs["Base Color"].default_value = (0.11, 0.14, 0.19, 1.0)
kbsdf.inputs["Roughness"].default_value = 0.36

def make_top_mat(name, tex_name, emit_tex=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    bs = nodes["Principled BSDF"]
    bs.inputs["Roughness"].default_value = 0.32
    ti = nodes.new("ShaderNodeTexImage")
    ti.image = bpy.data.images.load(str(tex_dir / tex_name))
    links.new(ti.outputs["Color"], bs.inputs["Base Color"])
    if emit_tex:
        links.new(ti.outputs["Color"], bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = 0.2
    return m

mat_blank = make_top_mat("MatBlank", "key_blank.png")
mat_enter = make_top_mat("MatEnter", "key_enter.png")
mat_shift = make_top_mat("MatShift", "key_shift.png")
mat_alt = make_top_mat("MatAlt", "key_alt.png")
mat_rctrl = make_top_mat("MatRCtrl", "key_rctrl.png", emit_tex=True)
mat_left = make_top_mat("MatLeft", "key_left.png", emit_tex=True)
mat_up = make_top_mat("MatUp", "key_up.png")
mat_down = make_top_mat("MatDown", "key_down.png")
mat_right = make_top_mat("MatRight", "key_right.png")

def add_keycap(name, x, y_local, w, d, top_mat, h=0.017):
    wy = kb_y + y_local * math.cos(kb_tilt)
    wz = kb_z + 0.020 + y_local * math.sin(kb_tilt)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, wy, wz))
    k = bpy.context.active_object
    k.name = name
    k.scale = (w, d, h)
    bpy.ops.object.transform_apply(scale=True)
    k.rotation_euler = (kb_tilt, 0, 0)
    bev = k.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.0028
    bev.segments = 2
    k.data.materials.append(mat_key_body)

    top_z = wz + (h * 0.5 + 0.0006) * math.cos(kb_tilt)
    top_y = wy - (h * 0.5 + 0.0006) * math.sin(kb_tilt)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, top_y, top_z))
    tp = bpy.context.active_object
    tp.name = name + "_Top"
    tp.scale = (w * 0.88, d * 0.88, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    tp.rotation_euler = (kb_tilt, 0, 0)
    tp.data.materials.append(top_mat)
    tp.parent = k
    tp.matrix_parent_inverse = k.matrix_world.inverted()
    return k, wz

for row_i, row_y in enumerate([0.092, 0.036, -0.020, -0.076]):
    cols = 6 if row_i < 3 else 3
    for c_i in range(cols):
        kx = -0.34 + c_i * 0.050 + (row_i * 0.010 if row_i < 3 else 0.0)
        kw = 0.043 if row_i < 3 else (0.135 if c_i == 2 else 0.046)
        if row_i == 3 and c_i == 2:
            kx = -0.155
        add_keycap(f"Decor_{row_i}_{c_i}", kx, row_y, kw, 0.044, mat_blank)

add_keycap("KeyEnter", 0.055, 0.036, 0.110, 0.044, mat_enter, h=0.019)
add_keycap("KeyRShift", 0.045, -0.020, 0.132, 0.044, mat_shift, h=0.019)
add_keycap("KeyRAlt", -0.035, -0.076, 0.050, 0.046, mat_alt, h=0.019)

key_rctrl, rctrl_z0 = add_keycap("KeyRCtrl", 0.055, -0.076, 0.106, 0.050, mat_rctrl, h=0.021)
key_left, left_z0 = add_keycap("KeyLeft", 0.180, -0.084, 0.052, 0.040, mat_left, h=0.021)
add_keycap("KeyDown", 0.240, -0.084, 0.050, 0.034, mat_down, h=0.019)
add_keycap("KeyRight", 0.300, -0.084, 0.050, 0.034, mat_right, h=0.019)
add_keycap("KeyUp", 0.240, -0.040, 0.050, 0.034, mat_up, h=0.019)

def add_under_glow(name, x, y_local, w, d, col):
    wy = kb_y + y_local * math.cos(kb_tilt)
    wz = kb_z + 0.0155 + y_local * math.sin(kb_tilt)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, wy, wz))
    pl = bpy.context.active_object
    pl.name = name
    pl.scale = (w, d, 1.0)
    pl.rotation_euler = (kb_tilt, 0, 0)
    m = bpy.data.materials.new(name + "_Mat")
    m.use_nodes = True
    nodes = m.node_tree.nodes
    bs = nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.06, 0.08, 0.12, 1.0)
    bs.inputs["Roughness"].default_value = 0.4
    bs.inputs["Emission Color"].default_value = col
    bs.inputs["Emission Strength"].default_value = 0.0
    pl.data.materials.append(m)
    return bs

glow_ctrl_bs = add_under_glow("UnderGlowCtrl", 0.055, -0.076, 0.124, 0.064, (0.06, 0.90, 0.82, 1.0))
glow_left_bs = add_under_glow("UnderGlowLeft", 0.180, -0.084, 0.068, 0.054, (0.20, 0.62, 1.0, 1.0))

rctrl_bsdf = mat_rctrl.node_tree.nodes["Principled BSDF"]
left_bsdf = mat_left.node_tree.nodes["Principled BSDF"]

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

frames_dir.mkdir(parents=True, exist_ok=True)

total_unique = 30
indices = [0, 11, 19] if test_only else list(range(total_unique))

for f in indices:
    press = 0.0
    active = 0.0
    if 1 <= f <= 10:
        t = (f - 1) / 9.0
        press = ease(t * 1.4) if t < 0.7 else 1.0
    elif 11 <= f <= 18:
        t = (f - 11) / 7.0
        press = 1.0 - ease(min(1.0, t * 1.3))
        active = ease(t)
    elif f == 19:
        press = 0.0
        active = 1.0
    elif 20 <= f <= 29:
        t = (f - 20) / 9.0
        press = ease(t * 2.0) if t < 0.5 else 1.0 - ease((t - 0.5) * 2.0)
        active = 1.0 - ease(max(0.0, (t - 0.3) / 0.7))

    key_rctrl.location.z = rctrl_z0 - press * 0.0055
    key_left.location.z = left_z0 - press * 0.0055

    key_glow = max(press, active * 0.4)
    rctrl_bsdf.inputs["Emission Strength"].default_value = 0.3 + key_glow * 1.1
    left_bsdf.inputs["Emission Strength"].default_value = 0.3 + key_glow * 1.2
    glow_ctrl_bs.inputs["Emission Strength"].default_value = press * 3.0 + active * 0.65
    glow_left_bs.inputs["Emission Strength"].default_value = press * 3.0 + active * 0.65

    mix_sh.inputs["Fac"].default_value = active
    mix_scr.inputs["Factor"].default_value = active

    scene.render.filepath = str(frames_dir / f"frame_{f:03d}.png")
    bpy.ops.render.render(write_still=True)

print("BLENDER_RENDER_DONE")
'''


def main() -> int:
    test_only = "--test" in sys.argv
    if SCRATCH_DIR.exists() and not test_only:
        for p in SCRATCH_DIR.glob("frame_*.png"):
            p.unlink()
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    prepare_key_textures()

    blender_py = SCRATCH_DIR / "scene_render.py"
    blender_py.write_text(BLENDER_SCRIPT, encoding="utf-8")

    env = os.environ.copy()
    env["LST_ASSETS_DIR"] = str(ASSETS_DIR)
    env["LST_FRAMES_DIR"] = str(SCRATCH_DIR)
    env["LST_TEST_ONLY"] = "1" if test_only else "0"

    res = subprocess.run(
        ["blender", "--background", "--python", str(blender_py)],
        env=env,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0 or "BLENDER_RENDER_DONE" not in res.stdout:
        print(res.stdout[-2000:])
        print(res.stderr[-2000:])
        return 1

    if test_only:
        print("Test frames rendered: 000, 011, 019")
        return 0

    from PIL import Image

    frames = []
    durations = []
    for f in range(30):
        fp = SCRATCH_DIR / f"frame_{f:03d}.png"
        im = Image.open(fp).convert("RGB").convert("P", palette=Image.Palette.ADAPTIVE, colors=224)
        frames.append(im)
        if f == 0:
            durations.append(1500)
        elif f == 19:
            durations.append(2000)
        else:
            durations.append(75)

    out_gif = ASSETS_DIR / "guide.gif"
    frames[0].save(
        out_gif,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"Saved realistic 3D guide.gif: {out_gif.stat().st_size} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
