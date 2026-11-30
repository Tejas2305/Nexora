"""NEXORA final film.  python video/final/build_final.py [--preview] [--only=a,b]  ->  video/NEXORA_DEMO_FINAL.mp4

Edit-only: the website recordings in video/clips/ are never re-recorded or modified. Frames are extracted into
video/final/build/ and composed in video/final/motion_final.html (camera moves + highlights on the real interface).
Narration: ONE voice (en-US-AvaMultilingualNeural), cached by a hash of voice+text so stale audio can never be reused.
Music: ONE synthesised composition with a build-up arc, plus subtle typing / search / confirm sounds.
"""
import asyncio
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

FINAL = Path(__file__).resolve().parent
HERE = FINAL.parent
CLIPS = HERE / "clips"
WORK = FINAL / "build"
TTS = WORK / "tts"
FPS, SR, CLIPFPS = 30, 48000, 25
OV = 0.5                                  # scenes overlap by this long: a dissolve over a constant background
VOICE = "en-US-AvaMultilingualNeural"
RATE = "+2%"
LINE_FX = "highpass=f=70,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=1.5,acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3"
BENCH = ["Official dev set", "Hand-authored set", "Adversarial corrections", "Unseen correction cues", "Fresh generator D"]
GREEN, AMBER, BLUE = "#3ddc84", "#ffb020", "#6ea8ff"


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


def inv(m, c):
    """Clip time -> scene time through the piecewise-linear time map."""
    for (t0, c0), (t1, c1) in zip(m, m[1:]):
        if c0 <= c <= c1 and c1 > c0:
            return t0 + (c - c0) / (c1 - c0) * (t1 - t0)
    return m[0][0] if c < m[0][1] else m[-1][0]


# ------------------------------------------------------------------------------------------------ the script
CARD = (230, 596, 1460, 296)        # the Result card in the scrolled Test Lab view (frame px)
COUNTER = (1440, 440, 240, 80)      # "1 candidate" counter in the Test Lab status panel


def S(name, kind, **kw):
    return dict(name=name, kind=kind, lines=[], caps=[], hl=[], sfx=[], tags={}, **kw)


# Clip timings were measured on the recordings. The app now answers faster, so the Shop clip is re-mapped piece by piece
# (old time -> new time); the Test Lab clips are shifted by how much later or earlier their "action start" mark landed.
REF_ACT = {"lab_clean": 2.7, "lab_corr": 2.6, "lab_hin": 2.7, "lab_fail": 2.7}
ANCH = [(0.0, -2.0), (6.0, 4.0), (7.2, 5.2), (9.2, 7.2), (11.2, 8.2), (14.2, 11.2), (18.2, 14.2), (30.0, 26.0)]


def adj(c):
    for (a0, b0), (a1, b1) in zip(ANCH, ANCH[1:]):
        if a0 <= c <= a1:
            return b0 + (c - a0) / (a1 - a0) * (b1 - b0)
    return c - 4.0


def lab_shift(name, m):
    marks = json.loads((CLIPS / "marks.json").read_text(encoding="utf-8"))
    d = marks[name]["act"] - REF_ACT[name]
    m2 = [(t, c + d) for t, c in m]
    return m2, (lambda c: inv(m2, c + d)), d


