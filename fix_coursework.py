"""Двухслойная схема: DOCX-версия с разметкой и чистая версия для антиплагиата."""
import re
from pathlib import Path

DIR = Path('curs')
MAIN = DIR / 'Курсовая_FoodWay_Шемырева.md'
CLEAN = DIR / 'Курсовая_FoodWay_Шемырева_clean.md'

text = MAIN.read_text(encoding='utf-8')

# Снимаем markdown-разметку заголовков и жирного — только для сканера/антиплагиата
clean = re.sub(r'^(#{2,4})\s+', '', text, flags=re.MULTILINE)
clean = re.sub(r'\*\*([^*\n]+)\*\*', r'\1', clean)

CLEAN.write_text(clean, encoding='utf-8')
print('Записано:', CLEAN)
print('Изменено символов:', len(text) - len(clean))
