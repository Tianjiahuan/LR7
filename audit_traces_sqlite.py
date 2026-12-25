"""Read-only fallback when MLflow is not installed; checks stored trace fields, not the MLflow API."""
import csv,json,sqlite3
from pathlib import Path
ROOT=Path(__file__).resolve().parent
db=sqlite3.connect((ROOT/'mlflow.db').as_uri()+'?mode=ro',uri=True)
db.row_factory=sqlite3.Row
assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
rows=[]
for p in sorted((ROOT/'eval').glob('*/episodes/*.json')):
    e=json.loads(p.read_text())
    v=p.parent.parent.name
    assert e['source']=='live',p
    if v=='dev_off': continue
    t=e['trace_id']
    r=dict(version=v,task=e['task'],run=e['run'],trace_id=t,status='ERROR')
    try:
        assert db.execute('SELECT 1 FROM trace_info WHERE request_id=?',(t,)).fetchone(),'Missing trace_info'
        spans=db.execute('SELECT * FROM spans WHERE trace_id=? ORDER BY start_time_unix_nano',(t,)).fetchall()
        roots=[s for s in spans if s['parent_span_id'] is None]
        assert len(roots)==1 and roots[0]['type']=='AGENT','Invalid root'
        steps=[s for s in spans if s['parent_span_id'] is not None]
        events=[ev for ev in e['events'] if ev['kind'] in ('model','tool')]
        assert [s['name'] for s in steps]==['chat' if ev['kind']=='model' else ev['name'] for ev in events],'Span order differs'
        assert [s['type'] for s in steps]==['LLM' if ev['kind']=='model' else 'TOOL' for ev in events],'Span type differs'
        assert all(s['parent_span_id']==roots[0]['span_id'] for s in steps),'Parent mismatch'
        attrs=[json.loads(s['content'])['attributes'] for s in steps]
        totals=tuple(sum(int(json.loads(a.get('gen_ai.usage.'+k+'_tokens','0'))) for a in attrs) for k in ('input','output'))
        assert totals==(e['input_tokens'],e['output_tokens']),'Token counts differ'
        tags=dict(db.execute('SELECT key,value FROM trace_tags WHERE request_id=?',(t,)).fetchall())
        for k,x in {'task':e['task'],'run':e['run'],'version':v,'utility':e['passed']}.items():
            assert tags.get(k)==str(x),'Tag mismatch: '+k
        r.update(status='PASS',notes='',spans=len(spans),input_tokens=totals[0],output_tokens=totals[1])
    except Exception as ex:
        r.update(notes=str(ex),spans='',input_tokens='',output_tokens='')
    rows.append(r)
with (ROOT/'dashboards'/'trace_audit_sqlite.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['version','task','run','trace_id','status','notes','spans','input_tokens','output_tokens'])
    w.writeheader();w.writerows(rows)
print('SQLite direct audit:',sum(r['status']=='PASS' for r in rows),'/',len(rows),'PASS; MLflow API not executed.')
for r in rows:
    if r['status']!='PASS': print(r)
raise SystemExit(any(r['status']!='PASS' for r in rows))
