"""Optional: render report/STUDY_REPORT.md to report/STUDY_REPORT.pdf.

Needs `pip install markdown==3.11.4 xhtml2pdf==0.2.29` (not part of requirements.txt).
"""
from __future__ import annotations

import re
from pathlib import Path

import markdown
from xhtml2pdf import pisa

ROOT = Path(__file__).resolve().parents[1]
TITLE = "Transmission Planning Study: ACTIVSg2000 Synthetic Texas Grid"
CSS = """
@page { size: letter landscape; margin: 1.3cm; }
body { font-family: Helvetica; font-size: 8.5pt; line-height: 1.3; }
h1 { font-size: 16pt; } h2 { font-size: 12.5pt; margin-top: 14pt; } h3 { font-size: 10.5pt; }
table { width: 100%; margin: 6pt 0; }
th, td { border: 0.5pt solid #999; padding: 2pt 3pt; font-size: 6.5pt; vertical-align: top; }
th { background-color: #e8edf3; }
code { font-family: Courier; font-size: 6.5pt; }
blockquote { color: #333; border-left: 2pt solid #2b6cb0; padding-left: 6pt; }
p.li { margin: 0 0 2pt 10pt; }
"""


def _lists_to_paragraphs(html: str) -> str:
    """xhtml2pdf draws list markers with a glyph Helvetica lacks; write the marker as text instead."""
    html = re.sub(r"</?ul>", "", html)
    html = re.sub(r"<li>(.*?)</li>", lambda m: f"<p class='li'>- {m.group(1)}</p>", html, flags=re.S)
    return html


# printed width per figure (landscape letter, 1.3 cm margins): wide figures fill the line, square ones do not
FIG_WIDTH_CM = {"hero.png": 19.0, "dc_vs_ac.png": 9.5, "base_case.png": 20.0, "n1_worst.png": 21.0,
                "large_load_curves.png": 22.0, "gen_interconnect.png": 22.0}


def _size_images(html: str) -> str:
    def one(m):
        src = m.group(1)
        w = FIG_WIDTH_CM.get(Path(src).name, 18.0)
        return f'<img src="{src}" width="{w * 37.8:.0f}" style="width: {w}cm;"'
    return re.sub(r'<img[^>]*?src="([^"]+)"', one, html)


def _hero_first(md: str) -> str:
    """Put the overview figure before the executive summary so page 1 is not left half empty."""
    hero = "![Study overview](figures/hero.png)"
    if hero in md and "## 1." in md:
        md = md.replace(hero + "\n", "", 1)
        md = md.replace("## 1.", hero + "\n\n## 1.", 1)
    return md


def main() -> None:
    rep = ROOT / "report"
    md = (rep / "STUDY_REPORT.md").read_text()
    md = _hero_first(md)
    md = re.sub(r"</?details>|<summary>(.*?)</summary>", lambda m: f"**{m.group(1)}**" if m.group(1) else "", md)
    html = _size_images(_lists_to_paragraphs(markdown.markdown(md, extensions=["tables"])))
    doc = (f"<html><head><meta charset='utf-8'><title>{TITLE}</title><meta name='author' content='polagoni-m'>"
           f"<meta name='subject' content='Steady-state planning study on a public synthetic grid'>"
           f"<style>{CSS}</style></head><body>{html}</body></html>")
    out = rep / "STUDY_REPORT.pdf"
    with open(out, "wb") as fh:
        res = pisa.CreatePDF(doc, dest=fh, link_callback=lambda uri, rel: str(rep / uri))
    if res.err:
        raise SystemExit("PDF build failed")
    print(f"wrote {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
