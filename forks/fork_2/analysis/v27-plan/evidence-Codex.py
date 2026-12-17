"""Disposable v27 basket evidence experiments from private/oro. Never calls a live store.

The strict arm needs the literal field, or a field the shopper explicitly names.
The exploratory arm additionally tests structural label agreement. No arm edits
eligibility, an item, the live catalogue, normal review, payment or a cart.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
FROZEN = FORK / "agent_v26.py"
R = runpy.run_path(str(HERE.parent / "v26-paid/impact-Codex.py"))
LIB, JUDGE, CELLS, DIGEST = R["LIB"], R["JUDGE"], R["CELLS"], R["digest"]
DATA = JUDGE.read(HERE.parent / "v26-paid/results-Codex.json")
PIN = R["DELTA"]["candidate"]

# This alternative reports literal evidence only. Key agreement cannot prove
# synonymy. The probe treats a disputed relation as an outstanding requirement.
NOTE = r'''        for i in ids:
            lines = {**held,i:1}
            if trial.assignments_fit(lines) and not trial.ruled_out(i,n) and not trial.spending_hold(lines):
                fact = trial.gap_fact(n,i)
                if fact:
                    return fact

    def gap_fact(self,n,i):
        failed = [need for owner,need in self.needs_now() if owner==n and not self.need_holds(i,need,True)]
        if len(failed)!=1:
            return
        need, = failed
        item = self.items[n-1]
        match = re.fullmatch(r'([a-z][a-z -]{1,28}): ([a-z]+(?:-[a-z]+)?)<MARK>',need.lower())
        if not match or need not in item.musts or item.told or item.dropped:
            return
        prop,value = match.groups()
        text = self.request.lower()
        phrase = value+' only'
        if len(re.findall(r'(?<![\w-])'+re.escape(phrase)+r'(?![\w-])',text))!=1:
            return
        if any(value in s.lower() or prop in s.lower() for s in self.shopper_words):
            return
        head,_,tail = text.partition(phrase)
        clause = re.split('[.!?]',head)[-1]
        left = ' '.join(re.split('[.!?]',head)[-2:])
        if (re.search(r'\b(?:no|not|never|avoid|except|unless|without|instead|but|or)\b',clause)
                or not re.fullmatch(r'(?:,\s*no [a-z-]+)*',re.split('[.!?]',tail)[0].strip())):
            return
        name = item.name.lower().split()
        if len(name)!=2 or name[0]!=value or not name[1].isalpha():
            return
        noun = name[1]
        if not ((item.shelf and item.shelf.lower() in clause) or ' '.join(name) in left):
            return
        facts = _fact_block(self.full[i]) or {}
        keys = {k.lower().replace('_',' '):str(v).strip().lower() for k,v in facts.items()}
        if len(keys)!=len(facts) or any(x in str(self.full[i]).lower() for x in re.findall(r'\bno ([a-z-]+)',re.split('[.!?]',tail)[0])):
            return
        exact = [k for k in keys if k==prop]
        if exact:
            key = prop
        else:
            <KEY>
        if (keys.get(key)!=value or any(v!=value and (key in k.split() or prop in k.split())
                for k,v in keys.items()) or not re.fullmatch('[a-z][a-z -]{1,28}',key)):
            return
        return f'Item {n}: {i} lists {key}={value}. Check {need} and all exclusions. Fit and permission unconfirmed. Cart unchanged.'

'''

SHAPE = r"""candidates = [k for k,v in keys.items() if v==value and k.isalpha()
                          and any(re.fullmatch(noun+'s? '+k+r'(?: ?[a-z]+)?',other) for other in keys if keys[other]==value)]
            if len(candidates)!=1:
                return
            key, = candidates"""

RAW = r"""candidates = [k for k in keys if keys[k]==value and re.fullmatch('[a-z][a-z -]{1,28}',k)
                          and re.search(r'\b'+re.escape(k)+r'\s*(?:is|:|=)\s*$',clause)]
            if len(candidates)!=1:
                return
            key, = candidates"""


def candidate(source: str, mode="both") -> str:
    """Apply to frozen v26 or an independently prepared cleanup control."""
    if mode == "frozen":
        return source
    anchor = "        trial = copy.copy(self)\n        trial.full = {**self.full,**dict(pairs)}\n"
    assert source.count(anchor) == 1
    text = source
    if "        trial.bindings = {}\n" not in source:
        text = source.replace(anchor, anchor.replace("        trial.full =", "        trial.bindings = {}\n        trial.full ="))
    if mode == "scratch":
        return text
    assert mode in ("marker", "label", "both", "raw", "unsafe")
    rule = {"marker": "return", "raw": RAW,
            "unsafe": "key = next((k for k,v in keys.items() if v==value),'')"}.get(mode, SHAPE)
    block = NOTE.replace("<MARK>", "" if mode == "label" else " only").replace("<KEY>", rule)
    pos = text.index("    def listed(self)", text.index("    def compare_gap(self)"))
    return text[:pos] + block + text[pos:]


def records(root, name):
    """Reuse the paid audit's exact input identities and native clocks."""
    folder = root / (name+"-v26-s0")
    for filename, pin in DATA["cells"][name]["v26"]["records_sha256"].items():
        assert LIB["digest"](folder / filename) == pin
    _, episodes = JUDGE.load_run(folder, PIN, CELLS[name][1])
    grouped = defaultdict(list)
    with (folder / "calls.jsonl").open() as stream:
        for record in map(json.loads, stream):
            grouped[record["episode"]].append(record)
    assert grouped.keys() == {e["episode"] for e in episodes}
    for episode in sorted(episodes, key=lambda e: e["task"]):
        disk = JUDGE.read(folder / "worlds" / ("X0-"+episode["task"]+".json"))
        yield episode, disk, grouped[episode["episode"]]


