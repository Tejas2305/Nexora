"""Build the demo video: python video/build_video.py   ->  video/AAGE_Demo.mp4

Scenes are drawn from real agent traces on real dev requests (HTML -> Chrome screenshots), narrated with
edge-tts, and stitched with ffmpeg together with a synthesised music bed. Needs: Chrome/Edge, ffmpeg, pip install edge-tts.
"""
import asyncio
import html
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

W, H, FPS = 1920, 1080, 30
WORK = Path(__file__).resolve().parent / "build"
import os
import re
VOICE = os.environ.get("AAGE_VOICE", "en-US-AvaMultilingualNeural")
SLOT_COL = {"category": "#7aa2ff", "colour": "#ff8bd1", "brand": "#c58bff", "size": "#ffd166", "max_price": "#5de0c8"}
SLOT_LABEL = {"category": "CATEGORY", "colour": "COLOUR", "brand": "BRAND", "size": "SIZE", "max_price": "BUDGET"}

CSS = f"""
*{{box-sizing:border-box;margin:0}}
body{{width:{W}px;height:{H}px;overflow:hidden;color:#f2f7f3;font-family:"Segoe UI",Arial,sans-serif;
background:radial-gradient(1200px 700px at 75% 10%,#14402a 0%,#0a1a12 45%,#050b08 100%)}}
.grid{{position:absolute;inset:0;background-image:linear-gradient(#ffffff08 1px,transparent 1px),linear-gradient(90deg,#ffffff08 1px,transparent 1px);background-size:80px 80px}}
.brand{{position:absolute;left:70px;top:48px;font-size:26px;letter-spacing:.22em;color:#8fd9ae;font-weight:600}}
.brand b{{color:#fff}}
.tag{{position:absolute;right:70px;top:50px;font-size:22px;color:#7c9a88}}
.center{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 160px}}
h1{{font-size:104px;line-height:1.08;font-weight:700;letter-spacing:-.02em}}
h2{{font-size:76px;line-height:1.12;font-weight:700;letter-spacing:-.01em}}
.sub{{font-size:38px;color:#a9c4b4;margin-top:34px;line-height:1.4;max-width:1500px}}
.g{{color:#46e08a}} .a{{color:#ffb020}} .r{{color:#ff6b6b}}
.pill{{display:inline-block;padding:10px 26px;border-radius:40px;border:2px solid #2f6b4a;background:#0f2a1c;font-size:30px;margin:8px}}
.card{{background:#0f2a1ccc;border:2px solid #1f4a33;border-radius:22px;padding:28px 34px}}
.big{{font-size:120px;font-weight:800;line-height:1}}
.lab{{font-size:28px;color:#8fb7a0;margin-top:12px}}
"""


def page(body, extra=""):
    return f'<!doctype html><meta charset="utf-8"><style>{CSS}{extra}</style><body><div class="grid"></div>{body}</body>'


def brand():
    return '<div class="brand"><b>AAGE</b> &nbsp;ANTICIPATORY COMMERCE AGENT</div><div class="tag">AgentX · Challenge 1</div>'


# ------------------------------------------------------------------ static scenes
def s_hook():
    return page(f"""{brand()}<div class="center"><h1>It's already walking<br>to the shelf.</h1>
<div class="sub">A good shop assistant starts before you finish your sentence.<br>Software never has.</div></div>""")


def s_title():
    return page(f"""<div class="center"><div style="font-size:30px;letter-spacing:.3em;color:#8fd9ae">AGENTX · TECHFEST 2026-27</div>
<h1 style="font-size:190px;margin-top:20px" class="g">AAGE</h1>
<h2 style="font-size:62px;margin-top:8px;color:#e8f4ec">Anticipatory Commerce Agent</h2>
<div class="sub">Reads a request one word at a time.<br>Finds the right product early.<br><b style="color:#fff">Never commits to the wrong one.</b></div></div>""")


def s_math():
    return page(f"""{brand()}<div class="center"><h2>Why so careful? The scoring is lopsided.</h2>
<div style="display:flex;gap:60px;margin-top:70px">
<div class="card" style="width:560px"><div class="big g">+0.04</div><div class="lab">one word earlier</div></div>
<div class="card" style="width:560px;border-color:#7a2f2f"><div class="big r">−1.00</div><div class="lab">one wrong commit</div></div></div>
<div class="sub" style="margin-top:56px">Break-even confidence, derived from the scorer's own constants:<br><b class="a" style="font-size:64px">commit only above 96.1% sure</b></div></div>""")


