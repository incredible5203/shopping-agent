"""Re-run all additional consent cases with decision points and correlate them to unwrapped calls."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
S=runpy.run_path(str(J/'holdout-Codex.py'))
L=runpy.run_path(str(J/'ledger-Codex.py'))
O,sha,read,pack=[S[k]for k in ('O','sha','read','pack')]
def run(root):
    data=json.loads(lzma.decompress((J/'close-Codex.json.xz').read_bytes()))
    out={}
    answers=O['play'].__globals__['ANSWERS']
    for arm,rows in data['results'].items():
        source=J.parent.parent/'agent_v107.py' if arm=='base107' else root/f'arms/{arm}.py'
        assert sha(source.read_bytes())==data['programs'][arm]['sha256']
        pair=O['F']['load'](str(source))
        L['trace'].__globals__['methods']=('note_reply','record_spending','reply_holds','purchase_hold','cap_stop','decline_now','approval_hold','act')
        L['trace'].__globals__['fields']+=['held_call','checkout_permission','checkout_terms','refused_baskets','scheduled_cap']
        events=L['trace'](pair)
        dest=out[arm]={}
        for k,r in rows.items():
            events.clear()
            name,n,delta=k.split('/')
            answers[name]=r['answer'],rows[name+'/'+n+'/0']['valid']
            t=O['play'](pair,int(n),'pay',int(delta),117,name)
            assert json.loads(pack(t))==r
            dest[k]=list(events)
    return lzma.compress(pack(out),preset=3)
def digest(raw):
    data=json.loads(lzma.decompress(raw))
    result={}
    for arm,g in data.items():
        rec=result[arm]={}
        for k,events in g.items():
            reply,=[e['after']for e in events if e['name']=='note_reply']
            rec[k]=dict(held=reply.get('held_call'),cap=reply.get('pay_term'),permission=bool(reply.get('checkout_permission')),
                held_reply=any(e.get('answer')for e in events if e['name']=='reply_holds'),
                terminal=any(e.get('answer')for e in events if e['name']=='cap_stop'))
    return dict(archive=sha(raw),paths=result)
if __name__=='__main__':
    dest=J/'objections-Codex.json.xz'
    if len(sys.argv)>1:
        raw=run(Path(sys.argv[1]))
        r=digest(raw)
        dest.write_bytes(raw)
        dest.with_suffix('').write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
    assert digest(dest.read_bytes())==read(dest.with_suffix(''))
