"""Build Three-Wishes-v6.blend from the v4 scene (bpy 5.x, Python 3.13):

    python build_v6.py            -> src/Three-Wishes-v6.blend

v4 frames 1..960 stay as they are. v6 adds authored shots after them (see SHOTS): a night at the
laptop (REJECTED), head in hands, asleep on the bed. Each authored shot starts as a copy of a v4
pose, then the camera, Sami's arms/head/eyes and the lights are keyed on top.
Also: a screen plane on the laptop (its corners are tracked so the UI is composited later), a red
"rejected" light, a cool moon key for the night shots, and Cycles-friendly materials.
"""
from __future__ import annotations

import math
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

HERE = Path(__file__).resolve().parent
SRC = HERE / "src" / "Three-Wishes-v4.blend"
DST = HERE / "src" / "Three-Wishes-v6.blend"

O = bpy.data.objects

# authored shot ranges (blend frames)
LAPTOP = (1001, 1100)
HANDS = (1101, 1230)
SLEEP = (1231, 1350)
END = 1360


def fcurves(action):
    fc = getattr(action, "fcurves", None)
    if fc is not None:
        return list(fc)
    return [f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]


def animated_ids():
    ids = []
    for o in O:
        for idb in (o, o.data):
            if idb is not None and getattr(idb, "animation_data", None) and idb.animation_data.action \
                    and all(idb.as_pointer() != x.as_pointer() for x in ids):
                ids.append(idb)
    for m in bpy.data.materials:
        if m.animation_data and m.animation_data.action:
            ids.append(m)
    return ids


def clone(ref: int, frames, only=None):
    """Copy the evaluated v4 pose at `ref` onto `frames` (CONSTANT keys)."""
    for idb in animated_ids():
        if only is not None and idb.name not in only:
            continue
        for fc in fcurves(idb.animation_data.action):
            v = fc.evaluate(ref)
            for f in frames:
                k = fc.keyframe_points.insert(f, v, options={"FAST"})
                k.interpolation = "CONSTANT"
    for idb in animated_ids():
        for fc in fcurves(idb.animation_data.action):
            fc.update()


def key(obj, path, value, frame, interp="BEZIER"):
    """Insert keys for a vector/scalar property, creating the curves if needed."""
    if obj.animation_data is None:
        obj.animation_data_create()
    if obj.animation_data.action is None:
        obj.animation_data.action = bpy.data.actions.new(obj.name + "_v6")
    vals = value if hasattr(value, "__len__") else [value]
    for i, v in enumerate(vals):
        fc = None
        for c in fcurves(obj.animation_data.action):
            if c.data_path == path and c.array_index == i:
                fc = c
                break
        if fc is None:
            try:
                fc = obj.animation_data.action.fcurve_ensure_for_datablock(obj, path, index=i)
            except Exception:
                fc = obj.animation_data.action.fcurves.new(path, index=i)
        k = fc.keyframe_points.insert(frame, float(v))
        k.interpolation = interp
        if interp == "BEZIER":
            k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
        fc.update()


def key_obj(o, frame, loc=None, rot=None, scl=None, interp="BEZIER"):
    if loc is not None:
        key(o, "location", tuple(loc), frame, interp)
    if rot is not None:
        key(o, "rotation_euler", tuple(rot), frame, interp)
    if scl is not None:
        key(o, "scale", tuple(scl), frame, interp)


# ---------------------------------------------------------------- arm rig (Sami-local space)
ARMS = {
    "L": dict(upper="Sleeve", lower="Sleeve.001", elbow="Elbow", cuff="Cuff", hand="Hand",
              shoulder=Vector((-0.32, 0.0, 1.41)), finger=Vector((1, 0, 0))),
    "R": dict(upper="Sleeve.002", lower="Sleeve.003", elbow="Elbow.001", cuff="Cuff.001", hand="Hand.001",
              shoulder=Vector((0.32, 0.0, 1.41)), finger=Vector((-1, 0, 0))),
}
UPPER, LOWER = 0.47, 0.47


def _seg(o, a: Vector, b: Vector, frame, interp):
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized())
    s = o.scale.copy()
    key_obj(o, frame, loc=(a + b) / 2, rot=q.to_euler(), scl=(s.x, s.y, d.length), interp=interp)


def solve(shoulder: Vector, target: Vector, pole: Vector):
    """2-bone IK: elbow position for fixed bone lengths, bending towards `pole`."""
    d = target - shoulder
    dist = min(d.length, UPPER + LOWER - 1e-3)
    d = d.normalized()
    a = (UPPER ** 2 - LOWER ** 2 + dist ** 2) / (2 * dist)
    h = math.sqrt(max(0.0, UPPER ** 2 - a ** 2))
    perp = (pole - d * pole.dot(d))
    perp = perp.normalized() if perp.length > 1e-6 else Vector((0, -1, 0))
    return shoulder + d * a + perp * h, shoulder + d * dist


