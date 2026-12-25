import re

orig = open('curs/Курсовая_FoodWay_Шемырева.md', encoding='utf-8').read()
new = open('curs/Курсовая_FoodWay_Шемырева_v2.md', encoding='utf-8').read()

out = []

# Числа
nums_o = set(re.findall(r'\d+[\.,]?\d*', orig))
nums_n = set(re.findall(r'\d+[\.,]?\d*', new))
lost = nums_o - nums_n
out.append(f'ПОТЕРЯННЫЕ ЧИСЛА: {sorted(lost) if lost else "НЕТ"}')

# URL
urls_o = set(re.findall(r'https?://\S+', orig))
urls_n = set(re.findall(r'https?://\S+', new))
out.append(f'ПОТЕРЯННЫЕ URL: {urls_o - urls_n if urls_o - urls_n else "НЕТ"}')

# Ссылки [N]
ref_o = set(re.findall(r'\[\d+\]', orig))
ref_n = set(re.findall(r'\[\d+\]', new))
out.append(f'ПОТЕРЯННЫЕ ССЫЛКИ: {ref_o - ref_n if ref_o - ref_n else "НЕТ"}')

# Ключевые термины
terms = ['Миффлин', 'FoodWay', 'PostgreSQL', 'Django', 'Docker', 'ORM', 'КБЖУ',
         'Python', 'Яндекс', 'SOLID', 'CRUD', 'TDEE', 'ИМТ', 'BMR']
for t in terms:
    c_o = orig.count(t)
    c_n = new.count(t)
    flag = '' if c_n >= c_o else '  <<< ПОТЕРЯ'
    out.append(f'{t}: было {c_o}, стало {c_n}{flag}')

with open('factcheck3.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('OK')
