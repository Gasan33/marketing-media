"""Three Wishes v6: the night-at-the-laptop opening, the genie's shortcut, full-screen Rolefora.

Each segment re-times a range of the v4 timeline (old frames, 24 fps) to a new length that fits
its spoken lines. New frames map to fractional old frames, so the 3D pass is rendered with
Blender subframes: every output frame is a unique pose (animated "on ones").
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

FPS = 24
HERE = Path(__file__).resolve().parent

# voices (Kokoro, Apache-2.0): Sami = young man, Nuri the genie = older, theatrical, Mama = warm
VOICES = {"S": "am_michael", "G": "bm_george", "M": "af_heart"}
SPEED = {"S": 1.0, "G": 0.92, "M": 1.0}
LANG = {"S": "en-us", "G": "en-gb", "M": "en-us"}


@dataclass
class Seg:
    name: str
    old: tuple[int, int]               # inclusive v4 frame range
    min_s: float                       # minimum new length (seconds)
    lines: list = field(default_factory=list)   # (speaker, en, ar, start_offset_s or None = after previous)
    kind: str = "3d"                   # 3d = Blender pass + overlays; 2d = overlays only (editor, end card)
    tag: tuple | None = None           # (en, ar) small top label


SEGMENTS = [
    # night: the laptop, the rejection, Mama, sleep
    Seg("laptop", (1001, 1100), 4.6, [("S", "Application number fifty-two...", "الطلب رقم اثنين وخمسين...", 0.3)],
        tag=("Dubai  /  2:14 AM", "دبي، ٢:١٤ صباحاً")),
    Seg("hands", (1101, 1230), 4.8, [("S", "Why doesn't anyone|even reply?", "ليش ولا أحد|حتى يرد؟", 1.5)]),
    Seg("mama_call", (1, 72), 5.2,
        [("M", "Any news, habibi?", "في جديد يا حبيبي؟", 0.9),
         ("S", "Not yet, Mama.", "مو بعد يا ماما.", None)]),
    Seg("sleep", (1231, 1350), 3.4),
    # the next day: desert, lamp, genie
    Seg("next_day", (73, 140), 3.0, tag=("Next day  /  Al Qudra desert", "اليوم التالي، صحراء القدرة")),
    Seg("brass", (157, 183), 2.2),
    Seg("why_not", (184, 236), 3.2, [("S", "Sure. Why not?", "يلا... ليش لا؟", 0.6)]),
    Seg("three_wishes", (237, 300), 5.0,
        [("G", "Ahhh... finally free!|Three wishes...|anything you want!", "آآه... أخيراً حر!|ثلاث أمنيات...|اطلب أي شي!", 1.0)]),
    Seg("a_job", (301, 326), 2.0, [("S", "I want a job.", "أبغى وظيفة.", 0.3)]),
    Seg("their_wish", (327, 400), 6.0,
        [("G", "A job?!", "وظيفة؟!", 0.9),
         ("G", "That's above|my pay grade.", "هذي فوق طاقتي.", None),
         ("G", "But... I know a shortcut.", "بس... عندي لك اختصار.", None)]),
    # Rolefora, full screen (honest product claims only)
    Seg("ui_cv", (0, 0), 5.0,
        [("G", "\"Responsible for social media\"?|Habibi, my lamp is|responsible for oil.",
          "«مسؤول عن السوشيال ميديا»؟|يا حبيبي، حتى مصباحي|مسؤول عن الزيت!", 0.5)], kind="ui"),
    Seg("show_me", (448, 490), 3.0, [("G", "What did you actually do?", "إيش سويت بالضبط؟", 0.3)]),
    Seg("remembers", (491, 576), 6.6,
        [("S", "I made short videos|for a café workshop...", "صوّرت فيديوهات قصيرة|لورشة في كافيه...", 0.3),
         ("S", "and we filled every seat.", "وكل الكراسي انحجزت!", None),
         ("G", "THAT goes on your CV.", "هذا اللي ينكتب في سيرتك!", None)]),
    Seg("ui_fix", (0, 0), 4.4, [("G", "Same story.|Told right.", "نفس القصة.|بس محكية صح.", 0.6)], kind="ui"),
    Seg("ui_match", (0, 0), 4.8, [("G", "Now check it against|the job you want.", "والحين قارنها|بالوظيفة اللي تبغاها.", 0.5)], kind="ui"),
    Seg("ui_portfolio", (0, 0), 4.4, [("G", "And show your work.|One link.", "واعرض شغلك.|في لينك واحد.", 0.5)], kind="ui"),
    Seg("one_job", (697, 750), 3.0),
    Seg("week_later", (751, 792), 3.4, [("S", "No way...", "مستحيل...", 1.5)]),
    Seg("calling_home", (793, 840), 4.8,
        [("S", "Mama... I have an interview!", "ماما... عندي مقابلة!", 0.3),
         ("M", "Habibi! I knew it!", "حبيبي! كنت عارفة!", None)]),
    Seg("two_left", (841, 870), 2.6, [("G", "You still have two wishes.", "باقي لك أمنيتين.", 0.2)]),
    Seg("keep_them", (871, 900), 2.8, [("S", "Keep them. I've got this.", "خلّهم لك. أنا قدها.", 0.25)]),
    Seg("end", (901, 960), 4.2, [("G", "No lamp needed.", "ما تحتاج مصباح.", 0.6)], kind="2d"),
]

# segments where the v4 compositor shows its own UI cards (kept as-is, re-timed)
OLD_SKY = None


def plan(durations: dict[str, float] | None = None, gap: float = 0.18, tail: float = 0.45):
    """Return the finished timeline: segments with start/len (s) and lines with absolute times.
    `durations` maps line id -> seconds of synthesized speech (estimates are used if missing)."""
    out, t = [], 0.0
    for si, seg in enumerate(SEGMENTS):
        lines, cursor = [], 0.0
        for li, (who, en, ar, at) in enumerate(seg.lines):
            lid = f"{si:02d}-{li}"
            d = (durations or {}).get(lid) or estimate(en, who)
            start = at if at is not None else cursor + gap
            lines.append({"id": lid, "who": who, "en": en, "ar": ar, "start": start, "dur": d})
            cursor = start + d
        length = max(seg.min_s, cursor + tail)
        out.append({"name": seg.name, "old": list(seg.old), "kind": seg.kind, "tag": seg.tag, "start": t, "len": length,
                    "lines": [{**l, "t0": t + l["start"], "t1": t + l["start"] + l["dur"]} for l in lines]})
        t += length
    return out


def estimate(text: str, who: str) -> float:
    words = len(text.replace("|", " ").split())
    return 0.35 + words / (2.6 * SPEED[who])


def frames(tl) -> list[dict]:
    """One entry per output frame: segment, kind, fractional old frame."""
    res, n = [], 0
    for seg in tl:
        count = round(seg["len"] * FPS)
        a, b = seg["old"]
        for k in range(count):
            u = k / max(1, count - 1)
            res.append({"i": n, "seg": seg["name"], "kind": seg["kind"], "old": a + (b - a) * u, "t": n / FPS,
                        "u": u, "local": k / FPS})
            n += 1
    return res


def load(path: Path = HERE / "build" / "timeline.json"):
    return json.loads(Path(path).read_text())


if __name__ == "__main__":
    tl = plan()
    print(f"{sum(s['len'] for s in tl):.1f}s, {len(frames(tl))} frames, "
          f"{sum(1 for f in frames(tl) if f['kind'] == '3d')} rendered in 3D")
    print(f"stamp lands at {tl[0]['len'] * 60 / 99:.2f}s")
    for s in tl:
        print(f"{s['start']:6.2f} {s['len']:5.2f} {s['name']}")
