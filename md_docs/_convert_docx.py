# -*- coding: utf-8 -*-
"""Convert docs/*.docx to AI-readable Markdown. ASCII-only source."""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(r"D:\project\yaomin_CTG")
DOCS = ROOT / "docs"
OUT = ROOT / "md_docs"
ASSETS = OUT / "assets"

NSMAP = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "v": "urn:schemas-microsoft-com:vml",
    "wps": "http://schemas.microsoft.com/office/word/2010/wordprocessingShape",
}


def slug(name: str) -> str:
    name = Path(name).stem
    name = re.sub(r"[^\w\u4e00-\u9fff\-]+", "_", name, flags=re.UNICODE)
    name = re.sub(r"_+", "_", name).strip("_")
    return name[:80]


def md_escape_cell(text: str) -> str:
    return (text or "").replace("\n", "<br>").replace("|", "\\|").strip()


def iter_block_items(parent):
    body = parent.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, parent)
        elif child.tag == qn("w:tbl"):
            yield Table(child, parent)


def paragraph_text(p: Paragraph) -> str:
    parts = []
    for run in p.runs:
        t = run.text or ""
        if not t:
            continue
        if run.bold and run.italic:
            t = "***" + t + "***"
        elif run.bold:
            t = "**" + t + "**"
        elif run.italic:
            t = "*" + t + "*"
        parts.append(t)
    text = "".join(parts).strip()
    if not text:
        text = (p.text or "").strip()
    return text


def heading_level(p: Paragraph) -> int | None:
    style = ""
    try:
        if p.style is not None and p.style.name:
            style = p.style.name
    except Exception:
        style = ""
    m = re.match(r"Heading\s+(\d+)", style, re.I)
    if m:
        return int(m.group(1))
    if style in ("Title",):
        return 1
    if style in ("Subtitle",):
        return 2
    # Chinese Word styles contain U+6807 U+9898 (biao ti)
    if "\u6807\u9898" in style:
        m = re.search(r"(\d+)", style)
        if m:
            return int(m.group(1))
        return 1
    # outline level in XML
    pPr = p._element.find(qn("w:pPr"))
    if pPr is not None:
        ol = pPr.find(qn("w:outlineLvl"))
        if ol is not None:
            val = ol.get(qn("w:val"))
            if val is not None:
                return int(val) + 1
    return None


def table_to_md(table: Table) -> str:
    rows = []
    for row in table.rows:
        cells = [md_escape_cell(c.text or "") for c in row.cells]
        rows.append(cells)
    if not rows:
        return ""
    ncols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < ncols:
            r.append("")
    header = rows[0]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join(["---"] * ncols) + " |",
    ]
    for r in rows[1:]:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def extract_all_images(doc: Document, img_dir: Path, prefix: str) -> dict[str, str]:
    mapping = {}
    img_dir.mkdir(parents=True, exist_ok=True)
    idx = 0
    for rel in doc.part.rels.values():
        rt = (rel.reltype or "").lower()
        if "image" not in rt:
            continue
        idx += 1
        blob = rel.target_part.blob
        ext = Path(str(rel.target_ref)).suffix or ".png"
        if ext.lower() not in {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".wmf", ".emf"}:
            ext = ".png"
        fname = f"{prefix}_img{idx:02d}{ext}"
        (img_dir / fname).write_bytes(blob)
        mapping[rel.rId] = f"assets/{img_dir.name}/{fname}"
    return mapping


def drawing_image_rids(p: Paragraph) -> list[str]:
    rids = []
    el = p._element
    for blip in el.iter():
        tag = blip.tag if isinstance(blip.tag, str) else ""
        if tag.endswith("}blip") or tag == qn("a:blip"):
            rid = blip.get(qn("r:embed")) or blip.get(qn("r:link"))
            if rid:
                rids.append(rid)
        # VML imagedata
        if tag.endswith("}imagedata"):
            rid = blip.get(qn("r:id")) or blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
            if rid:
                rids.append(rid)
    return rids


