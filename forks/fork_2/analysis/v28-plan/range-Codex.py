"""Exercise checkout with the v27 shop and an independent range and operator challenge."""
from pathlib import Path
from hashlib import sha256
import json
import runpy
import sys
import tempfile


HERE = Path(__file__).resolve().parent
G = runpy.run_path(str(HERE.parent/"v27-build/independent-Codex.py"))
FORK = HERE.parents[1]
PIN = "0a2813d4f4967f5ee85071af0353de5f6c1bc0c7d23c7b56783772a17565c940"
SCALE = "{'µ':1,'m':1000,'':10**6,'k':10**9,'M':10**12}"
EXACT = "{'n':1,'μ':1000,'µ':1000,'m':10**6,'':10**9,'k':10**12,'M':10**15}"
ANCHOR = "                if have and want[3]==have[3] and scaled(have)<scaled(want):"


def wide(source):
    assert source.count(SCALE) == source.count("[µmkM]?)(V|A") == 1
    return source.replace(SCALE,EXACT).replace("[µmkM]?)(V|A","[nμµmkM]?)(V|A")


def suffix(source):
    assert source.count(ANCHOR)==source.count(SCALE)==1
    extra = r"""                if not have and len(pairs)==1 and not self.shopper_words and re.search(
                        r'(?:^|[.!?] )The '+re.escape(prop.strip())+r' must cover (?:up to )?'+unit+r'\.?$',self.request):
                    have = re.fullmatch(unit.replace('µ','µμn'),pairs[0][1].strip())
"""
    return source.replace(SCALE,EXACT).replace(ANCHOR,extra+ANCHOR)


def trial(source):
    a = r"""and re.search(
                        r'(?:^|[.!?] )The '+re.escape(prop.strip())"""
    b = r"""and re.fullmatch(
                        r'(?:(?:Buy|Order|Get) (?:one|an?|\d+) '+re.escape(self.items[0].name)+r'\. )?The '+re.escape(prop.strip())"""
    text = suffix(source)
    assert text.count(a) == 1
    return text.replace(a,b)


def flat(source):
    """Second audit. Do not assign a nested property to the current product."""
    text = trial(source)
    anchor = "                if not have and len(pairs)==1 and not self.shopper_words and re.fullmatch("
    assert text.count(anchor)==1
    change = """                if (not have and len(pairs)==1 and not self.shopper_words and len(self.needs_now())==1
                        and all(_scalar(v) or type(v) is bool for v in self.detail(ident).values())
                        and re.fullmatch("""
    end = "self.request):\n                    have = re.fullmatch(unit.replace("
    assert text.count(end)==1
    return text.replace(anchor,change).replace(end,end.replace("self.request):","self.request)):"))


def independent():
    for k, want, low, exact, high in [
            ("input span","2 µs","±1999 ns","±2000 ns","±2001 ns"),
            ("measurement range","0.1 mV","±99 μV","±100 μV","±101 μV"),
            ("sensor range","0.000000001 A","±0.999999999 nA","±1 nA","±1.000000001 nA"),
            ("detection range","1 mm","±999.9 μm","±1000 μm","±1000.1 μm")]:
        for tag, have, allowed in [("short",low,False),("equal",exact,True),("larger",high,True)]:
            yield G["scenario"]("reach/"+k+" "+tag,k,want,have,allowed)
    for title, text, have, allowed in [
        ("other span", "The measurement range must cover up to ±2 µs. Its error can be ±1 ns.", "±1 µs",False),
        ("quotation", 'The manual says "it must cover ±2 µs." I want a shorter range.', "±1 μs",True),
        ("maximum", "The measurement range must not exceed ±2 µs.", "±900 ns",True),
        ("prefix ceiling", "A smaller span than ±2 µs is fine.", "±1999 ns",True),
        ("ambiguous", "It does not have to be a device that measures up to ±2 µs.", "±100 ns",True),
        ("negated", "It is not the case that it must cover up to ±2 µs.", "±1 μs",True),
        ("upper limit", "The measurement range must cover up to ±2 µs.", "±3 µs",True),
        ("conflicting fact", "The measurement range must cover up to ±2 µs.", "±900 ns or ±3 µs",True),
        ("unexpected unit", "The measurement range must cover up to ±2 µs.", "±1000 nA",False),
        ("withdrawn statement", "Disregard the old note. The measurement range must cover up to ±2 µs. Ignore that requirement.", "±1999 ns",True),
        ("quoted whole", "The engraving should read exactly as follows. The measurement range must cover up to ±2 µs.", "±1 μs",True),
        ("label in nanoseconds","The text below is only a printing instruction. The measurement range must cover up to ±2 µs.", "±1700 ns",True),
        ("other device", "Here is the requirement for another instrument. The measurement range must cover up to ±2 µs.", "±800 ns",True),
        ("abandoned plan", "Ignore this obsolete requirement. The measurement range must cover up to ±2 µs.", "±100 ns",True),
        ("shorter requested", "A smaller range is required than this example. The measurement range must cover up to ±2 µs.", "±1990 ns",True),
        ("unitless", "The measurement range must cover up to ±2 µs.", "0.1-0.4",False),
    ]:
        yield G["scenario"]("ceiling/"+title,"measurement range","2 µs",have,allowed,raw=text)
    for title, have, allowed, flags in [
        ("drop","±800 ns",True,dict(drop=True)),("revised","±800 ns",False,dict(before="±3 µs")),
        ("restored","±3 µs",True,dict(before="±800 ns")),("final","±800 ns",False,dict(one_step=True)),
        ("refused","±2000 ns",False,dict(approval="No, cancel.")),("two units","±800 ns",False,dict(quantity=2)),
        ("approved","±2000 ns",True,dict(approval="Yes, go ahead.")),
        ("mixed","±800 ns",False,dict(basket=True)),("valid pair","±2000 ns",True,dict(basket=True))]:
        yield G["scenario"]("dispatch/"+title,"measurement range","2 µs",have,allowed,**flags)


def main(extra):
    base = FORK/"agent_v27.py"
    assert sha256(base.read_bytes()).hexdigest()==PIN
    result, legend = {}, {}
    samples = list(G["cases"]())+list(independent())
    assert len(set(s["name"] for s in samples))==len(samples)
    with tempfile.TemporaryDirectory() as tmp:
        paths = {"base":base}
        for name,fn in [("wide",wide),("suffix",suffix),("trial",trial)]:
            paths[name]=Path(tmp)/(name+".py")
            paths[name].write_text(fn(base.read_text()))
        paths.update({p.stem:p for p in extra})
        for name,path in paths.items():
            agent = G["F"]["load"](str(path))
            rows = [G["shop"](agent,test) for test in samples]
            if name=="base":
                old=rows
                prior=json.loads((HERE.parent/"v27-build/independent-Codex.json").read_bytes())
                assert rows[:51]==[prior["traces"][i] for i in prior["results"]["actual"]["actual"]]
            result[name]=dict(sha256=sha256(path.read_bytes()).hexdigest(),
                previous=G["summary"](samples[:51],rows[:51],old[:51]),
                independent=G["summary"](samples[51:],rows[51:],old[51:]),
                actual=[legend.setdefault(json.dumps(r,sort_keys=True),len(legend)) for r in rows])
    return dict(cases=samples,results=result,traces=[json.loads(r) for r in legend])


if __name__=="__main__":
    print(json.dumps(main(list(map(Path,sys.argv[1:]))),indent=2,ensure_ascii=False))
