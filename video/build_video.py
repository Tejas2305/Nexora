"""Nexora launch film.  python video/build_video.py [--preview] [--only=name,name]  ->  video/Nexora_Demo.mp4

1. video/record_site.py records the real app (clips/*.webm).      2. This script narrates (edge-tts, Ava Multilingual),
renders every frame of video/motion.html in Chrome (kinetic type, device-tilt app shots, animated stats), synthesises a
music bed with ducking and hits, and muxes everything with ffmpeg.  A recording at video/voice/<scene>.mp3 replaces the TTS.
"""
import asyncio
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WORK = HERE / "build"
CLIPS = HERE / "clips"
FRAMES = WORK / "clipframes"
VOICE = os.environ.get("NEXORA_VOICE", "en-US-AvaMultilingualNeural")
FPS, SR, LEAD, TAIL = 30, 48000, 0.5, 0.7
POST = ("highpass=f=70,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=1.5,"
        "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,aecho=0.85:0.9:55:0.12,loudnorm=I=-16:TP=-1.5:LRA=9")
PAUSE = {".": 0.36, "?": 0.5, "!": 0.4, ",": 0.2}
BENCH_ORDER = ["Official dev set", "Hand-authored set", "Adversarial corrections", "Unseen correction cues", "Fresh generator D"]


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


# ----------------------------------------------------------------------------- narration
SCENES = [
    dict(name="hook", kind="hook", text="Your shopper is still typing. Your assistant already knows what they want."),
    dict(name="title", kind="title", text="Meet Nexora. The anticipatory commerce agent that finds the right product before the sentence ends."),
    dict(name="shop", kind="site", clip="shop", label="LIVE · THE REAL APP", focus=[-70, -30],
         text="Watch it work. Every word sharpens the filters. Category, colour, size, budget. The catalogue narrows live.",
         callouts=[(.34, "CATEGORY", "#6ea8ff"), (.44, "COLOUR", "#ff8bd1"), (.54, "SIZE", "#ffd166"), (.64, "BUDGET", "#4de3d0")]),
    dict(name="early", kind="site", clip="lab_clean", label="LIVE · TEST LAB · CLEAN EARLY COMMIT", focus=[60, -20],
         text="And the moment exactly one product fits, safely, Nexora commits. Here, four words before the shopper finished.",
         callouts=[(.50, "PICKED AT WORD 11 OF 15", "#3ddc84"), (.70, "4 WORDS EARLY ✓", "#3ddc84")]),
    dict(name="math", kind="math", text="Why so careful? One word earlier earns four hundredths of a point. One wrong commit costs a full point. "
                                         "So Nexora only acts when it's ninety six percent sure."),
    dict(name="corr", kind="site", clip="lab_corr", label="LIVE · TEST LAB · A CORRECTION, HELD", focus=[-40, 10],
         text="Shoppers change their minds. A naive agent commits too soon. Nexora spots the correction, holds, and picks the right product.",
         callouts=[(.30, "HOLD · MAYBE A CORRECTION", "#ffb020"), (.72, "COMMITTED ✓ THE RIGHT PRODUCT", "#3ddc84")]),
    dict(name="hin", kind="site", clip="lab_hin", label="LIVE · TEST LAB · HINGLISH", focus=[0, 0],
         text="It speaks Hinglish, and understands typos.", callouts=[(.45, "HINGLISH ✓", "#3ddc84")]),
    dict(name="fail", kind="site", clip="lab_fail", label="LIVE · TEST LAB · FAILURE INJECTED", focus=[0, 0],
         text="And a failed search never becomes a wrong answer.", callouts=[(.45, "2 FAULTS SURVIVED · SAME PRODUCT", "#3ddc84")]),
    dict(name="stress", kind="stress", text="We attacked it with two thousand adversarial requests, fixed every weakness we found, "
                                             "and lifted accuracy from eighty eight to ninety nine percent."),
    dict(name="bench", kind="bench", label="LIVE · BENCHMARK · FIVE DIFFERENT TEST SETS", focus=[0, 0],
         text="Then we ran five different benchmarks. Forty six on the official dev set. Between forty two and forty four on every harder set we threw at it, "
              "with zero wrong commits on four of the five."),
    dict(name="score", kind="score", text="About a tenth of a millisecond per word. No paid model. Zero cost per request."),
    dict(name="close", kind="close", text="We're upfront about the limits. A correction that arrives after the request is finished can't be foreseen. "
                                           "That's why Nexora holds instead of gambling. Nexora. The right product, early. Never the wrong one."),
]


