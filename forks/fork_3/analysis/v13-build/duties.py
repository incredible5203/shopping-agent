"""Public stock-after-approval counterfactual. No change to either checked source."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import sys
import tempfile

ROOT=Path(__file__).resolve().parent
reader=runpy.run_path(str(ROOT/'independent/legacy_probes.py'))


def run(source):
    assert __debug__ and reader['digest'](source)==reader['PIN']
    assert all(reader['digest'](k)==v for k,v in reader['FIXTURE_PINS'].items())
    assert reader['digest'](reader['PROBES']/reader['APPROVAL'])==reader['PINS'][reader['APPROVAL']]
    program,_=reader['declarations'](reader['APPROVAL'])
    parent=source.read_text()
    original="for k, p in enumerate(steps) if re.search(APPROVAL_STEP, p['step'], re.I)"
    alternative=original.replace('if re.search',"if p['messages']>0 and re.search")
    assert parent.count(original)==1
    results={}
    with tempfile.TemporaryDirectory() as work:
        trial=Path(work)/'agent.py'
        trial.write_text(parent.replace(original,alternative))
        for label,path in [('pin',source),('message_only',trial)]:
            results[label]={}
            for case,update in [('available',{}),('wrong listing',dict(sku='other')),('unavailable',dict(available=False))]:
                for key in ('src.agent.proxy_client','src.agent','src'):
                    sys.modules.pop(key,None)
                sys.argv=[str(reader['FIXTURE']),str(path)]
                f=runpy.run_path(str(reader['FIXTURE']),run_name='fixture')
                proxy=f['proxy']
                result=proxy.Result
                def visible(payload,*args,**kwargs):
                    obs=payload.get('observation') if isinstance(payload,dict) else None
                    if isinstance(obs,dict) and 'available' in obs:
                        obs.update(update)
                    return result(payload,*args,**kwargs)
                proxy.Result=visible
                row=reader['observation'](program['run'],f,[program['YES']],True)
                assert len(row['stock_responses'])==1 and all(row['stock_responses'][0][k]==v for k,v in update.items())
                results[label][case]=dict(terminal=row['end'],actions=row['actions'],observed=row['stock_responses'])
        trial_hash=sha256(trial.read_bytes()).hexdigest()
    assert reader['digest'](source)==reader['PIN']
    return dict(candidate=reader['PIN'],alternative=trial_hash,results=results)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),indent=2))
