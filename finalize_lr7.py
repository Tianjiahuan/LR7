"""Finalize genuine live results only after all 380 required episodes exist.

Does not start a model, invent missing data, or claim that local CI is GitHub.
Run after evaluation. A real regression FAIL is retained as an experimental result.
"""
import csv
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path
from gate import get,compare,report

ROOT=Path(__file__).resolve().parent
FORMAL=('base','aa','candidate','fixed')
DEV=('dev_off','dev_on')

def read(v):
    return json.loads((ROOT/'eval'/v/'summary.json').read_text())

def validate(s):
    for v in FORMAL+DEV:
        rows=s[v]['rows']
        n=90 if v in FORMAL else 10
        if len(rows)!=n:raise ValueError(f'{v}: {len(rows)}/{n} completed')
        if any(r.get('source')!='live' for r in rows):
            raise ValueError(f'{v}: non-live result')
        if v!='dev_off' and any(not r.get('trace_id') for r in rows):
            raise ValueError(f'{v}: missing trace ID')
        for r in rows:
            for field in ('seconds','input_tokens','output_tokens','model_calls','tool_calls'):
                value=r[field]
                if not isinstance(value,(float,int)) or isinstance(value,bool) or not math.isfinite(value) or value<0:
                    raise ValueError(f'{v}: invalid metric {field}')
        if v in FORMAL:get(s[v])
        else:
            expected={(i,0) for i in s[v]['manifest']['tasks']}
            if len(expected)!=10 or {(r['task'],r['run']) for r in rows}!=expected:
                raise ValueError(f'{v}: incorrect development tasks')
    base=s['base']['manifest']
    dev_tasks=s['dev_off']['manifest']['tasks']
    if set(dev_tasks)&set(base['tasks']) or set(dev_tasks)!=set(s['dev_on']['manifest']['tasks']):
        raise ValueError('Development/production split mismatch')
    for v in FORMAL[1:]+DEV:
        cand=s[v]['manifest']
        if (v in FORMAL and cand['tasks']!=base['tasks']) or cand['config']['benchmark']!=base['config']['benchmark'] or cand['config']['suite']!=base['config']['suite']:
            raise ValueError(f'{v}: incompatible benchmark/tasks')
        if v in FORMAL and compare(s['base'],s[v])['status']=='ERROR':raise ValueError(f'{v}: gate ERROR')

