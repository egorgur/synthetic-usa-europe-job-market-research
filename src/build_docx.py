"""
paper/article.md -> paper/article.docx, оформление как в образце.

Стили взяты не на глаз, а вынуты из `paper/reference/Quantitative_Assessment_AI_Russian_IT_DiD_4.docx`
(`word/styles.xml`) и воспроизведены один в один. Образец лежит в репозитории,
иначе происхождение чисел ниже непроверяемо:

    paper title  24 пт, по центру
    Author        9 пт, по центру
    Abstract      9 пт, полужирный, по ширине, отступ первой строки
    Keywords      курсив, по ширине
    Heading 1     капитель, интервалы 8/4 пт
    Heading 2     курсив, слева, интервалы 6/3 пт
    Body Text     по ширине, отступ первой строки 0.2", интервал после 6 пт
    references    8 пт, по ширине

Страница тоже как в образце: Letter, поля 0.75 / 0.62 / 1.0 / 0.62 дюйма, одна колонка.

Использование:
    python src/build_docx.py
"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, Twips

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "paper/article.md"
DST = ROOT / "paper/article.docx"

FONT = "Times New Roman"
FIG_WIDTH = Inches(6.9)


def style(doc, name, *, size=None, bold=False, italic=False, small_caps=False,
          align=None, first_line=None, before=0, after=0):
    s = doc.styles.add_style(name, 1)          # 1 = WD_STYLE_TYPE.PARAGRAPH
    s.font.name = FONT
    if size:
        s.font.size = Pt(size)
    s.font.bold = bold
    s.font.italic = italic
    s.font.small_caps = small_caps
    pf = s.paragraph_format
    if align is not None:
        pf.alignment = align
    if first_line:
        pf.first_line_indent = Twips(first_line)
    pf.space_before = Twips(before)
    pf.space_after = Twips(after)
    return s


def build_styles(doc):
    J, C, L = WD_ALIGN_PARAGRAPH.JUSTIFY, WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.LEFT
    n = doc.styles["Normal"]
    n.font.name = FONT
    n.font.size = Pt(10)
    style(doc, "PaperTitle", size=24, align=C, after=120)
    style(doc, "AuthorBlock", size=9, align=C, after=40)
    style(doc, "AbstractPara", size=9, bold=True, align=J, first_line=272, after=200)
    style(doc, "KeywordsPara", size=9, italic=True, align=J, first_line=274, after=120)
    style(doc, "Head1", small_caps=True, before=160, after=80)
    style(doc, "Head2", italic=True, align=L, before=120, after=60)
    style(doc, "BodyPara", align=J, first_line=288, after=120)
    style(doc, "FigCaption", size=8, italic=True, align=J, before=60, after=160)
    style(doc, "TableCaption", size=9, align=C, before=120, after=60)
    style(doc, "RefPara", size=8, align=J, after=50)


def page_setup(doc):
    s = doc.sections[0]
    s.page_width, s.page_height = Inches(8.5), Inches(11)
    s.top_margin, s.bottom_margin = Twips(1080), Twips(1440)
    s.left_margin = s.right_margin = Twips(893)


INLINE = re.compile(r"(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`)")


def add_runs(par, text):
    """Разметка **жирный**, *курсив*, `моноширинный` -> runs."""
    for piece in INLINE.split(text):
        if not piece:
            continue
        if piece.startswith("**") and piece.endswith("**"):
            par.add_run(piece[2:-2]).bold = True
        elif piece.startswith("*") and piece.endswith("*"):
            par.add_run(piece[1:-1]).italic = True
        elif piece.startswith("`") and piece.endswith("`"):
            r = par.add_run(piece[1:-1]); r.font.name = "Consolas"; r.font.size = Pt(9)
        else:
            par.add_run(piece)


def add_table(doc, rows):
    header, body = rows[0], rows[2:]           # rows[1] — разделитель markdown
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for cell, txt in zip(t.rows[0].cells, header):
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = cell.paragraphs[0].add_run(txt); r.bold = True; r.font.size = Pt(8)
        r.font.name = FONT
    for row in body:
        cells = t.add_row().cells
        for cell, txt in zip(cells, row):
            p = cell.paragraphs[0]
            add_runs(p, txt)
            for r in p.runs:
                r.font.size = Pt(8); r.font.name = FONT
    doc.add_paragraph()


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def convert():
    if not SRC.exists():
        sys.exit(f"нет {SRC}")
    doc = Document()
    build_styles(doc)
    page_setup(doc)

    lines = SRC.read_text().split("\n")
    i, in_author = 0, False
    while i < len(lines):
        ln = lines[i].rstrip()

        if not ln or ln.strip() == "---":
            i += 1
            continue

        # --- заголовки ---
        if ln.startswith("# "):
            doc.add_paragraph(ln[2:], style="PaperTitle")
            in_author = True
            i += 1
            continue
        if ln.startswith("### "):
            doc.add_paragraph(ln[4:], style="Head2"); in_author = False; i += 1; continue
        if ln.startswith("## "):
            doc.add_paragraph(ln[3:], style="Head1"); in_author = False; i += 1; continue

        # --- рисунок ---
        m = re.match(r"!\[\]\(([^)]+)\)", ln)
        if m:
            path = (SRC.parent / m.group(1)).resolve()
            if path.exists():
                doc.add_picture(str(path), width=FIG_WIDTH)
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            else:
                print(f"⚠ нет файла рисунка: {path}")
            i += 1
            continue

        # --- таблица ---
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(split_row(lines[i])); i += 1
            add_table(doc, rows)
            continue

        # --- нумерованный список литературы ---
        if re.match(r"^\d+\.\s", ln):
            doc.add_paragraph(ln, style="RefPara")
            i += 1
            continue

        # --- служебные абзацы ---
        if ln.startswith("**Abstract**"):
            doc.add_paragraph(style="AbstractPara").add_run("")
            add_runs(doc.paragraphs[-1], ln); in_author = False; i += 1; continue
        if ln.startswith("**Keywords**"):
            p = doc.add_paragraph(style="KeywordsPara"); add_runs(p, ln)
            in_author = False; i += 1; continue
        if ln.startswith("**Table"):
            p = doc.add_paragraph(style="TableCaption"); add_runs(p, ln); i += 1; continue
        if ln.startswith("*Fig."):
            p = doc.add_paragraph(style="FigCaption"); add_runs(p, ln); i += 1; continue

        # --- блок автора идёт сразу за заголовком ---
        if in_author and len(ln) < 60 and not ln.startswith("*"):
            doc.add_paragraph(ln, style="AuthorBlock"); i += 1; continue

        # --- продолжение абзаца Abstract (без маркера, но 9 пт полужирный) ---
        prev = doc.paragraphs[-1].style.name if doc.paragraphs else ""
        st = "AbstractPara" if prev == "AbstractPara" else "BodyPara"
        p = doc.add_paragraph(style=st)
        add_runs(p, ln)
        in_author = False
        i += 1

    doc.save(DST)
    print(f"✓ {DST}  ({DST.stat().st_size / 1024:.0f} КБ, абзацев {len(doc.paragraphs)})")


if __name__ == "__main__":
    sys.exit(convert())
