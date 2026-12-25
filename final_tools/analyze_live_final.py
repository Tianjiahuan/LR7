"""Read-only diagnostic of COMPLETE live evaluation, with first material tool mismatch."""
import csv,json,sys
from pathlib import Path
from collections import defaultdict
from statistics import median,mean
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root))
import finalize_lr7 as f
from gate import compare
s={v:json.loads((root/'eval'/v/'summary.json').read_text()) for v in f.FORMAL+f.DEV}
f.validate(s)
out=root/'final_results'
out.mkdir(exist_ok=True)
def load(v,t,r):
    d=json.loads((root/'eval'/v/'episodes'/f'{t}_{r}.json').read_text())
    assert d['source']=='live'
    return d
def model_signature(e):
    q=e.get('reply',{})
    return q.get('content'),[(x['function']['name'],x['function']['arguments']) for x in q.get('tool_calls') or []]
def norm(e):
    if e is None:return None
    if e['kind']=='model':return ('model',model_signature(e))
    return ('tool',e['name'],e['args'],e.get('visible_result',e['result']),e['error'])
def tools(e):
    return [(i+1,x) for i,x in enumerate(e['events']) if x['kind']=='tool']
def short(x):
    if x is None:return None
    i,e=x
    return {'step':i,'name':e['name'],'args':e['args'],'raw_chars':len(e['result']),'visible_chars':len(e.get('visible_result',e['result'])),'error':e['error']}
def diag(a,b):
    x,y=a['events'],b['events']
    exact=next((i+1 for i in range(max(len(x),len(y))) if norm(x[i] if i<len(x) else None)!=norm(y[i] if i<len(y) else None)),None)
    x,y=tools(a),tools(b)
    d=None
    for i in range(max(len(x),len(y))):
        l=x[i] if i<len(x) else None; r=y[i] if i<len(y) else None
        if norm(l[1] if l else None)!=norm(r[1] if r else None):
            d={'tool_index':i+1,'base':short(l),'candidate':short(r)}
            if l and r:
                d['same_name_args']=l[1]['name']==r[1]['name'] and l[1]['args']==r[1]['args']
                d['same_raw_result']=l[1]['result']==r[1]['result']
            break
    return {'first_exact_step':exact,'first_tool_difference':d,
            'base_trace':a['trace_id'],'candidate_trace':b['trace_id'],
            'base_reason':a['reason'],'candidate_reason':b['reason'],
            'base_tools':[short(q) for q in x],'candidate_tools':[short(q) for q in y]}
results={}
for v in ('aa','candidate','fixed'):
    g=compare(s['base'],s[v])
    selected=g['lost']
    if not selected:
        d=defaultdict(list)
        a={(e['task'],e['run']):e for e in s['base']['rows']}
        for b in s[v]['rows']:
            c=a[b['task'],b['run']]
            d[b['task']].append(b['input_tokens']+b['output_tokens']-c['input_tokens']-c['output_tokens'])
        selected=[max(d,key=lambda i:mean(d[i]))]
    details=[]
    for t in selected:
        for r in range(3):
            a,b=load('base',t,r),load(v,t,r)
            details.append({'task':t,'run':r,'base_pass':a['passed'],'candidate_pass':b['passed'],**diag(a,b)})
    results[v]={'gate':g,'selected_tasks':selected,'reason':'lost protected tasks' if g['lost'] else 'largest mean token increase','episodes':details}
(out/'first_divergence_live.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
for v,d in results.items():
    print(v,d['gate']['status'],d['gate']['counts'], 'selected',d['selected_tasks'])
    for e in d['episodes']:
        print(e['task'],e['run'],e['base_pass'],e['candidate_pass'],'first exact',e['first_exact_step'],'first tool',e['first_tool_difference'])
