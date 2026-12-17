"""Public development comparisons. Only complete builds undergo independent interface measurement."""
from contextlib import redirect_stdout
from hashlib import sha256
from pathlib import Path
import io
import json
import runpy
import sys
import subprocess

HERE=Path(__file__).resolve().parent
steps=runpy.run_path(str(HERE/'build.py'))
edits={k:runpy.run_path(str(HERE/(v+'.py')))['apply'] for k,v in steps['STEPS'].items()}


def isolate(original,active):
    # Keep fact definitions when a downstream user needs them. Restore all
    # consumers of the omitted behavior directly from the preceding source.
    s=edits['B'](original)
    def revert(start,end):
        nonlocal s
        a=s.index(start)
        x=original.index(start)
        s=s[:a]+original[x:original.index(end,x+len(start))]+s[s.index(end,a+len(start)):]
    if 'evidence' not in active:
        revert('def _condition(obj,text):','def _terms(obj, text, trace=None):')
        revert('    def stated_items(self,text):','    def proposal(self,text):')
        revert("                    limits = self.__dict__.get('direct_limits')\n","                    if re.search(r'\\b(but|only|free)")
    if 'identity' not in active:
        revert('    def terms(self, action):','    def veto(self):')
        revert('    def selection(self,i):','    def stated_items(self,text):')
        revert('                        restated = re.search(', '                    self.offer_proof = (len(self.done_log)')
    if 'held' not in active:
        revert('    def allocation_faults(self,owners):','    def order_check(self, allocation=False):')
    return s


def version(base,branch):
    if branch=='base':
        return base
    if branch in ('evidence','identity','held'):
        return isolate(base,[branch])
    s=base
    for key,apply in edits.items():
        if key in branch:
            s=apply(s)
        elif key=='B' and 'D' in branch:
            s=isolate(s,[])
    return s


def scores(path):
    pin=sha256(path.read_bytes()).hexdigest()
    result={}
    def add(panel,labels,misses):
        names=set(labels)
        assert names and set(misses)<=names
        result[panel]=dict(n=len(names),passed=len(names)-len(misses),misses=sorted(misses))
    opts=runpy.run_path(str(HERE/'options/check.py'))
    matrix,errors=opts['matrix'](path,pin)
    result['effects']=dict(n=sum(r['trials'] for r in matrix['matrix'].values()),misses=sorted(errors))
    result['effects']['passed']=result['effects']['n']-len(errors)
    other,errors=opts['adjacent'](path,pin)
    add('option_context',other['other_contracts'],errors)
    for label,field in [('facts','panels'),('endings','groups')]:
        report=runpy.run_path(str(HERE/label/'check.py'))['run'](path,pin)
        for k,rows in report[field].items():
            add(label+'/'+k,rows,[name for name,r in rows.items() if not r['matches']])
    for key in ('src.agent.proxy_client','src.agent','src'):
        sys.modules.pop(key,None)
    d=runpy.run_path(str(HERE/'decisions.py'))
    f=runpy.run_path(str(HERE.parent/'v10-review/limits.py'))['load'](path,pin)
    rows=list(d['baskets'](f))
    add('cost',[r['case'] for r in rows],[r['case'] for r in rows if not r['matches']])
    rows=[d['notice'](f,w,m,p) for p in (10,15) for w,m in (
        ('Check the current price.',True),('A price changed since this cart was selected.',True),
        ('Please verify the final amount due before retrying.',True),('Confirm your updated total!',True),
        ('Do not check the current price.',False),('The current price is shown.',False),
        ('Check the current stock.',False),('Please retry.',False))]
    add('price_notice',[r['case'] for r in rows],[r['case'] for r in rows if not r['matches']])
    assert sha256(path.read_bytes()).hexdigest()==pin
    return dict(sha256=pin,bytes=path.stat().st_size,panels=result)


def main(neutral,final,root):
    base=neutral.read_text()
    assert sha256(base.encode()).hexdigest()==steps['NEUTRAL']
    branch_names='base A evidence identity held B C E AB BC ABC BD ABCD ABCDE BCDE ACDE ABDE ABCE'.split()
    out={}
    for branch in branch_names:
        dest=root/branch
        dest.mkdir(exist_ok=True,parents=True)
        s=version(base,branch)
        path=dest/'agent.py'
        if path.exists():
            assert path.read_text()==s
        else:
            with path.open('xb') as f:
                f.write(s.encode())
        if branch=='ABCDE':
            assert path.read_bytes()==final.read_bytes()
        dest=dest/'mock.json'
        if not dest.exists():
            data=subprocess.check_output([sys.executable,'-IB',__file__,'--score',str(path)])
            dest.write_bytes(data)
        row=out[branch]=json.loads(dest.read_bytes())
        assert row['sha256']==sha256(s.encode()).hexdigest()
        print(branch,row['bytes'],[panel['passed'] for panel in row['panels'].values()],file=sys.stderr,flush=True)
    for branch,row in out.items():
        for key,panel in row['panels'].items():
            before=out['base']['panels'][key]
            assert before['n']==panel['n']
            if branch!='base':
                misses=panel.pop('misses')
                panel['lost']=sorted(set(misses)-set(before['misses']))
                panel['gained']=len(set(before['misses'])-set(misses))
    print(json.dumps(out,indent=2))


if __name__=='__main__':
    assert __debug__
    if sys.argv[1]=='--score':
        with redirect_stdout(io.StringIO()):
            data=scores(Path(sys.argv[2]).resolve())
        print(json.dumps(data))
    else:
        main(*[Path(p).resolve() for p in sys.argv[1:]])
