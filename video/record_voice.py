"""Record the two new feature clips from the real web app:  python video/record_voice.py [voice] [budget]

voice : the voice-search panel. Headless Chrome has no real person speaking, so the browser's speech recogniser is
        replaced by a scripted one that emits interim/final results word by word. Everything else is the app's own
        code: the panel, the live waveform (Web Audio on Chrome's fake microphone), the transcript streaming into
        Nexora's understanding panel, auto-stop on silence, and the search.
budget: the Test Lab "Search budget" control (a tunable cap on searches per request).
Needs the server running (NEXORA_URL, default http://localhost:8766/).
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record_site as rs  # noqa: E402

rs.URL = os.environ.get("NEXORA_URL", "http://localhost:8766/")
OUT, W, H = rs.OUT, rs.W, rs.H
FAKE_SPEECH = """
(() => {
  const WORDS = "blue running shoes size nine under six thousand".split(' ');
  const CHUNKS = [3, 5, 8];                       // phrases the engine finalises: "blue running shoes" | "size nine" | "under six thousand"
  class FakeSpeech {
    constructor() { this.lang = ''; this.interimResults = false; this.continuous = false; this.t = []; }
    emit(n) {
      const results = []; let start = 0;
      for (const end of CHUNKS) {
        if (start >= n) break;
        const r = [{ transcript: WORDS.slice(start, Math.min(end, n)).join(' ') }];
        r.isFinal = n >= end; results.push(r); start = end;
      }
      this.onresult && this.onresult({ results });
    }
    start() {
      setTimeout(() => this.onstart && this.onstart(), 150);
      WORDS.forEach((w, i) => this.t.push(setTimeout(() => this.emit(i + 1), 1200 + i * 560)));
    }
    stop() { this.t.forEach(clearTimeout); setTimeout(() => this.onend && this.onend(), 120); }
  }
  window.SpeechRecognition = window.webkitSpeechRecognition = FakeSpeech;
})();
"""


def context(browser, name):
    ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(OUT / "_tmp"), record_video_size={"width": W, "height": H})
    ctx.add_init_script(rs.CURSOR)
    if name == "voice":
        ctx.add_init_script(FAKE_SPEECH)
    t0 = time.time()
    pg = ctx.new_page()
    pg.goto(rs.URL, wait_until="networkidle")
    pg.mouse.move(W * 0.6, H * 0.35)
    pg.wait_for_timeout(900)
    return ctx, pg, t0


def finish(ctx, pg, name, marks):
    pg.wait_for_timeout(1800)
    path = pg.video.path()
    ctx.close()
    mp = OUT / "marks.json"
    allm = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
    allm[name] = marks
    mp.write_text(json.dumps(allm, indent=1), encoding="utf-8")
    target = OUT / f"{name}.webm"
    target.unlink(missing_ok=True)
    shutil.move(path, target)
    print("recorded", name, {k: round(v, 1) for k, v in marks.items()})


def glide(pg, loc, steps=38):
    b = loc.bounding_box()
    pg.mouse.move(b["x"] + b["width"] / 2, b["y"] + b["height"] / 2, steps=steps)
    pg.wait_for_timeout(260)


def click(pg, loc):
    loc.scroll_into_view_if_needed()
    glide(pg, loc)
    pg.mouse.down()
    pg.wait_for_timeout(70)
    pg.mouse.up()
    pg.wait_for_timeout(450)


def record_voice(b):
    ctx, pg, t0 = context(b, "voice")
    marks = {"act": time.time() - t0}
    pg.mouse.wheel(0, 300)
    pg.wait_for_timeout(700)
    click(pg, pg.locator("button.mic-button").first)
    marks["start"] = time.time() - t0
    try:
        pg.locator(".voice-text .interim, .voice-text span").first.wait_for(timeout=8000)
        pg.get_by_text("thoughtfully narrowed").first.wait_for(timeout=25000)
    except Exception:
        print("  (voice panel did not reach 'Got it')", file=sys.stderr)
    marks["key"] = time.time() - t0
    pg.wait_for_timeout(2600)
    marks["key2"] = time.time() - t0
    finish(ctx, pg, "voice", marks)


def record_budget(b):
    r = rs.Rec(b, "budget")
    rs.tab(r, "Test Lab")
    r.click(r.pg.locator("button", has_text="Clean early commit").first)
    r.pg.wait_for_timeout(500)
    sel = r.pg.get_by_label("Maximum searches per request")
    r.glide(sel)
    sel.select_option(label="Max 2 searches")
    r.pg.wait_for_timeout(900)
    r.marks["pick"] = time.time() - r.t0
    r.click(r.pg.get_by_role("button", name="Replay word by word"))
    r.wait_text("Matches ground truth")
    r.key()
    r.pg.wait_for_timeout(900)
    r.scroll_above_footer()
    r.pg.wait_for_timeout(1500)
    r.done()


def main():
    (OUT / "_tmp").mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True, args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream"])
        if not only or "voice" in only:
            record_voice(b)
        if not only or "budget" in only:
            record_budget(b)
        b.close()
    shutil.rmtree(OUT / "_tmp", ignore_errors=True)


if __name__ == "__main__":
    main()