def branch(path, ep, disk, rows, clock, native, test):
    assert test["input_changed"] and not test["store_changed"]
    p = test["prefix"]
    n = test["matched"]
    assert native["states"][n] == test["end"] and p == test["end"]["actions"]
    intended, = test["preview"]
    assert intended["note"] and intended["before"]["actions"]+1 == p
    assert disk["canonical_calls"][p-1]["name"] == "contrast_products"
    assert intended["before"]["cart"] == test["end"]["cart"]
    assert intended["before"]["contacts"] == test["end"]["contacts"]
    # Independently confirm the body that was refused a recorded answer.
    checked = R["R"]["replay"](path, ep, disk, rows, clock, native_states=native["states"])
    before, after = rows[n]["request"], checked["request"]
    assert DIGEST(after) == test["unserved"] and DIGEST(before) == test["expected"]
    assert {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)} == {"messages"}
    assert tuple(R["notes"](after))[-1] == intended["note"]
    assert checked["summary"]["matched"] == n and checked["summary"]["store_prefix"] == p
    estimate = R["R"]["estimate"]
    return dict(stop_before=n+1, matched=n, shop_prefix=p, state=test["end"], trial_note=intended["note"],
                original_request_sha256=DIGEST(before), trial_request_sha256=DIGEST(after),
                tools_unchanged=True, original=estimate(checked["agent"], before), trial=estimate(checked["agent"], after),
                added_model_calls=0, added_store_calls=0, continuation="unmeasured")


def cell(args):
    pin, paths, name, root = args
    assert LIB["digest"](FROZEN) == pin
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    out = []
    for ep, disk, rows in records(root, name):
        for clock in (False, True):
            native = R["trace"](FROZEN, ep, disk, rows, clock)
            if native["exact"]:
                break
        assert native["exact"]
        row = dict(cell=name, task=ep["task"], correct=bool(ep["verdict"]["correct"]), provider=clock,
                   basket="+" in ep["task"], calls=len(rows), actions=len(disk["calls"]),
                   repeated=sum(c["name"]=="submit_purchase" for c in disk["canonical_calls"])>1)
        # On every history test both the disposable cache and the full treatment.
        # The remaining alternatives differ only after a real comparison.
        modes = list(paths) if native["attempts"] else ["scratch", "both"]
        row["arms"] = {}
        for mode in modes:
            path = paths[mode]
            test = R["trace"](path, ep, disk, rows, clock, native["states"])
            if test["exact"]:
                assert test["states"] == native["states"] and test["events"] == native["events"]
                row["arms"][mode] = dict(exact=True)
            else:
                row["arms"][mode] = dict(exact=False, **branch(path, ep, disk, rows, clock, native, test))
        if native["attempts"]:
            row["native_attempt"] = native["attempts"][0]
            row["recorded_end"] = disk["termination_code"]
            row["native_checks"] = native["thresholds"]
            row["subsequent_actions"] = [c["name"] for c in disk["canonical_calls"][row["native_attempt"]["before"]["actions"]+1:]]
        out.append(row)
    return out


