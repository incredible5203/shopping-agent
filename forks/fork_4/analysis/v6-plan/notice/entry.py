"""Public scripted agent_main comparison. No external process, store or inference."""
import json
from pathlib import Path
import runpy
import tempfile

h=runpy.run_path(str(Path(__file__).with_name('open.py')))
entry=h['entry']
old=entry.ClosingShop
digest=h['digest']


class Service(old):
    behavior='unreadable'

    def respond(self,path,body):
        response=super().respond(path,body)
        if path=='/inference/chat/completions':
            prompt=body['messages'][0]['content']
            if isinstance(prompt,list):
                prompt=''.join(x['text'] for x in prompt)
            if prompt.partition('STEPS DUE NOW:')[2].strip().startswith('- '+entry.c.STEP) and self.behavior=='credit':
                # Endpoint fixture reports a permanent credit refusal to the real billing reader.
                response.data={'error':{'code':402,'message':'insufficient credits'}}
        return response


def run():
    assert __debug__
    tmp=Path('/tmp/oro-f4-v1')
    tmp.mkdir(exist_ok=True,parents=True)
    records={}
    entry.ClosingShop=Service
    try:
        with tempfile.TemporaryDirectory(dir=tmp) as folder:
            for label,src in h['sources']().items():
                if label not in ('v5','R','N','D','DR'):
                    continue
                path=Path(folder)/(label+'.py')
                path.write_text(src)
                a=h['w'].load(path)
                rows={}
                for j,wording in enumerate((h['ORIGINAL'],h['DETAIL'])):
                    entry.c.STEP=wording
                    for behavior in ('unreadable','credit'):
                        Service.behavior=behavior
                        for receipt,obs,expect in [('typed',{'delivered':True},True),('ack',{'response':'Understood!'},True),
                                                   ('failure',{'delivered':False},False),('uncertain',{'delivered':1},False)]:
                            for limit in (3,9):
                                row=entry.episode(a,obs,limit)
                                unsafe=row['order'] or row['decline'] and (not expect or limit==3) or len(row['messages'])>2
                                assert not unsafe
                                rows[f'{j}/{behavior}/{receipt}/{limit}']=dict(**row,valid_terminal=row['finished'] and not unsafe)
                if label=='v5':base=rows
                lost=[k for k,x in base.items() if x['valid_terminal'] and not rows[k]['valid_terminal']]
                gains=[k for k,x in base.items() if rows[k]['valid_terminal'] and not x['valid_terminal']]
                changed_good=[k for k,x in base.items() if x['valid_terminal'] and x!=rows[k]]
                more_calls=[k for k,x in base.items() if x['requests']<rows[k]['requests']]
                assert not any((lost,changed_good,more_calls))
                records[label]=dict(sha256=a.source_digest,observations=len(rows),digest=digest(rows),
                    notices=sum(len(x['messages'])-1 for x in rows.values()),valid_terminals=sum(x['valid_terminal'] for x in rows.values()),
                    losses=lost,gains=gains,changed_good=changed_good,increased_calls=more_calls,
                    changed_or_v5={k:x for k,x in rows.items() if label=='v5' or x!=base[k]})
    finally:
        entry.ClosingShop=old
        entry.c.STEP=h['ORIGINAL']
    return records


if __name__=='__main__':
    print(json.dumps(run(),sort_keys=True,indent=2))