def convert_docx(src: Path) -> Path:
    prefix = slug(src.name)
    img_dir = ASSETS / prefix
    doc = Document(str(src))
    img_map = extract_all_images(doc, img_dir, prefix)

    src_note = "Source file: `docs/" + src.name + "`"
    type_note = "Converted from Word (.docx) to Markdown for AI reading. Structure, tables, and figures preserved."

    lines = [
        "# " + src.stem,
        "",
        "> " + src_note,
        "> " + type_note,
        "",
    ]

    used = set()
    for block in iter_block_items(doc):
        if isinstance(block, Table):
            md = table_to_md(block)
            if md:
                lines.append(md)
                lines.append("")
            continue

        p = block
        text = paragraph_text(p)
        lvl = heading_level(p)
        rids = drawing_image_rids(p)

        if lvl and text:
            lines.append("#" * min(lvl + 1, 6) + " " + text)
            lines.append("")
        elif text:
            lines.append(text)
            lines.append("")

        for rid in rids:
            rel = img_map.get(rid)
            if rel:
                used.add(rel)
                lines.append("![figure](" + rel + ")")
                lines.append("")

    orphans = [v for v in img_map.values() if v not in used]
    if orphans:
        lines.append("## Embedded figures")
        lines.append("")
        for i, rel in enumerate(orphans, 1):
            lines.append("![figure " + str(i) + "](" + rel + ")")
            lines.append("")

    out = OUT / (prefix + ".md")
    text = "\n".join(lines).strip() + "\n"
    text = re.sub(r"\n{3,}", "\n\n", text)
    out.write_text(text, encoding="utf-8")
    print("WROTE", out, "chars", len(text), "images", len(img_map))
    return out


def patch_pdf_headers():
    mapping = {
        "A_normalized_drug_response_metric": (
            "A normalized drug response metric improves accuracy and consistency of anticancer drug sensitivity quantification in cell-based screening.pdf",
            0,
        ),
        "Development_and_validation_of_the_Normalized_Organoid_Growth_Rate": (
            "Development and validation of the Normalized Organoid Growth Rate (NOGR) metric in brightfield imaging-based assays.pdf",
            0,
        ),
        "Growth_rate_inhibition_metrics": (
            "Growth rate inhibition metrics correct for confounders in measuring sensitivity to cancer drugs.pdf",
            0,
        ),
        "Head_and_neck_tumor_organoid": (
            "Head and neck tumor organoid biobank for modelling individual responses to radiation therapy according to the TP53HPV status.pdf",
            0,
        ),
    }
    for md in OUT.glob("*.md"):
        key = None
        for k in mapping:
            if md.name.startswith(k):
                key = k
                break
        if not key:
            continue
        src_name = mapping[key][0]
        text = md.read_text(encoding="utf-8")
        lines = text.splitlines()
        # replace first blockquote lines
        new = []
        replaced = False
        i = 0
        while i < len(lines):
            if lines[i].startswith(">") and not replaced:
                new.append("> Source file: `docs/" + src_name + "`")
                new.append("> Converted from PDF to Markdown for AI reading. Body text, headings, auto-detected tables, and extracted figures are included. Equations follow original typesetting as closely as extraction allows.")
                i += 1
                while i < len(lines) and lines[i].startswith(">"):
                    if "page" in lines[i].lower() or re.search(r"\d+", lines[i]):
                        # keep page count if present
                        m = re.search(r"(\d+)", lines[i])
                        if m and "page" not in "".join(new[-2:]).lower():
                            new.append("> Pages: " + m.group(1))
                    i += 1
                replaced = True
                continue
            new.append(lines[i])
            i += 1
        md.write_text("\n".join(new).strip() + "\n", encoding="utf-8")
        print("PATCHED", md.name)


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    for src in sorted(DOCS.iterdir(), key=lambda p: p.name.lower()):
        if src.suffix.lower() == ".docx" and not src.name.startswith("~$"):
            print("DOCX", src.name)
            convert_docx(src)
    patch_pdf_headers()


if __name__ == "__main__":
    main()
