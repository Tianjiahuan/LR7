# Local validation of the same pytest and gate commands as the GitHub workflow.
import json,subprocess,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path('tests').resolve()))
from test_gate import synthetic
p=Path('ci_logs');p.mkdir(exist_ok=True)
b=synthetic();b['manifest']['version']='synthetic-base'
c=copy.deepcopy(b);c['manifest']['version']='synthetic-pass'
d=copy.deepcopy(b);d['manifest']['version']='synthetic-fail'
for r in d['rows']:
 if r['task']==0:r['passed']=False
 if r['task']==12:r['passed']=True
for data in (b,c,d):
 for r in data['rows']:r['trace_id']='synthetic'
for name,data in [('base',b),('pass',c),('fail',d)]:
 (p/(name+'.json')).write_text(json.dumps(data,indent=2))
for n,expected in [('pass',0),('fail',1)]:
 with (p/(n+'.log')).open('w') as f:
  f.write('Local equivalent of GitHub Actions; synthetic summaries only.\n');f.flush()
  r=subprocess.run([sys.executable,'-m','pytest','tests/','-q'],stdout=f,stderr=subprocess.STDOUT)
  f.write(f'pytest exit={r.returncode}\n');f.flush()
  assert r.returncode==0
  r=subprocess.run([sys.executable,'gate.py','ci_logs/base.json','ci_logs/'+n+'.json','--report','ci_logs/'+n+'.md'],stdout=f,stderr=subprocess.STDOUT)
  f.write(f'gate exit={r.returncode}\n')
  assert r.returncode==expected
