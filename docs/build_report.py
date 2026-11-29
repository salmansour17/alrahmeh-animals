"""Build the Assignment 2 report: markdown to print HTML to PDF.

    python docs/build_report.py                 # the final PDF; refuses while TODO-EVIDENCE is left
    python docs/build_report.py --draft OUT.pdf # a draft PDF anywhere, markers allowed

Standard library only. The markdown subset is the one the report uses:
headings, paragraphs, **bold**, *italic*, `code`, links, bare URLs, images,
lists, tables and HTML comments. An image whose source is an .svg in
docs/diagrams/ is inlined, so its text prints sharp and can be searched.
Chrome or Edge prints the PDF (headless); --chrome overrides the path. If
pypdf is installed, the page count and font embedding are checked afterwards.
"""

from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
SOURCE = DOCS / "report-assignment-2.md"
PRINT_HTML = DOCS / "report-assignment-2-print.html"
PDF = DOCS / "report-assignment-2.pdf"
MARKER = "TODO-EVIDENCE"
MAX_PAGES = 5
BROWSERS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "google-chrome",
    "chromium",
    "msedge",
)

CSS = """
@page { size: A4; margin: 13mm 14mm 13mm 14mm; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: Inter, "Segoe UI", Arial, sans-serif; font-size: 9pt; line-height: 1.36;
       color: #2b2118; background: #fff; margin: 0; }
h1 { font-size: 15pt; margin: 0 0 3pt; color: #a8460f; }
h2 { font-size: 11pt; margin: 9pt 0 3pt; color: #a8460f; break-after: avoid; }
p { margin: 0 0 4.5pt; }
ul { margin: 0 0 4.5pt 14pt; padding: 0; }
li { margin: 0 0 2pt; }
code { font-family: "JetBrains Mono", Consolas, monospace; font-size: 8pt; background: #f6efe8;
       padding: 0 2px; border-radius: 2px; overflow-wrap: anywhere; }
a { color: #a8460f; text-decoration: none; overflow-wrap: anywhere; }
table { border-collapse: collapse; width: 100%; margin: 3pt 0 6pt; font-size: 8.2pt; break-inside: avoid; }
th, td { border: 0.6pt solid #c9b29c; padding: 2pt 4pt; text-align: left; vertical-align: top; }
th { background: #f6efe8; }
figure { margin: 4pt 0 6pt; break-inside: avoid; }
figure svg { width: 100%; height: auto; display: block; }
figure img { max-width: 52%; height: auto; display: block; border: 0.6pt solid #c9b29c; }
figcaption, .caption { font-size: 8pt; color: #5c4a3a; margin-top: 2pt; }
p.caption { font-style: italic; }
"""


def inline(text: str) -> str:
    """Escape, then apply code, bold, italic, links and bare URLs."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for part in parts:
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
            continue
        s = html.escape(part, quote=False)
        s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
        s = re.sub(
            r"(?<![\"'>=])(https?://[^\s<)]+[^\s<).,;:])", r'<a href="\1">\1</a>', s
        )
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<em>\1</em>", s)
        out.append(s)
    return "".join(out)


def svg_inline(path: Path, prefix: str) -> str:
    """The SVG file's markup with its ids made unique to this figure."""
    svg = path.read_text(encoding="utf-8")
    svg = re.sub(r'\bid="([^"]+)"', lambda m: f'id="{prefix}-{m.group(1)}"', svg)
    svg = re.sub(r"url\(#([^)]+)\)", lambda m: f"url(#{prefix}-{m.group(1)})", svg)
    svg = re.sub(
        r'aria-labelledby="([^"]+)"',
        lambda m: 'aria-labelledby="'
        + " ".join(f"{prefix}-{i}" for i in m.group(1).split())
        + '"',
        svg,
    )
    return svg


