#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Генерация DOCX курсовой работы FoodWay из Markdown с оформлением по эталону:
Times New Roman 14 pt, интервал 1.5, абзацный отступ 0.85 см, поля 3/1.5/2/2 см.
- убран подраздел 1.2.3 (SOLID);
- ASCII-диаграммы заменены на пустые места с подписями;
- добавлены места под скриншоты сайта с подписями.
"""
import re
import docx
from docx.shared import Pt, Cm, Mm
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

MD_PATH = 'curs/Курсовая_FoodWay_Шемырева.md'
OUT_PATH = 'curs/Курсовая_FoodWay_Шемырева.docx'

with open(MD_PATH, 'r', encoding='utf-8') as f:
    md_text = f.read()

doc = docx.Document()

# ---------- Страница ----------
sec = doc.sections[0]
sec.page_width = Mm(210)
sec.page_height = Mm(297)
sec.left_margin = Cm(3)
sec.right_margin = Cm(1.5)
sec.top_margin = Cm(2)
sec.bottom_margin = Cm(2)


def set_style_font(style, name='Times New Roman', size=14, bold=False):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.bold = bold
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rfonts.set(qn(attr), name)


normal = doc.styles['Normal']
set_style_font(normal, 'Times New Roman', 14)
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.first_line_indent = Cm(0.85)

h1 = doc.styles['Heading 1']
set_style_font(h1, 'Times New Roman', 16, True)
h1.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
h1.paragraph_format.space_before = Pt(12)
h1.paragraph_format.space_after = Pt(6)
h1.paragraph_format.line_spacing = 1.5
h1.paragraph_format.first_line_indent = Cm(0)

h2 = doc.styles['Heading 2']
set_style_font(h2, 'Times New Roman', 14, True)
h2.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
h2.paragraph_format.space_before = Pt(8)
h2.paragraph_format.space_after = Pt(4)
h2.paragraph_format.line_spacing = 1.5
h2.paragraph_format.first_line_indent = Cm(0.85)

h3 = doc.styles['Heading 3']
set_style_font(h3, 'Times New Roman', 14, True)
h3.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
h3.paragraph_format.space_before = Pt(6)
h3.paragraph_format.space_after = Pt(3)
h3.paragraph_format.line_spacing = 1.5
h3.paragraph_format.first_line_indent = Cm(0.85)


def add_run(p, text, bold=False, italic=False, size=14, name='Times New Roman'):
    r = p.add_run(text)
    r.font.name = name
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    rpr = r._element.get_or_add_rPr()
    rfonts = rpr.find(qn('w:rFonts'))
    if rfonts is None:
        rfonts = OxmlElement('w:rFonts')
        rpr.append(rfonts)
    for attr in ('w:ascii', 'w:hAnsi', 'w:cs', 'w:eastAsia'):
        rfonts.set(qn(attr), name)
    return r


def add_inline(p, text, size=14, base_bold=False):
    """Добавляет текст с поддержкой **bold**, *italic*, `code`."""
    for tok in re.split(r'(\*\*.*?\*\*|`[^`]*`|(?<!\*)\*[^*]+\*(?!\*))', text):
        if not tok:
            continue
        if tok.startswith('**') and tok.endswith('**') and len(tok) > 4:
            add_run(p, tok[2:-2], bold=True, size=size)
        elif tok.startswith('`') and tok.endswith('`') and len(tok) > 2:
            add_run(p, tok[1:-1], size=size - 2, name='Courier New')
        elif tok.startswith('*') and tok.endswith('*') and len(tok) > 2:
            add_run(p, tok[1:-1], italic=True, bold=base_bold, size=size)
        else:
            add_run(p, tok, bold=base_bold, size=size)


def strip_md(text):
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'\1', text)
    text = re.sub(r'`([^`]*)`', r'\1', text)
    return text.strip()


def blank_line(n=1):
    for _ in range(n):
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)


def figure_placeholder(caption, n_lines=8):
    """Пустое место под рисунок + подпись по центру."""
    blank_line(n_lines)
    p = doc.add_paragraph()
    p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(10)
    add_run(p, caption, bold=True, size=13)


def table_caption(caption):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(4)
    add_inline(p, caption, size=14)


def listing_caption(caption):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    add_inline(p, caption, size=14, base_bold=True)


# ================= ТИТУЛЬНЫЙ ЛИСТ =================
def centered(text, bold=False, size=14, space_before=0, spacing=1.0):
    p = doc.add_paragraph()
    p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = spacing
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(0)
    add_run(p, text, bold=bold, size=size)


centered('Министерство науки и высшего образования РФ', bold=True)
centered('Ульяновский государственный университет', bold=True)
blank_line(2)
centered('Факультет Математики, Информационных и Авиационных технологий', bold=True)
centered('Кафедра Информационных технологий', bold=True)
blank_line(1)
centered('КУРСОВАЯ РАБОТА', bold=True, size=16, space_before=24)
centered('по дисциплине «Объектно-ориентированное программирование»', bold=True)
blank_line(1)
centered(
    'Проектирование и реализация серверной части веб-приложения «FoodWay» '
    'для учёта КБЖУ и визуализации продуктовой корзины на основе геолокации данных',
    spacing=1.5,
)
blank_line(1)
centered('Прикладная информатика — 09.03.03')
blank_line(2)

# Таблица исполнителей без границ
table = doc.add_table(rows=4, cols=7)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
tblPr = table._tbl.tblPr
borders = OxmlElement('w:tblBorders')
for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
    el = OxmlElement(f'w:{edge}')
    el.set(qn('w:val'), 'none')
    borders.append(el)
tblPr.append(borders)

title_rows = [
    ['Проект выполнил студент', 'ПРИ-О-23/1', '', '', '', 'Шемырева Е.М.', ''],
    ['', 'группа', '', 'подпись, дата', '', 'Ф.И.О', ''],
    ['Научный руководитель', 'Доцент, к.ф-м.н.', '', '', '', 'Шевченко Т.В.', ''],
    ['', 'должность', '', 'подпись, дата', '', 'Ф.И.О', ''],
]
for ri, row in enumerate(title_rows):
    for ci, cell_text in enumerate(row):
        cell = table.cell(ri, ci)
        cell.text = ''
        p = cell.paragraphs[0]
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        add_run(p, cell_text, size=10)

blank_line(4)
centered('У Л Ь Я Н О В С К')
centered('2026 г.')
doc.add_page_break()

# ================= ОСНОВНОЙ ТЕКСТ =================
pos = md_text.find('**СОДЕРЖАНИЕ**')
if pos == -1:
    pos = md_text.find('СОДЕРЖАНИЕ')
    if pos != -1:
        # отступаем к началу строки, чтобы не потерять «## » перед словом
        pos = md_text.rfind('\n', 0, pos) + 1
body_md = md_text[pos:] if pos != -1 else md_text
lines = body_md.split('\n')

DIAGRAM_CHARS = set('┌┐└┘├┤┬┴┼─│▼▲◄►╔╗╚╝║═')

# Подписи для скриншотов сайта (глава 4)
SCREENSHOTS = [
    'Рисунок 4.1 — Главная страница сайта «FoodWay»',
    'Рисунок 4.2 — Каталог блюд с фильтрами и сортировкой',
    'Рисунок 4.3 — Страница блюда с КБЖУ, ингредиентами и отзывами',
    'Рисунок 4.4 — Страница регистрации',
    'Рисунок 4.5 — Страница входа',
    'Рисунок 4.6 — Профиль пользователя с табами',
    'Рисунок 4.7 — Форма добавления блюда с ингредиентами',
    'Рисунок 4.8 — Мастер калькулятора КБЖУ и ИМТ',
    'Рисунок 4.9 — Результат расчёта: ИМТ, норма КБЖУ и рацион на день',
    'Рисунок 4.10 — Карта магазинов с расчётом стоимости корзины',
    'Рисунок 4.11 — Страница маршрута до магазина',
]

i = 0
while i < len(lines):
    raw = lines[i]
    stripped = raw.strip()

    if not stripped:
        i += 1
        continue
    if stripped == '---':
        i += 1
        continue

    plain = strip_md(stripped)

    # --- Заголовки ---
    if stripped.startswith('#### '):
        title = strip_md(stripped[5:])
        # Пропускаем подраздел 1.2.3 SOLID вместе с содержимым
        if title.startswith('1.2.3') and 'SOLID' in title:
            i += 1
            while i < len(lines):
                nxt = lines[i].strip()
                if nxt.startswith('## ') or nxt.startswith('### ') or nxt.startswith('#### '):
                    break
                i += 1
            continue
        doc.add_paragraph(title, style='Heading 3')
        i += 1
        continue

    if stripped.startswith('### '):
        title = strip_md(stripped[4:])
        if title.startswith('4.1.3'):
            for cap in SCREENSHOTS:
                figure_placeholder(cap, n_lines=8)
        doc.add_paragraph(title, style='Heading 2')
        i += 1
        continue

    if stripped.startswith('## '):
        title = strip_md(stripped[3:])

        # Удаляем подраздел 1.2.3 SOLID вместе с содержимым
        if title.startswith('1.2.3') and 'SOLID' in title:
            i += 1
            while i < len(lines):
                nxt = lines[i].strip()
                if nxt.startswith('## ') or nxt.startswith('### '):
                    break
                i += 1
            continue

        # Содержание
        if 'СОДЕРЖАНИЕ' in title.upper():
            doc.add_paragraph('СОДЕРЖАНИЕ', style='Heading 1')
            i += 1
            while i < len(lines):
                t0 = lines[i].strip()
                if t0 == '---':
                    i += 1
                    continue
                if t0:
                    break
                i += 1
            while i < len(lines):
                t = lines[i].strip()
                if not t:
                    i += 1
                    continue
                if t == '---' or t.startswith('## '):
                    break
                # пропускаем удалённый подраздел в оглавлении
                if '1.2.3' in t or 'SOLID' in t:
                    i += 1
                    continue
                txt = strip_md(t)
                p = doc.add_paragraph()
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.5
                p.paragraph_format.space_after = Pt(0)
                # точки-заполнители оставляем как есть
                add_inline(p, txt, size=14)
                i += 1
            continue

        doc.add_paragraph(title, style='Heading 1')
        i += 1
        continue

    # --- Таблицы ---
    if stripped.startswith('|') and stripped.count('|') >= 2:
        table_lines = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            table_lines.append(lines[i].strip())
            i += 1
        rows = []
        for tl in table_lines:
            if re.fullmatch(r'\|[\s\-\|:]+\|?', tl):
                continue
            cells = [c.strip() for c in tl.split('|')[1:-1]]
            if cells:
                rows.append(cells)
        if rows:
            ncols = max(len(r) for r in rows)
            tbl = doc.add_table(rows=len(rows), cols=ncols)
            tbl.style = 'Table Grid'
            for ri, row in enumerate(rows):
                for ci in range(ncols):
                    cell = tbl.cell(ri, ci)
                    cell.text = ''
                    p = cell.paragraphs[0]
                    p.paragraph_format.first_line_indent = Cm(0)
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.space_after = Pt(0)
                    add_inline(p, row[ci] if ci < len(row) else '', size=11)
                    if ri == 0:
                        for r in p.runs:
                            r.font.bold = True
        continue

    # --- Кодовые блоки ---
    if stripped.startswith('```'):
        i += 1
        code_lines = []
        while i < len(lines) and not lines[i].strip().startswith('```'):
            code_lines.append(lines[i])
            i += 1
        i += 1  # закрывающий ```
        code_text = '\n'.join(code_lines)
        if any(ch in DIAGRAM_CHARS for ch in code_text):
            # Это ASCII-диаграмма: вместо неё — пустое место (подпись будет ниже)
            blank_line(10)
        elif code_lines:
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.5)
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(6)
            r = p.add_run(code_text)
            r.font.name = 'Courier New'
            r.font.size = Pt(9)
        continue

    # --- Подписи рисунков / диаграмм ---
    if plain.startswith('Рисунок') or plain.startswith('Диаграмма'):
        # Место уже добавлено (для ASCII-диаграмм) — добавляем подпись
        p = doc.add_paragraph()
        p.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(10)
        add_run(p, plain, bold=True, size=13)
        i += 1
        continue

    # --- Подписи таблиц ---
    if plain.startswith('Таблица'):
        table_caption(plain)
        i += 1
        continue

    # --- Подписи листингов ---
    if plain.startswith('Листинг'):
        listing_caption(plain)
        i += 1
        continue

    # --- Списки ---
    if stripped.startswith('- ') or stripped.startswith('* '):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.25)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        add_inline(p, '– ' + stripped[2:].strip(), size=14)
        i += 1
        continue

    if re.match(r'^\d+\.\s', stripped):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.25)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.5
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        add_inline(p, stripped, size=14)
        i += 1
        continue

    # --- Обычный абзац ---
    p = doc.add_paragraph()
    p.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.first_line_indent = Cm(0.85)
    add_inline(p, plain, size=14)
    i += 1

doc.save(OUT_PATH)
print('OK:', OUT_PATH)