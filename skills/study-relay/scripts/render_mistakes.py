"""Render a course's saved mistake data to a verified PDF (requires PyMuPDF)."""
import argparse
import json
import os
import re
from collections import defaultdict
import tempfile
from html import escape
from pathlib import Path

import pymupdf as fitz

PENDING = {"needs-attempt", "needs-independent-retry"}
FIELDS = {
    "source": "Source", "original_number": "Original problem",
    "first_date": "First recorded", "problem": "Problem", "approach": "Learner approach",
    "first_error": "First error", "hint": "Hint", "status": "Status",
}


def item_html(item, course_root):
    lines = [f"<h3>{escape(item['id'])}</h3>"]
    for key, label in FIELDS.items():
        if item.get(key):
            lines.append(f"<p><b>{label}:</b> {escape(item[key])}</p>")
    if item.get("image"):
        relative = Path(item["image"])
        target = (course_root / relative).resolve()
        if course_root not in target.parents or not target.is_file():
            raise ValueError(f"invalid screenshot path: {relative}")
        lines.append(f'<img src="{escape(relative.as_posix(), quote=True)}" width="420">')
    if item.get("retries"):
        lines.append("<h3>Retries</h3><ul>")
        lines.extend(
            f"<li>{escape(retry['date'])}: {escape(retry['result'])}</li>"
            for retry in item["retries"]
        )
        lines.append("</ul>")
    return "".join(lines)


def natural_key(value):
    return [int(part) if part.isdigit() else part.casefold()
            for part in re.split(r"([0-9]+)", value)]


def section_html(heading, items, chapter_order, root):
    grouped = defaultdict(list)
    for item in items:
        grouped[item.get("chapter") or "Uncategorized"].append(item)
    order = {chapter: index for index, chapter in enumerate(chapter_order)}
    chapters = sorted(grouped, key=lambda chapter: (
        chapter == "Uncategorized", order.get(chapter, len(order)), natural_key(chapter)
    ))
    html = [f"<h1>{heading}</h1>"]
    for chapter in chapters:
        html.append(f"<h2>{escape(chapter)}</h2>")
        html.extend(item_html(item, root) for item in sorted(grouped[chapter], key=lambda item: natural_key(item["id"])))
    if not chapters:
        html.append("<p>No entries.</p>")
    return "".join(html)


def render(data_path, output):
    data = json.loads(data_path.read_text(encoding="utf-8"))
    root = data_path.resolve().parent.parent
    items = data["items"]
    ids = [item["id"] for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate mistake IDs")
    if any(item["status"] not in PENDING | {"resolved"} for item in items):
        raise ValueError("invalid mistake status")
    if not items:
        raise ValueError("record a real problem before creating a PDF")
    pending = [item for item in items if item["status"] in PENDING]
    resolved = [item for item in items if item["status"] == "resolved"]
    html = f"<h1>{escape(data['course'])} Mistake Notebook</h1><p>{len(pending)} pending / {len(resolved)} resolved</p>"
    for heading, group in (("Pending Practice", pending), ("Resolved", resolved)):
        html += section_html(heading, group, data.get("chapter_order", []), root)

    page = fitz.paper_rect("a4")
    content = page + (44, 44, -44, -44)
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        candidate = Path(folder) / "notebook.pdf"
        story = fitz.Story(html=html, archive=fitz.Archive(str(root)))
        writer = fitz.DocumentWriter(str(candidate))
        try:
            story.write(writer, lambda *_: (page, content, None))
        finally:
            writer.close()
        with fitz.open(candidate) as pdf:
            text = "\n".join(p.get_text() for p in pdf)
            if not pdf.page_count or any(identifier not in text for identifier in ids):
                raise ValueError("rendered PDF did not contain all problem IDs")
        os.replace(candidate, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.data, args.output)