def build_scenes():
    sc = []
    # 1 -- hook ---------------------------------------------------------------------------------------------
    s = S("hook", "hook")
    s["lines"] = [dict(text="Every shopping search starts with a finished sentence.", at=0.7),
                  dict(text="But what if the search could begin before the sentence ends?", tag="q", gap=0.4)]
    s["sfx"] = [(0.9 + i * 0.2, "click") for i in range(0, 18)]
    sc.append(s)
    # 2 -- problem ------------------------------------------------------------------------------------------
    s = S("problem", "problem")
    s["lines"] = [dict(text="A typical assistant waits for the whole request, then searches.", at=0.5),
                  dict(text="After one word, seventy four products are left.", tag="n74", gap=0.5),
                  dict(text="After three, seventeen.", tag="n17", gap=0.35),
                  dict(text="After five, just four.", tag="n4", gap=0.35)]
    s["sfx"] = [(1.3 + i * 0.5, "click") for i in range(8)]
    sc.append(s)
    # 3 -- reveal -------------------------------------------------------------------------------------------
    s = S("reveal", "reveal")
    s["lines"] = [dict(text="This is Nexora. Commerce that thinks ahead.", at=1.2)]
    sc.append(s)
    # 4 -- shop: the real storefront, one shopper ------------------------------------------------------------
    m = [(t, adj(c)) for t, c in [(0, 5.2), (2.6, 6.0), (16.9, 14.6), (19.7, 18.2), (24.5, 19.6)]]
    T = lambda c: inv(m, adj(c))
    s = S("shop", "site", clip="shop", win=(adj(4.4), adj(21.5)), map=m, label="LIVE · THE REAL PRODUCT")
    s["lines"] = [dict(text="Here's the real Nexora storefront. A shopper starts typing.", at=0.5),
                  dict(text="Blue. A colour. Seventy four products left.", at=T(7.0) - 0.3),
                  dict(text="Running shoes. Seventeen.", at=T(9.0) - 0.3),
                  dict(text="Size nine. Just four.", at=T(11.0) - 0.3),
                  dict(text="And a budget: under six thousand.", at=T(14.0) - 0.3),
                  dict(text="Four products fit, so Nexora doesn't guess. It waits for the full request.", at=T(18.2) - 1.0)]
    s["caps"] = [["One shopper · one request", 1.0, 3.3], ["Colour read · 74 products", T(7.2), T(9.2)], ["Category read · 17 products", T(9.2), T(11.2)],
                 ["Size read · 4 products", T(11.2), T(14.2)], ["Budget read · ₹6,000 · still 4", T(14.2), T(18.0)], ["4 fit · no guessing", T(18.3), 24.5, AMBER]]
    hl = lambda c0, c1, r, col, tag: dict(t0=T(c0), t1=T(c1), x=r[0], y=r[1], w=r[2], h=r[3], col=col, tag=tag)
    s["hl"] = [hl(6.0, 14.6, (230, 448, 1460, 62), GREEN, "the request"),
               hl(7.2, 9.2, (248, 696, 82, 56), BLUE, "colour"), hl(9.2, 11.2, (432, 696, 78, 56), BLUE, "category"),
               hl(11.2, 14.2, (586, 696, 66, 56), BLUE, "size"), hl(14.2, 17.6, (744, 694, 180, 60), BLUE, "budget"),
               hl(7.2, 8.8, (1436, 586, 166, 76), AMBER, "74 left"), hl(9.2, 10.8, (1436, 586, 166, 76), AMBER, "17 left"),
               hl(11.2, 12.8, (1436, 586, 166, 76), AMBER, "4 left"),
               hl(14.4, 17.4, (252, 800, 540, 48), GREEN, "understood"),
               dict(t0=T(18.4) + 0.2, t1=24.5, x=236, y=556, w=1466, h=224, col=GREEN, tag="best match")]
    s["sfx"] = [(T(6.2 + i), "click") for i in range(8)] + [(T(7.2), "blip"), (T(9.2), "blip"), (T(11.2), "blip"), (T(14.2), "blip"), (T(18.3), "blip")]
    s["min"] = 23.5
    sc.append(s)
    # 5 -- voice: speak instead of type -------------------------------------------------------------------------
    m = [(0, 4.0), (9.5, 12.6), (12.5, 16.6)]
    T = lambda c: inv(m, c)
    s = S("voice", "site", clip="voice", win=(3.5, 17.5), map=m, label="LIVE · VOICE SEARCH")
    s["lines"] = [dict(text="You can also just speak.", at=0.5),
                  dict(text="Nexora listens, and every word streams straight into the same agent, so it understands as you talk.", at=T(5.6) - 0.3),
                  dict(text="Hinglish works by voice too.", gap=0.3)]
    s["caps"] = [["Tap the microphone", T(4.2), T(5.2)], ["Listening", T(5.2), T(6.3)], ["Words stream in as you speak", T(6.3), T(11.4)], ["The search runs the moment you stop", T(12.1), 13.0]]
    s["hl"] = [dict(t0=T(4.2), t1=T(5.3), x=1420, y=476, w=100, h=66, col=GREEN, tag="voice"),
               dict(t0=T(5.4), t1=T(11.4), x=228, y=536, w=1464, h=206, col=GREEN, tag="listening"),
               dict(t0=T(6.6), t1=T(11.4), x=228, y=770, w=1464, h=260, col=BLUE, tag="understanding live")]
    s["sfx"] = [(T(4.9), "blip")] + [(T(6.3 + 1.1 * i), "click") for i in range(8)] + [(T(11.6), "chime")]
    s["min"] = 11.5
    sc.append(s)
    # 6 -- lab: an early commit -------------------------------------------------------------------------------
    m, T, d = lab_shift("lab_clean", [(0, 3.2), (2.6, 7.1), (7.5, 11.0), (9.2, 13.2), (11.5, 17.0)])
    s = S("early", "site", clip="lab_clean", win=(3.0 + d, 18.0 + d), map=m, label="LIVE · TEST LAB")
    s["lines"] = [dict(text="Next, the Test Lab, replaying real requests word by word.", at=0.5),
                  dict(text="At word eleven of fifteen, one product fits, so Nexora commits: four words early.", at=T(10.2) - 0.2)]
    s["caps"] = [["Test Lab · pick a scenario", 0.6, 2.6], ["Replayed one word at a time", 2.8, T(10.6)], ["Picked at word 11 of 15 · 4 words early", T(10.9), T(14.4), GREEN], ["Matches ground truth", T(15.2), 12.8, GREEN]]
    s["hl"] = [dict(t0=T(10.8), t1=T(13.2), x=COUNTER[0], y=COUNTER[1], w=COUNTER[2], h=COUNTER[3], col=GREEN, tag="exactly one fits"),
               dict(t0=T(15.3), t1=12.8, x=CARD[0], y=CARD[1], w=CARD[2], h=CARD[3], col=GREEN, tag="matches ground truth")]
    s["sfx"] = [(T(11.0), "chime")]
    sc.append(s)
    # 7 -- why wait for exactly one -----------------------------------------------------------------------------
    s = S("math", "math")
    s["lines"] = [dict(text="Why wait? The scoring is lopsided.", at=0.5),
                  dict(text="One word earlier: four hundredths of a point.", tag="a", gap=0.3),
                  dict(text="One wrong commit: a full point.", tag="b", gap=0.3),
                  dict(text="So Nexora acts only at ninety six percent.", tag="g", gap=0.3)]
    sc.append(s)
    # 8 -- lab: a correction, held ---------------------------------------------------------------------------------
    m, T, d = lab_shift("lab_corr", [(0, 6.6), (3.6, 10.0), (7.0, 11.8), (10.0, 14.2), (13.5, 17.8)])
    s = S("corr", "site", clip="lab_corr", win=(6.4 + d, 18.5 + d), map=m, label="LIVE · TEST LAB")
    s["lines"] = [dict(text="Now the shopper changes their mind.", at=0.4),
                  dict(text="Size XL, sorry, I meant M.", at=3.4),
                  dict(text="Nexora holds until it's safe, then commits.", at=6.8),
                  dict(text="The right dress, at word fifteen.", at=T(15.0) - 0.2)]
    s["caps"] = [["A request with a correction", 0.5, 3.5], ["Possible correction · holding", T(10.0), T(11.8), AMBER], ["Correction lands · size M", T(11.8), T(12.3)],
                 ["Only one fits · committed", T(12.3), T(14.4), GREEN], ["Right product · matches ground truth", T(15.3), 14.8, GREEN]]
    s["hl"] = [dict(t0=T(10.1), t1=T(11.9), x=886, y=552, w=400, h=84, col=AMBER, tag="holding", grow=[[T(10.1), 80], [T(10.27), 80], [T(10.6), 168], [T(10.9), 242], [T(11.26), 328], [T(11.6), 400]]),
               dict(t0=T(12.3), t1=T(13.4), x=COUNTER[0], y=COUNTER[1], w=COUNTER[2], h=COUNTER[3], col=GREEN, tag="one fits"),
               dict(t0=T(15.3), t1=T(17.8), x=250, y=175, w=1440, h=165, col=AMBER, tag="held: change of mind"),
               dict(t0=T(15.3), t1=T(17.8), x=250, y=458, w=1440, h=40, col=GREEN, tag="committed"),
               dict(t0=T(15.8), t1=14.8, x=CARD[0], y=CARD[1], w=CARD[2], h=CARD[3], col=GREEN, tag="matches ground truth")]
    s["sfx"] = [(T(10.0), "hold"), (T(12.3), "chime")]
    sc.append(s)
    # 9 -- lab: Hinglish, then failure injection --------------------------------------------------------------------
    m, T, d = lab_shift("lab_hin", [(0, 7.0), (3.0, 10.0), (5.6, 14.6)])
    s = S("hin", "site", clip="lab_hin", win=(6.6 + d, 15.5 + d), map=m, label="LIVE · TEST LAB")
    s["lines"] = [dict(text="Hinglish works too. Picked at word five of eight.", at=0.5)]
    s["caps"] = [["Hinglish request · replayed live", 0.6, 2.8], ["Picked at word 5 of 8", 2.9, 7.0, GREEN]]
    s["hl"] = [dict(t0=T(13.3), t1=7.0, x=CARD[0], y=CARD[1], w=CARD[2], h=CARD[3], col=GREEN, tag="matches ground truth")]
    s["sfx"] = [(T(9.0), "chime")]
    s["min"] = 7.0
    sc.append(s)
    m, T, d = lab_shift("lab_fail", [(0, 7.0), (4.0, 11.0), (6.6, 16.4)])
    s = S("fail", "site", clip="lab_fail", win=(6.6 + d, 17.0 + d), map=m, label="LIVE · TEST LAB")
    s["lines"] = [dict(text="And when searches fail on purpose, the answer doesn't change.", at=0.5)]
    s["caps"] = [["Scenario: search failure injected", 0.6, 4.2], ["2 injected faults · same product", 4.4, 7.4, GREEN]]
    s["hl"] = [dict(t0=T(8.0), t1=T(11.5), x=250, y=328, w=1420, h=46, col=AMBER, tag="3 searches · 2 faults survived"),
               dict(t0=T(15.6), t1=7.4, x=CARD[0], y=CARD[1], w=CARD[2], h=CARD[3], col=GREEN, tag="same product")]
    s["sfx"] = [(T(11.0), "chime")]
    s["min"] = 7.4
    sc.append(s)
    # 10 -- the search budget -----------------------------------------------------------------------------------------
    m = [(0, 5.0), (2.0, 7.4), (7.0, 13.4), (9.0, 16.4)]
    T = lambda c: inv(m, c)
    s = S("budget", "site", clip="budget", win=(4.5, 17.5), map=m, label="LIVE · TEST LAB · SEARCH BUDGET")
    s["lines"] = [dict(text="And you control the cost. Cap the searches per request, here at two, and Nexora still lands on the right product.", at=0.5)]
    s["caps"] = [["Set a search budget", T(5.6), T(7.4)], ["Max 2 searches · replay", T(7.5), T(11.6)], ["Committed with the cap in place", T(11.9), T(15.0), GREEN], ["Cap 2 · 1 search · none wasted", T(15.2), 9.5, GREEN]]
    s["hl"] = [dict(t0=T(6.0), t1=T(7.6), x=1000, y=590, w=290, h=50, col=BLUE, tag="search budget"),
               dict(t0=T(15.3), t1=9.5, x=780, y=766, w=300, h=64, col=GREEN, tag="cap 2 · none wasted")]
    s["sfx"] = [(T(11.9), "chime")]
    s["min"] = 9.5
    sc.append(s)
    # 11 -- we tried to break it, found the gaps, fixed them ----------------------------------------------------------
    s = S("stress", "stress")
    s["lines"] = [dict(text="We attacked our own agent with thousands of tricky requests.", tag="s1", at=0.5),
                  dict(text="We fixed every gap.", tag="s2", gap=0.3),
                  dict(text="Accuracy rose from eighty eight to ninety nine and a half percent, with no new wrong commits.", tag="s3", gap=0.3)]
    s["min"] = 12.0
    sc.append(s)
    # 12 -- the benchmarks -----------------------------------------------------------------------------------------------
    s = S("bench", "bench", label="LIVE · BENCHMARK · FIVE TEST SETS")
    s["lines"] = [dict(text="Five different benchmarks.", at=0.5), dict(text="Forty seven point three on the official dev set.", gap=0.3),
                  dict(text="Between forty two and forty five on every harder set we threw at it,", gap=0.3),
                  dict(text="with zero wrong commits on four of the five.", gap=0.2)]
    s["min"] = 13.0
    sc.append(s)
    # 13 -- everything we built -----------------------------------------------------------------------------------------
    s = S("built", "built")
    s["lines"] = [dict(text="All three must-haves from the brief.", tag="m", at=0.5),
                  dict(text="All three stretch goals: Hinglish, voice, and a tunable search limit.", tag="s", gap=0.35),
                  dict(text="Plus failure injection, five benchmarks, a live API, and a hundred seventy eight tests.", tag="x", gap=0.35)]
    s["min"] = 12.0
    sc.append(s)
    # 14 -- close ------------------------------------------------------------------------------------------------------
    s = S("close", "close")
    s["lines"] = [dict(text="We're upfront about the limits: a correction after a finished request can't be foreseen, so Nexora holds rather than gambles.", at=0.5),
                  dict(text="Nexora. Commerce that thinks ahead.", tag="t1", gap=0.6)]
    s["min"] = 12.5
    sc.append(s)
    return sc


