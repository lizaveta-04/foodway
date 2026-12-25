import docx
from docx.oxml.ns import qn
d = docx.Document('curs/Курсовая_Шемырева.docx')
out = []

def ppr(p):
    pr = p._p.find(qn('w:pPr'))
    if pr is None: return "<no pPr>"
    # strip namespaces for readability
    s = pr.xml
    s = s.replace(' xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"','')
    return s

out.append("BODY 35 pPr:\n" + ppr(d.paragraphs[35]))
out.append("HEADING1 34 pPr:\n" + ppr(d.paragraphs[34]))
out.append("CAP figure 116 pPr:\n" + ppr(d.paragraphs[116]))
out.append("CAP table 139 pPr:\n" + ppr(d.paragraphs[139]))
# run props of body
p=d.paragraphs[35]; r=p.runs[0]
out.append("BODY run rPr:\n" + r._r.xml.split('>',1)[1][:600])
open('ref_ppr.txt','w',encoding='utf-8').write("\n\n".join(out))
print("ok")
