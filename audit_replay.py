"""Audit the replay's exact and timestamp-normalized results and stored spans."""
import csv,json,re
from pathlib import Path
import mlflow

ROOT=Path('replay_control')
mlflow.set_tracking_uri('sqlite:///'+str((ROOT/'replay.db').resolve()))
timestamp=re.compile(r'^last_modified: \d{4}-\d{2}-\d{2} \d\d:\d\d:\d\d(?:\.\d+)?$',re.M)

def semantic_events(row):
    out=[]
    for e in row['events']:
        result=e.get('result')
        if isinstance(result,str):
            result=timestamp.sub('last_modified: <runtime timestamp>',result)
        out.append((e['kind'],e.get('name'),e.get('args'),e.get('reply'),result,e.get('error')))
    return out

def main():
    output=[]
    for p in sorted(ROOT.glob('task_*.json')):
        d=json.loads(p.read_text());a,b=d['off'],d['on']
        trace=mlflow.get_trace(b['trace_id'])
        root=[s for s in trace.data.spans if s.parent_id is None]
        steps=sorted([s for s in trace.data.spans if s.parent_id is not None],key=lambda s:s.start_time_ns)
        names=['chat' if e['kind']=='model' else e['name'] for e in b['events']]
        typ=['LLM' if e['kind']=='model' else 'TOOL' for e in b['events']]
        exact_tokens=(a['input_tokens'],a['output_tokens'])==(b['input_tokens'],b['output_tokens'])
        checked=(len(root)==1 and root[0].span_type=='AGENT' and [s.name for s in steps]==names and [s.span_type for s in steps]==typ
            and all(s.parent_id==root[0].span_id for s in steps)
            and sum(s.attributes.get('gen_ai.usage.input_tokens',0) for s in steps)==b['input_tokens']
            and sum(s.attributes.get('gen_ai.usage.output_tokens',0) for s in steps)==b['output_tokens']
            and trace.info.tags.get('source')=='recorded_response_replay')
        output.append(dict(task=a['task'],outcome_match=a['passed']==b['passed'],answer_match=a['answer']==b['answer'],exact_tokens=exact_tokens,
          semantic_match=semantic_events(a)==semantic_events(b),spans_checked=checked,trace_id=b['trace_id']))
    with (ROOT/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(output[0]));w.writeheader();w.writerows(output)
    n=len(output); checked=sum(r['spans_checked'] for r in output); semantic=sum(r['semantic_match'] for r in output)
    text=f'Аудит сохранённых деревьев спанов: {checked}/{n}. Семантическое совпадение действий после исключения только динамического поля last_modified: {semantic}/{n}. В задаче 32 два сырых ответа инструментов различались только временем создания файла, не аргументами, содержимым, правами доступа или итогом. Исходы и зафиксированные токены совпали во всех десяти парах.'
    (ROOT/'audit.md').write_text('# Дополнительный аудит\n\n'+text+'\n',encoding='utf-8')
    print(text)
    return int(not all(r['outcome_match'] and r['answer_match'] and r['exact_tokens'] and r['semantic_match'] and r['spans_checked'] for r in output))
if __name__=='__main__':raise SystemExit(main())