async def speak(text, out, i, gate):
    import edge_tts
    rate = ["+1%", "-2%", "+3%", "+0%"][i % 4]            # small variation so it does not drone
    if out.exists() and out.stat().st_size > 1000 and not os.environ.get("NEXORA_FRESH"):
        return
    async with gate:
        for attempt in range(4):
            try:
                await edge_tts.Communicate(text, VOICE, rate=rate).save(str(out))
                return
            except Exception:
                await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"voice failed for: {text[:50]}")


def narrate(sc):
    """-> (wav path, [(sentence, start, duration)]) for one scene."""
    name, wav = sc["name"], WORK / f"{sc['name']}_voice.wav"
    own = next((f for e in ("mp3", "wav", "m4a") for f in [HERE / "voice" / f"{name}.{e}"] if f.exists()), None)
    if own:
        run(["ffmpeg", "-y", "-i", str(own), "-af", POST, "-ar", str(SR), "-ac", "1", str(wav)])
        return wav, [(sc["text"], 0.0, dur(wav))]
    sents = [s for s in re.split(r"(?<=[.?!])\s+", sc["text"].strip()) if s]
    merged = []
    for s in sents:                                   # the service returns nothing for one-word clips
        if merged and len(s.split()) < 3:
            merged[-1] += " " + s
        else:
            merged.append(s)

    async def go():
        gate = asyncio.Semaphore(2)
        await asyncio.gather(*[speak(s, WORK / f"{name}_{i}.mp3", i, gate) for i, s in enumerate(merged)])
    asyncio.run(go())
    cmd, labels, k, t, timing = ["ffmpeg", "-y"], [], 0, 0.0, []
    for i, s in enumerate(merged):
        d = dur(WORK / f"{name}_{i}.mp3")
        timing.append((s, t, d))
        t += d
        cmd += ["-i", str(WORK / f"{name}_{i}.mp3")]
        labels.append(f"[{k}:a]")
        k += 1
        if i < len(merged) - 1:
            pz = PAUSE.get(s[-1], 0.3)
            t += pz
            cmd += ["-f", "lavfi", "-t", str(pz), "-i", "anullsrc=r=24000:cl=mono"]
            labels.append(f"[{k}:a]")
            k += 1
    cmd += ["-filter_complex", f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1,{POST}", "-ar", str(SR), "-ac", "1", str(wav)]
    run(cmd)
    return wav, timing


def captions(timing):
    """Chunks of up to 3 words, timed across each sentence by character count (scene time, includes LEAD)."""
    out = []
    for text, start, d in timing:
        chunks, cur = [], []
        for w in text.split():
            cur.append(w)
            if len(cur) >= 3 or w[-1] in ".?!,":
                chunks.append(" ".join(cur))
                cur = []
        if cur:
            chunks.append(" ".join(cur))
        total, t = sum(len(c) for c in chunks), start
        for c in chunks:
            seg = d * len(c) / total
            out.append([c.upper().rstrip(".,"), round(LEAD + t, 3), round(LEAD + t + seg, 3)])
            t += seg
    return out


# ----------------------------------------------------------------------------- frames
def extract(name):
    d = FRAMES / name
    if not d.exists() or not any(d.iterdir()):
        d.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-y", "-i", str(CLIPS / f"{name}.webm"), "-vf", f"fps={FPS},scale=1280:720", "-q:v", "4", str(d / "%05d.jpg")])
    return d, len(list(d.glob("*.jpg"))), dur(CLIPS / f"{name}.webm")


def make_spec(sc, total, timing):
    s = {k: v for k, v in sc.items() if k != "text"}
    s["dur"], s["caps"] = round(total, 3), captions(timing)
    if sc["kind"] == "site":
        d, n, c = extract(sc["clip"])
        mk = json.loads((CLIPS / "marks.json").read_text(encoding="utf-8"))[sc["clip"]]
        a, b = max(0.0, mk["act"] - 0.2), min(c - 0.3, mk.get("key2", mk["key"]) + 1.8)       # the part of the recording that matters
        speed = min(max((b - a) / (total - 1.0), 1.0), 3.0)
        s["clip"] = dict(dir=d.as_uri(), n=n, speed=speed, off=a)
        shop = sc["name"] == "shop"
        s["callouts"] = [dict(t=round(a * total, 2), text=t, col=c_, x=1330 if shop else 1010, y=(180 + 90 * i) if shop else (700 + 80 * i), size=36 if shop else 40)
                         for i, (a, t, c_) in enumerate(sc.get("callouts", []))]
    if sc["kind"] == "bench":
        res = json.loads((CLIPS / "bench_results.json").read_text(encoding="utf-8"))
        segs = []
        for i, key in enumerate(BENCH_ORDER):
            lab = next(k for k in res if k.startswith(key))
            d, n, c = extract(f"bench{i}")
            r = res[lab]
            mk = json.loads((CLIPS / "marks.json").read_text(encoding="utf-8"))[f"bench{i}"]
            segs.append(dict(label=lab.upper(), dir=d.as_uri(), n=n, start=max(0.0, mk["key"] - 3.0), speed=min(4.5 / (total / 5), 2.5),
                             score=float(r["score"]), accuracy=float(r["accuracy"]), wrong=int(r["wrong"])))
        s["segs"] = segs
    return s


def render_chunk(job):
    spec, f0, f1, out = job
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        pg = b.new_page(viewport={"width": 1920, "height": 1080})
        pg.goto((HERE / "motion.html").as_uri())
        pg.evaluate("s=>setup(s)", spec)
        for f in range(f0, f1):
            pg.evaluate("t=>draw(t)", f / FPS)
            pg.screenshot(path=str(Path(out) / f"{f + 1:05d}.jpg"), type="jpeg", quality=92)
        b.close()
    return f1 - f0


# ----------------------------------------------------------------------------- audio
def read_wav(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)


def smooth(x, win):
    c = np.cumsum(np.insert(x, 0, 0))
    out = (c[win:] - c[:-win]) / win
    return np.pad(out, (win // 2, len(x) - len(out) - win // 2), mode="edge")


def music(total, cuts):
    n = int(total * SR)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(7)
    beat = 60 / 108
    chords = [(110, 164.8, 220, 261.6), (87.3, 130.8, 174.6, 220), (130.8, 196, 261.6, 329.6), (98, 146.8, 196, 246.9)]
    idx = (t // (beat * 8)).astype(int) % 4
    pad = np.zeros(n, np.float32)
    for ci, ch in enumerate(chords):
        env = smooth((idx == ci).astype(np.float32), int(SR * 0.6))
        sig = sum(np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t + 0.4) + 0.12 * np.sin(2 * np.pi * 3 * f * t) for f in ch)
        pad += env * sig
    pad *= 0.045 * (0.75 + 0.25 * np.sin(2 * np.pi * t / (beat * 16)))
    out = pad.copy()
    start = cuts[1] if len(cuts) > 1 else 0
    tt = np.arange(int(0.28 * SR)) / SR
    kick = (np.sin(2 * np.pi * (46 * tt + 5.5 * (1 - np.exp(-20 * tt)))) * np.exp(-tt * 10) * 0.55).astype(np.float32)
    for k in range(int((total - start) / beat) - 1):                   # kick on every beat, hats on the off-beats
        i0 = int((start + k * beat) * SR)
        out[i0:i0 + len(kick)] += kick[:max(0, min(len(kick), n - i0))]
        h0 = int((start + (k + .5) * beat) * SR)
        if h0 + 1500 < n:
            out[h0:h0 + 1500] += np.diff(rng.standard_normal(1501)).astype(np.float32) * np.exp(-np.arange(1500) / 260).astype(np.float32) * 0.05
    for j, c in enumerate(cuts):                                       # whoosh into every cut, boom on it
        w0, ln = max(0, int((c - 0.35) * SR)), int(0.6 * SR)
        env = (np.sin(np.linspace(0, np.pi, ln)) ** 2).astype(np.float32)
        seg = np.diff(rng.standard_normal(ln + 1)).astype(np.float32) * env * 0.13
        out[w0:w0 + ln] += seg[:max(0, min(ln, n - w0))]
        b0 = int((c + 0.30) * SR)
        if b0 < n:
            tb = np.arange(min(int(1.1 * SR), n - b0)) / SR
            out[b0:b0 + len(tb)] += (np.sin(2 * np.pi * 52 * tb) * np.exp(-tb * 4) * (0.55 if j in (1, len(cuts) - 1) else 0.32)).astype(np.float32)
    return out


def build_audio(voices, starts, total):
    voice = np.zeros(int(total * SR), np.float32)
    for wav, st in zip(voices, starts):
        v = read_wav(wav)
        i0 = int((st + LEAD) * SR)
        voice[i0:i0 + len(v)] += v[:max(0, len(voice) - i0)]
    mus = music(total, starts)
    mus /= max(1e-6, float(np.abs(mus).max()))
    env = smooth(np.abs(voice), int(SR * 0.18))
    duck = 1 - 0.68 * np.clip(env / 0.07, 0, 1)
    ar = np.arange(len(mus))
    fade = np.minimum(1, np.minimum(ar / (SR * 1.5), (len(mus) - ar) / (SR * 2.5)))
    mix = voice + mus * duck * 0.30 * fade
    mix = np.tanh(mix * 0.9) / np.tanh(0.9)
    out = WORK / "mix.wav"
    subprocess.run(["ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-ac", "2", str(out)], input=mix.astype(np.float32).tobytes(),
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out


# ----------------------------------------------------------------------------- main
def main():
    preview = "--preview" in sys.argv
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
    WORK.mkdir(exist_ok=True)
    plan, t0 = [], 0.0
    for sc in SCENES:
        wav, timing = narrate(sc)
        total = max(4.5, LEAD + dur(wav) + TAIL)
        plan.append(dict(sc=sc, wav=wav, total=total, start=t0, spec=make_spec(sc, total, timing)))
        t0 += total
        print(f"{sc['name']:7} {total:5.1f}s", flush=True)
    print(f"total {t0:.1f}s", flush=True)
    jobs = []
    for pl in plan:
        if only and pl["sc"]["name"] not in only:
            continue
        out = WORK / f"f_{pl['sc']['name']}"
        out.mkdir(exist_ok=True)
        n = int(math.ceil(pl["total"] * FPS))
        if preview:
            f = int(n * 0.62)
            jobs.append((pl["spec"], f, f + 1, str(out)))
        else:
            jobs += [(pl["spec"], a, min(n, a + 90), str(out)) for a in range(0, n, 90)]
    with ProcessPoolExecutor(4) as ex:
        done = 0
        for k in ex.map(render_chunk, jobs):
            done += k
            if done % 360 < 90:
                print(f"  rendered {done} frames", flush=True)
    if preview:
        shown = [pl for pl in plan if not only or pl["sc"]["name"] in only]
        sheet = [WORK / f"f_{pl['sc']['name']}" / f"{int(int(math.ceil(pl['total'] * FPS)) * 0.62) + 1:05d}.jpg" for pl in shown]
        cmd = ["ffmpeg", "-y"]
        for s in sheet:
            cmd += ["-i", str(s)]
        cols = 3
        lay = "|".join(f"{(i % cols) * 640}_{(i // cols) * 360}" for i in range(len(sheet)))
        scaled = "".join(f"[{i}:v]scale=640:360[s{i}];" for i in range(len(sheet)))
        run(cmd + ["-filter_complex", scaled + "".join(f"[s{i}]" for i in range(len(sheet))) + f"xstack=inputs={len(sheet)}:layout={lay}", str(WORK / "preview.jpg")])
        print("preview ->", WORK / "preview.jpg")
        return
    clips = []
    for pl in plan:
        name = pl["sc"]["name"]
        out = WORK / f"{name}.mp4"
        run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(WORK / f"f_{name}" / "%05d.jpg"), "-frames:v", str(int(math.ceil(pl["total"] * FPS))),
             "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", str(out)])
        clips.append(out)
    (WORK / "all.txt").write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
    silent = WORK / "silent.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / "all.txt"), "-c", "copy", str(silent)])
    mix = build_audio([pl["wav"] for pl in plan], [pl["start"] for pl in plan], dur(silent))
    final = HERE / "Nexora_Demo.mp4"
    run(["ffmpeg", "-y", "-i", str(silent), "-i", str(mix), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "224k", "-shortest", "-movflags", "+faststart", str(final)])
    (ROOT / "docs" / "video_voiceover.txt").write_text(
        "Voice-over script, one block per scene. Record each as video/voice/<scene>.mp3 (or .wav/.m4a) and rerun build_video.py;\n"
        "your recording replaces the synthetic voice and the picture is retimed to fit.\n\n"
        + "\n\n".join(f"[{s['name']}]\n{s['text']}" for s in SCENES) + "\n", encoding="utf-8")
    print(f"{final}  {dur(final):.1f}s  {final.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
