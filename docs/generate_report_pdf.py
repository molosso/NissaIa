from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


ROOT_DIR = Path(__file__).resolve().parents[1]
SOURCE_PATH = ROOT_DIR / "docs" / "technical-report.md"
OUTPUT_PATH = ROOT_DIR / "report.pdf"


def build_styles():
    styles = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#7A2748"),
            spaceAfter=14,
        ),
        "h2": ParagraphStyle(
            "ReportH2",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=15,
            leading=18,
            textColor=colors.HexColor("#7A2748"),
            spaceBefore=12,
            spaceAfter=8,
        ),
        "h3": ParagraphStyle(
            "ReportH3",
            parent=styles["Heading3"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#23424A"),
            spaceBefore=10,
            spaceAfter=6,
        ),
        "body": ParagraphStyle(
            "ReportBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "bullet": ParagraphStyle(
            "ReportBullet",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=14,
            leftIndent=14,
            bulletIndent=2,
            spaceAfter=4,
        ),
        "code": ParagraphStyle(
            "ReportCode",
            parent=styles["BodyText"],
            fontName="Courier",
            fontSize=9,
            leading=12,
            backColor=colors.HexColor("#F4F0F2"),
            leftIndent=8,
            rightIndent=8,
            spaceAfter=6,
        ),
    }


def escape_pdf_text(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\t", "    ")
    )


def markdown_to_story(source_text: str):
    styles = build_styles()
    story = []
    in_code_block = False

    for raw_line in source_text.splitlines():
        line = raw_line.rstrip()

        if line.startswith("```"):
            in_code_block = not in_code_block
            if not in_code_block:
                story.append(Spacer(1, 0.1 * cm))
            continue

        if in_code_block:
            if line:
                story.append(Paragraph(escape_pdf_text(line), styles["code"]))
            else:
                story.append(Spacer(1, 0.08 * cm))
            continue

        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 0.14 * cm))
            continue

        if stripped.startswith("# "):
            story.append(Paragraph(escape_pdf_text(stripped[2:]), styles["title"]))
            continue

        if stripped.startswith("## "):
            story.append(Paragraph(escape_pdf_text(stripped[3:]), styles["h2"]))
            continue

        if stripped.startswith("### "):
            story.append(Paragraph(escape_pdf_text(stripped[4:]), styles["h3"]))
            continue

        if stripped.startswith("- "):
            story.append(Paragraph(escape_pdf_text(stripped[2:]), styles["bullet"], bulletText="•"))
            continue

        if stripped[:2].isdigit() and ". " in stripped[:4]:
            story.append(Paragraph(escape_pdf_text(stripped), styles["body"]))
            continue

        story.append(Paragraph(escape_pdf_text(stripped), styles["body"]))

    return story


def main():
    source_text = SOURCE_PATH.read_text(encoding="utf-8")
    doc = SimpleDocTemplate(
        str(OUTPUT_PATH),
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title="Rapport Technique GynCycleCare",
        author="OpenAI Codex",
    )
    doc.build(markdown_to_story(source_text))
    print(f"PDF generated at {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
