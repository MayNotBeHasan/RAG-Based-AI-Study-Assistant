"""Regenerate the original sample PDFs from course-notes.json."""
import json
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from xml.sax.saxutils import escape

root = Path(__file__).resolve().parents[1]
data = root / "data"
notes = json.loads((data / "course-notes.json").read_text(encoding="utf8"))
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="NoteBody", fontName="Helvetica", fontSize=12, leading=19,
                          textColor=colors.HexColor("#243b53"), spaceAfter=15))
for name, pages in notes.items():
    story = []
    for i, facts in enumerate(pages, 1):
        if i > 1:
            story.append(PageBreak())
        story.append(Paragraph(escape(name.removesuffix(".pdf").replace("-", " ")), styles["Title"]))
        story.append(Paragraph(f"Course notes | Page {i}", styles["Heading2"]))
        story.append(Spacer(1, 18))
        for fact in facts:
            story.append(Paragraph(escape(fact), styles["NoteBody"]))
    SimpleDocTemplate(str(data / name), title=name).build(story)
