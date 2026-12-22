"""Replay each failed v120 visit plus a passing peer, following reply locals through payment and seller effects."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,re,csv
J=Path(__file__).resolve().parent
R=runpy.run_path(str(J/'replay-Codex.py'))
T=R['T']
def main(q,out):
    shops,_=R['R']['E']['groups']()
    old=R['prior']('base-visits')['rows']|R['prior']('selected-visits')['rows']
    trial=old|R['raw'](out/'visits-selected-Codex.json.xz')
    groups={r['case']:r['cause_group']for r in csv.DictReader((R['P']/'failures-Codex.tsv').open(),delimiter='\t')if r['trial_errors']!='-'}
    assert set(groups)=={k for k,t in old.items()if t['errors']}
    # A peer shares the seller, item shape, detail fidelity and exit path.
    peers={}
    for k in groups:
        n,rest=k.split('/',1)
        suffix='/'+rest.split('/',1)[1]
        opts=[p for p,t in old.items()if p.startswith(n+'/')and p.endswith(suffix)and not t['errors']]
        assert opts,k
        peers[k]=min(opts,key=lambda p:(-int(old[p]['visit']['result']['charge']>0),p))
    names='tn ev raw who txt ask au content lim paused src msg req tp q ban lit negated recent pc pay eligible marked changed prior adj got ship ins yc pe kn'.split()
    shared='msg_used cart_at cart_seen_at delivery_turn delivery_term mandate pay_term cart_pause tag_left copy_left swap_at grant_note cancelled_order resumed_at restart renewed held_grant pending_write cart_lines reply_failed'.split()
    rows={}
    def safe(x):
        if isinstance(x,re.Match):return [x.group(),x.groups()]
        return json.loads(json.dumps(x,default=str))
    for arm,expected in [('base',old),('selected',trial)]:
        path=q/f'arms/{arm}.py'
        assert R['sha'](path.read_bytes())==json.loads((q/'meta.json').read_bytes())[arm]['sha256']
        pair=shops['aqua'][0]['FIX']['load'](str(path))
        cl=pair[0].Loom
        codes={getattr(cl,name).__code__ for name in ('note_reply','apply_instruction')if hasattr(cl,name)}
        events=T['adapt'](T['P']/'causes-Codex.py',[('fixed_at cart_rule','fixed_at cart_rule restart renewed tag_left')])['watch'](pair)
        def record(f,event,arg):
            if f.f_code not in codes:return
            if event=='call':frames[id(f)]={}
            if event in ('line','return'):
                loc=f.f_locals
                s=vars(loc['self'])
                vals={n:loc[n]for n in names if n in loc}
                vals.update({'self.'+n:s[n]for n in shared if n in s})
                before=frames[id(f)]
                delta={n:safe(x)for n,x in vals.items()if n not in before or x!=before[n]}
                if delta:lines.append([f.f_code.co_name,f.f_lineno,delta])
                frames[id(f)]=vals
                if event=='return':del frames[id(f)]
            return record
        for key in sorted(set(groups)|set(peers.values())):
            n,k=key.split('/',1)
            api,cases=shops[n]
            lines=[];frames={};events.clear()
            previous=sys.gettrace()
            sys.settrace(record)
            try:v=api['visit'](pair,cases[k])
            finally:sys.settrace(previous)
            assert not frames and json.loads(R['pack'](v))==expected[key]['visit'],(arm,key)
            rows.setdefault(key,{})[arm]=dict(locals=lines,calls=list(events))
    totals=Counter(groups.values())
    R['save'](out,'trace',dict(rows=rows,peers=peers,groups=groups),dict(groups=totals,failures=len(peers),peers=len(set(peers.values())),cases=len(rows)))
    print(len(rows),totals)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
