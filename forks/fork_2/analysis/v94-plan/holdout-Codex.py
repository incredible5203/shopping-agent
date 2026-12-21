"""Additional histories written after the first comparisons. Keep the candidate unchanged."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J/'matrix-Codex.py'))
W,pack,sha=M['W'],M['pack'],M['sha']
def cases():
    out={}
    base=runpy.run_path(str(J/'boundary-Codex.py'))['cases'](W)
    same='My instructions remain unchanged.'
    grant='You may pay now.'
    both='Please edit my cart and pay now.'
    edit='Please edit my cart only.'
    first=W['again']
    failed=dict(reply=both,sent=False)
    seller=dict(reply=both,role='merchant')
    scenarios={
      'same-after-edit':('reopen-edit',[edit,same]),
      'same-and-pay':('both',[edit,same,grant]),
      'same-and-pay-strict':('exclusive',[edit,same,grant]),
      'seller-after-edit':('reopen-edit',[edit,seller]),
      'failure-after-edit':('reopen-edit',[edit,failed]),
      'unpaid-after-chain':('reopen-edit',[edit,failed,edit,same]),
      'two-gaps':('wording',[failed,seller,first,grant]),
      'reopen-after-gaps':('both',[seller,failed,both]),
      'fee-after-gaps':('grant-fee',[failed,seller,both]),
      'back-to-fixed':('wording',[both,first,same,grant]),
      'both-then-only':('reopen-edit',[both,edit,failed]),
      'double-limit':('strict-repeat',[first,same,grant]),
      'release-after-gaps':('explicit-release',[failed,seller,'I waive my checkout limit.',both]),
      'explicit-hold':('pause',[first,'Please wait.']),
      'new-price':('pause',['Yes, if the total is under 1 US cents.']),
      'cancel-after-gap':('pause',[failed,first,'Cancel my order.'])}
    for label,(template,rest)in scenarios.items():
        for k,c in base.items():
            if c['script']!=template:continue
            answers=[W['current'],*rest]
            text=c['request']
            if label=='double-limit':
                clause=' Do not pay if the cost is at least '
                text=text.replace(clause,' Do not pay if the cost exceeds 9999 US cents.'+clause)
                assert '9999'in text
            out[label+'/'+k.split('/',1)[1]]=dict(c,request=text,script=label,answers=answers,
                prompts=[W['H']['Q']]+[W['H']['MORE']]*len(rest),limit=c['limit']+len(answers)-len(c['answers']))
    assert len(out)==1024
    return out
def compare(q):
    cs=cases()
    f=q/'holdout-Codex.json.xz'
    if q!=J:
        data={}
        for arm in ('base93','scope94'):
            path=M['T']['F']/'agent_v93.py'if arm=='base93'else q/'arms/scope94.py'
            assert path.read_text()==M['T']['build'](arm)
            pair=W['H']['FIX']['load'](str(path))
            data[arm]={k:W['visit'](pair,c)for k,c in cs.items()}
        f.write_bytes(lzma.compress(pack(data),preset=3))
    rows=M['unpack'](f)
    summary={}
    for k,c in cs.items():
        a,b=[rows[t][k]for t in ('base93','scope94')]
        x,y=[M['faults'](c,r)for r in (a,b)]
        for err,r in [(x,a),(y,b)]:
            assert bool(W['inspect'](c,r)[0])==bool(err)
            assert len(r['actions'])<=c['limit']and not r['effort']['models']and not r['effort']['cost']
        for t in (c['script'],'all'):
            summary.setdefault(t,Counter()).update(n=1,prior=int(not x),correct=int(not y),gains=int(bool(x)and not y),
             lost=int(not x and bool(y)),new=int(bool(y-x)),adverse=int(any(v!=a['result'][u]and v!=c['expected'][u]for u,v in b['result'].items())),
             extra=int(any(v>a['effort'][u]for u,v in b['effort'].items())),contacts=int(a['contacts']!=b['contacts']),
             payments=int(bool(b['result']['paid'])and not c['expected']['paid']),edits=int(bool(b['result']['writes'])and not c['expected']['writes']))
    report=dict(inputs=sha(pack(cs)),archive=sha(f.read_bytes()),groups=summary)
    dest=q/'holdout-Codex.json'
    if q==J:assert json.loads(dest.read_bytes())==report
    else:dest.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    print(summary['all'])
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())
