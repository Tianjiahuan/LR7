"""Run selected task IDs with the frozen evaluation implementation."""
import argparse
from eval import setup,summarize,evaluate,IDS,DEV
p=argparse.ArgumentParser()
p.add_argument('--tasks',type=int,nargs='+',required=True)
p.add_argument('--group',choices=['formal','dev'],required=True)
a=p.parse_args()
versions=['base','aa','candidate','fixed'] if a.group=='formal' else ['dev_off','dev_on']
pool=IDS if a.group=='formal' else DEV
assert all(i in pool for i in a.tasks)
setup()
for v in versions:summarize(v)
for i in a.tasks:
 for k in range(3 if a.group=='formal' else 1):
  for v in versions:evaluate(v,i,k)
