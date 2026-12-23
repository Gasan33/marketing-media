"""Blender pass for Three Wishes v6 (run with the bpy module, Python 3.13):

    python render_v6.py --chunk 0 --of 12 [--samples 24] [--scale 75]

v6 on top of v5: the v6 blend (authored night shots), a rim light, procedural life (breathing,
head sway and speech nods, genie float, blinks kept from v4), and per-frame laptop-screen corners
for the UI composite (build/screen/NNNNN.json).

* opens the v4 scene, smooths its on-twos keys into on-ones motion (no blending across cuts),
* switches Workbench -> Cycles (denoised) with a key light and ambient that follow the mood,
* renders each new frame at its fractional v4 frame (subframes) with lip-sync from the voices.
Output: build/frames/NNNNN.png (RGBA; the sky and overlays are composited later).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import bpy

import timeline as T

SRC = T.HERE / "src" / "Three-Wishes-v6.blend"
OUT = T.HERE / "build"
SAMI = ("Voice", "Frown", "Smile")
NURI = ("Voice.001", "Frown.001", "Smile.001")


def _fcurves(action):
    fc = getattr(action, "fcurves", None)
    if fc is not None:
        return list(fc)
    return [f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves]


def smooth_on_ones(scene):
    """v4 holds each pose for two frames. Drop the held duplicates and interpolate, except into a
    cut (the key before each shot marker stays CONSTANT so shots never blend)."""
    cuts = sorted(m.frame for m in scene.timeline_markers)
    for act in bpy.data.actions:
        for fc in _fcurves(act):
            pts = fc.keyframe_points
            if len(pts) < 3 or fc.data_path.startswith("hide"):
                continue
            prev, drop = None, []
            for i, k in enumerate(pts):
                if prev is not None and abs(k.co.y - prev) < 1e-6 and (int(k.co.x) % 2 == 0):
                    drop.append(i)
                prev = k.co.y
            for i in reversed(drop):
                pts.remove(pts[i], fast=True)
            fc.update()
            for k in pts:
                k.interpolation = "BEZIER"
                k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
            for c in cuts:                               # hold into each cut
                before = [k for k in pts if k.co.x < c]
                if before:
                    before[-1].interpolation = "CONSTANT"
            fc.update()


MOODS = {  # v4 compositor sky per old-frame range -> key light colour / energy, ambient
    "night": ((0.55, 0.65, 1.0), 1.6, (0.20, 0.22, 0.45), 0.55),
    "dusk": ((1.0, 0.62, 0.40), 3.2, (0.55, 0.36, 0.42), 0.6),
    "magic": ((1.0, 0.70, 0.42), 3.4, (0.55, 0.38, 0.50), 0.65),
    "morning": ((1.0, 0.95, 0.85), 3.6, (0.55, 0.70, 0.95), 0.7),
    "sunrise": ((1.0, 0.78, 0.55), 3.4, (0.70, 0.50, 0.60), 0.7),
}


def mood(old: float) -> str:
    if old >= 1000:
        return "night"
    return "night" if old <= 72 else "dusk" if old < 237 else "magic" if old < 697 else "morning" if old <= 840 else "sunrise"


def setup(samples: int, scale: int, engine: str = "cycles"):
    bpy.ops.wm.open_mainfile(filepath=str(SRC))
    sc = bpy.context.scene
    smooth_on_ones(sc)
    if engine == "workbench":            # the v4 look (fast, CPU-only): keep its own shading settings
        sc.render.resolution_percentage = scale
        sc.render.film_transparent = True
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGBA"
        return sc, None, None
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2
    sc.render.use_persistent_data = True
    sc.render.film_transparent = True
    sc.render.resolution_percentage = scale
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(52), math.radians(12), math.radians(-38)))
    sun = bpy.context.object; sun.data.angle = math.radians(5)
    bpy.ops.object.light_add(type="SUN", rotation=(math.radians(-58), math.radians(0), math.radians(160)))
    rim = bpy.context.object; rim.name = "Rim"; rim.data.energy = 2.2; rim.data.angle = math.radians(8)
    rim.data.color = (1.0, 0.86, 0.72)
    sc.view_settings.look = "None"
    w = sc.world; w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    out = next(n for n in w.node_tree.nodes if n.type == "OUTPUT_WORLD")
    w.node_tree.links.new(bg.outputs[0], out.inputs[0])
    return sc, sun, bg


BAKED: dict[str, list] = {}


def detach_mouths():
    """Take the mouth rig's scale curves out of the animation (render would re-apply them) and keep
    them to sample the v4 rest faces. The mouth is then driven per frame by `lips`."""
    for name in SAMI + NURI:
        o = bpy.data.objects.get(name)
        if not (o and o.animation_data and o.animation_data.action):
            continue
        fcs = [fc for fc in _fcurves(o.animation_data.action) if fc.data_path == "scale"]
        BAKED[name] = [[(k.co.x, k.co.y) for k in fc.keyframe_points] for fc in sorted(fcs, key=lambda f: f.array_index)]
        for fc in fcs:
            try:
                o.animation_data.action.fcurves.remove(fc)
            except AttributeError:                            # layered actions (4.4+)
                for layer in o.animation_data.action.layers:
                    for strip in layer.strips:
                        for bag in strip.channelbags:
                            if fc in list(bag.fcurves):
                                bag.fcurves.remove(fc)


def _baked(name, old):
    out = []
    for keys in BAKED.get(name, []):
        v = keys[0][1]
        for x, y in keys:
            if x <= old:
                v = y
            else:
                break
        out.append(v)
    return tuple(out) if out else (0, 0, 0)


def life(t: float, tl, voices):
    """Small procedural motion on top of the keys (delta transforms, never keyed):
    breathing, idle head sway, nods while speaking, the genie's float."""
    O = bpy.data.objects
    speak = {"S": 0.0, "G": 0.0}
    for seg in tl:
        for l in seg["lines"]:
            if l["t0"] <= t < l["t1"] and l["who"] in speak:
                env = voices.get(l["id"], {}).get("env", [])
                i = int((t - l["t0"]) * T.FPS)
                speak[l["who"]] = env[i] if i < len(env) else 0.0
    for head, who, ph in (("Head • Sami", "S", 0.0), ("Head • Nuri", "G", 1.7)):
        o = O.get(head)
        if o is None:
            continue
        e = speak[who]
        o.delta_rotation_euler = (0.025 * math.sin(t * 1.3 + ph) + 0.06 * e * math.sin(t * 9.0),
                                  0.02 * math.sin(t * 0.9 + ph),
                                  0.03 * math.sin(t * 0.7 + ph * 2) + 0.03 * e * math.sin(t * 5.0))
    for torso in ("Hoodie", "Cotton shirt"):
        o = O.get(torso)
        if o is not None:
            b = 1.0 + 0.012 * math.sin(t * 2.2)
            o.delta_scale = (b, b, 1.0 + 0.006 * math.sin(t * 2.2))
    nuri = O.get("Nuri")
    if nuri is not None:
        nuri.delta_location = (0, 0, 0.05 * math.sin(t * 1.6))
        nuri.delta_rotation_euler = (0, 0.03 * math.sin(t * 1.1), 0)
    for brow, who in (("Brow", "S"), ("Brow.001", "S")):
        o = O.get(brow)
        if o is not None:
            o.delta_location = (0, 0, 0.03 * speak[who])


