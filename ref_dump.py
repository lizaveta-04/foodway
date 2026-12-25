import docx
d = docx.Document('curs/Курсовая_Шемырева.docx')
out = []
out.append("=== body para 35 XML ===")
out.append(d.paragraphs[35]._p.xml[:1800])
out.append("=== heading1 34 XML ===")
out.append(d.paragraphs[34]._p.xml[:1200])
# table cell XML sample
out.append("=== table cell 0,0,0 XML ===")
t = d.tables[6]
out.append(t.rows[0].cells[0]._tc.xml[:1200])
open('ref_xml.txt','w',encoding='utf-8').write("\n".join(out))
print("ok")
