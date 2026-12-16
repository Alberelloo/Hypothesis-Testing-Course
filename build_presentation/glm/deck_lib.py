"""Помощники для минималистичной презентации к лекции 02 (версия GLM-01).

Принципы: белый фон, один спокойный акцент, единая сетка (поля 0.8", контент с y = 1.95"),
одна мысль на слайд, заметки докладчика на каждом слайде в формате
«Сценарий / Ловушка / Переход». Без карточек и декоративных плашек.
"""
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

# ---------- Палитра (спокойная, один акцент) ----------
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x1F, 0x2A, 0x37)
MUTED = RGBColor(0x6B, 0x72, 0x80)
ACCENT = RGBColor(0x2C, 0x5F, 0x7C)
ACCENT_PALE = RGBColor(0xE8, 0xEF, 0xF3)
WARN = RGBColor(0xB4, 0x53, 0x09)
WARN_PALE = RGBColor(0xFB, 0xF1, 0xE6)
RULE = RGBColor(0xD1, 0xD5, 0xDB)
PALE = RGBColor(0xF3, 0xF4, 0xF6)

FONT = "Segoe UI"
MATH = "Cambria Math"

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FIG = ROOT / "build_presentation" / "service_figs"
ASSETS = ROOT / "build_presentation" / "assets"

SW, SH = 13.333, 7.5
ML = 0.8                 # левое/правое поле
CW = SW - 2 * ML         # ширина контента 11.733
TOP = 1.95               # верх контента
FOOT_Y = 7.05            # строка футера
CAPTION_H = 0.72         # высота подписи под фигурой (2 строки по 13pt)
SOURCE_Y = 6.78          # строка «Источник»

COURSE = "02 · Введение в тестирование гипотез и дизайн A/B"


def runs_from_markup(s):
    """'**жирный** текст' -> [(text, {'bold': True}), ...]."""
    out = []
    for i, part in enumerate(s.split("**")):
        if part:
            out.append((part, {"bold": i % 2 == 1}))
    return out or [("", {})]