def pose_arm(side: str, hand: Vector, pole: Vector, frame, interp="BEZIER", palm_roll=0.0):
    r = ARMS[side]
    elbow, wrist = solve(r["shoulder"], Vector(hand), Vector(pole))
    _seg(O[r["upper"]], r["shoulder"], elbow, frame, interp)
    _seg(O[r["lower"]], elbow, wrist, frame, interp)
    key_obj(O[r["elbow"]], frame, loc=elbow, interp=interp)
    fwd = (wrist - elbow).normalized()
    c0 = wrist - fwd * 0.07
    key_obj(O[r["cuff"]], frame, loc=c0, rot=Vector((0, 0, 1)).rotation_difference(fwd).to_euler(),
            scl=(O[r["cuff"]].scale.x, O[r["cuff"]].scale.y, 0.11), interp=interp)
    q = r["finger"].rotation_difference(fwd)
    q = Quaternion(fwd, palm_roll) @ q
    key_obj(O[r["hand"]], frame, loc=wrist, rot=q.to_euler(), interp=interp)


def head(frame, rot, loc=(0.0, -0.05, 2.15), interp="BEZIER"):
    key_obj(O["Head • Sami"], frame, loc=loc, rot=rot, interp=interp)


def eyes(frame, open_=0.9, interp="BEZIER"):
    for n in ("Lids", "Lids.001"):
        o = O[n]
        key(o, "scale", (o.scale.x, o.scale.y, open_), frame, interp)


def mouth(frame, mood="frown", interp="CONSTANT"):
    vals = {"frown": ((1, 1, 0.49), (0, 0, 0)), "smile": ((0, 0, 0), (1, 1, 0.82)), "flat": ((0, 0, 0), (0, 0, 0))}[mood]
    key(O["Frown"], "scale", vals[0], frame, interp)
    key(O["Smile"], "scale", vals[1], frame, interp)
    key(O["Voice"], "scale", (0, 0, 0), frame, interp)


def camera(frame, loc, target, lens=40.0, focus=None, interp="BEZIER"):
    cam = bpy.context.scene.camera
    d = Vector(target) - Vector(loc)
    rot = d.to_track_quat("-Z", "Y").to_euler()
    key_obj(cam, frame, loc=loc, rot=rot, interp=interp)
    key(cam.data, "lens", lens, frame, interp)
    if focus is not None:
        key(cam.data, "dof.focus_distance", focus, frame, interp)


# ---------------------------------------------------------------- laptop screen + lights
def screen_plane():
    """A thin emissive plane on the display's inner face (towards Sami, +Y). Its 4 corners are
    exported per frame by the render pass so assemble can warp the UI onto it."""
    disp = O["Display"]
    bpy.ops.mesh.primitive_plane_add(size=1)
    p = bpy.context.object
    p.name = "Laptop screen"
    p.parent = disp
    p.matrix_parent_inverse = Matrix()
    p.rotation_euler = (math.radians(-90), 0, math.radians(180))   # face +Y, image upright
    p.location = (0, 0.04, 0.0)
    p.scale = (1.22, 0.74, 1)
    m = bpy.data.materials.new("Laptop screen")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (0.75, 0.82, 1.0, 1)
    em.inputs[1].default_value = 1.4
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs[0])
    p.data.materials.append(m)
    return p, em


def add_light(name, kind, energy, color, loc, rot=(0, 0, 0), size=1.0):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    if kind == "AREA":
        d.size = size
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    return o


def light_key(o, frame, energy, interp="BEZIER"):
    key(o.data, "energy", energy, frame, interp)


# ---------------------------------------------------------------- materials for Cycles
def materials():
    skin = set()
    for n in ("Face", "Ear", "Ear.001", "Nose", "Palm", "Palm.001", "Neck"):
        o = O.get(n)
        if o and o.type == "MESH":
            skin.update(m.name for m in o.data.materials if m)
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        p = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if p is None:
            continue
        outs = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"]
        for o in outs:                                       # make the Principled output the active one
            linked = any(l.from_node == p for l in o.inputs[0].links)
            o.is_active_output = linked
            if linked:
                o.target = "ALL"
        if m.name in skin:
            p.inputs["Subsurface Weight"].default_value = 0.18
            p.inputs["Subsurface Radius"].default_value = (0.9, 0.45, 0.3)
            p.inputs["Subsurface Scale"].default_value = 0.05
            p.inputs["Roughness"].default_value = 0.48
            p.inputs["Coat Weight"].default_value = 0.08
        elif p.inputs["Metallic"].default_value < 0.5 and p.inputs["Roughness"].default_value > 0.4:
            # soft fabric/clay: fine noise bump + a touch of sheen so it reads as material, not plastic
            tex = nt.nodes.new("ShaderNodeTexNoise")
            tex.inputs["Scale"].default_value = 180.0
            tex.inputs["Detail"].default_value = 4.0
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = 0.08
            nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], p.inputs["Normal"])
            p.inputs["Sheen Weight"].default_value = 0.25
            p.inputs["Sheen Roughness"].default_value = 0.4


