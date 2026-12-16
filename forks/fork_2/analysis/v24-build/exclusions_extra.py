"""Diagnose explicit exclusions and missing bindings against the same candidate source."""
from pathlib import Path
import runpy,sys,json
lib=runpy.run_path('forks/fork_2/checks/v22_cart_review_repair.py')
a,b=lib['A'],lib['B']
agent=lib['fixture']['load'](str(Path(sys.argv[1]).resolve()))
mk=lib['checks']['make_episode']
for (text, facts), expected in zip([
('Nothing in indigo.',{'tone':'indigo','weave':'cotton'}),
('Nothing in deep blue.',{'tone':'deep blue','weave':'cotton'}),
('Not in deep-blue.',{'tone':'deep-blue','weave':'cotton'}),
('Nothing in indigo.',{'tone':'indigo','trim':'indigo'}),
('Nothing in indigo.',{'tone':'blue','weave':'cotton'}),
('Anything but deep-blue.',{'tone':'deep-blue','weave':'cotton'}),
('No orange, please.',{'tone':'orange','shade':'orange'}),
('Anything but orange.',{'tone':'orange','shade':'plum'}),
('Anything but orange.',{'tone':'orange red','shade':'plum'}),
('Nothing in indigo.',{'tone':'red','trim':'plum'}),
], [True, True, True, True, False, True, True, True, False, False], strict=True):
 row=lib['garment'](a,100,attributes=facts)
 ep,store,prompts=mk(*agent,[row],[('scarf','Scarves',1,[])],[(a,1)],{'ok':True})
 ep.request='Buy one scarf.'
 ep.note_exclusions(text)
 ep.check_cart()
 held=bool(ep.purchase_hold())
 ep.bare_finish()
 print(json.dumps(dict(text=text,facts=facts,told=ep.items[0].told,held=held,end=store.ended)))
 assert held is expected and store.ended == (('declined', {}) if expected else ('bought', {a:1})), text
