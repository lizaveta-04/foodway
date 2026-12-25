import json

with open('scan_v2.json', 'r', encoding='utf-8') as f:
    d = json.load(f)

lines = []
lines.append(f"БАЛЛ: {d['score']}/100  ({d['band']})")
lines.append(f"Слов: {d['words']}")
lines.append(f"Хард-баны: {d['hard_ban_count']}")
lines.append(f"Маркеров: {d['marker_count']}")
lines.append('')
lines.append('ШТРАФЫ:')
for p in d['penalties']:
    lines.append(f"  {p['points']}  {p['reason']}")
lines.append('')
lines.append('ХАРД-БАНЫ:')
for hb in d['hard_bans']:
    lines.append(f"  {hb['name']} x{hb['count']} pos={hb['positions'][:3]}")
lines.append('')
lines.append('МАРКЕРЫ:')
for m in d['markers']:
    lines.append(f"  x{m['count']} [{m['category']}] {m['name']} pos={m['positions'][:5]}")
lines.append('')
r = d['rhythm']
lines.append(f"РИТМ: предложений {r['sentences']}, ср. длина {r['mean_len']}, "
             f"тире {r['em_dash']}, многоточий {r['ellipsis']}")
mo = d['morph']
lines.append(f"МОРФОЛОГИЯ: сущ {mo['nouns']}, глаг {mo['verbs']}, "
             f"отношение {mo['noun_verb_ratio']}, номинализаций {mo['nominalizations']}")
st = d['structure']
lines.append(f"СТРУКТУРА: абзацев {st['paragraphs']}, пунктов списка {st['list_items']}, "
             f"Title Case заголовков {st['title_case_headings']}")

with open('report_v2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print('OK')