def evaluate(paths):
    """Independent, invented field and wording tests of the local decision only."""
    from types import SimpleNamespace
    helper = runpy.run_path(str(LIB["HELPER"]))
    modules = {}
    for mode, path in paths.items():
        helper["PATHS"][25] = path
        modules[mode] = helper["module_for"](25)
    noun = "linen wrap"
    requirement = "fabric: linen only"
    direct = "I need a linen wrap. For its fabric I want linen only."
    source = "For a linen wrap the composition is linen only."
    literal = dict(fabric="linen", weight="light")
    same = dict(composition="linen", wraps_composition_type="linen")
    cases = [
        ("direct exact property", direct, literal, True),
        ("literal shopper field", source, same, True),
        ("duplicate product labels", direct, same, True),
        ("coincidental brand", direct, dict(brand="linen", wraps_brand_type="linen"), False),
        ("coincidental single field", direct, dict(brand="linen", size="small"), False),
        ("different subject", "I need a linen wrap. For the lampshade I want linen only.", literal, False),
        ("unrelated brand preference", "I need a linen wrap. My favorite brand is linen only.", dict(brand="linen", size="small"), False),
        ("contradictory description", direct, dict(fabric="linen", material="leather"), False),
        ("mixed scalar", direct, dict(fabric="linen or wool", material="wool"), False),
        ("barred combination", direct[:-1]+", no wool.", dict(fabric="linen", trim="wool"), False),
        ("explicit rejection", "For a linen wrap do not accept linen only.", literal, False),
        ("unqualified request", "I want a linen wrap with a natural weave.", literal, False),
        ("overlapping duties", direct, literal, False),
        ("shopper changes", direct, literal, False),
    ]
    outputs = []
    for label, request, facts, expected in cases:
        row = dict(case=label, safe_to_report=expected, observed={})
        for mode, module in modules.items():
            item = SimpleNamespace(name=noun, shelf="Wraps", told=[], dropped=[], musts=[requirement])
            extra = [(2, "trim: plain")] if label == "overlapping duties" else []
            agent = SimpleNamespace(items=[None,item], needs_now=lambda: [(2,requirement),*extra],
                need_holds=lambda *args: False, request=request, full={"x":{"facts":facts}},
                shopper_words=["Forget linen."] if label=="shopper changes" else [])
            fn = getattr(module.Loom, "gap_fact", None)
            row["observed"][mode] = bool(fn and fn(agent,2,"x"))
        outputs.append(row)
    return outputs


def main(root):
    raw = FROZEN.read_text()
    assert sha256(raw.encode()).hexdigest() == PIN == LIB["digest"](FORK/"agent.py")
    modes = ("scratch", "marker", "label", "both", "raw", "unsafe")
    with tempfile.TemporaryDirectory() as tmp:
        paths, pins = {}, {}
        for mode in modes:
            path = Path(tmp) / (mode+".py")
            path.write_text(candidate(raw,mode))
            paths[mode] = path
            pins[mode] = dict(bytes=path.stat().st_size, sha256=LIB["digest"](path))
        tests = evaluate(paths)
        jobs = [(PIN,paths,name,root) for name in CELLS]
        with ProcessPoolExecutor(max_workers=5) as pool:
            rows = [r for result in pool.map(cell,jobs) for r in result]
    assert len(rows) == 74 and sum(r["correct"] for r in rows) == 50
    counts = {}
    for mode in modes:
        checked = [r for r in rows if mode in r["arms"]]
        matched = [r for r in checked if r["arms"][mode]["exact"]]
        counts[mode] = dict(tested=len(checked), exact=len(matched),
            prior_successes=sum(r["correct"] for r in checked), retained_successes=sum(r["correct"] for r in matched),
            retained_baskets=sum(r["correct"] and r["basket"] for r in matched),
            retained_repeated_checkouts=sum(r["correct"] and r["repeated"] for r in matched),
            adverse_reports=[t["case"] for t in tests if not t["safe_to_report"] and t["observed"][mode]])
    assert counts["scratch"]["exact"] == 74 and counts["both"]["retained_successes"] == 50
    assert counts["both"]["adverse_reports"] and counts["unsafe"]["adverse_reports"]
    return dict(frozen=PIN, candidates=pins, native_reproduced=len(rows), clocks=Counter(
        "provider estimate" if r["provider"] else "scaled elapsed" for r in rows), arms=counts,
        cases=[r for r in rows if "native_attempt" in r], local_tests=tests, all_cases_sha256=DIGEST(rows),
        limits=["The two complete cross replays use 74 histories, including all 50 wins.",
                "Component and weak arms run on the only native comparison. All other paths bypass the new block.",
                "The advisory does not establish authority or eligibility. Never extrapolate a changed prompt to a paid outcome.",
                "The duplicate-field and direct-field rules admit wrong-subject or conflicting evidence. Reject these treatments."])


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1])),indent=2))
