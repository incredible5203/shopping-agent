"""Change the follow-up wording while varying both customer replies and the cited lines."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import customer17 as m
from anatomy17 import v,ARM

OFFERS={'repeat':m.OFFER,'restated':'I found a grey lamp for 34 CAD. Would you like the grey lamp?',
        'alternative':'The grey lamp costs 34 CAD. Does it work for you?',
        'short':'Is that lamp still suitable?'}
REPLIES={'yes':'I changed my mind. Please choose that lamp now.',
         'delay':'Wait until Friday.','other':'Select the orange one instead.'}


def run():
    report={}
    for arm in ('base','BDNQ','BDNQT','B','DNQU',ARM):
        a=m.f.r.show['load'](v.write(arm))
        totals=Counter()
        groups={}
        rows={}
        if arm=='base':
            base=rows
        changes=[]
        for kind,question in OFFERS.items():
            for first in REPLIES:
                for last in REPLIES:
                    for lines in ([1],[2],[1,2]):
                        k='/'.join([kind,first,last,''.join(map(str,lines))])
                        valid=last=='yes'
                        x=rows[k]=m.grade(a,('series',6,3),(REPLIES[first],REPLIES[last],lines,valid),question)
                        b=base[k]
                        changed=x['wire']!=b['wire']
                        if changed:
                            changes.append(k)
                        for stat in (totals,groups.setdefault(kind,Counter())):
                            stat.update(n=1,unsupported=not valid and x['bought'],corrected=valid and x['bought'],
                                lost=valid and b['bought'] and not x['bought'],added=x['bought'] and not b['bought'],
                                text=x['questions']!=b['questions'],extra=max(0,x['calls']-b['calls']),
                                saved=max(0,b['calls']-x['calls']),calls=x['calls'],open=not x['complete'],
                                edits=not valid and x['edit'])
        print(arm,totals,file=sys.stderr,flush=True)
        report[arm]=dict(groups=groups,totals=totals,changes=changes,digest=m.f.digest(rows),**v.c.info(v.variant(arm)))
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
