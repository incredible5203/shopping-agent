"""Price conditions on property replies, their units and fallback eligibility."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core23 import *
import cases17,prices22,conditional21
from ablate21 import study

def apply(code,arm='selected'):
    marker="        phrase = re.fullmatch(r'(?:(?:please|only|exactly)"
    assert code.count(marker)==1
    rule=r"""        cost=re.fullmatch(r'([a-z][a-z-]+(?: [a-z][a-z-]+)??) (?:only )?if (under|below|at most|up to|less than) (\d{1,8}(?:\.\d{1,2})?) ((?:us )?cents|[a-z]{3})',raw)
        if cost and re.search(r'\bspend at most \d+(?:\.\d+)? us cents\b',self.request,re.I) and cost[4] in ('usd','us cents','cents') and str(self.brief.get('budget_unit')).casefold()=='us cents' and len(self.items)==1 and self.items[0].qty==1:
            row=self.rows.get(ident) or {}
            p=row.get(self.price_key)
            limit=round(float(cost[3])*100,2) if cost[4]=='usd' else float(cost[3])
            if type(p) not in (int,float) or not 0<=p or str(row.get('currency','us cents')).casefold()!='us cents' or p>limit or p==limit and cost[2] not in ('at most','up to'):
                return False
            if not set(cost[1].split()) & bad:
                return actual==cost[1]
"""
    if arm=='digits':rule=rule.replace("round(float(cost[3])*100,2) if cost[4]=='usd' else ",'')
    elif arm=='strict':rule=rule.replace(" and cost[2] not in ('at most','up to')",'')
    elif arm=='veto':rule=rule[:rule.index("            if not set(")].replace('if type(p) not in','if ident and (type(p) not in').replace("('at most','up to'):","('at most','up to')):")
    elif arm=='parsed':rule=rule.replace('return actual==cost[1]','return reading==actual')
    elif arm=='bound':rule=rule.replace('return actual==cost[1]','return reading in (cost[1],raw) and actual==cost[1]')
    elif arm=='literal':rule=rule.replace('(?: [a-z][a-z-]+)??','')
    elif arm=='single':rule=rule.replace('not set(cost[1].split()) & bad:', 'not set(cost[1].split()) & bad and reading in (cost[1],raw):')
    else:assert arm=='selected'
    # Keep the original same-unit refusal for all other currencies and formats.
    return code.replace(marker,rule+marker)

CASES={
    'usd-equal':('Aqua if under 0.06 USD.','aqua',[]),
    'usd-just':('Aqua if below 0.07 USD.','aqua',[1]),
    'usd-higher':('Aqua if below 1 USD.','aqua',[1]),
    'usd-two':('Rose if at most 0.07 USD.','rose',[2]),
    'usd-deny':('Rose if at most 0.06 USD.','rose',[]),
    'fraction':('Rose if less than 7.01 cents.','rose',[2]),
    'exact':('Aqua if up to 6 cents.','aqua',[1]),
    'narrow':('Aqua only if under 6 cents.','aqua',[]),
    'low':('Aqua if less than 5 US cents.','aqua',[]),
    'high':('Rose if under 9 US cents.','rose',[2]),
    'bound':('Rose if at most 7 US cents.','rose',[2]),
    'strict':('Rose if below 7 US cents.','rose',[]),
    'lower':('Rose if under 0.06 usd.','rose',[]),
    'stock':('Rose if in stock.','rose',[2]),
    'answer':('Aqua.','aqua',[1]),
    'retracted':('Aqua if below 4 cents, otherwise aqua is fine.','aqua',[1]),
    'free':('Aqua if free.','aqua',[]),
    'two-words':('Dark aqua if under 4 cents.','aqua',[]),
    'pair-right':('Dark aqua if under 7 cents.','aqua',[1]),
    'pair-higher':('Dark aqua if up to 5 cents.','dark aqua',[]),
    'polite':('Please aqua if under 8 cents.','aqua',[1]),
    'two-colours':('Aqua or rose if below 9 cents.','aqua',[1,2]),
    'wrong-negative':('Not aqua if below 9 cents.','rose',[2]),
    'misreading':('Rose if at most 8 cents.','aqua',[2]),
    'absent':('Red if under 9 cents.','aqua',[]),
    'unchanged':('Aqua if under 7 cents.','aqua if under 7 cents',[1]),
    'denied':('Rose if up to 7 cents.','rose',[]),
}

def run(code):
    a=ex.load(code)
    data={}
    for brand in ('Y','Harbour Lane'):
        for duty in (0,1):
            for name,(raw,parsed,eligible) in CASES.items():
                if name=='denied' and not duty:continue
                key=f'{brand}/{name}/{duty}'
                data[key]=cases17.episode(a,name,(raw,'dark aqua' if name.startswith('pair-') else 'aqua','rose',parsed,eligible),brand,duty=bool(duty))
            for change in ('conflict','stock','shelf','expensive','mixed','other','alias','cheap'):
                wanted=[2] if change in ('alias','cheap') else []
                data[f'{brand}/inventory-{change}/{duty}']=cases17.episode(a,'panel',
                   ('Rose if below 0.08 USD.','aqua','rose','rose',wanted),brand,duty=bool(duty),change=change)
    return normalize(data)

def controls(code):
    return {'fresh':run(code),'prices':prices22.run(code),'condition':prices22.rescore(conditional21.run(code))}

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    results={}
    rows={}
    for arm in ('v22','selected','digits','strict','veto','parsed','bound','literal','single'):
        code=source() if arm=='v22' else apply(room(),arm)
        rows[arm]=controls(code)
        report={k:study(rows['v22'][k],d) for k,d in rows[arm].items()}
        results[arm]=dict(sha256=sha(code.encode()),bytes=len(code.encode()),groups=report)
        for k,r in report.items():print(arm,k,r['after']['results'],'loss',r['loss'],'new_bad',r['new_bad'],flush=True)
    for k,d in results['selected']['groups'].items():assert not d['loss'] and not d['new_bad'],k
    if '--pilot' not in sys.argv:
        check('money23.json',results,'--record' in sys.argv)
        check('money23.json.xz',rows,'--record' in sys.argv)