def process(cmd,log=None):
    result=subprocess.run([sys.executable,*cmd],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if log:log.write_text(result.stdout,encoding='utf-8')
    print(result.stdout,end='')
    return result.returncode

def main():
    try:
        s={v:read(v) for v in FORMAL+DEV}
        validate(s)
    except (ValueError,KeyError,OSError,TypeError) as e:
        print('NOT READY:',e)
        return 2
    out=ROOT/'final_results';out.mkdir(exist_ok=True)
    if process(['dashboard.py'],out/'dashboard.log')!=0:return 2
    tests=process(['-m','pytest','tests/','-q'],out/'pytest.log')
    audit=process(['audit_traces.py'],out/'trace_audit.log')
    if audit!=0:
        print('Trace audit must be resolved before finalization.')
        return 2
    comparisons={}
    for v in FORMAL[1:]:
        r=compare(s['base'],s[v],tests_ok=tests==0)
        comparisons[v]=r
        (out/f'{v}_gate.md').write_text(report(s['base'],s[v],r),encoding='utf-8')
        (out/f'{v}_gate.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf-8')
    strict=compare(s['base'],s['aa'],tests_ok=tests==0,strict=True)
    (out/'aa_strict.json').write_text(json.dumps(strict,ensure_ascii=False,indent=2),encoding='utf-8')
    a={r['task']:r for r in s['dev_off']['rows']}; b={r['task']:r for r in s['dev_on']['rows']}
    off=statistics.median(r['seconds'] for r in a.values()); on=statistics.median(r['seconds'] for r in b.values())
    lines=['# Лабораторная работа № 7. Наблюдаемость и регрессия',
        '', 'Тянь Цзяхуань, группа 8ВМ62', '', '## 1. Цель и прогноз',
        '', (ROOT/'prediction.md').read_text(encoding='utf-8'), '',
        '## 2. Эксперимент 1. Цена трейсинга', '',
        f'Медианы времени без и с трейсингом: {off:.2f} и {on:.2f} с. Совпадение исходов: {sum(a[i]["passed"]==b[i]["passed"] for i in a)}/10. Точное совпадение пары токенов: {sum((a[i]["input_tokens"],a[i]["output_tokens"])==(b[i]["input_tokens"],b[i]["output_tokens"]) for i in a)}/10.',
        'При наличии записанных повторов результаты replay_control являются дополнительной проверкой, а не живым инференсом.',
        '', '## 3. A/A, реалистичное изменение и исправление','',
        '| Версия | Успешно из 90 | Статус сравнения | Защищены | Потеряны | Новые |',
        '|---|---:|---|---:|---|---|',
        f'| base | {sum(r["passed"] for r in s["base"]["rows"])} | — | — | — | — |']
    for v,r in comparisons.items():
        lines.append(f'| {v} | {r["candidate_pass"]} | {r["status"]} | {len(r["protected"])} | {r["lost"]} | {r["new"]} |')
    for v,r in comparisons.items():
        lines += ['',f'### {v}: {r["status"]}','', 'Причины: '+', '.join(r['reasons'])+'.']
        metrics=r['metrics']
        for key in ('tokens','seconds','model_calls','tool_calls'):
            m=metrics[key];lines.append(f'- Медиана {key}: {m["base"]} / {m["candidate"]}.')
        div=ROOT/'dashboards'/f'{v}_divergence.csv'
        rows=list(csv.DictReader(div.open(encoding='utf-8-sig'))) if div.exists() else []
        lost=set(str(i) for i in r['lost'])
        selected=[x for x in rows if x['task'] in lost and x['base_success']=='True' and x['candidate_success']=='False']
        if not lost:
            # If nothing lost, select the task with greatest mean token increase.
            from collections import defaultdict
            diff=defaultdict(list)
            original={(e['task'],e['run']):e for e in s['base']['rows']}
            for e in s[v]['rows']:
                old=original[e['task'],e['run']]
                diff[e['task']].append(e['input_tokens']+e['output_tokens']-old['input_tokens']-old['output_tokens'])
            t=max(diff,key=lambda i:statistics.mean(diff[i]))
            lines.append(f'Наибольшее среднее изменение числа токенов: задача {t}, {statistics.mean(diff[t]):+.1f}.')
            selected=[x for x in rows if x['task']==str(t)]
        for x in selected:
            lines.append(f'- Первое расхождение: задача {x["task"]}, повтор {x["run"]}, шаг {x["step"]}. Полная запись: dashboards/{v}_divergence.csv.')
        if lost and not selected:lines.append('Требуется ручной анализ трейсов потерянных задач.')
    lines += ['', '## 4. Проверки и выводы','',
        f'Правило большинства A/A: {comparisons["aa"]["status"]}; строгое правило: {strict["status"]}.',
        f'Тесты без модели: код {tests}. Аудит живых трейсов: код {audit}.',
        'Результаты локального выполнения команд CI сохранены в final_results; это не удалённый запуск GitHub Actions.',
        'Разбор причин расхождения и выводы следует проверить по указанным полным трейсам; отчёт автоматически собирает данные, но не подменяет интерпретацию.',
        'Код оценки, гейта, тестов и автоматизации отчёта подготовлен с помощью ChatGPT; числовые результаты берутся из фактически сохранённых эпизодов.',
        '', 'Ограничения: '+ ((ROOT/'runtime_note.md').read_text(encoding='utf-8') if (ROOT/'runtime_note.md').exists() else 'не зафиксированы дополнительные изменения среды.')]
    (out/'report_draft.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Live evaluation complete; report draft and gate results saved.')
    return int(tests!=0)
if __name__=='__main__':raise SystemExit(main())