# ------------------------------------------------------------------------------------------------ voice
async def synth(text, out, gate):
    import edge_tts
    async with gate:
        for attempt in range(5):
            try:
                await edge_tts.Communicate(text, VOICE, rate=RATE).save(str(out))
                if out.stat().st_size > 1000:
                    return
            except Exception:
                pass
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"voice service failed for: {text[:50]}")


def narrate(scenes):
    TTS.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for s in scenes:
        for ln in s["lines"]:
            h = hashlib.md5(f"{VOICE}|{RATE}|{ln['text']}".encode()).hexdigest()[:12]
            ln["mp3"] = TTS / f"{h}.mp3"
            ln["wav"] = TTS / f"{h}.wav"
            if not ln["mp3"].exists() or ln["mp3"].stat().st_size < 1000:
                jobs[h] = (ln["text"], ln["mp3"])

    async def go():
        gate = asyncio.Semaphore(2)
        await asyncio.gather(*[synth(t, o, gate) for t, o in jobs.values()])
    if jobs:
        asyncio.run(go())
    for s in scenes:
        for ln in s["lines"]:
            if not ln["wav"].exists():
                run(["ffmpeg", "-y", "-i", str(ln["mp3"]), "-af", LINE_FX, "-ar", str(SR), "-ac", "1", str(ln["wav"])])
            ln["dur"] = dur(ln["wav"])


