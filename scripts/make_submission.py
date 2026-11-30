"""Build ../Drive_submit: everything for the Techfest Round 1 upload.  python scripts/make_submission.py"""
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT.parent / "Drive_submit"
if OUT.exists():
    shutil.rmtree(OUT)
(OUT / "1_Abstract").mkdir(parents=True)
(OUT / "2_Demo_Video").mkdir()
(OUT / "3_Dev_Set_Outputs").mkdir()
(OUT / "4_Supporting_Docs").mkdir()

pdf = ROOT / "docs" / "pdf"
shutil.copy(pdf / "Abstract_with_Architecture.pdf", OUT / "1_Abstract" / "Nexora_Abstract.pdf")
shutil.copy(ROOT / "docs" / "abstract_architecture.md", OUT / "1_Abstract" / "Nexora_Abstract.md")
shutil.copy(ROOT / "docs" / "architecture.svg", OUT / "1_Abstract" / "architecture.svg")
video = ROOT / "video" / "NEXORA_DEMO_FINAL.mp4"
if "--with-video" in sys.argv and video.exists():
    shutil.copy(video, OUT / "2_Demo_Video" / "Nexora_Demo_3min.mp4")
shutil.copy(ROOT / "video" / "NEXORA_FINAL_SCRIPT.md", OUT / "2_Demo_Video" / "Demo_Script.md")
shutil.copy(ROOT / "results_dev.jsonl", OUT / "3_Dev_Set_Outputs" / "results_dev.jsonl")
shutil.copy(ROOT / "results" / "dev_output.txt", OUT / "3_Dev_Set_Outputs" / "dev_output.txt")
for f in ("Architecture_Note.pdf", "Results.pdf", "Demo_Video_Script.pdf"):
    shutil.copy(pdf / f, OUT / "4_Supporting_Docs" / f)

SKIP_DIRS = {"__pycache__", "node_modules", ".git", "video", "reports", "collect", "holdout", "scratch", ".venv"}
SKIP_FILES = {"demo.mp4", "idea.jpeg"}
code = OUT / "code_repository.zip"
with zipfile.ZipFile(code, "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if p.is_dir() or SKIP_DIRS & set(rel.parts) or p.name in SKIP_FILES or p.suffix in (".pyc", ".mp4", ".webm") or rel.parts[:2] == ("stress", "regress_after.json"):
            continue
        if rel.name.startswith("regress_") and rel.suffix == ".json":
            continue
        z.write(p, Path("nexora-agentx") / rel)
(OUT / "README.md").write_text("""# Nexora: AgentX Challenge 1 (Anticipatory Commerce), Round 1 submission

**GitHub repository (public): https://github.com/Tejas2305/Nexora**

| Deliverable | Where |
|---|---|
| Abstract (491 words, limit 500), with architecture diagram, impact, cost estimate, innovation, build summary | `1_Abstract/Nexora_Abstract.pdf` (also `.md`, `architecture.svg`) |
| 3-minute demo video | `2_Demo_Video/Nexora_Demo_3min.mp4` (script: `Demo_Script.md`) |
| Code repository | GitHub link above; the same code is in `code_repository.zip` |
| Outputs on the public dev set | `3_Dev_Set_Outputs/dev_output.txt` (readable, one line per request) and `results_dev.jsonl` (raw log) |
| Architecture note, every number with its command, demo script | `4_Supporting_Docs/` |

**Result on the public dev set (official `evaluate.py`):** score **47.3** against the organisers' baseline of 20.0, accuracy 1.000, 0 wrong commits in 236, 1.67 words (12.2%) committed before the end.

## Reproduce

```bash
git clone https://github.com/Tejas2305/Nexora && cd Nexora      # or: unzip code_repository.zip
python3 evaluate.py --agent agent.py --log results_dev.jsonl    # official scorer on dev
python3 -m unittest discover -s tests                           # tests
python3 -m app.server                                           # web app on http://localhost:8000
python3 evaluate.py --agent agent.py --data stress/pool_2000.jsonl   # larger set: 2,000 hard requests
```

Python standard library only; no model, no network. More commands for larger test sets are in the repository README.

*Only the Team Leader may submit on the official Techfest website.*
""", encoding="utf-8")
print("built", OUT)
for p in sorted(OUT.rglob("*")):
    if p.is_file():
        print(f"{p.relative_to(OUT)}  {p.stat().st_size/1e6:.1f} MB")
