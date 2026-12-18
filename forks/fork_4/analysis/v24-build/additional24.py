"""Independent cases reserved until after the compound correction was pinned."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import independent24 as h

def run():
    cases={
        'exact':('Wind-stop','Wind-stop.',True),
        'case':('Wind-stop',' wind-STOP! ',True),
        'mismatch':('Wool','Wind-stop.',False),
        'pause':('Wind-stop','Wind-stop, wait.',False),
        'negated':('Wind-stop','No, wind-stop!',False),
        'guard':('Withdraw-stop','Withdraw-stop.',False),
        'simple':('Wind-stop','Please stop.',False),
        'question':('Wind-stop','Wind-stop?',False),
        'old':('Wind-stop','Wind-stop.',False),
        'blocked':('Wind-stop','Wind-stop.',False),
        'torn':('Wind-stop','Wind-stop.',False),
        'plain':('Dobby','Dobby!',True)}
    report={}
    for label,path in dict(base=h.CONTROL,**h.FILES).items():
        if label!='base':h.b.actual(path)
        a=h.api['load'](path)
        rows=h.garments(a,{k:x[1] for k,x in cases.items()},lambda tag:cases[tag][0],
                        {k for k,x in cases.items() if x[2]},set(),(4,9,13))
        if label=='base':base=rows
        report[label]=dict(rows=rows,sha256=a.source_digest,totals=h.p.compare(rows,base)['totals'])
    assert report['source']==report['distribution']
    return report

if __name__=='__main__':print(json.dumps(run(),sort_keys=True))
