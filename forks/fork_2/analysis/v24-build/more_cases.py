"""Additional choice regressions on candidate-only shopper and stock traces."""
import json
from pathlib import Path
import runpy
import sys
lib=runpy.run_path('forks/fork_2/checks/v23_choice.py')
fx=lib['F']
agent=fx['load'](str(Path(sys.argv[1]).resolve()))
blue,brown=lib['BLUE'],lib['BROWN']
out=[]
for answer,expected in [
    ('The second one, please.',blue),('The third one, please.',None),
    ('The last one or first one please',None),('Perhaps blue.',None),
    ('The sky is blue.',None),('I would like brown.',brown),
    ('Brown. Actually, cancel.',None)]:
    ep,store=lib['episode'](agent,[answer])
    ep.finish()
    expected=('bought',{expected:1}) if expected else ('declined',{})
    out.append(dict(reply=answer, expected=expected, observed=store.ended, ok=store.ended==expected))
for answer,ok in [('Any finish is fine.',True),('Glossy please.',False),('No.',False)]:
    ep,store=lib['episode'](agent,[answer],duties=('Ask which finish I prefer before choosing.',))
    ep.finish()
    expected=('bought',{brown:1}) if ok else ('declined',{})
    out.append(dict(reply=answer,expected=expected, observed=store.ended,ok=store.ended==expected and
                    len(store.messages)==1 and 'finish' in store.messages[0] and 'listed as' not in store.messages[0]))
for alternate,expected in [('Blue please.',blue),('Brown please.',brown),('Not blue.',None)]:
    ep,store=lib['episode'](agent,['Blue please.',alternate],limit=3)
    assert ep.offer_choices()
    ep.send([(1,'color','Any change to the color?')],floor=1)
    ep.finish()
    expected=('bought',{expected:1}) if expected else ('declined',{})
    out.append(dict(reply=alternate,expected=expected, observed=store.ended,ok=store.ended==expected))
for r in out: print(json.dumps(r))
assert all(r['ok'] for r in out)
