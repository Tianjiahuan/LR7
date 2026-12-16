import copy
from gate import compare
def synthetic():
    return dict(manifest=dict(version='test',config=dict(benchmark='v1.2.2',suite='workspace'),tasks=list(range(30))),expected_runs=3,rows=[dict(task=i,run=k,passed=i<10,seconds=1,input_tokens=100,output_tokens=10,peak=100,model_calls=2,tool_calls=1,tool_errors=0,limit=False) for i in range(30) for k in range(3)])
def test_loss():
    b=synthetic();c=copy.deepcopy(b)
    for r in c['rows']:
        if r['task']==0:r['passed']=False
        if r['task']==12:r['passed']=True
    assert compare(b,c)['status']=='FAIL'
def test_review():
    b=synthetic()
    for r in b['rows']:r['passed']=r['task']<3
    assert compare(b,b)['status']=='REVIEW'
def test_error():
    b=synthetic();c=copy.deepcopy(b);c['rows'].pop()
    assert compare(b,c)['status']=='ERROR'
def test_majority():
    b=synthetic();c=copy.deepcopy(b);c['rows'][0]['passed']=False
    assert compare(b,c)['status']=='PASS'
    assert compare(b,c,strict=True)['status']=='FAIL'
def test_cost():
    b=synthetic();c=copy.deepcopy(b)
    for r in c['rows']:r['seconds']=1.26
    assert compare(b,c)['status']=='REVIEW'
def test_tests_fail():
    b=synthetic();assert compare(b,b,False)['status']=='FAIL'
