"""Falsification trial for lifting the tool count in shared authority code."""
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope14 import v,ARM,d,case


def variant(mode):
    if mode=='selected':
        return v.write(ARM)
    text=v.variant(ARM)
    if mode=='front':
        text=text.replace('data and len(self.tools)==4 and data.get(\'replayed\')',
                          'data and len(self.tools) in (4,5) and data.get(\'replayed\')')
    else:
        text=text.replace('len(self.tools)==4','len(self.tools) in (4,5)')
        for k in ('tools','schemas'):
            text=text.replace('len(self.'+k+')!=4','len(self.'+k+') not in (4,5)')
    assert text!=v.variant(ARM)
    path=v.LAB/('scope-'+mode+'.py')
    path.write_text(text)
    return path


def run():
    report={}
    for mode in ('selected','front','wide'):
        path=variant(mode)
        a=d.f.load(path)
        groups={}
        records={}
        for flag in ('first','absent'):
            for answer in ('standard','limited','hold'):
                counts=groups[flag+'/'+answer]=Counter()
                for n in (4,7):
                    for tag in ('sale','poll','charged','retired','mandatory','halt','warning','conflict','corrected'):
                        key=flag,answer,n,tag
                        r=records[key]=case(a,5,*key)
                        b=r if mode=='selected' else old[key]
                        pay=r['actions'].count('pay_now')
                        paid=b['actions'].count('pay_now')
                        counts.update(n=1,requests=r['calls'],extra=max(0,r['calls']-b['calls']),
                                      changes=r!=b,gained_authority=bool(pay and not paid),
                                      removed_authority=bool(paid and not pay),
                                      conflict=tag=='conflict' and bool(pay),
                                      adverse_repeat=tag in ('mandatory','retired','halt','charged') and pay>1,
                                      lost_poll=tag=='poll' and pay<paid,newly_open=b['finished'] and not r['finished'])
        if mode=='selected':
            old=records
        report[mode]=dict(**v.c.info(path.read_text()),digest=d.digest(list(records.values())),groups=groups)
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
