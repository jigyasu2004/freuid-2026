#!/usr/bin/env python3
"""Build the required technical-report PDF from its Markdown source."""

from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("docs/technical_report.md"))
    parser.add_argument("--output", type=Path, default=Path("docs/technical_report.pdf"))
    return parser.parse_args()


def markup(text: str) -> str:
    text = re.sub(r"\[([^]]+)]\(([^)]+)\)", r"\1 (\2)", text)
    text = text.replace("**", "").replace("`", "")
    return html.escape(text)


def footer(canvas, document) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#555555"))
    canvas.drawString(22 * mm, 14 * mm, "FREUID Challenge 2026 — Team curiousiam")
    canvas.drawRightString(188 * mm, 14 * mm, f"Page {document.page}")
    canvas.restoreState()


def main() -> None:
    args = parse_args()
    lines = args.input.read_text(encoding="utf-8").splitlines()
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            alignment=TA_CENTER,
            spaceAfter=12,
            textColor=colors.HexColor("#142641"),
        )
    )
    styles["Heading2"].textColor = colors.HexColor("#142641")
    styles["Heading2"].spaceBefore = 13
    styles["Heading2"].spaceAfter = 6
    styles["BodyText"].fontName = "Helvetica"
    styles["BodyText"].fontSize = 9.4
    styles["BodyText"].leading = 13
    styles["BodyText"].spaceAfter = 7

    story = []
    paragraph: list[str] = []

    def flush() -> None:
        if paragraph:
            story.append(Paragraph(markup(" ".join(paragraph)), styles["BodyText"]))
            paragraph.clear()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush()
        elif stripped.startswith("# "):
            flush()
            story.append(Spacer(1, 8 * mm))
            story.append(Paragraph(markup(stripped[2:]), styles["ReportTitle"]))
        elif stripped.startswith("## "):
            flush()
            story.append(Paragraph(markup(stripped[3:]), styles["Heading2"]))
        elif stripped.startswith("- "):
            flush()
            story.append(Paragraph(markup(stripped[2:]), styles["BodyText"], bulletText="•"))
        else:
            paragraph.append(stripped.removesuffix("  "))
    flush()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(args.output),
        pagesize=A4,
        rightMargin=22 * mm,
        leftMargin=22 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title="FREUID Challenge 2026 Technical Report — curiousiam",
        author="curiousiam",
        subject="Identity-document fraud detection reproducibility report",
    )
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"wrote {args.output}")


if __name__ == "__main__":
    main()
