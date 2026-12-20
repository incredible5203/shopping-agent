"""Paired table observations without exposing the private answer to the agent."""
from types import SimpleNamespace
import json
from copy import deepcopy

def table(a,value):
    q=SimpleNamespace(category_key=lambda **_:None,seen_order=['second'],
        full={'second':{'details':{'weave':value,'shape':'square'}}},
        item_words=lambda:[],label_wanted=lambda *_:False,twins=a.Loom.twins)
    q.table_of=lambda groups:a.Loom.table_of(q,groups)
    return a.Loom.key_table(q)

def legacy(a):
    left='woven'
    right='specially treated for water resistance and outdoor use'
    literal=left+', '+right
    before=table(a,literal)
    assert not any(row[1]=='weave' for row in before)
    a._fold_twins({'weave':left,'WEAVE':'unrelated','shape':'round'})
    assert table(a,literal)==before
    observed=a._fold_twins({'weave':left,'WEAVE':right,'shape':'round'})
    assert observed['weave']==literal
    after=table(a,literal)
    return dict(before=before,after=after,prior=observed,
                unchanged_store={'second':{'details':{'weave':literal,'shape':'square'}}},
                spellings=len(getattr(a,'_FIRST_SPELLING',{})))

def run(a):
    data={}
    for i,(left,right) in enumerate([('woven','extensively inspected for outdoor exposure'),
                ('glazed','transparent / decorative'),('stamped','moulded with extra protective panels'),
                ('striped','striped'),('smooth','rough'),('spun','Spun')]):
        for reverse in (False,True):
            x,y=(right,left) if reverse else (left,right)
            literal=x if x.lower()==y.lower() else x+', '+y
            before=table(a,literal)
            original=table(a,x)
            other=x+', unrelated'
            a._fold_twins({'weave':x,'WEAVE':'unrelated','shape':'round'})
            assert literal!=other and table(a,literal)==before
            folded=a._fold_twins({'weave':x,'WEAVE':y,'shape':'round'})['weave']
            assert folded==literal and json.dumps(folded)==json.dumps(literal)
            record=dict(before=before,original=original,joined=table(a,folded),
                        same_text=table(a,literal),copy=table(a,deepcopy(folded)),
                        decoded=table(a,json.loads(json.dumps(folded))))
            for j in range(4):
                a._fold_twins({'weave':x,'WEAVE':str(j),'shape':'round'})
                assert table(a,folded)==record['joined'] and table(a,literal)==record['same_text']
            record.update(spellings=len(getattr(a,'_FIRST_SPELLING',{})))
            data[f'{i}/{int(reverse)}']=record
    return data
