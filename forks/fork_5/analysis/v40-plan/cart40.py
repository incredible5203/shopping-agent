"""Separate a direct per-offer conflict from global ranking. Diagnostic interventions only."""
from pathlib import Path
import sys,itertools
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial40 import *
rel.planning()
sys.path.insert(0,str(S))
import consumers as old
assert Path(old.__file__)==S/'consumers.py'
ARMS=('B','I','E','F','IEF','NIEF')
def source(arm):
    if arm=='B':return BASE
    s=replace(BASE,'    def property_conflict(self,i,probe=False):', '''    def remembered(self,i):
      return self.property_conflict(i) or (i in getattr(self,"observed_conflicts",()) and self.current_conflict(i,True) is True)

    def property_conflict(self,i,probe=False):
      result=self.current_conflict(i,probe)
      if '''+('probe' if 'N' in arm else 'probe is True')+''' and result is True:
          if not hasattr(self,"observed_conflicts"):self.observed_conflicts=set()
          self.observed_conflicts.add(i)
      return result

    def current_conflict(self,i,probe=False):''')
    if 'I' in arm:
        s=replace(s,'if self.ranked:fits=[i for i in fits if not self.property_conflict(i)]',
                  'fits=[i for i in fits if not (self.property_conflict(i) if self.ranked else i in getattr(self,"observed_conflicts",()) and self.current_conflict(i,True) is True)]')
    if 'E' in arm:
        s=replace(s,'i not in self.suggested_edits) and self.property_conflict(i):','i not in self.suggested_edits) and self.remembered(i):')
    if 'F' in arm:
        s=replace(s,'if any(self.property_conflict(i) for i in view[0])','if any(self.remembered(i) for i in view[0])')
    return s
def run(job):
    arm,g=job
    baseline=old.v.stable
    def check(x,y):
        if arm=='B':assert x==y,(g,x['result'],y['result'])
        baseline(x,y)
    with patch.object(old,'source',source),patch.object(old.v,'stable',check):
        return old.run(job)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==rel.ROOT
    pairs=list(itertools.product(ARMS,old.GROUPS))
    with ProcessPoolExecutor(4) as pool:
        data={a+'/'+g:d for (a,g),d in zip(pairs,pool.map(run,pairs))}
    (HERE/'cart.json.xz').write_bytes(lzma.compress(json.dumps(data,sort_keys=True).encode()))
