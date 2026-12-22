"""Rebind the prior fixture to the verified v122 observations before changing the program under test."""
from pathlib import Path
import runpy,sys,json,zipfile,lzma
K=Path(__file__).resolve().parent
V=runpy.run_path(str(K/'trials-Codex.py'))
R,T,P=V['R'],V['T'],V['P']
def raw(name):
    old=name in ('timing','later','expiry')
    with zipfile.ZipFile((K.parent/'v121-plan'if old else P)/'observations-Codex.zip')as z:
        summary=json.loads(z.read(('bounded/'if old else'limit/')+name+'.json'))
        blob=z.read('rows/'+summary['archive']+'.xz')
        assert R['sha'](blob)==summary['archive']
        return json.loads(lzma.decompress(blob))
def main(q,out,job):
    if job=='entry':
        env=T['adapt'](P/'entry-Codex.py',[
           ("if mode=='direct'and arm=='base':assert value==d['rows']['selected'][k]",
            "if arm=='base':assert value==expected[mode+'/combined'][name]"),
           ("(base!=value or not flow or c['fact']=='steel'and len(flow)<4)",
            "(base!=value or name in chosen)")])
        data=raw('resources')
        env.update(expected=data['rows'],chosen={k.split('/',1)[1]for k in data['flow']})
        env['main'](q,out,'combined')
    elif job=='timing':
        env=T['adapt'](T['P']/'timing-Codex.py',[("P['raw'](K.parent/f'v118-plan/final/{title}-Codex.json.xz')","expected(title)")])
        env['expected']=raw
        env['main'](q,out,'combined')
    elif job=='expiry':
        env=T['adapt'](K.parent/'v121-plan/expiry-Codex.py',[('arms/selected.py','arms/combined.py'),("['selected']['sha256']","['combined']['sha256']")])
        sys.argv.append('--plain')
        env['main'](q,out)
        assert R['raw'](out/'expiry-Codex.json.xz')==raw('expiry')
    else:raise ValueError(job)
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
