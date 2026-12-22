"""Trace first-loop affordability in matched high and low tariff entry visits."""
from pathlib import Path
import runpy,sys,inspect,json,zipfile
K=Path(__file__).resolve().parent
W=runpy.run_path(str(K/'watch-Codex.py'))
A,N=W['A'],W['N']
U=W['W'];R,E=U['R'],U['E']
def main(q,z):
    actual=R['accounting']()
    text=inspect.getsource(U['run']).replace("R['X']['run'](pair,case,'live')","actual(pair,case,'live')")
    text=text.replace('agent_main run read_tools','agent_main turns think call_guess fits note_usage account end_episode code_pass msgs_free run read_tools')
    text=text.replace('msg_limit msg_used','starved cost loop_calls calls loop_paid in_rate out_seen msg_limit msg_used')
    text=text.replace("if name in ('note_reply',","if name in ('fits','think','call_guess','note_reply',")
    text=text.replace("if event=='line'and name not in (","if event=='line'and name not in ('fits','think','call_guess',")
    text=text.replace("keys='ask tp","keys='guess rate out kind model asked refused ask tp")
    env=dict(U,actual=actual)
    exec(compile(text,'cost-observation','exec'),env)
    paths={}
    with zipfile.ZipFile(N['archive'])as archive:
        for panel in ('tariffs','validation'):
            d=N['rows'](archive,'final/'+panel)
            targets=d['rows']['base']|d['rows']['combined']
            keys=[k for k in sorted(targets)if targets[k]['errors']]
            for key in (keys[0],keys[-1]):
                for rate in ('0.005','0.00015'):
                    k=key.rsplit('/',1)[0]+'/'+rate
                    c=d['inputs'][k]
                    pair=R['load'](q,'base')
                    w,lines=env['run'](pair,c)
                    assert w==targets[k]==json.loads(E['pack'](actual(pair,c,'live')))
                    paths[panel+'/'+k]=dict(case=c,observed=w,lines=lines)
                    print(panel,k,w['errors'],[(v[0],v[2],v[5][:45])for v in lines if v[1]=='return'and v[0]in ('call_guess','fits')][:8])
    assert len(paths)==8
    E['save'](z,'cost',paths,dict(n=len(paths),program=json.loads((q/'meta.json').read_bytes())['base']))
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