class Deck:
    def __init__(self, sections):
        self.prs = Presentation()
        self.prs.slide_width = Inches(SW)
        self.prs.slide_height = Inches(SH)
        self.sections = sections  # [(num, name), ...]
        self.n = 0
        cp = self.prs.core_properties
        cp.title = COURSE
        cp.subject = "Курс «Дизайн и анализ экспериментов» · лекция 02 · минималистичная версия (GLM-01)"
        cp.author = "Курс «Дизайн и анализ экспериментов»"
        cp.keywords = "A/B-тест, RCT, MDE, p-value, peeking, SRM"

    # ---------- низкоуровневые помощники ----------
    def _blank(self):
        slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = WHITE
        self.n += 1
        return slide

    def _text(self, slide, name, x, y, w, h, paras, size=18, color=INK, bold=False, font=FONT,
              align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.15, space_after=0, italic=False):
        """paras: str | список str (с разметкой **жирный**) | список dict{'runs'|'text', ...}."""
        box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        box.name = name
        tf = box.text_frame
        tf.clear()
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = anchor
        if isinstance(paras, str):
            paras = [paras]
        for i, item in enumerate(paras):
            item = {"text": item} if isinstance(item, str) else item
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = item.get("align", align)
            p.line_spacing = item.get("spacing", spacing)
            p.space_before = Pt(item.get("space_before", 0))
            p.space_after = Pt(item.get("space_after", space_after))
            runs = item.get("runs") or runs_from_markup(item.get("text", ""))
            for text, opt in runs:
                r = p.add_run()
                r.text = text
                r.font.name = opt.get("font", font)
                r.font.size = Pt(opt.get("size", item.get("size", size)))
                r.font.bold = opt.get("bold", bold)
                r.font.italic = opt.get("italic", italic)
                r.font.color.rgb = opt.get("color", item.get("color", color))
            if item.get("bullet"):
                self._bullet(p, item["bullet"])
        return box

    @staticmethod
    def _bullet(p, char="•", marl=0.34, indent=-0.34):
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(marl))))
        pPr.set("indent", str(int(Inches(indent))))
        buFont = etree.SubElement(pPr, qn("a:buFont"))
        buFont.set("typeface", "Arial")
        buChar = etree.SubElement(pPr, qn("a:buChar"))
        buChar.set("char", char)

    def _rect(self, slide, name, x, y, w, h, fill=WHITE, line=INK, width=1.0):
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        shp.name = name
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill
        shp.line.color.rgb = line
        shp.line.width = Pt(width)
        shp.shadow.inherit = False
        return shp

    def _hline(self, slide, name, x, y, w, color=RULE, width=0.75):
        shp = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Pt(width))
        shp.name = name
        shp.fill.solid()
        shp.fill.fore_color.rgb = color
        shp.line.fill.background()
        shp.shadow.inherit = False
        return shp

    def _arrow(self, slide, x1, y1, x2, y2, color=MUTED, width=1.0):
        conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        conn.name = "block-arrow"
        conn.line.color.rgb = color
        conn.line.width = Pt(width)
        ln = conn.line._get_or_add_ln()
        tail = etree.SubElement(ln, qn("a:tailEnd"))
        tail.set("type", "triangle")
        tail.set("w", "sm")
        tail.set("len", "sm")
        return conn

    def notes(self, slide, scenario, trap, transition):
        tf = slide.notes_slide.notes_text_frame
        tf.text = f"Сценарий: {scenario}\nЛовушка: {trap}\nПереход: {transition}"

    def chrome(self, slide, section, page=True):
        """Верхний маркер раздела + футер с точками навигации."""
        if section is not None:
            num, name = self.sections[section]
            self._text(slide, "kicker", ML, 0.45, CW, 0.3, f"{num} · {name.upper()}", size=10.5, color=ACCENT, bold=True)
        if page:
            self._text(slide, "footer", ML, FOOT_Y, 8, 0.25, COURSE, size=8.5, color=MUTED)
            self._text(slide, "footer", SW - ML - 0.6, FOOT_Y - 0.03, 0.6, 0.28, f"{self.n:02d}", size=10,
                       color=MUTED, align=PP_ALIGN.RIGHT)
            # точки разделов: текущая — акцент, остальные — светлая линия
            k = len(self.sections)
            gap, d = 0.17, 0.075
            x0 = SW / 2 - (k * gap - (gap - d)) / 2
            for i in range(k):
                dot = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x0 + i * gap), Inches(FOOT_Y + 0.08),
                                             Inches(d), Inches(d))
                dot.name = "nav-dot"
                dot.fill.solid()
                dot.fill.fore_color.rgb = ACCENT if (section is not None and i == section) else RULE
                dot.line.fill.background()
                dot.shadow.inherit = False

    def title(self, slide, text, size=26):
        return self._text(slide, "title", ML, 0.8, CW, 1.05, text, size=size, color=INK, bold=True, spacing=1.0)

    # ---------- типы слайдов ----------
    def title_slide(self, course, title, subtitle, bottom, notes):
        slide = self._blank()
        self._text(slide, "kicker", ML, 1.75, CW, 0.3, course.upper(), size=11.5, color=ACCENT, bold=True)
        self._text(slide, "title", ML, 2.2, CW - 0.5, 1.9, title, size=44, color=INK, bold=True, spacing=0.98)
        self._hline(slide, "rule", ML, 4.25, 1.2, ACCENT, 2.0)
        self._text(slide, "block:subtitle", ML, 4.55, CW - 0.5, 0.5, subtitle, size=18, color=INK)
        self._text(slide, "block:bottom", ML, 6.3, CW - 0.5, 0.5, bottom, size=12.5, color=MUTED)
        self.notes(slide, *notes)
        self.chrome(slide, None)
        return slide

    def divider(self, section, title, items, notes):
        slide = self._blank()
        num, _ = self.sections[section]
        self._text(slide, "block:number", ML, 1.85, 2.4, 1.8, num, size=112, color=ACCENT, bold=True, spacing=0.85)
        self._text(slide, "block:heading", ML + 2.6, 2.2, CW - 2.6, 1.3, title, size=38, color=INK, bold=True, spacing=1.0)
        paras = [{"text": t, "bullet": "•", "space_after": 8} for t in items]
        self._text(slide, "block:items", ML + 2.6, 3.75, CW - 2.6, 2.2, paras, size=18, color=MUTED, spacing=1.1)
        self.notes(slide, *notes)
        self.chrome(slide, section)
        return slide

    def bullets(self, section, title, items, notes, size=19, caption=None):
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        cap_h = 0.55 if caption else 0
        paras = [{"text": t, "bullet": "•", "space_after": 11} for t in items]
        self._text(slide, "block:list", ML, TOP, CW - 0.3, 6.5 - cap_h - TOP, paras, size=size, color=INK, spacing=1.12)
        if caption:
            self._text(slide, "block:caption", ML, 6.5 - cap_h, CW, cap_h, caption, size=13, color=MUTED, spacing=1.1)
        self.notes(slide, *notes)
        return slide

    def columns(self, section, title, cols, notes, size=17, caption=None, gap=0.9):
        """cols: [(heading, [items]), ...] — 2 или 3 колонки."""
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        k = len(cols)
        w = (CW - gap * (k - 1)) / k
        for i, (head, items) in enumerate(cols):
            x = ML + i * (w + gap)
            self._text(slide, "block:head", x, TOP, w, 0.45, head, size=15, color=ACCENT, bold=True)
            paras = [{"text": t, "bullet": "•", "space_after": 9} for t in items]
            self._text(slide, "block:col", x, TOP + 0.55, w, 5.9 - TOP, paras, size=size, color=INK, spacing=1.1)
        if caption:
            self._text(slide, "block:caption", ML, 6.2, CW, 0.65, caption, size=13, color=MUTED, spacing=1.1)
        self.notes(slide, *notes)
        return slide

    def steps(self, section, title, steps, notes, caption=None):
        """Горизонтальная цепочка шагов: номер на тонкой линии, подпись под ним."""
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        k = len(steps)
        gap = 0.15
        w = (CW - gap * (k - 1)) / k
        self._hline(slide, "block:steps", ML, TOP + 0.42, CW, RULE, 0.75)
        for i, s in enumerate(steps):
            x = ML + i * (w + gap)
            # подложка под номером, чтобы линия не проходила сквозь цифру
            self._rect(slide, "block:steps", x + w / 2 - 0.26, TOP + 0.3, 0.52, 0.26, fill=WHITE, line=WHITE, width=0)
            self._text(slide, "block:steps", x, TOP, w, 0.5, str(i + 1), size=24, color=ACCENT, bold=True,
                       align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
            self._text(slide, "block:steps", x, TOP + 0.8, w, 1.6, s, size=14.5, color=INK, align=PP_ALIGN.CENTER, spacing=1.1)
        if caption:
            self._text(slide, "block:caption", ML, 6.1, CW, 0.65, caption, size=13, color=MUTED, spacing=1.1)
        self.notes(slide, *notes)
        return slide

    def formula(self, section, title, formula, explain, notes, size=24):
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        self._text(slide, "block:formula", ML, 2.5, CW, 1.6, formula, size=size, color=INK, font=MATH, spacing=1.2)
        self._text(slide, "block:explain", ML, 4.5, CW - 1.2, 1.6, explain, size=17, color=INK, spacing=1.15)
        self.notes(slide, *notes)
        return slide

    def table(self, section, title, data, col_widths, notes, caption=None, font_size=13, row_h=0.5,
              cell_fills=None, source=None):
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        self._table(slide, "block:table", ML, TOP + 0.1, data, col_widths, font_size, row_h, cell_fills)
        if caption:
            self._text(slide, "block:caption", ML, 6.15, CW, 0.6, caption, size=13, color=MUTED, spacing=1.1)
        if source:
            self.source(slide, source)
        self.notes(slide, *notes)
        return slide

    def _table(self, slide, name, x, y, data, col_widths, font_size, row_h, cell_fills=None, head_fill=PALE):
        rows, cols = len(data), len(data[0])
        total_w = sum(col_widths)
        shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(total_w), Inches(row_h * rows))
        shape.name = name
        tbl = shape.table
        tbl.first_row = False
        tbl.horz_banding = False
        tblPr = tbl._tbl.tblPr
        sid = tblPr.find(qn("a:tableStyleId"))
        if sid is None:
            sid = etree.SubElement(tblPr, qn("a:tableStyleId"))
        sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # No Style, No Grid
        for j, cw in enumerate(col_widths):
            tbl.columns[j].width = Inches(cw)
        for i, row in enumerate(data):
            tbl.rows[i].height = Inches(row_h)
            for j, value in enumerate(row):
                cell = tbl.cell(i, j)
                cell.text = str(value)
                cell.margin_left = Inches(0.1)
                cell.margin_right = Inches(0.08)
                cell.margin_top = Inches(0.04)
                cell.margin_bottom = Inches(0.04)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                borders = {"B": (INK if i == 0 else RULE, 0.75 if i == 0 else 0.5)}
                self._cell_borders(cell, borders)
                fill = head_fill if i == 0 else WHITE
                if cell_fills and (i, j) in cell_fills:
                    fill = cell_fills[(i, j)]
                cell.fill.solid()
                cell.fill.fore_color.rgb = fill
                for p in cell.text_frame.paragraphs:
                    p.space_after = Pt(0)
                    p.space_before = Pt(0)
                    p.line_spacing = 1.0
                    for r in p.runs:
                        r.font.name = FONT
                        r.font.size = Pt(font_size)
                        r.font.color.rgb = INK
                        r.font.bold = (i == 0) or (j == 0)
        return shape

    @staticmethod
    def _cell_borders(cell, spec):
        tcPr = cell._tc.get_or_add_tcPr()
        for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
            for el in tcPr.findall(qn(tag)):
                tcPr.remove(el)
        for idx, (tag, edge) in enumerate((("a:lnL", "L"), ("a:lnR", "R"), ("a:lnT", "T"), ("a:lnB", "B"))):
            ln = etree.Element(qn(tag))
            if edge in spec:
                rgb, wpt = spec[edge]
                ln.set("w", str(int(wpt * 12700)))
                ln.set("cap", "flat")
                ln.set("cmpd", "sng")
                ln.set("algn", "ctr")
                sf = etree.SubElement(ln, qn("a:solidFill"))
                c = etree.SubElement(sf, qn("a:srgbClr"))
                c.set("val", str(rgb))
                d = etree.SubElement(ln, qn("a:prstDash"))
                d.set("val", "solid")
            else:
                etree.SubElement(ln, qn("a:noFill"))
            tcPr.insert(idx, ln)

    def source(self, slide, text):
        return self._text(slide, "source", ML, SOURCE_Y, CW, 0.25, text, size=9.5, color=MUTED, align=PP_ALIGN.RIGHT)

    def picture(self, slide, path, x, y, max_w, max_h, name="figure"):
        path = Path(path)
        with Image.open(path) as im:
            ratio = im.size[0] / im.size[1]
        w = min(max_w, max_h * ratio)
        h = w / ratio
        pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), width=Inches(w))
        pic.name = name
        return pic, w, h

    def figure(self, section, title, path, caption, source, notes, max_h=None):
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        max_h = max_h or (SOURCE_Y - 0.12 - CAPTION_H - 0.12 - TOP)
        pic, w, h = self.picture(slide, path, ML, TOP, CW, max_h)
        pic.left = Inches(ML + (CW - w) / 2)  # центрируем
        self._text(slide, "block:caption", ML, TOP + h + 0.12, CW, CAPTION_H, caption, size=13, color=INK, spacing=1.1)
        self.source(slide, source)
        self.notes(slide, *notes)
        return slide

    def figure_table(self, section, title, path, caption, source, data, col_widths, notes, font_size=12):
        """Фигура слева, компактная таблица справа, подпись под ними."""
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        pic, w, h = self.picture(slide, path, ML, TOP + 0.15, 6.1, 3.4)
        self._table(slide, "block:table", ML + w + 0.5, TOP + 0.45, data, col_widths, font_size, 0.5)
        self._text(slide, "block:caption", ML, 6.0, CW, 0.75, caption, size=13, color=INK, spacing=1.1)
        self.source(slide, source)
        self.notes(slide, *notes)
        return slide

    def numbers(self, section, title, nums, caption, source, notes):
        """2–3 крупных числа с подписями: [(number, label), ...]."""
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        k = len(nums)
        gap = 0.6
        w = (CW - gap * (k - 1)) / k
        for i, (num, label) in enumerate(nums):
            x = ML + i * (w + gap)
            self._text(slide, "block:steps", x, TOP + 0.35, w, 0.9, num, size=46, color=ACCENT, bold=True, spacing=0.9)
            self._text(slide, "block:steps", x, TOP + 1.4, w, 1.6, label, size=14.5, color=INK, spacing=1.15)
        self._text(slide, "block:caption", ML, 5.75, CW - 0.8, 0.9, caption, size=14, color=MUTED, spacing=1.12)
        self.source(slide, source)
        self.notes(slide, *notes)
        return slide

    def question(self, section, title, situation, notes):
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title, size=24)
        self._text(slide, "block:question", ML, 2.6, CW - 1.0, 2.4, situation, size=22, color=INK, spacing=1.2)
        self._text(slide, "hint", ML, 6.2, CW, 0.3, "Ответ и разбор — в заметках докладчика", size=11.5, color=MUTED,
                   italic=True)
        self.notes(slide, *notes)
        return slide

    def rct_schematic(self, section, title, caption, notes):
        slide = self._blank()
        self.chrome(slide, section)
        self.title(slide, title)
        bx = 0.8
        self._rect(slide, "block:rct", bx, 3.25, 2.7, 1.0)
        self._text(slide, "block:rct", bx, 3.25, 2.7, 1.0, "Все пользователи", size=16, color=INK,
                   align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        self._arrow(slide, bx + 2.7, 3.75, bx + 4.1, 2.75)
        self._arrow(slide, bx + 2.7, 3.75, bx + 4.1, 4.75)
        self._text(slide, "block:rct", bx + 2.55, 3.25, 1.7, 0.4, "случайно", size=12.5, color=MUTED,
                   align=PP_ALIGN.CENTER)
        ax = bx + 4.1
        self._rect(slide, "block:rct", ax, 2.25, 3.4, 1.0)
        self._text(slide, "block:rct", ax, 2.25, 3.4, 1.0, "A — как было", size=16, color=INK,
                   align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        self._rect(slide, "block:rct", ax, 4.25, 3.4, 1.0)
        self._text(slide, "block:rct", ax, 4.25, 3.4, 1.0, "B — с изменением", size=16, color=INK,
                   align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        cx = ax + 3.4 + 0.9
        self._arrow(slide, ax + 3.4, 2.75, cx, 3.45)
        self._arrow(slide, ax + 3.4, 4.75, cx, 4.05)
        self._rect(slide, "block:rct", cx, 3.25, SW - ML - cx, 1.0, fill=ACCENT_PALE, line=ACCENT)
        self._text(slide, "block:rct", cx, 3.25, SW - ML - cx, 1.0, "Разница метрик = эффект", size=16, color=INK,
                   align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        self._text(slide, "block:caption", ML, 5.75, CW - 0.8, 0.9, caption, size=14, color=MUTED, spacing=1.12)
        self.notes(slide, *notes)
        return slide

    def save(self, path):
        self.prs.save(str(path))
        return path