def screen_corners(sc):
    """Laptop screen corners in output pixels (top-left, top-right, bottom-right, bottom-left)."""
    from bpy_extras.object_utils import world_to_camera_view
    from mathutils import Vector
    p = bpy.data.objects.get("Laptop screen")
    if p is None or p.matrix_world.to_scale().length < 1e-3:
        return None
    W = sc.render.resolution_x; H = sc.render.resolution_y
    pts = []
    for x, y in ((-0.5, 0.5), (0.5, 0.5), (0.5, -0.5), (-0.5, -0.5)):
        co = world_to_camera_view(sc, sc.camera, p.matrix_world @ Vector((x, y, 0)))
        pts.append((co.x * W, (1 - co.y) * H))
    return {"pts": pts, "w": W, "h": H}


def lips(frame_t: float, old: float, tl, voices):
    """Drive the mouth rig: open by the speech envelope while a character speaks."""
    O = bpy.data.objects
    talking = {}
    for seg in tl:
        for l in seg["lines"]:
            if l["t0"] <= frame_t < l["t1"] and l["who"] in "SG":
                env = voices.get(l["id"], {}).get("env", [])
                i = int((frame_t - l["t0"]) * T.FPS)
                talking[l["who"]] = env[i] if i < len(env) else 0.0
    for who, (voice, frown, smile) in (("S", SAMI), ("G", NURI)):
        if voice not in O:
            continue
        v, fr, sm = O[voice], O[frown], O[smile]
        fr.scale, sm.scale = _baked(frown, old), _baked(smile, old)
        if who in talking and talking[who] > 0.05:
            e = talking[who]
            v.scale = (0.72 + 0.1 * e, 1.0, 0.35 + 0.9 * e)
            fr.scale = sm.scale = (0, 0, 0)
        else:
            v.scale = (0, 0, 0)
            if fr.scale.length < 1e-3 and sm.scale.length < 1e-3:   # baked talk pose with no line: rest face
                happy = who == "G" or frame_t > _remember_t(tl)
                (sm if happy else fr).scale = (1, 1, 0.82 if happy else 0.49)