def s_lang():
    pills = "".join(f'<span class="pill">{html.escape(x)}</span>' for x in
                    ["kaala track pants, budget saadhe teen hazaar", "size-9 · Rs. 1,200/- · 2.5k", "Urbanyx, not black — other than grey",
                     "blck hoddie · Pcaevo", "twenty five hundred", "🎙 browser voice input"])
    return page(f"""{brand()}<div class="center"><h2>Understands how people really talk</h2>
<div style="margin-top:56px;max-width:1500px">{pills}</div>
<div class="sub">Hindi-English mixing · spelled-out prices · typos · negations · speech</div></div>""")


def s_robust():
    bar = lambda lab, v, col: (f'<div style="display:flex;align-items:center;gap:26px;margin:18px 0"><div style="width:330px;text-align:right;font-size:32px;color:#a9c4b4">{lab}</div>'
                               f'<div style="width:1000px;height:60px;background:#102418;border-radius:12px;overflow:hidden"><div style="width:{v}%;height:100%;background:{col}"></div></div>'
                               f'<div style="font-size:44px;font-weight:700;width:150px">{v}%</div></div>')
    return page(f"""{brand()}<div class="center"><h2>We attacked our own agent</h2>
<div class="sub" style="margin-top:14px;margin-bottom:34px">2,000 adversarial requests: typos, Hinglish, negations, stacked corrections</div>
{bar("before the fixes", 87.7, "#ff6b6b")}{bar("after the fixes", 99.3, "#46e08a")}
<div class="sub" style="margin-top:30px;font-size:32px">rupee formats · “other than” · typos · hyphenated and glued tokens — all found and fixed</div></div>""")


def s_score():
    tile = lambda big, lab, cls="g": f'<div class="card" style="width:430px"><div class="big {cls}" style="font-size:96px;white-space:nowrap">{big}</div><div class="lab">{lab}</div></div>'
    return page(f"""{brand()}<div class="center"><h2>Official dev set · 300 requests</h2>
<div style="display:flex;gap:30px;margin-top:56px">{tile("46.0","score · baseline 20.0")}{tile("100%","accuracy · baseline 52.7%")}{tile("0","wrong commits")}</div>
<div style="display:flex;gap:30px;margin-top:30px">{tile("~0.1 ms","per word on average","")}{tile("$0","per request · no paid model","")}{tile("163","tests passing","")}</div></div>""")


def s_close():
    return page(f"""<div class="center"><div class="sub" style="margin:0 0 30px;font-size:32px">Honest limits: 300 dev requests · a correction after a finished request can't be foreseen by any early-commit agent</div>
<h1 style="font-size:150px" class="g">AAGE</h1>
<h2 style="margin-top:14px">Right product early.<br>Never the wrong one.</h2>
<div class="sub" style="font-size:30px">github · ps1-anticipatory-commerce &nbsp;|&nbsp; localhost:8000 · /docs</div></div>""")


# ------------------------------------------------------------------ pipeline
def chrome():
    for n in ("chrome.exe", "msedge.exe", "google-chrome", "chromium"):
        p = shutil.which(n)
        if p:
            return p
    for p in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if Path(p).exists():
            return p
    raise SystemExit("Chrome or Edge not found")


def shot(job):
    src, png = job
    subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={W},{H}",
                    "--force-device-scale-factor=1", f"--screenshot={png}", Path(src).as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


SITE_BG = ('<div style="position:absolute;left:96px;top:26px;width:1728px;height:971px;border:2px solid #2f6b4a;border-radius:10px;'
           'box-shadow:0 0 90px #46e08a30"></div>'
           '<div style="position:absolute;left:0;right:0;bottom:22px;text-align:center;font-size:26px;letter-spacing:.14em;color:#8fd9ae">{cap}</div>')
PAUSE = {".": 0.34, "?": 0.5, "!": 0.4, ",": 0.2}
POST = ("highpass=f=70,equalizer=f=180:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=1.5,"
        "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,aecho=0.85:0.9:55:0.14,"
        "loudnorm=I=-16:TP=-1.5:LRA=9")


