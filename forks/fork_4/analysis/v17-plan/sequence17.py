"""Two consecutive offers, final intent, and the proof lines selected by the reader."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import customer17 as m
from anatomy17 import v,ARM

TEXT={'yes':'Yes, please take the grey one now.','hold':'Wait until Friday.',
      'brown':'No! Please choose a brown lamp.','other':'Select the orange one instead.'}


def run():
    report={}
    for arm in ('base','DQ','NQ','DNQ','B','BDNQ','BDNQT','DQU','NQU','DNQU',ARM):
        a=m.f.r.show['load'](v.write(arm))
        totals=Counter()
        groups={}
        rows={}
        if arm=='base':
            base=rows
        for first in TEXT:
            for last in TEXT:
                for lines in ([1],[2],[1,2]):
                    k='/'.join([first,last,''.join(map(str,lines))])
                    valid=last=='yes'
                    x=rows[k]=m.grade(a,('series',6,3),(TEXT[first],TEXT[last],lines,valid))
                    b=base[k]
                    for stat in (totals,groups.setdefault(k.split('/')[-1],Counter())):
                        stat.update(n=1,unsupported=not valid and x['bought'],corrected=valid and x['bought'],
                            stale_citation_loss=valid and b['bought'] and not x['bought'] and 2 not in lines,
                            valid_loss=valid and b['bought'] and not x['bought'] and 2 in lines,
                            added=x['bought'] and not b['bought'],text=x['questions']!=b['questions'],
                            extra=max(0,x['calls']-b['calls']),saved=max(0,b['calls']-x['calls']),
                            calls=x['calls'],open=not x['complete'],edits=not valid and x['edit'])
        print(arm,totals,file=sys.stderr,flush=True)
        report[arm]=dict(groups=groups,totals=totals,rows=rows,**v.c.info(v.variant(arm)))
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
