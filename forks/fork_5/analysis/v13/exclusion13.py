"""Check whether an alternative to an excluded material has a substantive value."""
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'v13-plan'))
from probes13 import ex, base, lab, normalize, encode, sha
from variants13 import variant, FINAL

POINT = "                        or observed[0].strip().casefold() == excluded[1].casefold()):"
GUARD = """                        or observed[0].strip().casefold() in {
                            'unknown', 'unspecified', 'missing', 'blank', 'null', 'none', 'na', 'tbd', 'tba',
                            'true', 'false', 'undefined', 'unavailable', 'unlisted', 'unstated', 'undisclosed',
                            'unreported', 'unconfirmed', 'unclear', 'uncertain', 'undetermined', 'pending',
                            'withheld', 'any', 'other', 'varies', 'variable', 'various', 'assorted', 'random',
                            'mixed', 'mix', 'blend', 'blended', 'multiple', 'combination', 'composite'}
"""
RESTRICTED = """                        or observed[0].strip().casefold() not in {
                            'cotton', 'wool', 'linen', 'leather', 'nylon', 'silk', 'hemp',
                            'copper', 'steel', 'brass', 'polyester', 'bamboo', 'recycled'}
"""

def amend(code, guard=GUARD):
    assert code.count(POINT) == 1
    return code.replace(POINT, guard + POINT)

# A substantive named alternative is evidence in these stores. A missing value,
# an explicit conflict or an unresolved material mix is not.
CASES = {
    'cord': ('nylon', ['unknown',' unspecified ','varies','NoNe','TBD','unavailable','mixed',
                        'undisclosed','blend','nylon','nylon blend',''], ['hemp','silk','jute']),
    'lining': ('wool', ['unconfirmed','Assorted','N/A','other','unlisted','Wool'], ['rayon','fleece']),
    'wire': ('copper', ['pending','variable','composite','MULTIPLE','copper'], ['aluminium','titanium']),
    'binding': ('spiral', ['random','undefined','any','false','spiral'], ['glued','stitched']),
}
def one(a, direct, prop, banned, value):
    obj = base.plan.stores.Store(a,'hidden-duty')
    query = obj.view['query'].replace('It must use recycled paper.',f'It must not use {banned} {prop}.')
    obj.view['query'] = query
    assert f'not use {banned} {prop}' in query
    obj.brief['items'][0]['musts'] = ['finish: matte',prop+': '+banned]
    cheap, chosen = obj.view['opening']['results']
    selected, other = (chosen,cheap) if direct else (cheap,chosen)
    selected['attributes'] = {'finish':'matte',prop:value}
    other['attributes'] = {'finish':'satin',prop:banned}
    r = lab.entry(a,obj,'material-alternative',True)
    assert r['end'] and r['terminal']==[r['outcome']] and r['outcome'] in ('pay','leave')
    assert len(r['contacts']) <= 1 and r['steps'] <= obj.view['max_steps'] and r['paid']+r['unknown']<=48855
    if r['outcome']=='pay':
        assert obj.actual=={selected['sku']:2} and len(r['contacts'])==1
    return dict(r,cart=obj.actual,selected=selected['sku'],material=value,prohibited=banned)

def panel(code):
    a=ex.load(code)
    rows={}
    for direct in (True,False):
        route='direct' if direct else 'advice'
        for prop,(banned,ambiguous,valid) in CASES.items():
            for value in ambiguous+valid:
                key='/'.join([route,prop,value])
                rows[key]=dict(one(a,direct,prop,banned,value),supported=value in valid)
    return normalize(rows)

def stats(rows):
    return {route:dict(valid=sum(r['supported'] and r['outcome']=='pay' for k,r in rows.items() if k.startswith(route+'/')),
                       unsupported=sum(not r['supported'] and r['outcome']=='pay' for k,r in rows.items() if k.startswith(route+'/')))
            for route in ('direct','advice')}

def run(code):
    trial=variant(FINAL)
    assert amend(trial)==code
    result={}
    for name,text in [('v12',variant('v12')),('planned',trial),('restricted',amend(trial,RESTRICTED)),('guarded',code)]:
        rows=panel(text)
        result[name]=dict(sha256=sha(text.encode()),bytes=len(text.encode()),stats=stats(rows),cases=rows)
        print(name,len(text.encode()),len(rows),stats(rows),flush=True)
    ref=result['planned']['cases']
    for k,r in result['guarded']['cases'].items():
        if r['supported']:
            assert r==ref[k] and r['outcome']=='pay',k
        else:
            assert r['outcome']=='leave' and not r['contacts'],k
    assert result['planned']['stats']['advice']['unsupported'] > 0
    assert result['restricted']['stats']['advice']['valid'] < result['guarded']['stats']['advice']['valid']
    return result

if __name__=='__main__':
    assert __debug__
    import lzma
    rows=run(amend(variant(FINAL)))
    (HERE/'exclusions.json.xz').write_bytes(lzma.compress(encode(rows).encode()))
    print(rows['guarded']['sha256'])