def run_quiet(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


async def speak_sentence(text, out, i, gate):
    import edge_tts
    rate = ["+1%", "-2%", "+3%", "+0%"][i % 4]          # small, deliberate variation so it does not drone
    if Path(out).exists() and Path(out).stat().st_size > 1000 and not os.environ.get("AAGE_FRESH"):
        return
    async with gate:
        for voice in (VOICE, "en-US-AndrewNeural", "en-US-BrianNeural"):
            for attempt in range(3):
                try:
                    await edge_tts.Communicate(text, voice, rate=rate).save(str(out))
                    return
                except Exception:
                    await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"voice service failed for: {text[:40]}")


def voice_for(name, text):
    """Narration for a scene: the user's own recording if video/voice/<name>.* exists, else TTS sentence by sentence."""
    voice_dir = Path(__file__).resolve().parent / "voice"
    own = next((f for ext in ("mp3", "wav", "m4a") for f in [voice_dir / f"{name}.{ext}"] if f.exists()), None)
    out = WORK / f"{name}_voice.wav"
    if own:
        run_quiet(["ffmpeg", "-y", "-i", str(own), "-af", POST, "-ar", "48000", "-ac", "1", str(out)])
        return out
    sents = [s for s in re.split(r"(?<=[.?!])\s+", text.strip()) if s]
    merged = []
    for s_ in sents:                        # the voice service returns nothing for one-word clips
        if merged and len(s_.split()) < 3:
            merged[-1] += " " + s_
        else:
            merged.append(s_)
    sents = merged

    async def run():
        gate = asyncio.Semaphore(2)
        await asyncio.gather(*[speak_sentence(s, WORK / f"{name}_{i}.mp3", i, gate) for i, s in enumerate(sents)])
    asyncio.run(run())
    cmd, labels, k = ["ffmpeg", "-y"], [], 0
    for i, s in enumerate(sents):
        cmd += ["-i", str(WORK / f"{name}_{i}.mp3")]
        labels.append(f"[{k}:a]")
        k += 1
        if i < len(sents) - 1:
            cmd += ["-f", "lavfi", "-t", str(PAUSE.get(s[-1], 0.3)), "-i", "anullsrc=r=24000:cl=mono"]
            labels.append(f"[{k}:a]")
            k += 1
    cmd += ["-filter_complex", f"{''.join(labels)}concat=n={len(labels)}:v=0:a=1,{POST}", "-ar", "48000", "-ac", "1", str(out)]
    run_quiet(cmd)
    return out


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


SCENES = [  # (name, kind, narration, static builder | (clip, caption))
    ("hook", "static", "A good shop assistant starts walking to the shelf before you've finished your sentence. Software never has. Until now.", s_hook),
    ("title", "static", "This is Aagay. It's Hindi for ahead. Aagay reads a shopping request one word at a time, finds the right product early, and never commits to the wrong one.", s_title),
    ("shop", "site", "Here's the real app. I start typing, and the agent works on every single word as it arrives. Category, colour, size, budget. "
                     "The catalogue narrows live, and the moment exactly one product fits, and it's safe, it picks.", ("shop", "LIVE · THE REAL APP · typing a request")),
    ("early", "site", "Here's what that looks like in the Test Lab. The agent picks the product at word eleven of fifteen. "
                      "Four words before the shopper finished, and it's the right one.", ("lab_clean", "LIVE · TEST LAB · a clean early commit")),
    ("math", "static", "So why so careful? Because the scoring is lopsided. One word earlier earns about four hundredths of a point. One wrong commit costs a full point. "
                       "So Aagay only commits when it's more than ninety six percent sure.", s_math),
    ("corr", "site", "People change their minds mid sentence. Here, the shopper corrects themselves. A naive agent would already have committed. "
                     "Aagay spots the cue, holds, waits, and picks the right product once the correction lands.", ("lab_corr", "LIVE · TEST LAB · a correction, held")),
    ("hin", "site", "It handles Hinglish too. Mixed Hindi and English, spelled out prices, even typos.", ("lab_hin", "LIVE · TEST LAB · Hinglish request")),
    ("fail", "site", "And when a search fails or times out, it never turns into a wrong answer.", ("lab_fail", "LIVE · TEST LAB · failure injected")),
    ("robust", "static", "We didn't just trust the dev set. We threw two thousand adversarial requests at it, found the weak spots, rupee formats, negations and typos, and fixed them. "
                         "Accuracy on that set went from eighty eight to ninety nine percent.", s_robust),
    ("bench", "site", "And this is the real benchmark, running on the official dev set. Score, forty six, against a baseline of twenty. Accuracy, a hundred percent. Zero wrong commits.",
     ("bench", "LIVE · BENCHMARK · official dev set, 300 requests")),
    ("score", "static", "About a tenth of a millisecond per word. Zero cost per request, because there's no paid model in the loop.", s_score),
    ("close", "static", "We're upfront about the limits. Dev is three hundred requests, and a correction that arrives after the request is finished can't be foreseen by any early commit agent. "
                        "That's why Aagay holds instead of gambling. Aagay. The right product, early. Never the wrong one.", s_close),
]


