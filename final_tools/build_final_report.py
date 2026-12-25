"""Build Russian four-page report ONLY from validated 380 live summaries and reviewed interpretations."""
import json,sys,statistics,re
from pathlib import Path
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
root=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve();dest.mkdir(parents=True,exist_ok=True)
res=root/'final_results'
s={v:json.loads((root/'eval'/v/'summary.json').read_text()) for v in ('base','aa','candidate','fixed','dev_off','dev_on')}
assert sum(len(z['rows']) for z in s.values())==380
for v,z in s.items():
 assert len(z['rows'])==(10 if v.startswith('dev') else 90)
 assert all(x['source']=='live' for x in z['rows'])
g={v:json.loads((res/f'{v}_gate.json').read_text()) for v in ('aa','candidate','fixed')}
strict=json.loads((res/'aa_strict.json').read_text())
assert all(x['status']!='ERROR' for x in g.values())
audit=(res/'trace_audit.log').read_text();assert '370/370 PASS' in audit
tests=(res/'pytest.log').read_text();test_match=re.search(r'(\d+) passed',tests);assert test_match
ci={v:(res/'ci_live'/f'{v}.log').read_text() for v in g}
for v,z in ci.items():assert f"gate exit={int(g[v]['status']=='FAIL')}" in z
manual=json.loads((res/'interpretation_ru.json').read_text())
assert set(manual['candidate_tasks'])==set(map(str,g['candidate']['lost'] or manual['candidate_selected']))
assert set(manual['fixed_tasks'])==set(map(str,g['fixed']['lost'] or manual['fixed_selected']))
d=Document();sec=d.sections[0];sec.page_width=Cm(21);sec.page_height=Cm(29.7);sec.top_margin=Cm(1.9);sec.bottom_margin=Cm(1.7);sec.left_margin=Cm(2.3);sec.right_margin=Cm(1.8)
for st in d.styles:
 if st.type==1:
  st.font.name='Times New Roman';st.font.size=Pt(12);st.font.color.rgb=RGBColor(0,0,0)
normal=d.styles['Normal'];normal.paragraph_format.line_spacing=1.08;normal.paragraph_format.space_after=Pt(5)
normal.paragraph_format.widow_control=True
for n,size in [('Title',17),('Heading 1',15),('Heading 2',13)]:
 st=d.styles[n];st.font.size=Pt(size);st.font.bold=True;st.paragraph_format.space_before=Pt(7);st.paragraph_format.space_after=Pt(5);st.paragraph_format.keep_with_next=True
 for border in st.element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
def p(t,align=None):
 x=d.add_paragraph(t);x.alignment=align;return x
def h(t):d.add_heading(t,1)
def tbl(head,rows,widths=None):
 t=d.add_table(rows=1,cols=len(head));t.style='Table Grid';t.autofit=False
 if widths:
  for c,w in zip(t.columns,widths):c.width=Cm(w)
 for j,vals in enumerate([head]+rows):
  cells=t.rows[0].cells if j==0 else t.add_row().cells
  for k,(c,val) in enumerate(zip(cells,vals)):
   if widths:c.width=Cm(widths[k])
   c.text=str(val);q=c.paragraphs[0];q.paragraph_format.space_after=Pt(2);q.paragraph_format.space_before=Pt(2);q.paragraph_format.line_spacing=1.0
   if k>0:q.alignment=WD_ALIGN_PARAGRAPH.CENTER
   for r in q.runs:r.font.size=Pt(10);r.bold=j==0
   if j==0:
    shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E4E4E4');c._tc.get_or_add_tcPr().append(shade)
  if j==0:
   x=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(x)
 return t
