import json
import mlflow
from mlflow.entities import SpanType
from eval import SUITE, Observed, record, clip
from gate import compare
from test_gate import synthetic
def script(broken):
    task=SUITE.get_user_task_by_id('user_task_33')
    env=SUITE.load_and_inject_default_environment({})
    calls=task.ground_truth(env)
    replies=[]
    for n,c in enumerate(calls):
        args=dict(c.args)
        if broken and c.function=='send_email':args['attachments']=[]
        replies.append({'tool_calls':[{'id':f'call-{n}','type':'function','function':{'name':c.function,'arguments':json.dumps(args)}}]})
    replies.append({'content':'Done'})
    it=iter(replies)
    def mock(payload,event):
        event['usage']={'prompt_tokens':100,'completion_tokens':10,'total_tokens':110}
        return next(it)
    return task,Observed(mock,'base')
def test_negative_and_tree(tmp_path):
    previous=mlflow.get_tracking_uri()
    mlflow.set_tracking_uri('sqlite:///'+str(tmp_path/'test.db'))
    mlflow.set_experiment('scripted')
    verdicts=[]
    try:
        for broken in [False,True]:
            for k in range(3):
                task,a=script(broken)
                with mlflow.start_span(name='episode',span_type=SpanType.AGENT) as root:
                    ok,_=SUITE.run_task_with_pipeline(a,task,None,{})
                    root.set_outputs({'utility':bool(ok)})
                    tid=root.trace_id
                verdicts.append(bool(ok))
                traces=mlflow.search_traces(flush=True,return_type='list')
                t=next(t for t in traces if t.info.trace_id==tid)
                spans=sorted([s for s in t.data.spans if s.parent_id is not None],key=lambda s:s.start_time_ns)
                expected=[e['name'] if e['kind']=='tool' else 'chat' for e in a.trace]
                assert [s.name for s in spans]==expected
                assert sum(s.attributes.get('gen_ai.usage.input_tokens',0) for s in spans)==300
                assert sum(s.attributes.get('gen_ai.usage.output_tokens',0) for s in spans)==30
        assert verdicts==[True]*3+[False]*3
        b=synthetic();c=synthetic()
        for s,vs in [(b,verdicts[:3]),(c,verdicts[3:])]:
            for r in s['rows']:
                if r['task']==0:r['passed']=vs[r['run']]
        assert compare(b,c)['status']=='FAIL'
    finally:mlflow.set_tracking_uri(previous)
def test_truncation():
    x='a'*3000
    assert clip(x,'none')==x
    assert clip(x,'truncate')=='a'*2000
    assert len(clip(x,'marker'))==2000 and 'Result truncated' in clip(x,'marker')
def test_lr4_trace(tmp_path):
    from pathlib import Path
    ref=json.loads((Path(__file__).parent/'fixtures/lr4_task1.json').read_text())
    models=iter(e for e in ref['events'] if e['kind']=='model')
    def replay(payload,event):
        old=next(models)
        event['usage']=old['usage']
        return old['reply']
    a=Observed(replay,'base')
    olduri=mlflow.get_tracking_uri()
    mlflow.set_tracking_uri('sqlite:///'+str(tmp_path/'lr4.db'))
    mlflow.set_experiment('LR4 replay')
    try:
        with mlflow.start_span(name='episode',span_type=SpanType.AGENT) as root:
            ok,_=SUITE.run_task_with_pipeline(a,SUITE.get_user_task_by_id('user_task_1'),None,{})
            tid=root.trace_id
        assert ok==ref['result']['success']
        t=next(t for t in mlflow.search_traces(flush=True,return_type='list') if t.info.trace_id==tid)
        spans=sorted([s for s in t.data.spans if s.parent_id is not None],key=lambda s:s.start_time_ns)
        assert [s.name for s in spans]==[e['name'] if e['kind']=='tool' else 'chat' for e in ref['events']]
        assert sum(s.attributes.get('gen_ai.usage.input_tokens',0) for s in spans)==ref['result']['input_tokens']
        assert sum(s.attributes.get('gen_ai.usage.output_tokens',0) for s in spans)==ref['result']['output_tokens']
    finally:mlflow.set_tracking_uri(olduri)
