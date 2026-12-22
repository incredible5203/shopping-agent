"""Replay opening and quote controls on the frozen code, factoring only and the combined proposal."""
from pathlib import Path
import runpy,sys,json
K=Path(__file__).resolve().parent
P=K.parent/'v113-plan'
def main(q,out):
    for name in ('baskets','partial','pricing'):
        source=P/(name+'-Codex.py')
        env=dict(__file__=str(source),__name__='panel')
        script=source.read_text().replace("('base','stop','pause','read','bounded','both','selected','check','compact')","('base','factored','selected')").replace("('base','bounded','selected','strict')","('base','factored','selected')").replace('meta=build(q)','meta=json.loads((q/"meta.json").read_bytes())["selected"]')
        exec(compile(script,str(source),'exec'),env)
        env['main'](q,out)
    runpy.run_path(str(K.parent/'v113-build/order-Codex.py'),run_name='__main__')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