def place(s):
    """Fix each line's start time inside the scene; lines never overlap; the scene length follows the narration."""
    prev_end = 0.0
    for ln in s["lines"]:
        at = ln.get("at")
        start = max(at if at is not None else prev_end + ln.get("gap", 0.25), prev_end + 0.12)
        ln["start"], prev_end = round(start, 3), start + ln["dur"]
        if ln.get("tag"):
            s["tags"][ln["tag"]] = ln["start"]
    s["dur"] = round(max(prev_end + 0.6, s.get("min", 4.5), (s["map"][-1][0] if s.get("map") else 0)), 3)


# ------------------------------------------------------------------------------------------------ frames
def extract(name, a, b):
    d = WORK / "frames" / name
    if not d.exists() or not any(d.iterdir()):
        d.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-y", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i", str(CLIPS / f"{name}.webm"), "-vf", f"fps={CLIPFPS},scale=1920:1080", "-q:v", "3", str(d / "%05d.jpg")])
    return d, len(list(d.glob("*.jpg")))


def make_spec(s):
    sp = {k: s[k] for k in ("name", "kind", "dur", "tags") if k in s}
    sp["caps"] = [[c[0].upper(), round(c[1], 3), round(min(c[2], s["dur"] - 0.3), 3)] + ([c[3]] if len(c) > 3 else []) for c in s["caps"]]
    if s["kind"] == "site":
        d, n = extract(s["clip"], *s["win"])
        sp.update(label=s["label"], map=s["map"], hl=s["hl"], clip=dict(dir=d.as_uri(), n=n, a=s["win"][0], fps=CLIPFPS))
        sp["cam"] = [dict(t=0, x=.5, y=.5, z=1.0)]          # no camera moves: the app is always shown full size
    if s["kind"] == "bench":
        res = json.loads((CLIPS / "bench_results.json").read_text(encoding="utf-8"))
        marks = json.loads((CLIPS / "marks.json").read_text(encoding="utf-8"))
        segs = []
        for i, key in enumerate(BENCH):
            lab = next(k for k in res if k.startswith(key))
            k = marks[f"bench{i}"]["key"]
            d, n = extract(f"bench{i}", max(0.0, k - 3.5), k + 1.8)
            r = res[lab]
            segs.append(dict(label=lab.upper(), dir=d.as_uri(), n=n, start=0.0, speed=min(5.0 / (s["dur"] / 5), 1.8), score=float(r["score"]),
                             accuracy=float(r["accuracy"]), wrong=int(r["wrong"]), early=float(r["earliness"])))
        sp.update(label=s["label"], segs=segs)
    return sp


