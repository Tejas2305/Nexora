"""Record the real web app (http://localhost:8000) driving it like a user: python video/record_site.py
Writes video/clips/<name>.webm. Needs the server running, `pip install playwright`, and Chrome."""
import shutil
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "http://localhost:8000/"
OUT = Path(__file__).resolve().parent / "clips"
W, H = 1920, 1080
CURSOR = """
(() => {
  const c = document.createElement('div');
  c.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;width:30px;height:30px;margin:-4px 0 0 -4px;left:-50px;top:-50px;transition:transform .08s';
  c.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#fff" stroke="#111" stroke-width="1.4" stroke-linejoin="round"/></svg>';
  const ring = document.createElement('div');
  ring.style.cssText = 'position:fixed;z-index:2147483646;pointer-events:none;width:46px;height:46px;margin:-23px 0 0 -23px;border-radius:50%;border:3px solid #46e08a;opacity:0;left:-50px;top:-50px';
  const add = () => { document.body.appendChild(ring); document.body.appendChild(c); };
  if (document.body) add(); else addEventListener('DOMContentLoaded', add);
  addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  addEventListener('mousedown', e => {
    ring.style.left = e.clientX + 'px'; ring.style.top = e.clientY + 'px';
    ring.animate([{opacity: .9, transform: 'scale(.4)'}, {opacity: 0, transform: 'scale(1.6)'}], {duration: 500});
    c.style.transform = 'scale(.85)'; setTimeout(() => c.style.transform = '', 120);
  }, true);
})();
"""


class Rec:
    def __init__(self, browser, name):
        self.name = name
        self.ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=str(OUT / "_tmp"),
                                       record_video_size={"width": W, "height": H})
        self.ctx.add_init_script(CURSOR)
        self.pg = self.ctx.new_page()
        self.pg.goto(URL, wait_until="networkidle")
        self.pg.mouse.move(W * 0.6, H * 0.35)
        self.pg.wait_for_timeout(900)

    def glide(self, loc):
        box = loc.bounding_box()
        self.pg.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=38)
        self.pg.wait_for_timeout(260)

    def click(self, loc):
        loc.scroll_into_view_if_needed()
        self.glide(loc)
        self.pg.mouse.down()
        self.pg.wait_for_timeout(70)
        self.pg.mouse.up()
        self.pg.wait_for_timeout(450)

    def wait_text(self, text, timeout=60000):
        try:
            self.pg.get_by_text(text).first.wait_for(timeout=timeout)
        except Exception:
            print(f"  (did not see {text!r} in {self.name})", file=sys.stderr)

    def done(self):
        self.pg.wait_for_timeout(1800)
        path = self.pg.video.path()
        self.ctx.close()
        shutil.move(path, OUT / f"{self.name}.webm")
        print("recorded", self.name)


def tab(r, name):
    r.click(r.pg.get_by_role("button", name=name, exact=True).first)
    r.pg.wait_for_timeout(900)


def scenario(r, index, wait_for):
    tab(r, "Test Lab")
    r.click(r.pg.locator("button", has_text=index).first)
    r.pg.wait_for_timeout(500)
    r.click(r.pg.get_by_role("button", name="Replay word by word"))
    r.wait_text(wait_for)
    r.pg.wait_for_timeout(1600)


def main():
    (OUT / "_tmp").mkdir(parents=True, exist_ok=True)
    only = set(sys.argv[1:])
    with sync_playwright() as p:
        b = p.chromium.launch(channel="chrome", headless=True)
        if not only or "shop" in only:
            r = Rec(b, "shop")
            box = r.pg.locator("input[placeholder^='Try']").first
            r.click(box)
            box.press_sequentially("blue running shoes, size nine, under six thousand", delay=115)
            r.pg.wait_for_timeout(2600)
            r.click(r.pg.get_by_role("button", name="Find my match"))
            r.pg.wait_for_timeout(3200)
            r.done()
        for name, idx in (("lab_clean", "Clean early commit"), ("lab_corr", "Correction held"),
                          ("lab_hin", "Hinglish request"), ("lab_fail", "Search failure injected")):
            if not only or name in only:
                r = Rec(b, name)
                scenario(r, idx, "Matches ground truth")
                r.done()
        if not only or "bench" in only:
            r = Rec(b, "bench")
            tab(r, "Benchmark")
            r.click(r.pg.get_by_role("button", name="Run benchmark"))
            r.pg.wait_for_timeout(6500)
            r.pg.mouse.wheel(0, 380)
            r.pg.wait_for_timeout(2600)
            r.pg.mouse.wheel(0, 420)
            r.pg.wait_for_timeout(3200)
            r.done()
        b.close()
    shutil.rmtree(OUT / "_tmp", ignore_errors=True)


if __name__ == "__main__":
    main()
