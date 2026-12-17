"""Isolated optional shopper-question trials. Run in private/oro with the v26 paid root.

Source selectors consume only normal miner state. The offline shopper and its
labels are accessed after the proposed wording has been fixed. Historical model
responses are consumed only on native histories. No substituted outcome is scored.
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from copy import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
F = HERE.parents[1]
P = HERE.parent / "v27-plan"
S = runpy.run_path(str(P / "singles-Codex.py"))
R, RW, LIB = (S[k] for k in ("R", "RW", "LIB"))
FROZEN = F / "agent_v26.py"
SELECTED = "0d6f502669f7b49bbed291b54c1e9c38c103161f96548209523dc01169958a91"
SEEDS = (0, 11, 17, 31, 47)
ARMS = ("frozen", "swap_all", "last", "paired", "complete", "target", "known", "single")

METHOD = '''    @_soft(False)
    def vary_first(self,labels):
        a = copy.copy(self)
        a.bindings,a.trace = {},[]
        pairs = []
        for i in a.proven_candidates(1):
            p,q = (a.prop_pairs(i,k,True) for k in labels[:2])
            if not p and not q:
                continue
            if len(p)!=1 or len(q)!=1:
                return False
            pairs.append((p[0][1].lower(),q[0][1].lower()))
        return len(pairs)>=3 and len({p for p,q in pairs})==1 and len({q for p,q in pairs})>1

'''

HOOK = '''                if (size>=2 and not shown and len(self.items)==1 and self.msg_used+1==self.msg_limit
                        and not (self.process or self.chosen or self.reserve or self.held or self.buys)
                        and self.vary_first(labels)):
                    other = [labels[1],labels[0],*labels[2:size]]
                    q = self.ask_text(number,other)
                    if _says(self.message_args(q) or {},q):
                        return other,q
'''


def candidate(source: str, mode="target"):
    assert mode in ARMS
    if mode == "frozen":
        return source
    anchor = "    def fit_ask("
    target = "                return labels[:size], text\n"
    assert source.count(anchor)==source.count(target)==1
    method, hook = METHOD, HOOK
    if mode in ("last", "swap_all"):
        method, hook = "", hook.replace("self.vary_first(labels)", "True")
    if mode in ("paired", "swap_all"):
        hook = hook.replace("self.msg_used+1==self.msg_limit", "True")
    if mode == "complete":
        method = method.replace("                continue", "                return False")
    if mode == "known":
        method = method.replace("        a = copy.copy(self)", "        if not self.told_about(1,labels[0]):\n            return False\n        a = copy.copy(self)")
    if mode == "single":
        hook = hook.replace("[labels[1],labels[0],*labels[2:size]]", "[labels[1]]")
    return source.replace(anchor, method+anchor).replace(target, hook+target)

def fixture(stage):
    # Extract the real fit_ask and helper into short-lived classes. Each bound
    # receiver is a private copy and never dispatches anything to a shopper.
    mod, _ = runpy.run_path(str(P.parent / "v21-instruments/fixture_store.py"))["load"](str(stage))
    arms = {}
    for mode in ARMS:
        source = candidate(stage.read_text(), mode)
        start = source.index(METHOD[:36] if "    def vary_first(" in source else "    def fit_ask(")
        end = source.index("    def ask_next(", start)
        scope = dict(vars(mod))
        exec("class Arm:\n" + source[start:end],scope)
        arms[mode] = scope["Arm"]
    return arms,mod


def isolated(a, variants, n, labels, shown):
    results = {}
    for mode, cls in variants.items():
        clone = copy(a)
        clone.bindings, clone.trace = {}, []
        if hasattr(cls, "vary_first"):
            clone.vary_first = cls.vary_first.__get__(clone)
        fitted, text = cls.fit_ask(clone,n,list(labels),shown)
        results[mode] = (fitted, text)
    return results


def collect(path, ep, disk, rows, clock, variants):
    old = LIB["replay"]
    slots = {}
    def capture(helper, version, records, episode):
        module = helper["run"].__globals__["module_for"](version)
        fit = module.Loom.fit_ask

        def observe(a, number, labels, shown):
            fitted, text = fit(a,number,labels,shown)
            idx = a.msg_used
            if idx >= len(disk["messages"]) or text != disk["messages"][idx] or not S["reorder"](text):
                return fitted, text
            results = isolated(a,variants,number,labels,shown)
            assert results["frozen"] == (fitted,text)
            record = dict(index=idx, texts={key:value[1] for key,value in results.items()})
            if results["target"][1] != text:
                assert a.msg_used+1 == a.msg_limit and not (a.process or a.chosen or a.reserve or a.held)
                assert results["target"][0] == [fitted[1],fitted[0],*fitted[2:]]
                clone = copy(a)
                clone.bindings, clone.trace = {}, []
                eligible = clone.proven_candidates(number)
                samples = [[clone.prop_pairs(i,k,True) for k in fitted[:2]] for i in eligible]
                record.update(eligible=len(eligible), compared=sum(bool(x and y) for x,y in samples),
                              fields=fitted, distinct=[len({row[j][0][1].lower() for row in samples if row[j]}) for j in (0,1)],
                              prior_contacts=idx, contact_limit=a.msg_limit, store_before=len(module._env.world.calls),
                              matched_before=module._env.index)
            slots[idx] = record
            return fitted,text

        module.Loom.fit_ask = observe
        return old(helper,version,records,episode)

    LIB["replay"] = capture
    try:
        result = R["replay"](path,ep,disk,rows,clock)
    finally:
        LIB["replay"] = old
    return result,slots


def evaluate(task, text, slot, shopper):
    response, source = shopper.reply(text, slot)
    return set(n["field"] for n in shopper.needs if shopper._is_reveal(response,n)),source


def study(job):
    version, root, cell, stage, changed_path = job
    audit = runpy.run_path(str(P.parent / "v26-paid/impact-Codex.py"))
    os.environ["REPLICA_SHOPPER_SEED"] = "0"
    variants,_ = fixture(stage)
    found = []
    for path,ep,disk,rows in R["records"](version,root,cell):
        for clock in (False,True):
            result,slots = collect(path,ep,disk,rows,clock,variants)
            if result["summary"]["exact"]:
                break
        assert result["summary"]["exact"],(version,ep["task"])
        world = result["world"]
        target_indices = {i for i,q in enumerate(world.messages) if S["reorder"](q)}
        assert set(slots) <= target_indices
        for idx in target_indices-set(slots):
            # A different builder sent these questions. No trial changes it.
            slots[idx] = dict(index=idx, texts=dict.fromkeys(ARMS,world.messages[idx]), elsewhere=True)
        for idx,record in sorted(slots.items()):
            record["scores"] = {}
            original,second,_ = S["reorder"](world.messages[idx])
            assert record["texts"]["frozen"] == original
            record["texts"]["unconditional"] = second
            for seed in SEEDS:
                shopper = RW.SubjectShopper(world.task, seed=seed)
                if seed == 0:
                    assert shopper.reply(original,idx)[0]==world.replies[idx]
                seen = set()
                for j,q in enumerate(world.messages[:idx]):
                    seen.update(evaluate(world.task,q,j,shopper)[0])
                # Evaluate only a single changed question against the same prior prefix.
                outcomes = {key: evaluate(world.task,q,idx,shopper) for key,q in record["texts"].items()}
                record["scores"][seed] = {k: (sorted(fields),sorted(fields-seen),source)
                                           for k,(fields,source) in outcomes.items()}
        live = None
        if version=="v26":
            live = audit["trace"](changed_path,ep,disk,rows,clock,result["states"])
            affected = [s for s in slots.values() if s["texts"]["frozen"]!=s["texts"]["target"]]
            assert live["exact"] == (not affected)
            if affected:
                change, = affected
                assert live["prefix"]==change["store_before"] and live["matched"]==change["matched_before"]
                assert live["end"]["contacts"]==change["contact_limit"] and live["store_changed"]
            else:
                live = {"exact":True}
        found.append(dict(cell=cell,version=version,task=ep["task"],credited=bool(ep["verdict"]["correct"]),live=live,
                          provider=clock,slots=list(slots.values())))
    return found


def summary(rows):
    flat = [(row,slot) for row in rows for slot in row["slots"]]
    result = dict(episodes=len(rows), eligible_slots=len(flat), builder_slots=sum(not s.get("elsewhere") for _,s in flat),
                  native_provider_clocks=sum(r["provider"] for r in rows), arms={})
    for arm in (*ARMS,"unconditional"):
        changed = [(r,s) for r,s in flat if s["texts"][arm]!=s["texts"]["frozen"]]
        totals = dict(changed=len(changed), prior_wins_touched=sum(r["credited"] for r,s in changed), seeds={})
        for seed in SEEDS:
            gain,loss,new_gain,new_loss = [],[],[],[]
            for row,slot in changed:
                scores = slot["scores"][seed]
                for index,add,sub in ((0,gain,loss),(1,new_gain,new_loss)):
                    base, trial = (set(scores[k][index]) for k in ("frozen",arm))
                    add.extend(trial-base)
                    sub.extend(base-trial)
            totals["seeds"][seed] = [len(gain),len(loss),len(new_gain),len(new_loss)]
        result["arms"][arm] = totals
    result["target_changes"] = []
    if rows[0]["version"] == "v26":
        result["integrated"] = dict(exact=sum(r["live"]["exact"] for r in rows),
            wins=sum(r["credited"] for r in rows), wins_exact=sum(r["credited"] and r["live"]["exact"] for r in rows))
    for r,s in flat:
        if s["texts"]["target"]==s["texts"]["frozen"]:
            continue
        result["target_changes"].append({**{k:v for k,v in r.items() if k!="slots"},
            **{k:v for k,v in s.items() if k not in ("texts","scores")},
            "old":s["texts"]["frozen"],"new":s["texts"]["target"],
            "outcomes":{seed:[values[k] for k in ("frozen","target")] for seed,values in s["scores"].items()}})
    return result


def compare(root,stage,changed_path):
    jobs = [(v,root if v=="v26" else root.parents[1]/("fork2-"+v+"-2026-12-17/paid"),c,stage,changed_path)
            for v in ("v26","v25","v24") for c in S["SINGLE"]]
    waves = defaultdict(list)
    with ProcessPoolExecutor(max_workers=6) as pool:
        for rows in pool.map(study,jobs):
            waves[rows[0]["version"]].extend(rows)
    return {k:summary(v) for k,v in waves.items()}

def independent(stage):
    classes,m = fixture(stage)
    labels = ["mounting","finish","width"]
    shelf = [("clip","blue"), ("clip","grey"), ("clip","black")]
    def choose(fields=shelf, **kw):
        def props(i,k,exact):
            assert exact
            v = fields[i][labels.index(k)]
            return [(k,v)] if v else []
        def ask(n,keys,shown=False):
            body = keys[0] if len(keys)==1 else ", ".join(keys[:-1])+" or "+keys[-1]
            return f"What {body} would you like for the reading lamp?"
        data = dict(items=[None], msg_used=2,msg_limit=3,process=[],chosen={},reserve=0,held=0,buys=0,
                    ask_text=ask, message_args=lambda q:dict(text=q), told_about=lambda *args:False,
                    proven_candidates=lambda n:list(range(len(fields))), prop_pairs=props)
        data.update(kw)
        return {k:x[1] for k,x in isolated(SimpleNamespace(**data),classes,1,labels,False).items()}
    # Freeze all candidate decisions before the test shopper's private preferences exist.
    wording=choose()
    assert wording["target"]!=wording["frozen"]==wording["known"]
    stopped = {
        "one-sided omission": choose(shelf+[(None,"red")]),
        "insufficient pairs": choose(shelf[:2]), "both fields vary":choose(shelf+[("base","red")]),
        "no split":choose([("clip","black")]*4), "prior turn":choose(msg_used=1),
        "multi-item":choose(items=[None,None]), "approval":choose(process=[{"when":"order"}]),
        "selection":choose(chosen={"decision":1}), "reserved":choose(reserve=1),
        "message held":choose(held=1), "retry after purchase":choose(buys=1),
        "schema rejects reorder":choose(message_args=lambda q: {} if q.startswith("What finish") else dict(text=q))}
    assert all(r["target"]==r["frozen"] for r in stopped.values())
    confirmed = choose(told_about=lambda n,k:k=="mounting")
    assert confirmed["known"]==wording["target"]
    # Ground truth is evaluated independently. Two shoppers have exactly the
    # same visible shelf and request. The first rejects all observed mounts.
    answers = {}
    for prop,value in (("mounting","a freestanding base"),("finish","blue"),("width","20 cm")):
        task = dict(task_id="independent-desk-lamp", hidden_needs=[dict(field=prop,reveal=f"I require {prop} {value}.")])
        counts = {k:Counter() for k in ("target","known","single")}
        for seed in range(32):
            shopper = RW.SubjectShopper(task,seed=seed)
            base = evaluate(task,wording["frozen"],2,shopper)[0]
            for arm,values in counts.items():
                changed = evaluate(task,wording[arm],2,shopper)[0]
                values["gain"] += len(changed-base)
                values["loss"] += len(base-changed)
                values["equal"] += int(changed==base)
        answers[prop] = counts
    assert answers["mounting"]["target"]["loss"] and answers["finish"]["target"]["gain"]
    return dict(paired_rows=shelf, wording={k:wording[k] for k in ("frozen","target","known","single")},
                unaffected=list(stopped), known_control_changed_only_after_told=True, seeds=32,
                per_hidden_property=answers)


def main(root,stage):
    assert LIB["digest"](FROZEN)==S["PIN"] and LIB["digest"](stage)==SELECTED
    src = stage.read_text()
    with tempfile.TemporaryDirectory() as work:
        changed = Path(work)/"order.py"
        changed.write_text(candidate(src))
        assert changed.stat().st_size < 900000
        waves = compare(root,stage,changed)
    assert sum(w["eligible_slots"] for w in waves.values())==493
    assert waves["v26"]["arms"]["unconditional"]["seeds"][0][:2]==[2,6]
    return dict(frozen=S["PIN"], selected=SELECTED, candidate_bytes=len(candidate(src).encode()),
                candidate_sha256=sha256(candidate(src).encode()).hexdigest(),
                arms={k:dict(bytes=len(candidate(src,k).encode()),sha256=sha256(candidate(src,k).encode()).hexdigest())
                      for k in ARMS},
                seed_columns=["fields gained","fields lost","new fields gained","new fields lost"],
                method=["Exact native histories. Each question is varied alone after the same recorded prefix.",
                        "New fields exclude answer fields already revealed in that seed's preceding questions.",
                        "The selected source with the target rule also runs on all 60 single-item v26 recordings.",
                        "The first changed question stops recorded replay before any later model reply.",
                        "Seed repetitions share tasks and are not independent performance observations."],
                waves=waves, independent=independent(stage),
                decision="Reject the ordering change. A uniform displayed property can still rule out all inspected listings. No purchase gain is established.")


if __name__ == "__main__":
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2))
