"""Compose offline v6 trials from the corrected v5 commit. No working tree mutations."""
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import layout
stock,authority,notice,terminal=[runpy.run_path(str(HERE/p)) for p in
    ('stock/trial.py','approval/trial.py','notice/bounded.py','terminal/trial.py')]
END="any(p['when']=='end' for p in self.process)"
GUARD=" and (not "+END+" or self.msg_used==getattr(self,'cancel_at',-2)+1 and self.received)"
BASE='v5'
read=lambda p:json.loads(p.read_bytes())


def once(src,old,new):
    assert src.count(old)==1,old
    return src.replace(old,new)


@cache
def trial(key):
    if key=='v5':
        return layout.control()
    if 'm' in key:
        assert not set(key)&set('sTt')
        return runpy.run_path(str(HERE/'notice/marker.py'))['change'](trial(key.replace('m','t')))
    assert set(key)<=set('FKCTDRcts')
    src=layout.tier(4) if 'F' in key else layout.control()
    if 'K' in key:
        src=stock['variant'](src,'DK')
    if 'C' in key or 'c' in key:
        src=authority['change'](src)
        if 'c' in key:
            src=once(src,"k=='correction' and len(obs)==2", "k=='correction' and not "+END+" and len(obs)==2")
    if 'D' in key:
        src=notice['notice'](src)
    if 'R' in key:
        src=notice['receipt'](src)
    if 'T' in key or 't' in key or 's' in key:
        src=terminal['change'](src)
        if 's' in key:
            src=once(src,terminal['STOP']+':',terminal['STOP']+' and not '+END+':')
        if 't' in key:
            src=once(src,terminal['STOP']+':',terminal['STOP']+GUARD+':')
    return src


def write(folder,key):
    p=Path(folder)/(key+'.py')
    p.write_text(trial(key))
    return p


def describe(key):
    raw=trial(key).encode()
    return dict(bytes=len(raw),usable=899999-len(raw),sha256=sha256(raw).hexdigest())


def stages():
    assert layout.equivalent(trial('ctDR'),trial('FctDR'))
    assert layout.equivalent(trial('csDR'),trial('FcsDR'))
    assert layout.equivalent(trial('cmDR'),trial('FcmDR'))
    assert layout.equivalent(trial('mDR'),trial('FmDR'))
    rows={key:describe(key) for key in ('v5','F','Fc','Fcm','FcmD','FcmDR','Fm','FmD','FmDR','mDR','cmDR',
                                        'Fcs','FcsD','FcsDR','FsDR','csDR','FctDR','ctDR')}
    assert all(r['usable']>=0 for k,r in rows.items() if k not in ('ctDR','csDR','cmDR','mDR'))
    return dict(layout_equivalent_on_behavior=True,arms=rows)


if __name__=='__main__':
    assert __debug__
    if sys.argv[1:]==['--stages']:
        print(json.dumps(stages(),indent=2,sort_keys=True))
        sys.exit()
    folder=Path(sys.argv[1])
    folder.mkdir(exist_ok=True,parents=True)
    for name in sys.argv[2:]:
        write(folder,name)
        print(name,describe(name),flush=True)
