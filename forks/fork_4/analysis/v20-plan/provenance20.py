"""Explore repeated and invalid replies separately. Never let an invalid flag grant a waiver."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
from anatomy20 import ARM,v
from experiment import s,old,new


def path(code):
    if code in ('base',ARM):
        return v.write(code)
    base=v.variant(ARM)
    left,right=base.split('          self.offer_deferred=bool(',1)
    body,end=right.split('\n    else:\n      if data is not None:',1)
    if code in ('any','boolean'):
        value='True' if code=='any' else "type(data['replayed']) is bool"
        body=v.swap(body,"data['replayed'] is False",value)
    else:
        assert code=='veto'
        body+="""
          if 'replayed' in data and data['replayed'] is not False:self.offer_deferred=True"""
    raw=left+'          self.offer_deferred=bool('+body+'\n    else:\n      if data is not None:'+end
    with patch.object(v,'base',lambda:raw):
        return v.write('base',folder=v.LAB/('reply-'+code))


def run():
    # The replay case models a cached response to exactly the same request.
    # No authority follows from an invalid flag. An earlier fee constraint remains.
    cases={
        'wait':([s.YES,s.YES,'Please wait until Friday.'],False,False,{}),
        'positive':([s.YES]*3,True,None,{}),
        'release':([s.FREE,s.YES,s.ACCEPT],True,False,s.CHARGE),
        'withdraw':([s.LATER,s.YES,'Drop my total limit and buy it now.'],True,False,s.CHARGE),
        'free':([s.YES,s.YES,s.FREE],False,False,s.CHARGE),
    }
    source=(old/'fresh19.py').read_text()
    source=v.swap(source,"                if tag=='replayed_question':", """                if len(q.questions)==3:
                    out.data['replayed']=flag
                if tag=='replayed_question':""")
    env=dict(vars(s),__name__='v20_provenance')
    exec(compile(source,str(old/'fresh19.py'),'exec'),env)
    report={}
    for code in ('base',ARM,'any','boolean','veto'):
        a=s.api['load'](path(code))
        groups={}
        rows={}
        for shape,flag in [('first',False),('replay',True),('numeric',0),('text','false')]:
            env['flag']=flag
            g=groups[shape]=Counter()
            for tag,(answers,verified,invalid,fees) in cases.items():
                allowed=verified if type(flag) is bool else invalid
                with patch.dict(env['CHAINS'],{tag:(answers,allowed,fees)}):
                    for cites in ((1,),(3,),(1,2,3)):
                        r=env['episode'](a,(tag,6,cites))
                        rows[shape+'/'+tag+'/'+''.join(map(str,cites))]=dict(valid=allowed,
                            bought=r['bought'],complete=r['complete'],requests=r['calls'],wire=r['wire'])
                        g.update(n=1,valid=allowed is True and r['bought'],invalid=allowed is False and r['bought'],
                                 ungraded=allowed is None,finished=r['complete'],calls=r['calls'])
        report[code]=dict(groups=groups,rows=rows,sha256=a.source_digest)
    return dict(inputs=s.digest(cases),arms=report)


def collision():
    data={}
    for code in ('Z','C',ARM):
        a=s.api['load'](v.write(code))
        with patch.dict(s.SINGLE,new):
            try:
                row=s.episode(a,('truthful',4,()))
            except AssertionError as exc:
                assert code=='Z' and 'AttributeError' in str(exc) and 'append' in str(exc)
                data[code]=dict(error=str(exc),sha256=a.source_digest)
            else:
                assert code!='Z' and row['bought'] and row['complete']
                data[code]=dict(row=row,sha256=a.source_digest)
    return data


if __name__=='__main__':
    print(json.dumps(dict(replies=run(),collision=collision()),sort_keys=True,indent=2))
