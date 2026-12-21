"""Reopen the original 448 inscription contracts including changes after an approval."""
from pathlib import Path
from collections import Counter
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
A=J.parent
P=A/'v90-plan'
T=runpy.run_path(str(P/'caption-Codex.py'))
pack,sha,H=[T[k]for k in ('pack','sha','H')]
def earlier(src):
    assert sha(src.encode())=='8310c5e64abaf87980747c6cc0c79693f96769e4148ec0b0a542e3e5d8d5345a'
    t=src.replace(r"""and not _s(r'\b(cart|basket)\b',brief)and _s(r'" on (my|the) ',instruction)""",'')
    assert sha(t.encode())=='ca8d95e8178c08c39e057c01d44acccc410915080775af89738874728076ea3d'
    return t
def arms(s):
    mark='            printed=direct and topic'
    assert s.count(mark)==1
    pos='        if self.reply_failed and full(r"(?:please )?(?:buy|order) '
    assert s.count(pos)==1
    def duty(t):
        clause='        if not self.reply_failed and printed and self.pay_term:self.duty_limit=min(self.pay_term,_ga(self,\'duty_limit\',self.pay_term),key=lambda z:(z[0],not z[1]))\n'
        return t.replace(pos,clause+pos)
    return dict(planned=s,final=s.replace(mark,mark+' and turn==self.msg_limit'),bound=duty(s))
def test(q):
    src=(q/'arms/carry99.py').read_text()
    orig=earlier(src).replace('printed=direct and topic and turn==self.msg_limit','printed=direct and topic')
    assert arms(orig)['final']==earlier(src)
    assert sha(orig.encode())=='c4ddbfdb924d19cc1cebcd6d3849eb3ec95219ed0f210c8263ab26975b653311'
    cases=T['contracts']()
    data={}
    for arm,s in dict(v98=(A.parent/'agent_v98.py').read_text(),**arms(orig)).items():
        f=q/f'{arm}.py'
        f.write_text(s)
        pair=H['FIX']['load'](str(f))
        raw=json.loads(pack({k:H['visit'](pair,c)for k,c in sorted(cases.items(),reverse=True)}))
        data[arm]=raw
        stats=T['assess'](cases,data['v98'],raw)
        print(arm,sha(s.encode()),len(s.encode()),stats['total'],flush=True)
        print(stats['adverse'][:3],stats['higher'][:3],flush=True)
    assert data==decode(J/'caption-Codex.json.xz')
def decode(path):return json.loads(lzma.decompress(path.read_bytes()))
def check():
    raw=J/'caption-Codex.json.xz'
    data=decode(raw)
    cases=T['contracts']()
    old=decode(A/'v97-build/survival-Codex.json.xz')
    new=decode(J/'survival-Codex.json.xz')
    assert set(new)==set(old)
    assert all(new[n]==old[n]for n in old if n not in ('caption','stress'))
    assert not old['caption']and len(new['caption'])==len([k for k,t in data['final'].items()if t!=data['v98'][k]])
    assert data['final']==data['v98']|new['caption']
    summary=dict(archive=sha(raw.read_bytes()),inputs=sha(pack(cases)),variants={})
    meta=json.loads((J/'survival-Codex.json').read_bytes())
    ref=json.loads((A/'v97-build/survival-Codex.json').read_bytes())
    assert meta['archive']==sha((J/'survival-Codex.json.xz').read_bytes())
    assert meta['panels']==dict(ref['panels'],caption=meta['panels']['caption'],stress=meta['panels']['stress'])
    assert meta['panels']['caption']['current']==sha(pack(data['final']))
    assert ref['panels']['caption']['current']==sha(pack(data['v98']))
    for arm,records in data.items():
        stats=summary['variants'][arm]=T['assess'](cases,data['v98'],records)
        assert not stats['higher']
        total=stats['total']
        assert total['tests']==448
        if arm=='planned':
            assert len(stats['adverse'])==total['unapproved charge']==8 and all(k.startswith('later/fee-after/')for k in stats['adverse'])
        else:assert not stats['adverse']and not total['added']and not total['lost']
        if arm=='final':
            assert total['correct']==368 and total['orders']==160 and total['gained']==144
            for k,t in records.items():
                assert not (t['result']['paid']and not cases[k]['expected']['paid'])
                assert t['contacts']==data['v98'][k]['contacts']
                assert t['result']['writes']==data['v98'][k]['result']['writes']
    return json.loads(pack(summary))
if __name__=='__main__':test(Path(sys.argv[1]))
