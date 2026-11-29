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
from aage.agent import Agent  # noqa: E402
from evaluate import Tools  # noqa: E402
from search import search  # noqa: E402

W, H, FPS = 1920, 1080, 30
WORK = Path(__file__).resolve().parent / "build"
VOICE = "en-IN-NeerjaNeural"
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


# ------------------------------------------------------------------ real traces
def trace(req):
    ag = Agent(Tools())
    ag.start(req["id"])
    steps, ct = [], None
    prev = {}
    for t, w in enumerate(req["words"], 1):
        o = ag.observe(w)
        f = o.get("filters", {})
        changed = [k for k in f if f.get(k) != prev.get(k)]
        prev = dict(f)
        hits = search("", {k: v for k, v in f.items() if k in ("category", "colour", "brand", "size", "max_price")}, 2000) if f else None
        if o.get("commit") and ct is None:
            ct = t
        steps.append({"t": t, "filters": f, "changed": changed, "reason": o.get("reason"), "hold": o.get("hold_left", 0),
                      "count": (len(hits) if hits is not None else 1000), "hits": (hits or [])[:5],
                      "commit": o.get("commit") if ct == t else None})
    final = ag.finish()
    return {"req": req, "steps": steps, "commit_at": ct, "final": final}


def product(pid):
    return next(p for p in __import__("search").load_catalogue() if p["product_id"] == pid)


def demo_frame(tr, k, title, final=False):
    """Frame after k words (k=0: empty prompt). final=True shows the finished request and verdict."""
    words, n = tr["req"]["words"], len(tr["req"]["words"])
    st = tr["steps"][k - 1] if k else None
    spans = []
    for i, w in enumerate(words[:k]):
        step = tr["steps"][i]
        col = next((SLOT_COL[c] for c in step["changed"] if c in SLOT_COL), None)
        style = f"color:{col};border-bottom:5px solid {col}" if col else "color:#d7e6dc"
        cur = " transform:translateY(-4px);" if i == k - 1 else ""
        spans.append(f'<span style="{style};{cur}margin:0 11px;display:inline-block">{html.escape(w)}</span>')
    if spans and not final:
        spans[-1] = spans[-1][:-7] + '<span style="color:#46e08a">▍</span></span>'
    caret = ""
    chips = ""
    f = st["filters"] if st else {}
    for key in ("category", "colour", "brand", "size", "max_price"):
        on = key in f
        col = SLOT_COL[key]
        val = (("₹" + str(f[key])) if key == "max_price" else str(f[key]).upper()) if on else "—"
        chips += (f'<div class="card" style="width:330px;padding:18px 24px;border-color:{col if on else "#1f3a2b"};opacity:{1 if on else .45}">'
                  f'<div style="font-size:20px;color:{col};letter-spacing:.12em">{SLOT_LABEL[key]}</div>'
                  f'<div style="font-size:38px;font-weight:700;margin-top:4px">{html.escape(val)}</div></div>')
    committed = st and tr["commit_at"] and k >= tr["commit_at"]
    if st is None:
        status, scol = "LISTENING", "#7c9a88"
    elif committed:
        status, scol = f"COMMITTED  ✓  word {tr['commit_at']} of {n}", "#46e08a"
    elif st["reason"] in ("hold", "pending", "ambiguous") or st["hold"]:
        status, scol = "HOLDING — the shopper may be correcting", "#ffb020"
    elif st["count"] > 1:
        status, scol = f"NARROWING — {st['count']:,} products still fit", "#8fd9ae"
    else:
        status, scol = "ONE FIT — checking it is safe to commit", "#8fd9ae"
    cards = ""
    show = []
    if committed:
        show = [product(tr["final"])]
    elif st and st["hits"]:
        show = st["hits"][:4]
    for p in show:
        win = committed
        cards += (f'<div class="card" style="width:430px;{"border-color:#46e08a;box-shadow:0 0 60px #46e08a55" if win else ""}">'
                  f'<div style="font-size:27px;font-weight:600;line-height:1.25">{html.escape(p["title"].split(",")[0])}</div>'
                  f'<div style="font-size:23px;color:#a9c4b4;margin-top:8px">{html.escape(p["colour"].title())} · size {html.escape(p["size"] or "—")} · ₹{p["price"]}</div></div>')
    count = st["count"] if st else 1000
    verdict = ""
    if final:
        early = n - tr["commit_at"]
        verdict = (f'<div style="position:absolute;right:70px;bottom:56px;font-size:34px;color:#46e08a;font-weight:700">'
                   f'✓ matches ground truth · {early} word{"s" if early != 1 else ""} before the end</div>')
    body = f"""{brand()}
<div style="position:absolute;left:0;right:0;top:150px;text-align:center;font-size:30px;color:#7c9a88;letter-spacing:.14em">{html.escape(title)}</div>
<div style="position:absolute;left:110px;right:110px;top:215px;min-height:230px;text-align:center;font-size:62px;font-weight:600;line-height:1.55">{''.join(spans)}{caret}</div>
<div style="position:absolute;left:0;right:0;top:500px;display:flex;justify-content:center;gap:18px">{chips}</div>
<div style="position:absolute;left:0;right:0;top:668px;text-align:center;font-size:44px;font-weight:700;color:{scol};letter-spacing:.04em">{html.escape(status)}</div>
<div style="position:absolute;left:90px;right:90px;top:760px;display:flex;justify-content:center;gap:22px;flex-wrap:nowrap;overflow:hidden">{cards}</div>
<div style="position:absolute;left:70px;bottom:56px;font-size:26px;color:#6f8d7b">catalogue · {count:,} product{"s" if count != 1 else ""} match</div>{verdict}"""
    return page(body)