def scene_video(name, kind, obj, total, png, voice, clips_dir):
    out = WORK / f"{name}.mp4"
    if kind == "static":
        vf = (f"[0:v]zoompan=z='min(1+0.0004*on,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(total * FPS)}:s={W}x{H}:fps={FPS},"
              f"fade=t=in:d=0.5,fade=t=out:st={total - 0.5:.2f}:d=0.5,format=yuv420p[v]")
        cmd, n_in = ["ffmpeg", "-y", "-loop", "1", "-i", str(png)], 1
    else:
        clip = clips_dir / f"{obj[0]}.webm"
        c = dur(clip)
        speed = min(max(c / total, 1.0), 1.6) if c > total else 1.0
        vf = (f"[1:v]fps={FPS},setpts=PTS/{speed:.4f},scale=1724:969,tpad=stop_mode=clone:stop_duration=40,trim=duration={total:.3f},setpts=PTS-STARTPTS[c];"
              f"[0:v][c]overlay=98:28,fade=t=in:d=0.4,fade=t=out:st={total - 0.4:.2f}:d=0.4,format=yuv420p[v]")
        cmd, n_in = ["ffmpeg", "-y", "-loop", "1", "-i", str(png), "-i", str(clip)], 2
    cmd += ["-i", str(voice), "-filter_complex", f"{vf};[{n_in}:a]adelay=500|500,apad,aresample=48000[a]", "-map", "[v]", "-map", "[a]",
            "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-c:a", "aac", "-b:a", "192k", str(out)]
    run_quiet(cmd)
    return out


def main():
    WORK.mkdir(exist_ok=True)
    clips_dir = Path(__file__).resolve().parent / "clips"
    voices = {name: voice_for(name, text) for name, _, text, _ in SCENES}
    jobs = []
    for name, kind, _, obj in SCENES:
        f = WORK / f"{name}.html"
        f.write_text(obj() if kind == "static" else page(SITE_BG.format(cap=html.escape(obj[1]))), encoding="utf-8")
        jobs.append((f, WORK / f"{name}.png"))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(shot, jobs))
    out_clips = []
    for name, kind, _, obj in SCENES:
        total = dur(voices[name]) + 1.2
        out_clips.append(scene_video(name, kind, obj, total, WORK / f"{name}.png", voices[name], clips_dir))
        print(f"{name}: {total:.1f}s")
    lst = WORK / "all.txt"
    lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in out_clips), encoding="utf-8")
    joined = WORK / "joined.mp4"
    run_quiet(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    total = dur(joined)
    final = ROOT / "video" / "AAGE_Demo.mp4"
    fc = ("[1:a][2:a][3:a][4:a]amix=inputs=4:normalize=0,lowpass=f=900,tremolo=f=0.15:d=0.5,volume=0.03,"
          f"afade=t=in:d=2,afade=t=out:st={total - 3:.1f}:d=3[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    cmd = ["ffmpeg", "-y", "-i", str(joined)]
    for f in (110, 164.81, 220, 277.18):
        cmd += ["-f", "lavfi", "-i", f"sine=f={f}:d={int(total) + 2}"]
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)]
    run_quiet(cmd)
    (ROOT / "docs" / "video_voiceover.txt").write_text(
        "Voice-over script, one block per scene. Record each as video/voice/<scene>.mp3 (or .wav/.m4a) and rerun build_video.py;\n"
        "your recording replaces the synthetic voice and the picture is retimed to fit.\n\n"
        + "\n\n".join(f"[{n}]\n{t}" for n, _, t, _ in SCENES) + "\n", encoding="utf-8")
    print(f"{final}  {dur(final):.1f}s  {final.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
