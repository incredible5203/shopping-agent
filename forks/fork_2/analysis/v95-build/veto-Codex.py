"""Reproduce the two historical veto regressions and isolate the two additional repairs."""
from pathlib import Path
from collections import Counter
import runpy,sys,json,lzma
J=Path(__file__).resolve().parent
I=runpy.run_path(str(J/'implement-Codex.py'))
L=runpy.run_path(str(J.parent/'v61-plan/ceramics-Codex.py'))
B=L['B']
pack=lambda o:json.dumps(o,sort_keys=True,separators=(',',':')).encode()
sha=I['sha']
def variants(data):
    gate=b"and(not self.mandate or self.mandate=='hold'and getattr(self,'scheduled_cap',0))and not getattr(self,'pay_term',None)and self.order_approval_steps():return text"
    original=b"and not self.mandate and not getattr(self,'pay_term',None)and self.order_approval_steps():return text"
    assert data.count(gate)==1
    strict=data.replace(gate,original)
    late=strict.replace(b"held=self.reply_holds(words)",b"held=words if direct and getattr(self,'scheduled_cap',0)and full(PAY_VETO,words.strip(),_i)else self.reply_holds(words)")
    before=b'if single and(self.pay_term[1]or len(entries)<before_filter'
    def narrow(t):return t.replace(before,b'if single and(len(entries)<before_filter')
    assert sha(narrow(strict))==I['PHASE']and sha(data)==I['CLOSE']and sha(late)=='aa01542bcf285c848a1f4511a661c98b8e707d90741642856ec25df78bd1be16'
    return dict(base94=(I['F']/'agent_v94.py').read_bytes(),phase95=narrow(strict),strict95=strict,reply95=narrow(data),late95=late,close95=data,safe95=I['stable'](data),proof95=I['amended'](I['stable'](data)))
def compare(q):
    programs=variants((q/'arms/close95.py').read_bytes())
    for arm,raw in programs.items():
        path=q/f'arms/{arm}.py'
        if not path.exists():path.write_bytes(raw)
        assert path.read_bytes()==raw
    doc={}
    results={}
    for name,m,play in [('bakery',B,B['play']),('ceramics',L,L['fixture']())]:
        keys=[t for t in m['cases']()if t[2]=='solo']
        rows={}
        for arm in programs:
            mod=B['L']['load'](str(q/f'arms/{arm}.py'))
            rows[arm]={'/'.join(map(str,k)):play(mod,*k)for k in keys}
        assert rows['base94']==rows['reply95']==rows['close95']==rows['safe95']==rows['proof95']
        assert rows['strict95']==rows['phase95']
        results[name]=rows
        totals={}
        for arm,observed in rows.items():
            ctr=totals[arm]=Counter()
            for k,t in observed.items():
                b=rows['base94'][k]
                ctr.update(n=1,different=int(b!=t),extra_models=len(t['models'])-len(b['models']),
                    messages=int(t['messages']!=b['messages']),bills=int(t['bills']!=b['bills']),reason=int(t['reason']!=b['reason']))
                assert t['errors']==b['errors']and t['bills']==b['bills']and t['messages']==b['messages']
        print(name,totals['phase95'],totals['late95'],flush=True)
        doc[name]=totals
    f=q/'veto.json.xz'
    f.write_bytes(lzma.compress(pack(results),preset=3))
    (q/'veto.json').write_text(json.dumps(dict(programs={a:sha(b)for a,b in programs.items()},results=doc,archive=sha(f.read_bytes())),sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]))
