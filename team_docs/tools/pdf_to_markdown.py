#!/usr/bin/env python3
"""Convert the three team_docs PDFs to Markdown and place figures under team_docs/Assets/.

Design notes:
- PDFs with a text layer are converted with pdftotext -layout (fidelity, no OCR noise).
- The GlowsAI walkthrough is screenshot-only, so each page is rendered and OCR'd with tesseract.
- Figures are extracted from the PDFs (not screen-cropped) and named by their figure number.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

TEAM = Path(__file__).resolve().parent.parent  # team_docs/
SCRATCH = Path.home() / ".hermes" / "cache" / "scratch"
MD = TEAM / "markdown"
ASSETS = TEAM / "Assets"


def run(*cmd: str) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.stderr.write(f"FAILED: {' '.join(cmd)}\n{p.stderr[:2000]}\n")
        raise SystemExit(1)
    return p.stdout


def pages_text(pdf: Path) -> list[str]:
    """Per-page text via pdftotext, split on the form feed."""
    raw = run("pdftotext", "-layout", "-enc", "UTF-8", str(pdf), "-")
    return raw.split("\f")


def tidy_pages(pages: list[str]) -> list[str]:
    out: list[str] = []
    for page in pages:
        lines = [ln.rstrip() for ln in page.splitlines()]
        # drop the running header/footer the course PDF repeats on every page
        lines = [ln for ln in lines if not re.match(r"^\s*Physical AI, TAICA\s+Course Project", ln)]
        # collapse runs of blank lines
        buf: list[str] = []
        blank = 0
        for ln in lines:
            if ln.strip():
                blank = 0
                buf.append(ln)
            else:
                blank += 1
                if blank <= 1:
                    buf.append("")
        out.append("\n".join(buf).strip("\n"))
    return out


def page_count(pdf: Path) -> int:
    m = re.search(r"^Pages:\s+(\d+)", run("pdfinfo", str(pdf)), re.M)
    return int(m.group(1)) if m else 0


def wrap_text_layer(pdf: Path, title: str, blocks: dict[int, str]) -> str:
    pages = tidy_pages(pages_text(pdf))
    while pages and not pages[-1].strip():
        pages.pop()
    parts = [f"# {title}", "",
             f"Source: `team_docs/{pdf.name}` ({page_count(pdf)} pages). Converted from the PDF text layer with "
             "`pdftotext -layout`; page order and wording are unchanged.",
             "",
             "Page numbers below are 1-indexed and match the PDF viewer.", ""]
    for i, body in enumerate(pages, start=1):
        if not body.strip():
            continue
        parts.append(f"## Page {i}")
        parts.append("")
        if i in blocks:
            parts.append(blocks[i])
            parts.append("")
        parts.append(body)
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def render_pages(pdf: Path, out_dir: Path, dpi: int = 200) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    run("pdftoppm", "-png", "-r", str(dpi), str(pdf), str(out_dir / "page"))
    return sorted(out_dir.glob("page-*.png"))


def render_temp(pdf: Path, dpi: int) -> list[Path]:
    tmp = SCRATCH / "pdfrender-hi"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    run("pdftoppm", "-png", "-r", str(dpi), str(pdf), str(tmp / "page"))
    return sorted(tmp.glob("page-*.png"))


def ocr(img: Path) -> str:
    txt = run("tesseract", str(img), "stdout", "-l", "eng", "--psm", "3")
    lines = [ln.strip() for ln in txt.splitlines()]
    # tesseract pads slide OCR with stray single characters; drop lines with no alphanumerics
    lines = [ln for ln in lines if re.search(r"[A-Za-z0-9]", ln)]
    merged: list[str] = []
    for ln in lines:
        if merged and not re.search(r"[.:;!?]$", merged[-1]) and len(merged[-1]) < 90 and not ln.startswith(("-", "•", "●")):
            merged[-1] = merged[-1] + " " + ln
        else:
            merged.append(ln)
    return "\n\n".join(merged)


def main() -> None:
    MD.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)

    # ---------- 1. Course project spec ----------
    spec = TEAM / "Course_Project_Robot_Learning_from_Evaluation_Feedback.pdf"
    fig_dir = ASSETS / "course-project-spec"
    if fig_dir.exists():
        shutil.rmtree(fig_dir)
    fig_dir.mkdir(parents=True, exist_ok=True)
    tmp = SCRATCH / "pdfimg-spec"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    run("pdfimages", "-png", "-p", str(spec), str(tmp / "img"))

    seen_shapes: set[tuple[int, int, int]] = set()
    keep = []
    for png in sorted(tmp.glob("img-*.png")):
        m = re.match(r"img-(\d+)-(\d+)\.png", png.name)
        if not m:
            continue
        page, idx = int(m.group(1)), int(m.group(2))
        dims = run("file", "--brief", str(png))
        size_m = re.search(r"(\d{3,5})\s*x\s*(\d{3,5})", dims)
        if not size_m:
            continue
        w, h = int(size_m.group(1)), int(size_m.group(2))
        if w < 600 or h < 200:
            continue  # drop smasks / icons
        shape = (page, w, h)
        if shape in seen_shapes:
            continue  # pdfimages emits the image and its soft mask as two files of equal size
        seen_shapes.add(shape)
        keep.append((page, idx, w, h, png))

    names = {
        (1, 0): ("fig-01-three-tasks-overview", "Figure 1: overview of the three predefined manipulation tasks"),
        (4, 2): ("fig-02-workflow", "Figure 2: robot learning workflow and its feedback loop"),
        (6, 4): ("fig-03-star-gen-taxonomy", "Figure 3: STAR-Gen taxonomy for evaluating generalist robot manipulation policies"),
        (12, 6): ("fig-04a-cup-stacking", "Figure 4a: Cup Stacking"),
        (12, 8): ("fig-04b-cutlery-arrangement", "Figure 4b: Cutlery Arrangement"),
        (12, 10): ("fig-04c-toy-blocks-collection", "Figure 4c: Toy Blocks Collection"),
    }
    figure_blocks: dict[int, list[str]] = {}
    written = []
    for page, idx, w, h, png in keep:
        key = (page, idx)
        if key not in names:
            # fall back to a page-based name so nothing silently disappears
            slug, caption = f"page-{page:02d}-img-{idx}", f"Image on page {page}"
        else:
            slug, caption = names[key]
        dest = fig_dir / f"{slug}.png"
        shutil.copy2(png, dest)
        written.append((page, dest.relative_to(TEAM), caption, w, h))
        figure_blocks.setdefault(page, []).append(
            f"![{caption}](../Assets/{dest.relative_to(ASSETS).as_posix()})\n\n*{caption}* ({w}x{h} px)"
        )

    blocks = {}
    for page, items in figure_blocks.items():
        blocks[page] = "\n\n".join(items)
    (MD / "course-project-spec.md").write_text(
        wrap_text_layer(spec, "Course Project: Robot Learning from Evaluation Feedback (spec)", blocks),
        encoding="utf-8",
    )

    # ---------- 2. Physical AI course project note ----------
    note = TEAM / "Physical_AI_Course_Project.pdf"
    (MD / "physical-ai-course-project.md").write_text(
        wrap_text_layer(note, "Physical AI Course Project", {}), encoding="utf-8"
    )

    # ---------- 3. GlowsAI walkthrough (screenshot slides, OCR) ----------
    walk = TEAM / "GlowsAI Walkthrough.pdf"
    walk_dir = ASSETS / "glowsai-walkthrough"
    if walk_dir.exists():
        shutil.rmtree(walk_dir)
    renders = render_pages(walk, walk_dir)
    hires = render_temp(walk, 300)
    titles = {
        1: "Glows AI Walkthrough - cover and contents",
        2: "Glows AI - platform overview",
        3: "Get started",
        4: "Team vs personal account",
        5: "Create instance",
        6: "Release the GPU instance",
        7: "SSH access",
        8: "SSH access (continued)",
        9: "VNC setup",
        10: "VNC - Windows users",
        11: "VNC - Windows users (installation options)",
        12: "VNC - Windows users (connect)",
        13: "VNC - macOS users",
        14: "VNC - Linux users",
        15: "Done",
        16: "Conda environment conflicts",
        17: "Conda environment conflicts - example",
        18: "Done",
    }
    parts = ["# Glows AI Walkthrough", "",
             "Source: `team_docs/GlowsAI Walkthrough.pdf` (18 slides). The slides are screenshots, so this "
             "version is OCR of each rendered page (`pdftoppm` 150 dpi + `tesseract`). Text may contain "
             "recognition slips; the page image next to each section is authoritative.", ""]
    for i, img in enumerate(renders, start=1):
        rel = img.relative_to(ASSETS).as_posix()
        parts.append(f"## Slide {i}: {titles.get(i, 'slide')}")
        parts.append("")
        parts.append(f"![Slide {i}](../Assets/{rel})")
        parts.append("")
        text = ocr(hires[i - 1]) if i - 1 < len(hires) else ocr(img)
        parts.append(text if text.strip() else "_No text recognised on this slide; see the image._")
        parts.append("")
    (MD / "glowsai-walkthrough.md").write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")

    print("figures written:")
    for page, rel, caption, w, h in written:
        print(f"  p{page:<2} {rel}  {w}x{h}  {caption}")
    print(f"\nslide renders: {len(renders)} in {walk_dir.relative_to(TEAM)}")
    for md in sorted(MD.glob("*.md")):
        print(f"{md.name}: {md.stat().st_size} bytes, {md.read_text().count(chr(10))} lines")


if __name__ == "__main__":
    main()
