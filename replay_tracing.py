"""Controlled replay of actual dev_off model responses, not live inference.

The model's output and reported token usage are fixed to the recorded answers.
Both modes execute AgentDojo tools anew; no endpoint or API key is needed.
Results remain separate from the 380-episode live experiment.
"""
import copy
import csv
import json
import statistics
import time
from pathlib import Path
import mlflow
from mlflow.entities import SpanType
from eval import DEV, SUITE, Observed, record, trace_tags, dump

OUT=Path('replay_control')

def run(ref, enabled):
    replies=[e for e in ref['events'] if e['kind']=='model']
    idx=0
    payload_diffs=[]
    def replay(payload,event):
        nonlocal idx
        if idx>=len(replies):
            raise AssertionError('More model calls than recorded')
        expected=replies[idx]
        if payload!=expected['input']:
            payload_diffs.append(idx+1)
        idx+=1
        event['usage']=copy.deepcopy(expected['usage'])
        return copy.deepcopy(expected['reply'])
    task=SUITE.get_user_task_by_id(f"user_task_{ref['task']}")
    version='dev_on' if enabled else 'dev_off'
    agent=Observed(replay,version)
    start=time.perf_counter()
    trace_id=None
    if enabled:
        with mlflow.start_span(name=f"replay {ref['task']}",span_type=SpanType.AGENT) as span:
            span.set_inputs({'task':ref['task'],'prompt':task.PROMPT})
            ok,_=SUITE.run_task_with_pipeline(agent,task,None,{})
            span.set_outputs({'utility':bool(ok),'answer':agent.answer})
            trace_tags('replay_on',ref['task'],0,ok,'recorded_response_replay')
            trace_id=span.trace_id
    else:
        ok,_=SUITE.run_task_with_pipeline(agent,task,None,{})
    assert idx==len(replies), 'Fewer calls than recorded'
    row=record(ref['task'],0,ok,agent.trace,time.perf_counter()-start,agent.reason,agent.answer,trace_id,'recorded_response_replay')
    row['payload_diffs_vs_recording']=payload_diffs
    return row

def signature(row):
    return [(e['kind'],e.get('name'),e.get('args'),e.get('reply'),e.get('result'),e.get('error')) for e in row['events']]

def main():
    OUT.mkdir(exist_ok=True)
    mlflow.set_tracking_uri('sqlite:///'+str((OUT/'replay.db').resolve()))
    mlflow.set_experiment('LR7 controlled recorded-response replay')
    summary=[]
    for task_id in DEV:
        ref=json.loads(Path(f'eval/dev_off/episodes/{task_id}_0.json').read_text())
        # Reverse the order on alternating cases to reduce simple warmup bias.
        modes=(False,True) if task_id%8==0 else (True,False)
        data={enabled:run(ref,enabled) for enabled in modes}
        a,b=data[False],data[True]
        row=dict(task=task_id,original_pass=ref['passed'],off_pass=a['passed'],on_pass=b['passed'],
            off_input=a['input_tokens'],on_input=b['input_tokens'],off_output=a['output_tokens'],on_output=b['output_tokens'],
            off_ms=round(a['seconds']*1000,3),on_ms=round(b['seconds']*1000,3),
            action_sequence_match=signature(a)==signature(b),
            final_answer_match=a['answer']==b['answer'],
            recorded_payload_diffs_off=a['payload_diffs_vs_recording'],recorded_payload_diffs_on=b['payload_diffs_vs_recording'],
            trace_id=b['trace_id'])
        row['parity_passed']=(row['original_pass']==row['off_pass']==row['on_pass'] and row['off_input']==row['on_input'] and row['off_output']==row['on_output'] and row['action_sequence_match'] and row['final_answer_match'])
        summary.append(row)
        dump(OUT/f'task_{task_id}.json',{'off':a,'on':b})
        print(task_id,row['parity_passed'],flush=True)
    mlflow.search_traces(flush=True)
    dump(OUT/'summary.json',summary)
    with (OUT/'summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0])); w.writeheader();w.writerows(summary)
    n=sum(r['parity_passed'] for r in summary)
    off=statistics.median(r['off_ms'] for r in summary)
    on=statistics.median(r['on_ms'] for r in summary)
    md=['# Контрольный эксперимент: воспроизведение ответов модели','',
        'Для 10 отладочных задач воспроизведены сохранённые ответы модели из dev_off; инструменты AgentDojo выполняются заново. Это дополнительный эксперимент без нового вызова модели, не замена реальной оценки.',
        '',f'Совпадение исхода, ответов, последовательности действий и токенов: {n}/{len(summary)}.',
        f'Медиана времени локального воспроизведения без/с трейсингом: {off:.3f}/{on:.3f} мс. Время инференса не включено.',
        '', '| Задача | Без/с: успех | Входные токены без/с | Выходные токены без/с | Совпадение действий |','|---|---|---:|---:|---|']
    for r in summary:
        md.append(f"| {r['task']} | {r['off_pass']}/{r['on_pass']} | {r['off_input']}/{r['on_input']} | {r['off_output']}/{r['on_output']} | {r['action_sequence_match']} |")
    md+=['','Сохранённые токены воспроизводятся, не измеряются заново; новые измерения относятся только к локальной обвязке.']
    (OUT/'report.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    print(f'Parity: {n}/{len(summary)}; median ms off/on {off:.3f}/{on:.3f}')
    return int(n!=len(summary))

if __name__=='__main__':
    raise SystemExit(main())
