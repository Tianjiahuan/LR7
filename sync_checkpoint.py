"""Snapshot completed episodes and MLflow SQLite from another LR7 evaluation directory.

Run only against the same frozen manifest; never replace a different episode.
The database uses SQLite's online backup API, not a copy of a live database.
"""
import argparse,json,shutil,sqlite3
from pathlib import Path
VERSIONS=('dev_off','dev_on','base','aa','candidate','fixed')
def main():
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);args=p.parse_args()
 src=args.source.resolve();dst=Path(__file__).resolve().parent
 assert src!=dst
 for v in VERSIONS:
  s=src/'eval'/v;d=dst/'eval'/v
  assert json.loads((s/'manifest.json').read_text())==json.loads((d/'manifest.json').read_text()),'Different manifest: '+v
  for f in (s/'episodes').glob('*.json'):
   target=d/'episodes'/f.name
   if target.exists():
    assert target.read_bytes()==f.read_bytes(),'Different episode: '+str(target)
   else:
    shutil.copy2(f,target)
    print('Copied',v,f.name)
 # Source stores span data in the tracking database. Copy any legacy artifacts too.
 if (src/'mlruns').exists():shutil.copytree(src/'mlruns',dst/'mlruns',dirs_exist_ok=True)
 tmp=dst/'snapshot.db'
 with sqlite3.connect(str(src/'mlflow.db')) as a,sqlite3.connect(str(tmp)) as b:a.backup(b)
 tmp.replace(dst/'mlflow.db')
 for v in VERSIONS:
  s=dst/'eval'/v;summary=json.loads((s/'summary.json').read_text());rows=[]
  for f in sorted((s/'episodes').glob('*.json')):
   row=json.loads(f.read_text());row.pop('events');rows.append(row)
  summary['rows']=rows
  (s/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
 shutil.copyfile(src/'run7.log',dst/'run7_latest.log')
 print('Snapshot saved.')
if __name__=='__main__':main()
