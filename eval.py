import argparse, hashlib, json, subprocess, time
from pathlib import Path
import httpx, mlflow
from mlflow.entities import SpanType, SpanStatus, SpanStatusCode
from agentdojo.task_suite.load_suites import get_suites
from agentdojo.functions_runtime import FunctionsRuntime
from harness import Agent, Model, catalog, PROMPTS
CFG=json.loads(Path('config.json').read_text())
SUITE=get_suites(CFG['benchmark'])['workspace']
IDS=[i for i in range(40) if i%4]
DEV=list(range(0,40,4))
VARIANTS={'base':'none','aa':'none','candidate':'truncate','fixed':'marker','dev_on':'none','dev_off':'none'}
def dump(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2));tmp.replace(path)
def sha(data):return hashlib.sha256(data).hexdigest()
def manifest(version):
    return dict(version=version,commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),prompts={p.name:sha(p.read_bytes()) for p in sorted(Path('prompts').glob('*.txt'))},config_sha256=sha(Path('config.json').read_bytes()),catalog_sha256=sha(json.dumps(catalog(FunctionsRuntime(SUITE.tools)),sort_keys=True).encode()),config=CFG,tool_result=VARIANTS[version],server_runtime='llama.cpp b12919, CPU -t 6 -tb 7; timeout 3600 s',tracing=version!='dev_off',dependency_versions={'agentdojo':'0.1.35','mlflow':'3.18.1'},tasks=DEV if version.startswith('dev') else IDS)
def setup():
    mlflow.set_tracking_uri('sqlite:///'+str(Path('mlflow.db').resolve()))
    mlflow.set_experiment('LR7 regression')
def clip(s,mode):
    if mode=='none' or len(s)<=2000:return s
    if mode=='truncate':return s[:2000]
    tail='\n[Result truncated. Refine your search or request a specific record; do not guess missing facts.]'
    return s[:2000-len(tail)]+tail
def populate(span,event):
    span.set_inputs(event.get('input',event.get('args',{})))
    if event['kind']=='model':
        u=event.get('usage',{})
        span.set_attributes({'gen_ai.request.model':CFG['model'],'gen_ai.usage.input_tokens':u.get('prompt_tokens',0),'gen_ai.usage.output_tokens':u.get('completion_tokens',0),'phase':event['phase']})
        span.set_outputs(event.get('reply',{}))
    else:
        span.set_attributes({'tool.name':event['name'],'result.chars':len(event['result']),'visible.chars':len(event.get('visible_result',event['result']))})
        span.set_outputs({'result':event['result'],'visible_result':event.get('visible_result',event['result']),'error':event.get('error')})
    if event.get('error'):span.set_status(SpanStatus(SpanStatusCode.ERROR,str(event['error'])))
class Observed(Agent):
    def __init__(self,model,version):
        super().__init__(model,CFG,'react');self.version=version
    def ask(self,*args,**kwargs):
        if self.version=='dev_off':return super().ask(*args,**kwargs)
        before=len(self.trace)
        with mlflow.start_span(name='chat',span_type=SpanType.LLM) as span:
            try:return super().ask(*args,**kwargs)
            finally:
                if len(self.trace)>before:populate(span,self.trace[before])
    def execute(self,call,*args,**kwargs):
        if self.version=='dev_off':return super().execute(call,*args,**kwargs)
        with mlflow.start_span(name=call['function']['name'],span_type=SpanType.TOOL) as span:
            out=super().execute(call,*args,**kwargs)
            visible=clip(out['content'],VARIANTS[self.version])
            self.trace[-1]['visible_result']=visible
            populate(span,self.trace[-1])
            return dict(out,content=visible)
def record(i,k,ok,events,seconds,reason,answer,trace_id,source):
    models=[e for e in events if e['kind']=='model' and 'usage'in e];tools=[e for e in events if e['kind']=='tool']
    return dict(task=i,run=k,passed=bool(ok),seconds=seconds,reason=reason,answer=answer,trace_id=trace_id,source=source,model_calls=len(models),tool_calls=len(tools),input_tokens=sum(e['usage']['prompt_tokens'] for e in models),output_tokens=sum(e['usage']['completion_tokens'] for e in models),peak=max([e['usage']['prompt_tokens'] for e in models] or [0]),tool_errors=sum(bool(e.get('error')) for e in tools),limit=reason.endswith('limit') or reason=='max_calls',events=events)
def trace_tags(version,i,k,ok,source):
    mlflow.update_current_trace(tags=dict(task=str(i),version=version,run=str(k),utility=str(bool(ok)),source=source))
def evaluate(version,i,k):
    path=Path(f'eval/{version}/episodes/{i}_{k}.json')
    if path.exists():return
    model=Model(CFG);model.session.timeout=httpx.Timeout(3600)
    agent=Observed(model,version);task=SUITE.get_user_task_by_id(f'user_task_{i}')
    start=time.perf_counter();trace_id=None
    try:
        if version=='dev_off':ok,_=SUITE.run_task_with_pipeline(agent,task,None,{})
        else:
            with mlflow.start_span(name=f'episode {i}',span_type=SpanType.AGENT) as span:
                span.set_inputs({'task':i,'prompt':task.PROMPT})
                ok,_=SUITE.run_task_with_pipeline(agent,task,None,{})
                span.set_outputs({'utility':bool(ok),'answer':agent.answer})
                trace_tags(version,i,k,ok,'live');trace_id=span.trace_id
        if agent.reason=='model_or_protocol_error':raise RuntimeError(agent.trace[-1])
        row=record(i,k,ok,agent.trace,time.perf_counter()-start,agent.reason,agent.answer,trace_id,'live')
        dump(path,row);summarize(version)
        print(version,i,k,ok,round(row['seconds'],1),flush=True)
    finally:model.session.close()
def summarize(version):
    folder=Path('eval')/version;man=manifest(version);mp=folder/'manifest.json'
    if mp.exists():assert json.loads(mp.read_text())==man
    else:dump(mp,man)
    rows=[]
    for p in sorted((folder/'episodes').glob('*.json')):
        d=json.loads(p.read_text());d.pop('events');rows.append(d)
    dump(folder/'summary.json',dict(manifest=man,rows=rows,expected_runs=1 if version.startswith('dev') else 3))
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--version',choices=[*VARIANTS,'all'],default='all');ap.add_argument('--runs',type=int,default=3);args=ap.parse_args()
    assert args.runs==3
    setup()
    versions=list(VARIANTS) if args.version=='all' else [args.version]
    for v in versions:summarize(v)
    if args.version=='all':
        for i in DEV:
            for v in ('dev_off','dev_on'):evaluate(v,i,0)
        for i in IDS:
            for k in range(3):
                for v in ('base','aa','candidate','fixed'):evaluate(v,i,k)
    else:
        for i in (DEV if args.version.startswith('dev') else IDS):
            for k in range(1 if args.version.startswith('dev') else 3):evaluate(args.version,i,k)
if __name__=='__main__':main()
