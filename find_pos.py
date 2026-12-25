import json

d = json.load(open('scan_clean.json', encoding='utf-8'))
out = []
out.append(f"CLEAN SCORE: {d['score']}/100  {d['band']}")
out.append(f"HARD: {d['hard_ban_count']}  MARK: {d['marker_count']}")
for p in d['penalties']:
    out.append(f"  {p['points']} {p['reason']}")
for hb in d['hard_bans']:
    out.append(f"  BAN {hb['name']} x{hb['count']}")
for m in d['markers']:
    out.append(f"  MARK x{m['count']} {m['name']}")
open('dump_out.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('OK')
