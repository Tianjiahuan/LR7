"""Synthetic unit test fixtures only, unrelated to live evaluation summaries."""
import json
import pytest
import finalize_lr7 as final
from test_gate import synthetic

def fixture_set():
    result={}
    for v in final.FORMAL+final.DEV:
        s=synthetic()
        s['manifest']['version']=v
        if v in final.DEV:
            s['manifest']['tasks']=list(range(30,40))
            s['expected_runs']=1
            s['rows']=[dict(s['rows'][0],task=i,run=0) for i in range(30,40)]
        for r in s['rows']:
            r['source']='live' # test-only imitation of the input contract
            r['trace_id']=None if v=='dev_off' else f'test-{v}-{r["task"]}-{r["run"]}'
        result[v]=s
    return result

@pytest.mark.parametrize('case',['missing','nonlive','duplicate','wrong_suite','missing_trace','overlap','different_dev','nan_metric'])
def test_reject_invalid(case):
    s=fixture_set()
    if case=='missing':s['base']['rows'].pop()
    if case=='nonlive':s['base']['rows'][0]['source']='recorded_response_replay'
    if case=='duplicate':s['base']['rows'][0]['run']=1
    if case=='wrong_suite':s['aa']['manifest']['config']['suite']='different'
    if case=='missing_trace':s['candidate']['rows'][0]['trace_id']=None
    if case=='overlap':
        for v in final.DEV:
            s[v]['manifest']['tasks'][0]=0;s[v]['rows'][0]['task']=0
    if case=='different_dev':
        s['dev_on']['manifest']['tasks'][0]=42;s['dev_on']['rows'][0]['task']=42
    if case=='nan_metric':s['fixed']['rows'][0]['seconds']=float('nan')
    with pytest.raises(ValueError):final.validate(s)

def test_full_path_isolated(tmp_path,monkeypatch):
    s=fixture_set()
    for r in s['candidate']['rows']:
        if r['task']==0:r['passed']=False
    # A genuine gate FAIL is a valid completed scientific result.
    final.validate(s)
    for v,d in s.items():
        p=tmp_path/'eval'/v/'summary.json';p.parent.mkdir(parents=True);p.write_text(json.dumps(d))
    (tmp_path/'prediction.md').write_text('SYNTHETIC UNIT TEST ONLY')
    monkeypatch.setattr(final,'ROOT',tmp_path)
    # Mock subprocesses explicitly; do not run live tracing or write actual eval.
    def mocked_process(cmd,log):log.write_text('MOCKED UNIT TEST');return 0
    monkeypatch.setattr(final,'process',mocked_process)
    assert final.main()==0
    out=tmp_path/'final_results'
    assert json.loads((out/'aa_gate.json').read_text())['status']=='PASS'
    assert json.loads((out/'candidate_gate.json').read_text())['status']=='FAIL'
    assert json.loads((out/'fixed_gate.json').read_text())['status']=='PASS'
    assert 'SYNTHETIC UNIT TEST ONLY' in (out/'report_draft.md').read_text()
