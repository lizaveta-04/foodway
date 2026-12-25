from docx import Document

d = Document('curs/Курсовая_FoodWay_Шемырева.docx')
out = []
for p in d.paragraphs:
    if p.style.name.startswith('Heading'):
        out.append(f'{p.style.name} | {p.text.strip()[:90]}')
open('dump_out.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('OK', len(out))
