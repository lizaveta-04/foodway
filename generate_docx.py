#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Генерация DOCX курсовой работы FoodWay из Markdown с форматированием по эталону.
"""
import docx
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT
from docx.oxml.ns import qn
import re

# Читаем Markdown
with open('curs/Курсовая_FoodWay_Шемырева.md', 'r', encoding='utf-8') as f:
    md_text = f.read()

# Создаём документ
doc = docx.Document()

# Настройка страницы (как в эталоне)
section = doc.sections[0]
section.page_width = 7560310  # A4
section.page_height = 10692130
section.left_margin = 1080135  # ~3 см
section.right_margin = 360045  # ~1 см
section.top_margin = 720090    # ~2 см
section.bottom_margin = 720090

# Базовый стиль Normal
normal_style = doc.styles['Normal']
normal_style.font.name = 'Times New Roman'
normal_style.font.size = Pt(14)
normal_style.paragraph_format.line_spacing = 1.5
normal_style.paragraph_format.space_after = Pt(0)
normal_style.paragraph_format.first_line_indent = 851

# Стили заголовков
h1_style = doc.styles['Heading 1']
h1_style.font.name = 'Times New Roman'
h1_style.font.size = Pt(16)
h1_style.font.bold = True
h1_style.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
h1_style.paragraph_format.space_before = Pt(18)
h1_style.paragraph_format.space_after = Pt(4)
h1_style.paragraph_format.line_spacing = 1.5

h2_style = doc.styles['Heading 2']
h2_style.font.name = 'Times New Roman'
h2_style.font.size = Pt(14)
h2_style.font.bold = True
h2_style.paragraph_format.space_before = Pt(8)
h2_style.paragraph_format.space_after = Pt(4)
h2_style.paragraph_format.line_spacing = 1.5

h3_style = doc.styles['Heading 3']
h3_style.font.name = 'Times New Roman'
h3_style.font.size = Pt(14)
h3_style.font.bold = True
h3_style.paragraph_format.space_before = Pt(8)
h3_style.paragraph_format.space_after = Pt(4)
h3_style.paragraph_format.line_spacing = 1.5

# Разбиваем на строки
lines = md_text.split('\n')
i = 0
while i < len(lines):
    line = lines[i].strip()
    
    # Пропускаем пустые
    if not line:
        i += 1
        continue
    
    # Разделитель
    if line == '---':
        i += 1
        continue
    
    # Заголовки ##
    if line.startswith('## '):
        text = line[3:].strip()
        p = doc.add_paragraph(text, style='Heading 1')
        i += 1
        continue
    
    # Заголовки ###
    if line.startswith('### '):
        text = line[4:].strip()
        p = doc.add_paragraph(text, style='Heading 2')
        i += 1
        continue
    
    # Заголовки ####
    if line.startswith('#### '):
        text = line[5:].strip()
        p = doc.add_paragraph(text, style='Heading 3')
        i += 1
        continue
    
    # Таблицы Markdown (| ... |)
    if line.startswith('|') and '|' in line[1:]:
        # Собираем таблицу
        table_lines = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            table_lines.append(lines[i].strip())
            i += 1
        
        if len(table_lines) >= 2:
            # Парсим строки
            rows = []
            for tl in table_lines:
                if '---' in tl:
                    continue
                cells = [c.strip() for c in tl.split('|')[1:-1]]
                if cells:
                    rows.append(cells)
            
            if rows:
                # Создаём таблицу
                num_cols = max(len(r) for r in rows)
                table = doc.add_table(rows=len(rows), cols=num_cols)
                table.style = 'Table Grid'
                
                for row_idx, row_data in enumerate(rows):
                    for col_idx, cell_text in enumerate(row_data):
                        if col_idx < num_cols:
                            cell = table.cell(row_idx, col_idx)
                            cell.text = cell_text
                            # Форматирование ячейки
                            for p in cell.paragraphs:
                                p.paragraph_format.space_after = Pt(0)
                                p.paragraph_format.line_spacing = 1.0
                                for r in p.runs:
                                    r.font.name = 'Times New Roman'
                                    r.font.size = Pt(12)
                                    if row_idx == 0:  # Заголовок
                                        r.font.bold = True
        continue
    
    # Кодовые блоки (```)
    if line.startswith('```'):
        # Собираем код
        i += 1
        code_lines = []
        while i < len(lines) and not lines[i].strip().startswith('```'):
            code_lines.append(lines[i])
            i += 1
        
        if code_lines:
            p = doc.add_paragraph('\n'.join(code_lines))
            p.paragraph_format.left_indent = 250000
            for r in p.runs:
                r.font.name = 'Courier New'
                r.font.size = Pt(10)
        i += 1
        continue
    
    # Обычный текст
    # Убираем markdown разметку
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', line)  # **bold**
    text = re.sub(r'\*(.*?)\*', r'\1', text)       # *italic*
    text = re.sub(r'`(.*?)`', r'\1', text)         # `code`
    
    # Подписи к рисункам/диаграммам
    if text.startswith('Рисунок') or text.startswith('Диаграмма'):
        p = doc.add_paragraph(text)
        p.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = 0
        for r in p.runs:
            r.font.name = 'Times New Roman'
            r.font.size = Pt(13)
            r.font.bold = True
    # Подписи к таблицам
    elif text.startswith('Таблица'):
        p = doc.add_paragraph(text)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = 0
        for r in p.runs:
            r.font.name = 'Times New Roman'
            r.font.size = Pt(14)
    # Обычный абзац
    else:
        p = doc.add_paragraph(text)
        p.paragraph_format.alignment = WD_PARAGRAPH_ALIGNMENT.JUSTIFY
        for r in p.runs:
            r.font.name = 'Times New Roman'
            r.font.size = Pt(14)
    
    i += 1

# Сохраняем
output_path = 'curs/Курсовая_FoodWay_Шемырева.docx'
doc.save(output_path)
print(f"DOCX сохранён: {output_path}")
