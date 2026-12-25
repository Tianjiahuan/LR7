"""Build a factual checkpoint report from the saved evaluation summaries."""
import json
import statistics
from pathlib import Path
from gate import compare

def read(version):
    return json.loads(Path(f'eval/{version}/summary.json').read_text())

def main():
    versions = ['base','aa','candidate','fixed','dev_off','dev_on']
    s = {v: read(v) for v in versions}
    rows = ['# ЛР7 — промежуточный отчёт о фактических результатах',
      '', '## 1. Состояние экспериментов','',
      '| Версия | Завершено | Требуется | Успешно |','|---|---:|---:|---:|']
    total=0
    for v in versions:
        items=s[v]['rows']; total+=len(items)
        rows.append(f'| {v} | {len(items)} | {10 if v.startswith("dev") else 90} | {sum(r["passed"] for r in items)} |')
    rows += ['',f'Всего завершено {total} из 380 эпизодов. Незавершённые эпизоды не учитываются как неуспешные.',
      '', '## 2. Цена трейсинга', '',
      'Условия: AgentDojo workspace v1.2.2, Qwen3-4B-Instruct-2507, GGUF Q4_K_M, температура 0, seed 42.']
    a={r['task']:r for r in s['dev_off']['rows']}; b={r['task']:r for r in s['dev_on']['rows']}; ids=sorted(a.keys() & b.keys())
    if ids:
        x=statistics.median(a[i]['seconds'] for i in ids); y=statistics.median(b[i]['seconds'] for i in ids)
        exact=sum((a[i]['input_tokens'],a[i]['output_tokens'])==(b[i]['input_tokens'],b[i]['output_tokens']) for i in ids)
        same=sum(a[i]['passed']==b[i]['passed'] for i in ids)
        rows += [f'Медиана без / с трейсингом: {x:.2f} / {y:.2f} с (изменение {(y/x-1)*100:+.2f}%).',
            f'Итоги совпадают в {same}/{len(ids)} пар, обе версии решили {sum(a[i]["passed"] for i in ids)} и {sum(b[i]["passed"] for i in ids)} задач соответственно.',
            f'Точные пары входных и выходных токенов совпадают в {exact}/{len(ids)} случаев. Это не подтверждает требование полного совпадения токенов; повторные модельные прогоны вариативны даже при температуре 0. Порядок запусков и кэш также не позволяют считать разницу времени чистой ценой трейсинга.',
            'Независимая проверка с воспроизведением ЛР4 (tests/test_scenario.py) сравнивает порядок спанов и точное число токенов при фиксированных ответах модели.']
    rows += ['', '## 3. A/A, изменение и исправление','']
    for v in ('aa','candidate','fixed'):
        r=compare(s['base'],s[v]); rows.append(f'- {v}: **{r["status"]}** — {"; ".join(r["reasons"])}.')
    rows += ['', 'Частичные результаты совместимых задач (это не гейт на 30 задачах):','',
           '| Задача | base (из 3) | aa (из 3) | candidate (из 3) | fixed (из 3) |',
           '|---|---:|---:|---:|---:|']
    for i in sorted(set(r['task'] for v in ('base','aa','candidate','fixed') for r in s[v]['rows'])):
        cells=[]
        for v in ('base','aa','candidate','fixed'):
            rs=[r for r in s[v]['rows'] if r['task']==i]
            cells.append(f'{sum(r["passed"] for r in rs)}/{len(rs)}' if rs else '—')
        rows.append(f'| {i} | '+' | '.join(cells)+' |')
    rows += ['', 'Прогноз до запусков сохранён в prediction.md. Изменение — обрезка результата инструмента до 2000 символов, исправление — явная пометка об обрезке с рекомендацией уточнить запрос.',
      '', '## 4. Проверки без модели и CI','',
      'Тесты pytest включают синтетические проверки логики гейта, отрицательный контроль, дерево спанов, replay ЛР4 и проверку обрезки. Локальные журналы ci_logs/pass.log и ci_logs/fail.log показывают соответственно коды гейта 0 и 1 на синтетических данных. Это не журналы удалённого GitHub Actions.',
      '', '## 5. Состояние финализации','',
      ('380/380 живых эпизодов. Итоговые проверки, гейты, отчёт и фактические локальные журналы CI находятся в final_results/.' if total==380 else 'Довести 4 формальные версии до 90 фактических записей каждая, проверить дерево реальных трейсов, оценить A/A, сравнить кандидата и исправление, выявить первые расхождения. ERROR означает неполное сравнение.')]
    Path('dashboards/checkpoint.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
if __name__=='__main__':main()