def to_html(markdown: str) -> str:
    markdown = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    lines = markdown.splitlines()
    body: list[str] = []
    para: list[str] = []
    figures = 0
    i = 0

    def flush() -> None:
        if para:
            text = " ".join(para)
            cls = ' class="caption"' if text.startswith("*Figure") else ""
            body.append(f"<p{cls}>{inline(text)}</p>")
            para.clear()

    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            flush()
        elif m := re.match(r"(#{1,3}) (.*)", line):
            flush()
            n = len(m.group(1))
            body.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif m := re.match(r"!\[([^\]]*)\]\(([^)]+)\)", line.strip()):
            flush()
            figures += 1
            src = DOCS / m.group(2)
            if src.suffix == ".svg" and src.exists():
                body.append(f"<figure>{svg_inline(src, f'f{figures}')}</figure>")
            else:
                body.append(
                    f'<figure><img src="{html.escape(m.group(2))}" alt="{html.escape(m.group(1))}"></figure>'
                )
        elif line.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(lines[i])
                i += 1
            cells = [
                [c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]
                for r in rows
            ]
            head, data = cells[0], [r for r in cells[2:]]
            t = (
                ["<table><thead><tr>"]
                + [f"<th>{inline(c)}</th>" for c in head]
                + ["</tr></thead><tbody>"]
            )
            for r in data:
                t += (
                    ["<tr>"]
                    + [f"<td>{inline(c.replace(chr(92) + '|', '|'))}</td>" for c in r]
                    + ["</tr>"]
                )
            body.append("".join(t + ["</tbody></table>"]))
            continue
        elif line.startswith("- "):
            flush()
            items = []
            while i < len(lines) and (
                lines[i].startswith("- ") or lines[i].startswith("  ")
            ):
                if lines[i].startswith("- "):
                    items.append(lines[i][2:].strip())
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            body.append(
                "<ul>" + "".join(f"<li>{inline(x)}</li>" for x in items) + "</ul>"
            )
            continue
        else:
            para.append(line.strip())
        i += 1
    flush()
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        "<title>Al-Rahmeh: Assignment 2 Report</title>"
        '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700'
        '&family=JetBrains+Mono:wght@500&family=Noto+Naskh+Arabic:wght@400&display=block" rel="stylesheet">'
        f"<style>{CSS}</style></head><body>" + "\n".join(body) + "</body></html>"
    )


def find_browser(given: str | None) -> str:
    for candidate in ([given] if given else []) + list(BROWSERS):
        path = shutil.which(candidate) or (
            candidate if Path(candidate).exists() else None
        )
        if path:
            return path
    sys.exit("build_report: no Chrome or Edge found; pass --chrome PATH")


def check_pdf(pdf: Path) -> None:
    try:
        from pypdf import PdfReader
    except ImportError:
        print("build_report: pypdf not installed, page count and fonts not checked")
        return
    reader = PdfReader(str(pdf))
    fonts: dict[str, bool] = {}
    for page in reader.pages:
        resources = page.get("/Resources") or {}
        for font in (resources.get("/Font") or {}).values():
            font = font.get_object()
            descriptor = font.get("/FontDescriptor")
            if descriptor is None and "/DescendantFonts" in font:
                descriptor = (
                    font["/DescendantFonts"][0].get_object().get("/FontDescriptor")
                )
            descriptor = descriptor.get_object() if descriptor else {}
            if font.get("/Subtype") == "/Type3":
                # Chrome draws a variable web font (Inter) as Type 3: every
                # glyph is a drawing stored in the PDF, so it is embedded.
                fonts["Type 3 (drawn glyphs, the web fonts)"] = True
                continue
            embedded = any(
                k in descriptor for k in ("/FontFile", "/FontFile2", "/FontFile3")
            )
            fonts[str(font.get("/BaseFont"))] = embedded
    print(f"pages: {len(reader.pages)} (limit {MAX_PAGES})")
    for name, embedded in sorted(fonts.items()):
        print(f"  font {name}: {'embedded' if embedded else 'NOT embedded'}")
    if len(reader.pages) > MAX_PAGES or not all(fonts.values()):
        sys.exit("build_report: over the page limit, or a font is not embedded")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--draft",
        type=Path,
        help="write a draft PDF here; TODO-EVIDENCE markers allowed",
    )
    parser.add_argument("--chrome", help="path to Chrome or Edge")
    args = parser.parse_args()
    markdown = SOURCE.read_text(encoding="utf-8")
    visible = re.sub(r"<!--.*?-->", "", markdown, flags=re.S)
    left = [line.strip() for line in visible.splitlines() if MARKER in line]
    if left and not args.draft:
        print(
            "build_report: refusing to build the final PDF; still marked:",
            file=sys.stderr,
        )
        for line in left:
            print("  " + line, file=sys.stderr)
        sys.exit(1)
    PRINT_HTML.write_text(to_html(markdown), encoding="utf-8")
    out = (args.draft or PDF).resolve()
    browser = find_browser(args.chrome)
    subprocess.run(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-pdf-header-footer",
            "--virtual-time-budget=15000",
            f"--print-to-pdf={out}",
            PRINT_HTML.resolve().as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )
    print(f"build_report: wrote {out}")
    check_pdf(out)


if __name__ == "__main__":
    main()
