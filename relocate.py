import sqlite3
from pathlib import Path
for db in [Path('mlflow.db'),Path('replay_control/replay.db')]:
 if not db.exists():continue
 with sqlite3.connect(db) as c:
  for table,col in [('experiments','artifact_location'),('trace_tags','value')]:
   for id,val in c.execute(f"select rowid,{col} from {table} where {col} like '%/mlruns/%'"):
    suffix=val.split('/mlruns/',1)[1]
    c.execute(f'update {table} set {col}=? where rowid=?',(str(Path('mlruns',suffix).resolve()),id))
