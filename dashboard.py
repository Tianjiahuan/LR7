import csv, json, statistics
from pathlib import Path
from gate import compare,report
root=Path('eval');out=Path('dashboards');out.mkdir(exist_ok=True)
read=lambda p:json.loads(Path(p).read_text())
s={v:read(root/v/'summary.json') for v in ['base','aa','candidate','fixed','dev_on','dev_off']}
def normalized(e):
 if e['kind']=='tool':return [e['kind'],e['name'],e['args'],e.get('visible_result',e['result']),e['error']]
 if e['kind']=='model':
  r=e.get('reply',{})
  return ['model',r.get('content'),[(c['function']['name'],c['function']['arguments']) for c in r.get('tool_calls') or []]]
 return [e['kind']]
for v in ['aa','candidate','fixed']:
 r=compare(s['base'],s[v]);(out/(v+'.md')).write_text(report(s['base'],s[v],r))
 (out/(v+'.json')).write_text(json.dumps(r,ensure_ascii=False,indent=2))
 if v=='aa':(out/'aa_strict.json').write_text(json.dumps(compare(s['base'],s[v],strict=True),indent=2))
 with (out/(v+'_divergence.csv')).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['task','run','base_success','candidate_success','step','base','candidate'])
  for a in s['base']['rows']:
   p=root/v/'episodes'/f"{a['task']}_{a['run']}.json"
   if not p.exists():continue
   b=read(p);x=read(root/'base'/'episodes'/p.name)
   xs=list(map(normalized,x['events']));ys=list(map(normalized,b['events']))
   for i in range(max(len(xs),len(ys))):
    l=xs[i] if i<len(xs) else None;r=ys[i] if i<len(ys) else None
    if l!=r:
     w.writerow([a['task'],a['run'],a['passed'],b['passed'],i+1,json.dumps(l,ensure_ascii=False),json.dumps(r,ensure_ascii=False)]);break
lines=['# LR7 · Ход оценки','','| Версия | Записей | Ожидается | Успехов |','|---|---:|---:|---:|']
for v,d in s.items():
 rows=d['rows'];lines.append(f"| {v} | {len(rows)} | {10 if v.startswith('dev') else 90} | {sum(r['passed'] for r in rows)} |")
d1={r['task']:r for r in s['dev_off']['rows']};d2={r['task']:r for r in s['dev_on']['rows']}
keys=sorted(d1.keys()&d2.keys())
lines+=['','## Трейсинг','| № | Без, с | С, с | Вход без/с | Выход без/с | Оценка без/с |','|---|---:|---:|---|---|---|']
for i in keys:
 a,b=d1[i],d2[i];lines.append(f"| {i} | {a['seconds']:.2f} | {b['seconds']:.2f} | {a['input_tokens']}/{b['input_tokens']} | {a['output_tokens']}/{b['output_tokens']} | {a['passed']}/{b['passed']} |")
if keys:lines+=[f"Медианы с: {statistics.median(d1[i]['seconds'] for i in keys):.2f} / {statistics.median(d2[i]['seconds'] for i in keys):.2f}. Порядок off → on даёт повторному вызову тёплый кэш. Это ограничивает причинный вывод о цене трейсинга."]
(out/'progress.md').write_text('\n'.join(lines)+'\n')
