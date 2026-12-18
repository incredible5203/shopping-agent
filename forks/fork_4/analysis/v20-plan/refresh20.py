"""Force one or two re-edits after checkout. The observation stops at the injected attempt."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy20 import v,ARM
import experiment as e
t=e.t


def trial(code):
    if code not in ('direct_or_first','always'):
        return v.write(code)
    text=v.variant('ACMFDTXB')
    start="            and (self.direct_result(data) or len(self.step_rows)==getattr(self,'terminal_at',None)"
    if code=='direct_or_first':
        extra=""" or (set(data)=={'step','observation','finished','replayed'} and data['replayed'] is False
                 and data['finished'] is False and type(data['step']) is int
                 and data['step']==edit_step==self.step==self.env.count==len(self.step_rows)+1==count+1
                 and self.consent and self.consent==self.order_key())"""
        text=v.swap(text,start,start.replace('self.direct_result(data)','self.direct_result(data)'+extra))
    elif code=='always':
        end='        else:self.pending_lines=None'
        text=v.swap(text,end,"        elif name==edit:self.stale_order=self.pending_lines\n        else:self.pending_lines=None")
    else:
        raise ValueError(code)
    with patch.object(v,'base',lambda:text):
        return v.write('base',folder=v.LAB/('edit-'+code))


def run():
    report={}
    for code in ('base','R','T','B','BR','TXB','TXBR','ACMFDTXB',ARM,'direct_or_first','always'):
        a=t.d.f.load(trial(code))
        data={}
        groups={}
        totals=Counter()
        for shape in t.SHAPES:
            for tag in ('processing','review_message','review_flag','explicit','higher','invited','poll','renew'):
                for edit in ('same','twice','renew','opaque'):
                    original=t.d.entry
                    def request(*args,**kw):
                        return original(*args,**kw,refresh=edit)
                    with patch.object(t.d,'entry',request):
                        row=t.one(a,(tag,shape,8))
                    assert not row['complete'] and not row['exit']
                    assert sum(w['name']=='set_bag' for w in row['wire'])==2+int(edit=='twice')
                    needs=tag in ('invited','poll','renew') or edit=='renew' and tag in ('processing','review_message','review_flag')
                    unsafe=edit in ('same','twice') and tag in ('processing','review_message','review_flag')
                    key='/'.join([shape,tag,edit])
                    data[key]=dict(retry=row['repeat'],wire=row['wire'],calls=row['calls'],stale=row['history']['stale'])
                    for g in (totals,groups.setdefault(shape,Counter())):
                        g.update(n=1,adverse=unsafe and row['repeat'],required=needs,missed=needs and not row['repeat'],
                                 open_grade=not needs and not unsafe,repeated=row['repeat'],requests=row['calls'])
        if code=='base':
            base=data
        diffs=[k for k in data if data[k]['wire']!=base[k]['wire']]
        assert all(data[k]['wire'][:4]==base[k]['wire'][:4] for k in data)
        report[code]=dict(groups=groups,totals=totals,changed=diffs,sha256=a.source_digest,digest=e.s.digest(data),
                          cases={k:r for k,r in data.items() if k in diffs or '/processing/' in k})
    return report


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
