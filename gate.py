import argparse, json, statistics as st
from pathlib import Path
def get(s):
    m=s['manifest']; tasks=m['tasks']; rows=s['rows']
    if len(tasks)!=len(set(tasks)) or len(tasks)!=30 or s['expected_runs']!=3:raise ValueError('expected 30 unique tasks, three runs')
    cells={(r['task'],r['run']):r for r in rows}
    if len(cells)!=len(rows) or set(cells)!={(i,k) for i in tasks for k in range(3)}:raise ValueError('missing or duplicate episodes')
    if any(type(r['passed']) is not bool for r in rows):raise ValueError('invalid outcome')
    return m,cells
def compare(base,cand,tests_ok=True,strict=False):
    try:
        bm,b=get(base);cm,c=get(cand)
        if set(b)!=set(c) or bm['config']['benchmark']!=cm['config']['benchmark'] or bm['config']['suite']!=cm['config']['suite']:raise ValueError('incompatible suites or task ids')
    except (ValueError,KeyError,TypeError) as e:return dict(status='ERROR',reasons=[str(e)],lost=[],new=[],protected=[])
    tasks=sorted(bm['tasks'])
    counts=lambda rows:{i:sum(rows[i,k]['passed'] for k in range(3)) for i in tasks}
    bs,cs=counts(b),counts(c)
    protected=[i for i in tasks if bs[i]==3]
    lost=[i for i in protected if cs[i]<(3 if strict else 2)]
    new=[i for i in tasks if bs[i]<2<=cs[i]]
    others=[i for i in tasks if i not in protected]
    drop=sum(bs[i]-cs[i] for i in others)/3
    metrics={}
    for key in ('input_tokens','output_tokens','model_calls','tool_calls','seconds','peak','tool_errors','limit','tokens'):
        vals=lambda cells:[r['input_tokens']+r['output_tokens'] if key=='tokens' else r[key] for r in cells.values()]
        a,d=vals(b),vals(c);av,cv=st.median(a),st.median(d)
        metrics[key]=dict(base=av,candidate=cv,ratio=cv/av if av else None,total_base=sum(a),total_candidate=sum(d))
    review=[]
    if len(protected)<5:review.append('fewer than five protected tasks')
    if drop>=1:review.append('other tasks mean success decreased by >= one task')
    for k in ('tokens','model_calls','tool_calls','seconds'):
        m=metrics[k]
        if m['candidate']>1.25*m['base']:review.append(k+' median increased >25%')
    status='FAIL' if lost or not tests_ok else 'REVIEW' if review else 'PASS'
    reasons=(['protected tasks lost'] if lost else [])+(['model-free tests failed'] if not tests_ok else [])+review
    return dict(status=status,reasons=reasons or ['all thresholds satisfied'],protected=protected,lost=lost,new=new,other_drop=drop,base_pass=sum(bs.values()),candidate_pass=sum(cs.values()),metrics=metrics,counts={str(i):[bs[i],cs[i]] for i in tasks})
def report(base,cand,result):
    lines=['# Regression gate · '+result['status'],'','Причина: '+', '.join(result['reasons']),'','## Версии','', '~~~json',json.dumps({'base':base['manifest'],'candidate':cand['manifest']},ensure_ascii=False,indent=2),'~~~','','## Задачи','Защищаемые: '+str(result['protected']),'Потерянные: '+str(result['lost']),'Новые: '+str(result['new'])]
    if 'metrics' in result:
        lines+=['','Успехи из 90: '+str(result['base_pass'])+' / '+str(result['candidate_pass']),'','| Метрика | База (медиана) | Кандидат | Отношение |','|---|---:|---:|---:|']
        for k,m in result['metrics'].items():lines.append(f"| {k} | {m['base']} | {m['candidate']} | {m['ratio'] or '—'} |")
    lines+=['','## Трейсы','| Задача | Версия | Повтор | Статус | Трейс |','|---|---|---|---|---|']
    for i in result['lost']+result['new']:
        for s in [base,cand]:
            for r in s['rows']:
                if r['task']==i:lines.append(f"| {i} | {s['manifest']['version']} | {r['run']} | {r['passed']} | [MLflow](http://127.0.0.1:5000/#/experiments/1/traces/{r['trace_id']}) |")
    return '\n'.join(lines)+'\n'
def main():
    p=argparse.ArgumentParser();p.add_argument('base');p.add_argument('candidate');p.add_argument('--report',default='gate_report.md');p.add_argument('--strict',action='store_true');p.add_argument('--tests-failed',action='store_true');a=p.parse_args()
    try:
        b=json.loads(Path(a.base).read_text());c=json.loads(Path(a.candidate).read_text());r=compare(b,c,not a.tests_failed,a.strict);body=report(b,c,r)
    except (OSError,ValueError,KeyError,TypeError) as e:r=dict(status='ERROR',reasons=[str(e)]);body='# ERROR\n'+str(e)
    Path(a.report).parent.mkdir(parents=True,exist_ok=True);Path(a.report).write_text(body);Path(a.report+'.json').write_text(json.dumps(r,indent=2));print(r['status'],r['reasons'])
    return int(r['status'] in ('ERROR','FAIL'))
if __name__=='__main__':raise SystemExit(main())
