import docx
from docx.oxml.ns import qn
d = docx.Document('curs/Курсовая_Шемырева.docx')
out = []
out.append("=== TITLE PARAGRAPHS 0-25 ===")
for i in range(0, 26):
    p = d.paragraphs[i]
    al = p.alignment
    r = p.runs[0] if p.runs else None
    out.append(f"{i} align={al} style={p.style.name} bold={r.font.bold if r else None} size={r.font.size if r else None} | {p.text!r}")
out.append("=== TABLE 0 ===")
t = d.tables[0]
out.append(f"style={t.style.name} rows={len(t.rows)} cols={len(t.columns)}")
for ri, row in enumerate(t.rows):
    out.append(f"  row{ri}: {[c.text for c in row.cells]}")
# page breaks
out.append("=== PAGE BREAKS ===")
body = d.element.body
for idx, br in enumerate(body.iter(qn('w:br'))):
    t_attr = br.get(qn('w:type'))
    if t_attr == 'page':
        # find index of paragraph
        out.append(f"page break #{idx}")
# count headings
out.append("=== HEADING LIST ===")
for p in d.paragraphs:
    if p.style.name.startswith('Heading'):
        out.append(f"{p.style.name} | {p.text[:70]}")
open('ref_title.txt','w',encoding='utf-8').write("\n".join(out))
print("ok")
