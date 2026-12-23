"""Composite, score and encode Three Wishes v6 (run from ads_v6/):

    python assemble_v6.py [--preview 30,300,...]

Reuses the v4 finishing code (skies, grade, cards, end card, instruments). v6 adds: the laptop
email warped onto the 3D screen, the full-screen Rolefora pages (build/ui), per-segment overlays,
fades, and a score written for the v6 cut. Outputs build/deliver/Three-Wishes-v6-EN.mp4 (voiced)
and -AR.mp4 (Arabic captions, music only).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import timeline as T  # noqa: E402

BUILD = HERE / "build"
os.chdir(HERE / "src")                      # the v4 compositor loads fonts/ relatively
sys.path.insert(0, str(HERE / "src"))
import compose_v4 as C  # noqa: E402

C.DIALOGUE = []                             # v6 draws its own captions, timed to the voices
OLD_OVERLAYS = {"one_job", "week_later", "calling_home", "end"}   # v4 cards still fit these shots


def mood(old: float) -> str:
    if old >= 1000:
        return "night"
    return "night" if old <= 72 else "dusk" if old < 237 else "magic" if old < 697 else "morning" if old <= 840 else "sunrise"


SEG_START: dict[str, int] = {}


def local_index(fr) -> int:
    return fr["i"] - SEG_START[fr["seg"]]


def warp_laptop(im: Image.Image, fr) -> Image.Image:
    """Put the email UI onto the 3D laptop screen using the corners tracked by render_v6."""
    j = BUILD / "screen" / f"{fr['i']:05d}.json"
    ui = BUILD / "ui" / "laptop" / f"{local_index(fr):04d}.jpg"
    if not (j.exists() and ui.exists()):
        return im
    c = json.loads(j.read_text())
    sx, sy = C.W / c["w"], C.H / c["h"]
    pts = [(x * sx, y * sy) for x, y in c["pts"]]
    dst = np.float32([pts[3], pts[2], pts[1], pts[0]])          # the plane's UVs run the other way
    src_img = cv2.imread(str(ui))
    h, w = src_img.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]), dst)
    warped = cv2.warpPerspective(src_img, M, (C.W, C.H), flags=cv2.INTER_LINEAR)
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (C.W, C.H))
    mask = cv2.GaussianBlur(mask, (3, 3), 0)
    rgb = cv2.cvtColor(warped, cv2.COLOR_BGR2RGB)
    mode = im.mode
    out = im.convert("RGB")
    out.paste(Image.fromarray(rgb), (0, 0), Image.fromarray(mask))
    return out.convert(mode)


def base(fr) -> Image.Image:
    old = fr["old"]
    f = int(round(old))
    if fr["kind"] == "ui":
        return Image.open(BUILD / "ui" / f"{fr['seg']}_{'ar' if fr.get('ar') else 'en'}" / f"{local_index(fr):04d}.jpg").convert("RGBA")
    if fr["kind"] == "2d":
        return C.sky("editor" if f <= 696 else "brand").copy()
    src = Image.open(BUILD / "frames" / f"{fr['i']:05d}.png").convert("RGBA")
    if src.size != (C.W, C.H):
        src = src.resize((C.W, C.H), Image.Resampling.LANCZOS)
    typ = mood(old)
    im = C.sky(typ).copy()
    im.paste(src, mask=src.getchannel("A"))
    table = {"night": [(.686, 2), (.786, 6), (.968, 18)], "morning": [(1.11, 6), (1.058, 5), (.984, 5)],
             "dusk": [(1.127, 6), (.984, 0), (1.016, 9)], "magic": [(1.124, 9), (1.017, 0), (1.01, 5)],
             "sunrise": [(1.18, 8), (1.079, 6), (1.012, 7)]}[typ]
    im = im.point([min(255, int(v * a + t)) for a, t in table for v in range(256)])
    im = ImageEnhance.Color(im).enhance(1.06)
    im.paste((17, 8, 47), (0, 0, C.W, C.H), C.mask(0))
    if fr["seg"] == "laptop":
        im = warp_laptop(im, fr)
    if f >= 1000 or f <= 72:
        C.screen(im, "#7096ff", 1, .30)
    if 72 < f <= 236:
        C.screen(im, "#ff8735", 2, .33)
    if 236 < f <= 576:
        C.screen(im, "#fc894d", 3, .26)
    if 696 < f <= 900:
        C.screen(im, "#ffca89", 2, .41)
    if 841 <= f <= 900:
        C.screen(im, "#ffcb71", 4, .112)
    return im


def fade(im: Image.Image, k: float, color=(0, 0, 0)) -> Image.Image:
    if k <= 0:
        return im
    return Image.blend(im.convert("RGB"), Image.new("RGB", im.size, color), min(1.0, k)).convert(im.mode)


def frame(fr, tl, ar: int) -> Image.Image:
    f = int(round(fr["old"]))
    fr = {**fr, "ar": ar}
    im = base(fr)
    seg = next(s for s in tl if s["name"] == fr["seg"])
    age = local_index(fr) + 1
    remain = round(seg["len"] * T.FPS) - age
    t_ = lambda en, a: a if ar else en  # noqa: E731
    if fr["seg"] in OLD_OVERLAYS:
        im = C.layer(im, f, ar)
    elif seg.get("tag"):
        C.paste(im, C.tag(t_(seg["tag"][0].upper(), seg["tag"][1])), 215, age - 2, min(remain, 70 - age))
    if fr["seg"] == "mama_call":
        C.paste(im, C.card("mama", ar), 350, age - 4, 66 - age, round(6 * np.sin(age * 2) * C.gauss(age, 8, 4)))
    if fr["kind"] in ("ui",) or fr["seg"] == "laptop":
        C.dram(ImageDraw.Draw(im), ar, 1765 if fr["kind"] == "ui" else 1621)  # below the captions
    t = fr["t"]
    for s in tl:
        if s["name"] == "end":
            continue
        for l in s["lines"]:
            if l["t0"] - 0.08 <= t <= l["t1"] + 0.25:
                a_ = (t - l["t0"]) * T.FPS + 1
                r_ = (l["t1"] + 0.25 - t) * T.FPS
                who = "G" if l["who"] == "G" else "S"
                txt = l["ar"] if ar else l["en"]
                y = {"calling_home": 1436, "week_later": 430}.get(s["name"], 1461)
                if s["kind"] == "ui":
                    y = 1540
                C.paste(im, C.caption(who, txt), y, a_, r_)
    # transitions
    local = fr["local"]
    if fr["seg"] == "sleep":
        im = fade(im, (local - (seg["len"] - 0.9)) / 0.8)
    if fr["seg"] == "next_day":
        im = fade(im, 1 - local / 0.6)
    if fr["seg"] == "laptop":
        im = fade(im, 1 - local / 0.5)
    if fr["kind"] == "ui" and local < 0.17:                     # the genie's snap into the shortcut
        im = fade(im, 1 - local / 0.17, (255, 246, 214))
    return im.convert("RGB")


# ------------------------------------------------------------------ sound
def score(tl, total: float, voices_dir: Path | None) -> Path:
    """Score written for the v6 cut with the v4 instruments: sad keys at night, the alarm on the
    stamp, wind in the desert, the genie's magic, the record scratch, plucks under the product
    pages, and the warm major finish."""
    src = (HERE / "src" / "score_v4.py").read_text().replace("mixfilm(40);mixfilm(15)", "")
    ns: dict = {}
    exec(compile(src, "score_v4", "exec"), ns)
    sr = ns["sr"]
    d = int(np.ceil(total)) + 2
    ns["out"] = np.zeros((d * sr, 2))
    S = {s["name"]: s for s in tl}
    st = lambda n: S[n]["start"]  # noqa: E731
    ln = lambda n: S[n]["len"]  # noqa: E731
    g = ns
    # night: slow minor keys, the stamp alarm, Mama's ring
    for i, (t, k) in enumerate([(0, 50), (.5, 57), (1.1, 65), (2.6, 64), (4.8, 46), (5.2, 53), (5.9, 62), (7.6, 64),
                                (9.4, 45), (9.9, 57), (11.6, 61), (13.2, 50), (14.8, 46), (15.6, 53)]):
        g["keys"](t, k, 2.8, .15 if k > 55 else .18, .2 * (-1) ** i)
    stamp = st("laptop") + ln("laptop") * 60 / 99
    g["hit"](stamp, .3, .32); g["alert"](stamp); g["buzz"](stamp + .35); g["alert"](stamp + .7)
    g["noise"](stamp, .5, 120, 900, .2, 0, 1)
    for j in range(2):                                              # phone ring
        for q in range(6):
            g["note"](st("mama_call") + .1 + j * .9 + q * .07, 88 if q % 2 else 84, .12, .07, .1, "bell")
    g["wind"](st("sleep"), ln("sleep") + 1.5)
    # desert
    g["wind"](st("next_day"), 9.0)
    g["clink"](st("brass") + ln("brass") * .55)
    g["magic"](st("three_wishes") + .2); g["twinkle"](st("three_wishes") + 2.6)
    g["scratch"](st("their_wish") + .05)
    g["hit"](st("their_wish") + .9, .2, .18)
    # product pages + memory: plucked groove
    bars = [(50, [65, 69, 74, 77]), (45, [64, 67, 73, 76]), (46, [62, 65, 69, 74]), (48, [64, 67, 72, 76])]
    t, i = st("ui_cv"), 0
    while t < st("one_job") + ln("one_job"):
        r, notes = bars[i % 4]
        g["pluck"](t, r, .581, .21, -.126); g["pluck"](t + .622, r + 7, .451, .12, -.094)
        for j, k in enumerate(notes):
            g["pluck"](t + .301 + (j % 2) * .621 + .024 * (j // 2), k, .35, .11, (j - 2) * .218)
        if i % 2 == 0:
            g["pluck"](t + .77, notes[-1] + 2, .315, .08, .194)
        t += 1.243; i += 1
    for n in ("ui_cv", "ui_fix", "ui_match", "ui_portfolio"):
        g["swipe"](st(n))
    g["pen"](st("ui_cv") + 1.5); g["pen"](st("ui_fix") + .2)
    for q in range(12):
        g["tap"](st("ui_fix") + .7 + q * .09, .2 * (-1) ** q)
    g["twinkle"](st("ui_match") + 2.2); g["tap"](st("ui_portfolio") + 2.0)
    for q in range(5):
        g["tap"](st("one_job") + .8 + q * .085)
    g["alert"](st("week_later") + .2, 1)
    # warm finish
    chords = [[46, 53, 62, 65, 69], [48, 55, 60, 64, 67], [50, 57, 62, 65, 69], [41, 48, 57, 64, 69], [41, 48, 57, 60, 65]]
    T0 = st("week_later")
    for j, c in enumerate(chords):
        tt = T0 + j * 2.6
        for q, k in enumerate(c):
            g["keys"](tt + q * .021, k, 2.5, .12 if q < 2 else .085, (q - 2) * .16)
            if q:
                g["strings"](tt, k, 2.5, .042, (q - 2) * .31)
    for q, k in enumerate([69, 72, 77, 81]):
        g["note"](st("end") + .5 + .083 * q, k, 2.0, .085, .227, "bell")
    out = ns["out"]
    for delay, gain in [(.053, .114), (.117, .083), (.201, .071), (.337, .053)]:
        n = int(sr * delay); out[n:] += out[:-n, ::-1] * gain
    out[-22500:] *= np.linspace(1, 0, 22500)[:, None]
    music = (.921 * np.tanh(out * 1.83)).astype(np.float32)
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    voice = np.zeros(len(music), np.float32)
    if voices_dir and voices_dir.exists():
        import soundfile as sf
        for seg in tl:
            for l in seg["lines"]:
                p = voices_dir / f"{l['id']}.wav"
                if not p.exists():
                    continue
                v, vsr = sf.read(p, dtype="float32")
                if vsr != sr:
                    v = resample_poly(v, sr, vsr).astype(np.float32)
                if l["who"] == "M":                       # Mama is on the phone: band-limit her voice
                    from scipy.signal import butter, sosfilt
                    v = sosfilt(butter(4, [300, 3400], btype="band", output="sos", fs=sr), v).astype(np.float32) * 1.4
                i = int(l["t0"] * sr)
                n = min(len(v), len(voice) - i)
                voice[i:i + n] += v[:n] * 0.95
        env = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same")
        duck = 1 - 0.55 * np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
        music = music * duck[:, None]
    n = int(total * sr)
    mixdown = 0.95 * np.tanh((music + voice[:, None])[:n] * 1.1)
    voiced = BUILD / "mix_en.wav"
    wavfile.write(voiced, sr, (mixdown * 32767).astype(np.int16))
    wavfile.write(BUILD / "mix_ar.wav", sr, ((0.95 * np.tanh(music[:n] * 1.1)) * 32767).astype(np.int16))
    return voiced


def encode(tl, frames, ar: int, wav: Path, out: Path):
    ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-video_size", f"{C.W}x{C.H}", "-r", "24", "-i", "pipe:0", "-i", str(wav),
                           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                           str(out)], stdin=subprocess.PIPE)
    for fr in frames:
        ff.stdin.write(frame(fr, tl, ar).tobytes())
        if fr["i"] % 120 == 0:
            print(f"{'AR' if ar else 'EN'} {fr['i']}/{len(frames)}", flush=True)
    ff.stdin.close()
    assert ff.wait() == 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="comma-separated frame numbers -> build/preview/*.png")
    a = ap.parse_args(argv)
    tl = T.load(BUILD / "timeline.json")
    frames = T.frames(tl)
    for fr in frames:
        SEG_START.setdefault(fr["seg"], fr["i"])
    if a.preview:
        (BUILD / "preview").mkdir(parents=True, exist_ok=True)
        for i in map(int, a.preview.split(",")):
            for ar in (0, 1):
                frame(frames[i], tl, ar).save(BUILD / "preview" / f"{'ar' if ar else 'en'}_{i:05d}.png")
        return
    total = len(frames) / T.FPS
    wav = score(tl, total, BUILD / "voices")
    (BUILD / "deliver").mkdir(parents=True, exist_ok=True)
    encode(tl, frames, 0, wav, BUILD / "deliver" / "Three-Wishes-v6-EN.mp4")
    encode(tl, frames, 1, BUILD / "mix_ar.wav", BUILD / "deliver" / "Three-Wishes-v6-AR.mp4")
    print("done")


if __name__ == "__main__":
    main()