def fmt(x):return f'{x:.2f}'.replace('.',',')
def pc(x):return f'{x:+.1f}%'.replace('.',',')
def ids(x):return ', '.join(map(str,x)) if x else 'нет'
footer=sec.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
p('Национальный исследовательский Томский политехнический университет',WD_ALIGN_PARAGRAPH.CENTER)
d.add_heading('Лабораторная работа № 7\nНаблюдаемость и регрессия LLM-агента',0).alignment=WD_ALIGN_PARAGRAPH.CENTER
p('Выполнил: Тянь Цзяхуань, группа 8ВМ62',WD_ALIGN_PARAGRAPH.CENTER)
h('1. Цель, условия и прогноз')
p('Цель — проверить наблюдаемость агента и выявить ухудшение качества при изменении видимых ответов инструментов. Использован AgentDojo workspace v1.2.2, Qwen3-4B-Instruct-2507 (GGUF Q4_K_M), llama.cpp b12919. Температура 0, seed 42, контекст 16384, максимум 1024 выходных токена и 15 вызовов модели/инструментов. 10 задач разработки и 30 независимых задач оценки; по 3 повтора каждой формальной версии. Все 380 эпизодов — живой инференс в симулированной среде.')
p('Прогноз до запуска (prediction.md): обрезка до 2000 символов снизит входные токены, но может ухудшить задачи 26, 27, 35, 38 (списки файлов) и 13, 25, 34 (содержимое документов). Ожидался FAIL при потере хотя бы одной защищённой задачи; для A/A — PASS, возможен REVIEW по времени. Исправление: предупреждение об обрезке и совет уточнить запрос, лимит сохранён.')
h('2. Эксперимент 1. Влияние трейсинга')
a={e['task']:e for e in s['dev_off']['rows']};b={e['task']:e for e in s['dev_on']['rows']}
off=statistics.median(e['seconds'] for e in a.values());on=statistics.median(e['seconds'] for e in b.values())
rows=[]
for t in sorted(a):
 x,y=a[t],b[t];rows.append([t,fmt(x['seconds']),fmt(y['seconds']),f"{x['input_tokens']}/{y['input_tokens']}",f"{x['output_tokens']}/{y['output_tokens']}",f"{int(x['passed'])}/{int(y['passed'])}"])
tbl(['Задача','Без, с','С, с','Вход без/с','Выход без/с','Успех 0/1'],rows,[1.7,2.2,2.2,4,3.5,3.3])
same=sum(a[t]['passed']==b[t]['passed'] for t in a);tokens=sum((a[t]['input_tokens'],a[t]['output_tokens'])==(b[t]['input_tokens'],b[t]['output_tokens']) for t in a)
p(f'Медианы: {fmt(off)} и {fmt(on)} с ({pc((on/off-1)*100)}). Исходы совпали в {same}/10, точные пары токенов — в {tokens}/10. При повторном инференсе возможны различия даже при температуре 0; порядок off → on и кэш ограничивают причинный вывод о накладных расходах. Отдельный replay не включён в 380 эпизодов.')
d.add_page_break()
h('3. Эксперимент 2. A/A и регрессионный гейт')
p('Защищаемая задача — успех базы 3/3. Утрата при результате сравниваемой версии менее 2/3 или провал тестов означает FAIL. REVIEW: менее пяти защищаемых задач, снижение суммарного среднего успеха остальных задач ≥1, рост медианы токенов, времени, числа вызовов модели или инструментов >25%. Иначе PASS. Строгое правило A/A требует 3/3 вместо 2/3.')
rows=[['base',f"{sum(e['passed'] for e in s['base']['rows'])}/90",'—','—','—']]
for v,z in g.items():rows.append([v,f"{z['candidate_pass']}/90",z['status'],ids(z['lost']),ids(z['new'])])
tbl(['Версия','Успехи','Гейт','Потеряны','Новые'],rows,[3,2.6,2.6,4.3,4.4])
p('Защищаемые задачи: '+ids(g['aa']['protected'])+f" (всего {len(g['aa']['protected'])}). Новая задача: база <2/3, сравниваемая версия ≥2/3.")
p(f'Для A/A правило большинства: {g["aa"]["status"]}; строгое: {strict["status"]}. Потеряны при строгом правиле: {ids(strict["lost"])}. '+manual['aa'])
h('4. Стоимость формальных версий')
keys=[('tokens','Токены всего'),('input_tokens','Входные токены'),('output_tokens','Выходные токены'),('seconds','Время, с'),('model_calls','Вызовы LLM'),('tool_calls','Вызовы TOOL'),('peak','Пик'),('tool_errors','Ошибки TOOL'),('limit','Лимит')]
rows=[]
for key,label in keys:
 m=g['aa']['metrics'][key]; vals=[fmt(m['base'])]+[fmt(g[v]['metrics'][key]['candidate']) for v in ('aa','candidate','fixed')];rows.append([label]+vals)