# ---------------------------------------------------------------- the authored shots
def build():
    global O
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    O = bpy.data.objects                 # re-bind after loading (the old collection is freed)
    sc = bpy.context.scene
    sc.frame_end = END
    all_frames = list(range(LAPTOP[0], SLEEP[1] + 1))

    # base: the v4 night apartment (frame 20: hoodie, window, night) + the desk from the week-later shot
    clone(20, [LAPTOP[0], SLEEP[1] + 5])
    office = ["Home office"] + [c.name for c in O["Home office"].children_recursive]
    clone(760, [LAPTOP[0], SLEEP[1] + 5], only=set(office))
    for f in (LAPTOP[0], SLEEP[1] + 5):
        key(O["Home office"], "scale", (1, 1, 1), f, "CONSTANT")
    phone = ["Sami phone"] + [c.name for c in O["Sami phone"].children_recursive] + ["To Mama"]
    for f in (LAPTOP[0],):
        for n in ("Sami phone", "To Mama"):
            key(O[n], "scale", (0, 0, 0), f, "CONSTANT")
    key(O["Sami"], "rotation_euler", (0, 0, 0), LAPTOP[0], "CONSTANT")
    key(O["Sami"], "location", (0, 0, 0), LAPTOP[0], "CONSTANT")

    scr, em = screen_plane()
    red = add_light("Rejected glow", "AREA", 0.0, (1.0, 0.12, 0.10), (0, -0.95, 1.55), (math.radians(-90), 0, 0), 0.9)
    red.rotation_euler = Euler((math.radians(90), 0, math.radians(180)))          # points at Sami (+Y)
    moon = add_light("Moon key", "AREA", 0.0, (0.55, 0.65, 1.0), (-3.2, 3.6, 3.4), (0, 0, 0), 3.0)
    moon.rotation_euler = (Vector((0, 0, 1.4)) - moon.location).to_track_quat("-Z", "Y").to_euler()
    for o in (red, moon):
        light_key(o, 1, 0.0, "CONSTANT")
        light_key(o, LAPTOP[0] - 1, 0.0, "CONSTANT")
        light_key(o, SLEEP[1] + 1, 0.0, "CONSTANT")
    light_key(moon, LAPTOP[0], 180.0, "CONSTANT")
    light_key(moon, SLEEP[1], 120.0, "CONSTANT")

    # --- 1. over the shoulder: the inbox, then REJECTED (stamp lands at frame +60)
    a, b = LAPTOP
    stamp = a + 60
    # his point of view: the screen fills the frame, slow push in
    camera(a, (0.03, -0.18, 2.08), (0.0, -1.08, 1.55), 25, 1.05)
    camera(b, (0.01, -0.30, 2.02), (0.0, -1.08, 1.55), 27, 0.92)
    for n in ("Neck",):
        ns = O[n].scale.copy()
        key(O[n], "scale", (0, 0, 0), a, "CONSTANT")
        key(O[n], "scale", tuple(ns), HANDS[0], "CONSTANT")
    hs = O["Head • Sami"].scale.copy()
    key(O["Head • Sami"], "scale", (0, 0, 0), a, "CONSTANT")            # we are behind his eyes
    key(O["Head • Sami"], "scale", tuple(hs), HANDS[0], "CONSTANT")
    for f, (hl, hr) in ((a, ((-0.22, -0.72, 1.27), (0.22, -0.72, 1.27))),
                        (a + 14, ((-0.18, -0.74, 1.28), (0.25, -0.71, 1.26))),
                        (a + 28, ((-0.24, -0.71, 1.26), (0.20, -0.74, 1.28))),
                        (stamp - 2, ((-0.22, -0.72, 1.27), (0.22, -0.72, 1.27))),
                        (stamp + 6, ((-0.26, -0.62, 1.34), (0.26, -0.62, 1.34))),
                        (b, ((-0.26, -0.62, 1.34), (0.26, -0.62, 1.34)))):
        pose_arm("L", hl, (-0.6, -0.2, -1), f)
        pose_arm("R", hr, (0.6, -0.2, -1), f)
    head(a, (0.28, 0, 0.0)); head(stamp - 1, (0.30, 0, 0.0))
    head(stamp + 4, (0.02, 0, 0.0), (0.0, 0.02, 2.17)); head(b, (0.05, 0, 0.02), (0.0, 0.02, 2.17))
    eyes(a, 0.8); eyes(stamp + 2, 1.0); eyes(b, 1.0)
    mouth(a, "flat"); mouth(stamp + 3, "frown")
    nt = scr.data.materials[0].node_tree
    EP = f'nodes["{em.name}"].inputs[1].default_value'
    key(nt, EP, 1.4, 1, "CONSTANT")
    light_key(red, a, 0.0, "CONSTANT")
    for i, f in enumerate(range(stamp, HANDS[1] + 1, 6)):
        light_key(red, f, 520.0 if i % 2 == 0 else 220.0, "LINEAR")

    # --- 2. head in hands (front, red light on his face)
    a, b = HANDS
    camera(a, (-0.45, -2.6, 3.05), (0.0, -0.1, 1.95), 46, 2.85)
    camera(b, (-0.30, -2.2, 2.95), (0.0, -0.1, 1.95), 52, 2.45)
    pose_arm("L", (-0.26, -0.62, 1.34), (-0.6, -0.2, -1), a)
    pose_arm("R", (0.26, -0.62, 1.34), (0.6, -0.2, -1), a)
    grab = a + 16
    for f in (grab, b):
        pose_arm("L", (-0.50, -0.30, 2.08), (-0.4, -1.0, -0.6), f, palm_roll=math.radians(-80))
        pose_arm("R", (0.50, -0.30, 2.08), (0.4, -1.0, -0.6), f, palm_roll=math.radians(80))
    head(a, (0.05, 0, 0.02), (0.0, 0.02, 2.17))
    head(grab, (0.32, 0, 0.0), (0.0, -0.06, 2.10))
    for j, f in enumerate(range(grab + 10, b, 18)):        # slow, defeated head shake
        head(f, (0.34, 0, 0.10 * (1 if j % 2 else -1)), (0.0, -0.06, 2.10))
    head(b, (0.36, 0, 0.0), (0.0, -0.07, 2.09))
    eyes(a, 1.0); eyes(grab, 0.35); eyes(b, 0.3)
    mouth(a, "frown")

    # --- 3. asleep on the bed, laptop light off
    a, b = SLEEP
    bed = O["Bed"].matrix_world.translation
    # lying on his back along X, head towards the pillow (-X), face up:
    # local Z -> world -X, local -Y (front) -> world +Z, local X -> world +Y
    rot = Matrix(((0, 0, -1), (1, 0, 0), (0, -1, 0))).to_euler()
    where = (bed.x + 1.30, bed.y + 0.02, 1.0)
    key_obj(O["Sami"], a, loc=where, rot=rot, interp="CONSTANT")
    key_obj(O["Sami"], b, loc=where, rot=rot, interp="CONSTANT")
    key_obj(O["Sami"], b + 1, loc=(0, 0, 0), rot=(0, 0, 0), interp="CONSTANT")
    for f in (a, b):
        pose_arm("L", (-0.40, -0.05, 0.95), (-1, 0.2, 0), f, "CONSTANT")
        pose_arm("R", (0.40, -0.05, 0.95), (1, 0.2, 0), f, "CONSTANT")
    head(a, (0.0, 0, 0.18), interp="CONSTANT"); head(b, (0.0, 0, 0.18), interp="CONSTANT")
    eyes(a, 0.05, "CONSTANT"); eyes(b, 0.05, "CONSTANT")
    mouth(a, "flat")
    key(O["Home office"], "scale", (0, 0, 0), a, "CONSTANT")
    key(O["Home office"], "scale", (1, 1, 1), b + 1, "CONSTANT")
    camera(a, (bed.x + 0.3, bed.y - 2.7, 3.5), (bed.x - 0.5, bed.y, 0.95), 32, 3.3)
    camera(b, (bed.x + 0.1, bed.y - 2.3, 3.2), (bed.x - 0.6, bed.y, 0.95), 36, 2.9)
    light_key(red, a, 0.0, "CONSTANT")
    key(nt, EP, 1.4, a - 1, "CONSTANT")
    key(nt, EP, 0.0, a, "CONSTANT")
    key(nt, EP, 1.4, b + 1, "CONSTANT")

    # hide the screen plane outside the night shots
    for f, s in ((1, 0), (LAPTOP[0], 1), (SLEEP[1] + 1, 0)):
        key(scr, "scale", (1.22 * s, 0.74 * s, 1), f, "CONSTANT")

    # markers for the authored shots
    for name, (fa, _) in (("v6 laptop", LAPTOP), ("v6 hands", HANDS), ("v6 sleep", SLEEP)):
        sc.timeline_markers.new(name, frame=fa)
    sc.timeline_markers.new("v6 end", frame=SLEEP[1] + 1)

    materials()
    bpy.ops.wm.save_as_mainfile(filepath=str(DST), compress=True)
    print("saved", DST)


if __name__ == "__main__":
    build()