def render_chunk(job):
    spec, f0, f1, out = job
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto((FINAL / "motion_final.html").as_uri())
        pg.evaluate("s=>setup(s)", spec)
        for f in range(f0, f1):
            pg.evaluate("t=>draw(t)", f / FPS)
            pg.screenshot(path=str(Path(out) / f"{f + 1:05d}.jpg"), type="jpeg", quality=92)
        b.close()
    return f1 - f0


# ------------------------------------------------------------------------------------------------ audio
def read_wav(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def smooth(x, win):
    c = np.cumsum(np.insert(x, 0, 0))
    out = (c[win:] - c[:-win]) / win
    return np.pad(out, (win // 2, len(x) - len(out) - win // 2), mode="edge")


def add(buf, x, t):
    i = int(t * SR)
    if i < 0 or i >= len(buf):
        return
    x = x[:len(buf) - i]
    buf[i:i + len(x)] += x


def sfx_wave(kind):
    rng = np.random.default_rng(3)
    if kind == "click":
        tt = np.arange(int(0.05 * SR)) / SR
        return (np.diff(rng.standard_normal(len(tt) + 1)) * np.exp(-tt * 140) * 0.16 + np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt * 110) * 0.06).astype(np.float32)
    if kind == "blip":
        tt = np.arange(int(0.16 * SR)) / SR
        return (np.sin(2 * np.pi * (880 * tt + 2200 * tt ** 2)) * np.exp(-tt * 18) * 0.15).astype(np.float32)
    if kind == "hold":
        tt = np.arange(int(0.3 * SR)) / SR
        return (np.sin(2 * np.pi * (330 * tt - 180 * tt ** 2)) * np.exp(-tt * 9) * 0.16).astype(np.float32)
    tt = np.arange(int(1.2 * SR)) / SR                                     # chime: a confirmed commit
    return ((np.sin(2 * np.pi * 1046.5 * tt) + 0.6 * np.sin(2 * np.pi * 1568 * tt)) * np.exp(-tt * 4.5) * 0.12).astype(np.float32)


def music(total, starts, names):
    """One composition for the whole film: a fixed chord loop at 108 BPM whose layers build with the story."""
    n = int(total * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(7)
    beat = 60 / 108
    at = dict(zip(names, starts))
    reveal, close = at["reveal"], at["close"]
    arc = np.interp(t, [0, at["problem"], reveal - 0.3, reveal, at["bench"], at["built"], close, total - 7, total],
                    [0.0, 0.25, 0.75, 1.0, 1.0, 0.9, 0.85, 0.35, 0.0])         # beat layer: sparse, build, drive, resolve
    padg = np.interp(t, [0, at["problem"], reveal, close, total - 3, total], [0.55, 0.7, 1.0, 1.0, 0.8, 0.0])
    chords = [(110, 164.8, 220, 261.6), (87.3, 130.8, 174.6, 220), (130.8, 196, 261.6, 329.6), (98, 146.8, 196, 246.9)]
    idx = (t // (beat * 8)).astype(int) % 4
    pad = np.zeros(n, np.float32)
    for ci, ch in enumerate(chords):
        env = smooth((idx == ci).astype(np.float32), int(SR * 0.7))
        pad += env * sum(np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t + 0.4) + 0.12 * np.sin(2 * np.pi * 3 * f * t) for f in ch)
    out = pad * 0.05 * padg * (0.8 + 0.2 * np.sin(2 * np.pi * t / (beat * 16)))
    tt = np.arange(int(0.28 * SR)) / SR
    kick = (np.sin(2 * np.pi * (46 * tt + 5.5 * (1 - np.exp(-20 * tt)))) * np.exp(-tt * 10) * 0.5).astype(np.float32)
    hat = (np.diff(rng.standard_normal(1501)) * np.exp(-np.arange(1500) / 260) * 0.05).astype(np.float32)
    for k in range(int(total / beat) - 1):
        tk = k * beat
        g = float(arc[min(n - 1, int(tk * SR))])
        if g > 0.3:
            add(out, kick * g, tk)
            add(out, hat * g, tk + beat / 2)
    for nm in ("reveal", "close"):                                    # the only two big hits: brand moments
        add(out, (np.sin(2 * np.pi * 52 * (np.arange(int(1.3 * SR)) / SR)) * np.exp(-np.arange(int(1.3 * SR)) / SR * 3.5) * 0.5).astype(np.float32), at[nm] + 0.3)
    ln = int(3.0 * SR)                                                # riser into the reveal
    add(out, (np.diff(rng.standard_normal(ln + 1)) * (np.linspace(0, 1, ln) ** 2) * 0.12).astype(np.float32), reveal - 3.0)
    for c in starts[1:]:                                              # soft whoosh on every cut
        wl = int(0.9 * SR)
        add(out, (np.diff(rng.standard_normal(wl + 1)) * np.sin(np.linspace(0, np.pi, wl)) ** 2 * 0.045).astype(np.float32), c - 0.2)
    return out


def build_audio(scenes, starts, total):
    voice = np.zeros(int(total * SR), np.float32)
    for s, st in zip(scenes, starts):
        for ln in s["lines"]:
            add(voice, read_wav(ln["wav"]), st + ln["start"])
    vp = WORK / "voice_raw.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", str(vp)], input=voice.tobytes(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    vn = WORK / "voice_norm.wav"
    run(["ffmpeg", "-y", "-i", str(vp), "-af", "loudnorm=I=-16:TP=-1.5:LRA=7", "-ar", str(SR), "-ac", "1", str(vn)])
    voice = read_wav(vn)[:len(voice)]
    voice = np.pad(voice, (0, len(voice) and max(0, int(total * SR) - len(voice))))
    mus = music(total, starts, [s["name"] for s in scenes])
    mus /= max(1e-6, float(np.abs(mus).max()))
    fx = np.zeros(int(total * SR), np.float32)
    for s, st in zip(scenes, starts):
        for tm, kind in s["sfx"]:
            add(fx, sfx_wave(kind), st + tm)
    env = smooth(np.abs(voice), int(SR * 0.18))
    duck = 1 - 0.62 * np.clip(env / 0.06, 0, 1)
    mix = voice + mus * duck * 0.30 + fx * 0.9
    mix = np.tanh(mix * 0.9) / np.tanh(0.9)
    out = WORK / "mix.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ac", "2", str(out)], input=mix.astype(np.float32).tobytes(), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


# ------------------------------------------------------------------------------------------------ docs
def write_docs(scenes, starts, total):
    out = HERE / "NEXORA_FINAL_SCRIPT.md"
    L = ["# NEXORA — final script (narration and on-screen captions)", "", f"One narrator: `{VOICE}`. Total {total:.0f}s. Captions describe what is on screen at that moment; narration adds the explanation.", ""]
    for s, st in zip(scenes, starts):
        L += [f"## {s['name'].upper()}  ({st:.1f}s – {st + s['dur']:.1f}s)", ""]
        L += [f"- **Narration** @{ln['start']:.1f}s: {ln['text']}" for ln in s["lines"]]
        L += [f"- **Caption** {c[1]:.1f}–{c[2]:.1f}s: {c[0]}" for c in s["caps"]] + [""]
    out.write_text("\n".join(L), encoding="utf-8")
    t = ["# NEXORA — scene timeline", "", "| # | Scene | Start | End | Source footage (unmodified) | What is on screen |", "|---|---|---|---|---|---|"]
    what = dict(hook="typed request, the assistant that waits", problem="waits-vs-reads timeline with the real candidate counts 1,074 → 74 → 17 → 4", reveal="NEXORA brand reveal",
                shop="real Shop recording: typing, intent chips, candidate counter, best match", early="real Test Lab: clean early commit (word 11 of 15)", math="why a commit needs 96.1% confidence",
                corr="real Test Lab: correction held, then committed (word 15 of 16)", hin="real Test Lab: Hinglish request (word 5 of 8)", fail="real Test Lab: injected search faults",
                stress="tricky requests written to break the agent, failures found and fixed: 87.7% → 99.5% and 94.4% → 100%", bench="real Benchmark runs: five sets with their measured score, accuracy, wrong commits, earliness",
                score="measured summary of the official dev set", close="brand close, tagline, honest limits", voice="real voice-search panel: live waveform, transcript streaming into the agent", budget="real Test Lab: tunable search budget (max 2 searches) and its result", built="checklist: must-haves, stretch goals and extras")
    for i, (s, st) in enumerate(zip(scenes, starts), 1):
        src = f"`clips/{s['clip']}.webm` {s['win'][0]:.1f}–{s['win'][1]:.1f}s" if s["kind"] == "site" else ("`clips/bench0-4.webm`" if s["kind"] == "bench" else "motion graphics")
        t.append(f"| {i} | {s['name']} | {st:.1f}s | {st + s['dur']:.1f}s | {src} | {what[s['name']]} |")
    (HERE / "NEXORA_SCENE_TIMELINE.md").write_text("\n".join(t) + "\n", encoding="utf-8")
    (HERE / "NEXORA_AUDIO_NOTES.md").write_text(f"""# NEXORA — audio notes

**Narration.** One voice for the whole film: `{VOICE}` (rate {RATE}), generated line by line and cached by a hash of voice + text, so audio from an old script can never be reused. Every line is placed on the exact footage moment it describes. Lines are EQ'd and lightly compressed, then the whole narration track is loudness-normalised to -16 LUFS in a single pass.

**Music.** One synthesised composition, not several tracks: a four-chord loop (Am – F – C – G) at 108 BPM. Its layers follow the story: hook = pad only; problem = beat fades in; reveal = riser, then full groove; shop and Test Lab = steady drive; benchmark = same groove; close = resolves and fades. It ducks about 60% under the voice.

**Sound design.** Typing clicks on typed words, a soft blip each time the candidate count changes, a low tone on a held commit, a chime on each confirmed commit, a soft whoosh on every cut, and two brand hits (reveal and close).

**Source.** Everything is generated locally by `video/final/build_final.py`; no third-party music or sound files are used, so there are no licence concerns.
""", encoding="utf-8")


# ------------------------------------------------------------------------------------------------ main
def main():
    preview = "--preview" in sys.argv
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    WORK.mkdir(parents=True, exist_ok=True)
    scenes = build_scenes()
    narrate(scenes)
    starts, t0 = [], 0.0
    for s in scenes:
        place(s)
        starts.append(t0)
        t0 += s["dur"] - OV
        print(f"{s['name']:8} {s['dur']:5.1f}s", flush=True)
    total = t0 + OV
    print(f"total {total:.1f}s", flush=True)
    specs = [make_spec(s) for s in scenes]
    jobs = []
    for s, sp in zip(scenes, specs):
        if only and s["name"] not in only:
            continue
        out = WORK / f"f_{s['name']}"
        out.mkdir(exist_ok=True)
        n = int(math.ceil(s["dur"] * FPS))
        if preview:
            jobs += [(sp, int(n * q), int(n * q) + 1, str(out)) for q in (0.3, 0.62, 0.9)]
        else:
            jobs += [(sp, a, min(n, a + 90), str(out)) for a in range(0, n, 90)]
    with ProcessPoolExecutor(4) as ex:
        done = 0
        for k in ex.map(render_chunk, jobs):
            done += k
            if done % 360 < 90:
                print(f"  rendered {done} frames", flush=True)
    if preview:
        shown = [s for s in scenes if not only or s["name"] in only]
        files = [WORK / f"f_{s['name']}" / f"{int(math.ceil(s['dur'] * FPS) * q) + 1:05d}.jpg" for s in shown for q in (0.3, 0.62, 0.9)]
        cmd = ["ffmpeg", "-y"]
        for f in files:
            cmd += ["-i", str(f)]
        cols = 3
        lay = "|".join(f"{(i % cols) * 640}_{(i // cols) * 360}" for i in range(len(files)))
        sc = "".join(f"[{i}:v]scale=640:360[s{i}];" for i in range(len(files)))
        run(cmd + ["-filter_complex", sc + "".join(f"[s{i}]" for i in range(len(files))) + f"xstack=inputs={len(files)}:layout={lay}", str(WORK / "preview.jpg")])
        print("preview ->", WORK / "preview.jpg")
        return
    clips = []
    for s in scenes:
        out = WORK / f"{s['name']}.mp4"
        run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(WORK / f"f_{s['name']}" / "%05d.jpg"), "-frames:v", str(int(math.ceil(s["dur"] * FPS))),
             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(out)])
        clips.append(out)
    silent = WORK / "silent.mp4"
    fc, prev = "[0:v]fade=t=in:st=0:d=0.6[f0];", "[f0]"
    for k in range(1, len(clips)):
        fc += f"{prev}[{k}:v]xfade=transition=fade:duration={OV}:offset={starts[k]:.3f}[x{k}];"
        prev = f"[x{k}]"
    cmd = ["ffmpeg", "-y"]
    for c in clips:
        cmd += ["-i", str(c)]
    run(cmd + ["-filter_complex", fc.rstrip(";"), "-map", prev, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(silent)])
    mix = build_audio(scenes, starts, dur(silent))
    final = HERE / "NEXORA_DEMO_FINAL.mp4"
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-shortest",
         "-metadata", "title=NEXORA — Commerce that thinks ahead", "-movflags", "+faststart", str(final)])
    write_docs(scenes, starts, total)
    print(f"{final}  {dur(final):.1f}s  {final.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