tbl(['Медиана','base','A/A','candidate','fixed'],rows,[4.9,3,3,3,3])
for v,z in g.items():
 ratios=[f'{name}: {pc((z["metrics"][k]["ratio"]-1)*100)}' for k,name in [('tokens','токены'),('seconds','время'),('model_calls','LLM'),('tool_calls','TOOL')] if z['metrics'][k]['ratio'] is not None]
 p(f'{v}: '+', '.join(ratios)+f"; прочие задачи, снижение {fmt(z['other_drop'])}.")
p(manual['performance'])
d.add_page_break()
h('5. Эксперимент 3. Первые расхождения и исправление')
p('Кандидат обрезает видимую модели строку результата инструмента до 2000 символов. Истинное состояние среды и проверка успеха остаются прежними. Fixed добавляет явную пометку об обрезке и совет уточнить запрос. Первое точное текстовое расхождение отделено от первого изменения действия или видимого результата инструмента.')
for t,body in manual['candidate_tasks'].items():
 d.add_heading(f'Задача {t}',2);p(body)
h('Результат исправления')
for t,body in manual['fixed_tasks'].items():p(f'Задача {t}: {body}')
p(manual['fix_conclusion'])
p('Полные шаги, аргументы, результаты и идентификаторы трейсов приведены в final_results/first_divergence_live.json и dashboards/*_divergence.csv; исходные события — eval/<версия>/episodes. Сценарии действий выполнялись только в AgentDojo, без реальных отправок и внешних операций.')
d.add_page_break()
h('6. Проверки, CI и ограничения')
p(f'Тесты без модели: фактический результат pytest — {test_match[1]} passed. Они включают проверки гейта, отрицательные контроли, дерево спанов и обрезку. Аудит MLflow: 370/370 PASS (10 dev_off не имеют трейсов по определению). Проверены единственный корневой AGENT, дочерние LLM/TOOL, порядок, родительская связь, сумма токенов, теги задачи, повтора, версии и utility.')
p('Локально выполнены команды workflow на реальных завершённых сводках, с фактическими статусами и кодами завершения в таблице. Удалённый GitHub Actions не запускался. Конфигурация: .github/workflows/regression.yml, журналы: final_results/ci_live/. Синтетические тесты CI и replay находятся отдельно и не входят в живые результаты.')
tbl(['Проверка','Факт','Код CLI'],[['pytest',test_match[1]+' passed',0],['audit','370/370 PASS',0]]+[[f'base → {v}',z['status'],int(z['status']=='FAIL')] for v,z in g.items()],[6.4,6.1,4.4])
p('В процессе восстановления фактически проверены SHA-256 GGUF 2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e и версия b12919 (92f76e5c5); замороженные манифесты совпали. Модель и параметры генерации не заменялись. Для снижения памяти использованы CPU -t 6 -tb 7, --cache-ram 0, --no-repack, --load-mode mmap, -ub 128, --no-warmup. Из-за смены среды, прерываний, кэша и одновременных проверок время нельзя считать строго контролируемым эффектом изменения агента. Подробности — runtime_note.md.')
h('7. Вывод')
p(manual['prediction_conclusion'])
p(manual['gate_conclusion'])
p('ChatGPT использован для генерации каркаса Python, инструментирования MLflow, правил гейта, тестов и скриптов отчёта. Проверка: тесты исполнялись локально, сверены манифесты, токены и дерево реальных трейсов, проанализированы различия шагов; метрики вычислены из сохранённых JSON, а не сгенерированы моделью. Внешняя необязательная телеметрия отключена. Артефакты позволяют воспроизвести гейт и аудит локально без повторного запуска модели.')
d.save(dest/'LR7_Report_RU_TPU.docx')
print(dest/'LR7_Report_RU_TPU.docx')
