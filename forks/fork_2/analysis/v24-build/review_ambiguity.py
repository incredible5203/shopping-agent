"""Compound evidence, title identity and shopper exclusion diagnosis, no external calls."""
import runpy,sys,json
from pathlib import Path
lib=runpy.run_path("forks/fork_2/checks/v22_cart_review_repair.py")
a,b=lib['A'],lib['B']
agent=lib['fixture']['load'](str(Path(sys.argv[1]).resolve()))
mk=lib['checks']['make_episode']
for (key, values, need), reject in zip([
 ('two supplied',{'pack type':'two', 'packaging type':'cans'},'pack type: one bottle or one can, not a multipack'),
 ('opaque count',{'pack type':'four-pack','packaging type':'bottle'},'pack type: one bottle or one can, not a multipack'),
 ('wrong property',{'pack type':'six','product type':'bottle'},'pack type: one bottle or one can, not a multipack'),
 ('exclusion in secondary',{'pack type':'single','packaging type':'bottle'},'pack type: one bottle or one can, not a bottle'),
 ('contradictory secondary',{'pack type':'single','packaging type':'cans','packaging_type':'bottles'},'pack type: one jar or one can, not a multipack'),
 ('exact contradiction',{'pack type':'blue','pack_type':'red','material':'plastic'},'pack type: blue'),
 ('two colors',{'color':'blue','color_':'red','material':'plastic'},'color: blue'),
 ('same line different domains',{'stripe finish':'fine','interior finish':'gold'},'stripe finish: fine red or fine gold'),
 ('positive ordinary',{'pack type':'single','packaging type':'cans'},'pack type: one bottle or one can, not a multipack'),
 ('positive named secondary',{'pack type':'single','packaging type':'cans','packaging_type':'cans'},'pack type: one bottle or one can, not a multipack')], [True]*8 + [False]*2, strict=True):
 row=dict(lib['listing'](a,'Juices',100,values),title='Fruit juice')
 ep,store,prompts=mk(*agent,[row],[('juice','Juices',1,[need])],[(a,1)],{'ok':True})
 ep.request='Buy juice with '+need+'.'
 state=ep.review_requirement(a,1,need,{a:1},True)
 ep.check_cart(); held=bool(ep.purchase_hold()); ep.bare_finish()
 print(json.dumps(dict(case=key,state=state['state'],held=held,order=store.ended)))
 assert held is reject and store.ended == (('declined', {}) if reject else ('bought', {a:1})), key

for (key, title, attrs), expected in zip([
 ('accessory label','Blue wool belt buckle',{'product class':'buckle'}),
 ('accessory app','Blue wool belt buckle',{'accessory':'buckle'}),
 ('accessory field title','Blue wool belt cover',{'form':'cover'}),
 ('accessory dynamic','Replacement buckle for belt size medium',{}),
 ('accessory postfix','Blue wool belt stand size medium',{}),
 ('normal postfix','Blue belt in medium',{}),
 ('valid pair','Blue belt size medium',{}),
 ('multi suffix','Wool belt blue medium',{})], [False]*5 + [True, True, None], strict=True):
 rows=[lib['garment'](a,100,category='Belts',title='Wool belt'),lib['garment'](b,75,category='Belts',title=title,attributes={**lib['FACTS'],**attrs})]
 ep,store,prompts=mk(*agent,rows,[('belt','Belts',1,['material: wool'])],[(a,1)],lib['CLAIM'])
 ep.items[0].pick=ep.brief['pick']='cheapest'
 ep.request='Buy the cheapest belt.'
 kind=ep.review_kind(b,1)
 visible=ep.review_visible(b,1,1,True)
 ep.check_cart()
 held=bool(ep.purchase_hold());ep.bare_finish()
 print(json.dumps(dict(case=key,kind=kind,visible=visible,held=held,order=store.ended)))
 # A title with several trailing descriptors is diagnostic only.
 if expected is not None:
    assert visible is expected and held is expected, key
    assert store.ended == (('declined', {}) if held else ('bought', {a:1})), key