def _remember_t(tl):
    return next(s["start"] for s in tl if s["name"] == "remembers") + 2.0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--scale", type=int, default=75)
    ap.add_argument("--only", help="comma-separated new frame numbers (previews)")
    ap.add_argument("--engine", choices=["cycles", "workbench"], default="cycles")
    a = ap.parse_args(argv)
    tl = T.load()
    voices = json.loads((OUT / "voices.json").read_text()) if (OUT / "voices.json").exists() else {}
    todo = [f for f in T.frames(tl) if f["kind"] == "3d"]
    if a.only:
        want = {int(x) for x in a.only.split(",")}
        todo = [f for f in todo if f["i"] in want]
    else:
        todo = todo[a.chunk::a.of]
    sc, sun, bg = setup(a.samples, a.scale, a.engine)
    detach_mouths()
    (OUT / "frames").mkdir(parents=True, exist_ok=True)
    for n, f in enumerate(todo):
        path = OUT / "frames" / f"{f['i']:05d}.png"
        if path.exists():
            continue
        whole = int(math.floor(f["old"]))
        sc.frame_set(whole, subframe=f["old"] - whole)
        if sun is not None:
            col, energy, amb, amb_s = MOODS[mood(f["old"])]
            sun.data.color, sun.data.energy = col, energy
            bg.inputs[0].default_value = (*amb, 1); bg.inputs[1].default_value = amb_s
            rim = bpy.data.objects["Rim"]
            rim.data.color = (0.6, 0.7, 1.0) if mood(f["old"]) == "night" else (1.0, 0.86, 0.72)
            rim.data.energy = 1.4 if mood(f["old"]) == "night" else 2.4
        lips(f["t"], f["old"], tl, voices)
        life(f["t"], tl, voices)
        if f["seg"] == "laptop":
            c = screen_corners(sc)
            if c:
                (OUT / "screen").mkdir(parents=True, exist_ok=True)
                (OUT / "screen" / f"{f['i']:05d}.json").write_text(json.dumps(c))
        sc.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        if n % 10 == 0:
            print(f"chunk {a.chunk}: {n + 1}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
