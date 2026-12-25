"""Validate persisted live MLflow traces against the episode logs, without inference."""
import csv
import json
from pathlib import Path
import mlflow

ROOT = Path(__file__).resolve().parent
mlflow.set_tracking_uri('sqlite:///'+str(ROOT/'mlflow.db'))
rows = []
for path in sorted((ROOT/'eval').glob('*/episodes/*.json')):
    episode = json.loads(path.read_text())
    version = path.parent.parent.name
    if version == 'dev_off':
        continue
    event_names = ['chat' if e['kind']=='model' else e['name'] for e in episode['events'] if e['kind'] in ('model','tool')]
    item = dict(version=version, task=episode['task'], run=episode['run'], trace_id=episode['trace_id'], status='ERROR')
    try:
        trace = mlflow.get_trace(episode['trace_id'])
        assert trace is not None, 'Missing trace'
        spans = sorted(trace.data.spans, key=lambda s:s.start_time_ns)
        roots = [s for s in spans if s.parent_id is None]
        assert len(roots)==1 and roots[0].span_type=='AGENT', 'Invalid root'
        steps = [s for s in spans if s.parent_id is not None]
        assert [s.name for s in steps] == event_names, 'Span order differs'
        assert [s.span_type for s in steps] == ['LLM' if e['kind']=='model' else 'TOOL' for e in episode['events'] if e['kind'] in ('model','tool')], 'Span type differs'
        assert all(s.parent_id == roots[0].span_id for s in steps), 'Parent mismatch'
        actual_in = sum(s.attributes.get('gen_ai.usage.input_tokens', 0) for s in steps)
        actual_out = sum(s.attributes.get('gen_ai.usage.output_tokens', 0) for s in steps)
        assert (actual_in,actual_out)==(episode['input_tokens'],episode['output_tokens']), 'Token counts differ'
        for key, value in {'task':episode['task'],'run':episode['run'],'version':version,'utility':episode['passed']}.items():
            assert trace.info.tags.get(key)==str(value), 'Tag mismatch: '+key
        item.update(status='PASS',notes='',spans=len(spans),input_tokens=actual_in,output_tokens=actual_out)
    except Exception as exc:
        item.update(notes=str(exc),spans='',input_tokens='',output_tokens='')
    rows.append(item)
out=ROOT/'dashboards'/'trace_audit.csv'
out.parent.mkdir(exist_ok=True)
with out.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=['version','task','run','trace_id','status','notes','spans','input_tokens','output_tokens'])
    w.writeheader(); w.writerows(rows)
print(f'Trace audit: {sum(r["status"]=="PASS" for r in rows)}/{len(rows)} PASS')
raise SystemExit(any(r['status']!='PASS' for r in rows))