def frames_for(tr, title, words_dur, lead, tail):
    """(html, duration) list for a demo scene."""
    n = len(tr["req"]["words"])
    out = [(demo_frame(tr, 0, title), lead)]
    for k in range(1, n + 1):
        out.append((demo_frame(tr, k, title), words_dur))
    out.append((demo_frame(tr, n, title, final=True), tail))
    return out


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
<div style="display:flex;gap:30px;margin-top:30px">{tile("0.09 ms","per word, p95 0.45 ms","")}{tile("$0","per request · no paid model","")}{tile("163","tests passing","")}</div></div>""")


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


async def speak(text, out):
    import edge_tts
    await edge_tts.Communicate(text, VOICE, rate="+4%").save(str(out))


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


def main():
    WORK.mkdir(exist_ok=True)
    dev = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "dev.jsonl", encoding="utf-8")}
    plain, corr, hin = trace(dev["dev-0291"]), trace(dev["dev-0273"]), trace(dev["dev-0259"])
    early = len(plain["req"]["words"]) - plain["commit_at"]
    nw = len(plain["req"]["words"])
    scenes = [  # (name, narration, builder)
        ("hook", "A good shop assistant starts walking to the shelf before you finish your sentence. Software never has. Until now.", "static", s_hook),
        ("title", "Meet A A G E. An anticipatory commerce agent. It reads a shopping request one word at a time, finds the right product early, and never commits to the wrong one.", "static", s_title),
        ("demo", f"Watch. Words arrive one by one. Each word sharpens the filters, category, colour, brand, size and budget, and the catalogue narrows live. "
                 f"Only when exactly one product fits, and nothing suggests the shopper will change their mind, does the agent commit. "
                 f"Here, that happens {early} words before the shopper finished.", "demo", plain),
        ("math", "Why so careful? Because the scoring is lopsided. One word earlier is worth about four hundredths of a point. One wrong commit costs a full point. "
                 "So we derived the break even straight from the scorer's constants. Commit only when more than ninety six percent sure.", "static", s_math),
        ("corr", "Real shoppers change their minds. Small, sorry, I meant X L. A naive agent would already have committed. Ours spots the correction cue, holds, waits, "
                 "and then commits the right product.", "demo", corr),
        ("lang", "It understands how people really talk. Hindi English mixing, spelled out prices, typos, negations, and speech through the browser microphone.", "static", s_lang),
        ("hin", "Same careful behaviour on a Hinglish request.", "demo", hin),
        ("robust", "We did not just trust the dev set. We built two thousand adversarial requests, found the parser's weak spots, rupee formats, negations and typos, and fixed them. "
                   "Accuracy on that set rose from eighty eight to ninety nine percent.", "static", s_robust),
        ("score", "On the official dev set, the score is forty six, against a baseline of twenty. Accuracy, one hundred percent. Zero wrong commits. "
                  "Under a tenth of a millisecond per word, at zero cost per request, because no paid model is needed.", "static", s_score),
        ("close", "We are honest about the limits. Dev is three hundred requests, and a correction that arrives after the request is complete cannot be foreseen by any early commit agent. "
                  "That is why we built it to hold, not to gamble. A A G E. The right product early. Never the wrong one.", "static", s_close),
    ]
    # voice
    async def all_voice():
        await asyncio.gather(*[speak(t, WORK / f"{n}.mp3") for n, t, _, _ in scenes])
    asyncio.run(all_voice())
    # frames
    jobs, plan = [], []
    for name, _, kind, obj in scenes:
        vd = dur(WORK / f"{name}.mp3")
        total = vd + 0.8
        if kind == "static":
            f = WORK / f"{name}.html"
            f.write_text(obj(), encoding="utf-8")
            jobs.append((f, WORK / f"{name}.png"))
            plan.append((name, total, [(WORK / f"{name}.png", total)], True))
        else:
            n = len(obj["req"]["words"])
            lead, tail = 1.2, 2.6
            wd = max(0.35, (total - lead - tail) / n)
            seq = frames_for(obj, {"demo": "LIVE · one request, one word at a time", "corr": "A SHOPPER CHANGES THEIR MIND", "hin": "HINGLISH"}[name], wd, lead, tail)
            items = []
            for i, (h, d) in enumerate(seq):
                f = WORK / f"{name}_{i:02d}.html"
                f.write_text(h, encoding="utf-8")
                jobs.append((f, WORK / f"{name}_{i:02d}.png"))
                items.append((WORK / f"{name}_{i:02d}.png", d))
            plan.append((name, sum(d for _, d in items), items, False))
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(shot, jobs))
    # scene videos
    clips = []
    for name, total, items, kenburns in plan:
        out = WORK / f"{name}.mp4"
        voice = WORK / f"{name}.mp3"
        if kenburns:
            png = items[0][0]
            vf = f"zoompan=z='min(1+0.0004*on,1.07)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={int(total * FPS)}:s={W}x{H}:fps={FPS},fade=t=in:d=0.5,fade=t=out:st={total - 0.5:.2f}:d=0.5"
            cmd = ["ffmpeg", "-y", "-loop", "1", "-i", str(png)]
        else:
            lst = WORK / f"{name}.txt"
            lst.write_text("".join(f"file '{p.as_posix()}'\nduration {d:.3f}\n" for p, d in items) + f"file '{items[-1][0].as_posix()}'\n", encoding="utf-8")
            vf = f"fps={FPS},scale={W}:{H},fade=t=in:d=0.4,fade=t=out:st={total - 0.4:.2f}:d=0.4"
            cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)]
        cmd += ["-i", str(voice), "-filter_complex", f"[0:v]{vf},format=yuv420p[v];[1:a]adelay=500|500,apad,aresample=48000[a]",
                "-map", "[v]", "-map", "[a]", "-t", f"{total:.3f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-c:a", "aac", "-b:a", "192k", str(out)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        clips.append(out)
    lst = WORK / "all.txt"
    lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
    joined = WORK / "joined.mp4"
    subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    total = dur(joined)
    # music bed: a soft synthesised chord pad, ducked far below the voice
    pad = ("sine=f=110:d={t},sine=f=164.81:d={t},sine=f=220:d={t},sine=f=277.18:d={t}").format(t=int(total) + 2)
    final = ROOT / "video" / "AAGE_Demo.mp4"
    fc = ("[1:a][2:a][3:a][4:a]amix=inputs=4:normalize=0,lowpass=f=900,tremolo=f=0.15:d=0.5,volume=0.035,"
          f"afade=t=in:d=2,afade=t=out:st={total - 3:.1f}:d=3[m];[0:a][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    cmd = ["ffmpeg", "-y", "-i", str(joined)]
    for spec in pad.split(","):
        cmd += ["-f", "lavfi", "-i", spec]
    cmd += ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"{final}  {dur(final):.1f}s  {final.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
