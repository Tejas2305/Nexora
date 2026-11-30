"""Turn the submission documents into PDFs (docs/pdf/), using markdown-it and headless Chrome.

    python3 scripts/make_pdfs.py

Needs `pip install markdown-it-py` and Chrome or Edge. The architecture note must stay on one page;
the script says so if it does not.
"""
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "pdf"

# (source, output name, base font size in pt, page margin in mm)
DOCS = [
    ("docs/abstract.md", "Abstract.pdf", 11, 18),
    ("docs/abstract_architecture.md", "Abstract_with_Architecture.pdf", 9.2, 14),
    ("docs/ARCHITECTURE.md", "Architecture_Note.pdf", 9.6, 11),
    ("docs/RESULTS.md", "Results.pdf", 9.5, 14),
    ("docs/video_script.md", "Demo_Video_Script.pdf", 10.5, 16),
]

CSS = """
@page {{ size: A4; margin: {margin}mm; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; font-size: {size}pt; line-height: 1.38; color: #1d2a24; }}
h1 {{ font-size: 1.6em; margin: 0 0 .5em; color: #234734; }}
h2 {{ font-size: 1.2em; margin: 1.1em 0 .35em; color: #234734; border-bottom: 1px solid #d9e0d4; padding-bottom: 2px; }}
h3 {{ font-size: 1.05em; margin: .9em 0 .3em; }}
p {{ margin: .45em 0; }}
code {{ font-family: Consolas, "Courier New", monospace; font-size: .92em; background: #eef2ea; padding: 0 3px; border-radius: 3px; }}
pre {{ background: #eef2ea; padding: 7px 9px; border-radius: 5px; overflow: hidden; white-space: pre-wrap; line-height: 1.25; }}
pre code {{ background: none; padding: 0; }}
table {{ border-collapse: collapse; width: 100%; margin: .6em 0; font-size: .93em; }}
th, td {{ border: 1px solid #cfd8c9; padding: 3px 6px; text-align: left; vertical-align: top; }}
th {{ background: #e8efe2; }}
a {{ color: #2d5a3e; }}
ul, ol {{ margin: .4em 0 .4em 1.2em; padding: 0; }}
tr, pre, h1, h2, h3 {{ break-inside: avoid; }}
.fig {{ margin: .5em 0; }}
.fig svg {{ width: 100%; height: auto; }}
"""


def find_browser():
    for name in ("chrome.exe", "msedge.exe", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    for path in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                 r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"):
        if os.path.exists(path):
            return path
    raise SystemExit("Chrome or Edge not found")


def page_count(pdf):
    try:
        from pypdf import PdfReader
        return len(PdfReader(str(pdf)).pages)
    except ImportError:
        return None


def main():
    browser = find_browser()
    md = MarkdownIt("commonmark", {"html": True}).enable("table")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for source, name, size, margin in DOCS:
            text = (ROOT / source).read_text(encoding="utf-8")
            # an image link to a local .svg is drawn inline so the PDF needs no extra files
            text = re.sub(r"!\[[^\]]*\]\(([^)]+\.svg)\)",
                          lambda m: '<div class="fig">' + " ".join(
                              line.strip() for line in (ROOT / "docs" / m.group(1)).read_text(encoding="utf-8")
                              .split("?>")[-1].splitlines() if line.strip() and not line.strip().startswith("<!--"))
                          + "</div>", text)
            body = md.render(text)
            page = (f'<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(name)}</title>'
                    f"<style>{CSS.format(size=size, margin=margin)}</style></head><body>{body}</body></html>")
            src = Path(tmp) / (Path(name).stem + ".html")
            src.write_text(page, encoding="utf-8")
            target = OUT / name
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                            f"--print-to-pdf={target}", src.as_uri()],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
            pages = page_count(target)
            note = f"{pages} page{'s' if pages != 1 else ''}" if pages else "pages not counted (pypdf missing)"
            print(f"{target.relative_to(ROOT)}: {note}")
            if name == "Architecture_Note.pdf" and pages and pages != 1:
                print("  WARNING: the architecture note should be one page", file=sys.stderr)


if __name__ == "__main__":
    main()
