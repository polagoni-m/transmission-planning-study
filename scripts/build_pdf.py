"""Optional: render report/STUDY_REPORT.md to report/STUDY_REPORT.pdf.

Needs `pip install markdown==3.11.4 xhtml2pdf==0.2.29` (not part of requirements.txt).
"""
from __future__ import annotations

import re
from pathlib import Path

import markdown
from xhtml2pdf import pisa

ROOT = Path(__file__).resolve().parents[1]
CSS = """
@page { size: letter; margin: 1.6cm; }
body { font-family: Helvetica; font-size: 8.5pt; line-height: 1.3; }
h1 { font-size: 16pt; } h2 { font-size: 12.5pt; margin-top: 14pt; } h3 { font-size: 10.5pt; }
table { width: 100%; margin: 6pt 0; }
th, td { border: 0.5pt solid #999; padding: 2pt 3pt; font-size: 7pt; vertical-align: top; }
th { background-color: #e8edf3; }
code { font-family: Courier; font-size: 7pt; }
blockquote { color: #333; border-left: 2pt solid #2b6cb0; padding-left: 6pt; }
img { width: 17cm; }
ul { list-style-type: disc; }
li { list-style-type: disc; }
"""


def main() -> None:
    rep = ROOT / "report"
    md = (rep / "STUDY_REPORT.md").read_text()
    md = re.sub(r"</?details>|<summary>(.*?)</summary>", lambda m: f"**{m.group(1)}**" if m.group(1) else "", md)
    html = markdown.markdown(md, extensions=["tables"])
    doc = f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>"
    out = rep / "STUDY_REPORT.pdf"
    with open(out, "wb") as fh:
        res = pisa.CreatePDF(doc, dest=fh, link_callback=lambda uri, rel: str(rep / uri))
    if res.err:
        raise SystemExit("PDF build failed")
    print(f"wrote {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
