"""Recreate independent and combined disposable controls from the committed plan."""
from pathlib import Path
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / "v27-plan"
BASE = HERE.parents[1] / "agent_v26.py"
S = runpy.run_path(str(PLAN / "space-Codex.py"))
P, U, Q = [runpy.run_path(str(HERE / (n+"-Codex.py")))["candidate"]
           for n in ("permission", "units", "questions")]


def payment(source):
    p = runpy.run_path(str(HERE / "permission-Codex.py"))
    return p["transaction"](source).replace("def stop_order(self,edit=False):", "def stop_order(self):").replace(
        "elif not edit and re.fullmatch(", "elif re.fullmatch(")


def revised(source):
    # Withdrawal of this extra veto returns control to all existing checks.
    # A preference or a bare yes to an unrelated question cannot clear it.
    a = "                elif re.fullmatch(r'actually,? (?:please )?(?:place the order|check out) now',t):\n"
    b = r'''                elif hold and (re.fullmatch(r'(?:(?:actually|this time|now|yes),? )?(?:(?:please|you may) )?(?:place (?:the|my) order|check ?out|buy (?:it|them))(?: now)?',t)
                        or len(self.items)==1 and _words(t)==_words('buy the '+self.items[0].name+' now')):
'''
    original = payment(source)
    assert original.count(a)==1
    return original.replace(a,b)


def quoted(source):
    a = r'"[^"]*"|“[^”]*”|(?<!\w)\x27[^\x27]*\x27(?!\w)'
    b = r'"[^"]*"|„[^“]*“|“[^”]*”|«[^»]*»|‹[^›]*›|「[^」]*」|『[^』]*』|\x60[^\x60]*\x60|‘(?:[^’]|’(?=\w))*’|(?<!\w)\x27(?:[^\x27]|\x27(?=\w))*\x27(?!\w)'
    original = revised(source)
    assert original.count(a)==1
    return original.replace(a,b)


def lower(source):
    # Compare like dimensions. Never promote a previously unproven listing.
    supported = U(source)
    grant = "                if not self.process and not self.excluded_terms:\n                    return True\n"
    assert supported.count(grant) == 1
    return supported.replace(grant, "").replace("want[3]!=have[3] or scaled", "want[3]==have[3] and scaled")


END = r'''        if len(self.items)==len(lines)==1 and self.short_range(next(iter(lines))):
            return 'Insufficient measurement range'
'''
SHORT = r'''    def short_range(self,ident):
        unit = r'(?:±|\+\s*/\s*-)\s*([0-9]{1,9}(?:\.[0-9]{1,9})?)\s*([µmkM]?)(V|A|W|Pa|Hz|N|J|T|F|m|s)'
        def scaled(m):
            whole, _, part = m[1].partition('.')
            scale = {'µ':1,'m':1000,'':10**6,'k':10**9,'M':10**12}
            return int(whole+part.ljust(9,'0')) * scale[m[2]]
        for _,need in self.needs_now():
            prop, _, value = need.partition(':')
            want = re.fullmatch(r'(?i:up to)\s*'+unit, value.strip())
            if want and need not in self.ref_values:
                pairs = self.prop_pairs(ident,prop.strip(),True)
                have = len(pairs)==1 and re.fullmatch(unit,pairs[0][1].strip())
                if have and want[3]==have[3] and scaled(have)<scaled(want):
                    return True
        return False

'''


def last(source):
    a = "    def purchase_hold(self):\n"
    b = "        return self.purchase_duty_hold()\n"
    assert source.count(a)==source.count(b)==1
    return source.replace(a,SHORT+a).replace(b,END+b)


def make(old, work):
    pins = json.loads((PLAN / "space-Codex.json").read_bytes())
    frozen = BASE.read_text()
    assert S["snapshot"](frozen) == pins["control"]
    assert all((BASE.parent / k).read_bytes() == frozen.encode() for k in ("agent.py", "dist/agent.py"))
    prior = (old / "selected.py").read_text()
    assert S["snapshot"](prior) == pins["arms"]["selected"]
    kinds = S["GUARDS"]["shapes"]
    kinds.clear()
    kinds["_is_dict"] = "dict"
    reserve, sites = S["extract"](prior, "shapes")
    assert P(U(prior)) == U(P(prior))
    assert S["extract"](P(U(prior)), "shapes")[0] == U(P(reserve))
    joint = P(U(reserve))
    assert Q(joint) == P(U(Q(reserve)))
    sources = dict(prior=prior, permission=P(prior), units=U(prior), questions=Q(prior),
                   reserve=reserve, both=P(U(prior)), joint=joint, stress=Q(joint))
    final = payment(lower(reserve))
    sources.update(payment=payment(prior), lower=lower(prior), final=final,
                   with_question=Q(final))
    assert final == lower(payment(reserve)) == S["extract"](payment(lower(prior)), "shapes")[0]
    assert Q(final) == payment(lower(Q(reserve)))
    assert len(final.encode()) < 900000
    selected = last(payment(reserve))
    sources.update(last=last(prior), selected=selected, also_question=Q(selected))
    assert selected == payment(last(reserve)) == S["extract"](last(payment(prior)), "shapes")[0]
    assert len(selected.encode()) < 900000
    guarded = last(revised(reserve))
    sources.update(revised=revised(prior), guarded=guarded)
    assert guarded == revised(last(reserve)) == S["extract"](last(revised(prior)), "shapes")[0]
    assert len(guarded.encode()) < 900000
    corrected = last(quoted(reserve))
    sources.update(quoted_only=quoted(prior), quoted=corrected)
    assert corrected == quoted(last(reserve)) == S["extract"](last(quoted(prior)), "shapes")[0]
    assert len(corrected.encode()) < 900000
    work.mkdir(parents=True, exist_ok=False)
    for name, text in sources.items():
        compile(text, name, "exec")
        (work / (name+".py")).write_text(text)
    return dict(control=pins["control"], extraction=sites, order_independent=True,
                arms={k:S["snapshot"](v) for k,v in sources.items()})


if __name__ == "__main__":
    print(json.dumps(make(*map(Path,sys.argv[1:])), indent=2))
