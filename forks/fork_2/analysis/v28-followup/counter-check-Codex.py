"""Exercise grouped reads, skipped actions, list questions and emitted agent_main telemetry offline."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
C = runpy.run_path(str(HERE/"counter-Codex.py"))
R = runpy.run_path(str(HERE/"reserve-Codex.py"))
D = runpy.run_path(str(HERE.parent/"v28-build/dispatch-Codex.py"))
F = D["F"]
FIXED = SimpleNamespace(monotonic=lambda:10.0, sleep=lambda seconds:None)


def digest(data):
    return sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()


def batch(module,kind):
    trace, sent, results = [], [], []
    names = ("first","second","third")
    group = [dict(name=k,args={"index":i}) for i,k in enumerate(names,1)]
    def post(route,body):
        assert route=="/environment/call"
        sent.append(deepcopy(body))
        if "actions" in body:
            if kind in ("unsupported","billing"):
                return SimpleNamespace(data=None,error={"status":422 if kind=="unsupported" else 402,"body":"denied"})
            return SimpleNamespace(data=dict(observations=[dict(id=k) for k in names],
                                              step=3,finished=kind=="finished",replayed=False))
        return SimpleNamespace(data=dict(observation={"id":body["action"]["name"]},
                                         step=body["step"],finished=False))
    old = module._env
    module._env = SimpleNamespace(post_verbose=post)
    try:
        env = module._EnvLane({},False,trace.append,0)
        env.foresee(group)
        results.append(env.call(**group[0]))
        if kind=="consume":
            results.extend(env.call(**row) for row in group[1:])
        if kind=="skip":
            results.append(env.call(**group[2]))
        if kind in ("finished","substitute"):
            results.append(env.call("different",{}))
        if kind=="partial":
            env.drop(1)
            env.drop(1)
        counters = {name:getattr(env,name,None) for name in ("grouped","unused")}
        state = dict(kept=env.kept,step=env.step,finished=env.finished,requests=env.count,
                     groups=env.groups,proved=sorted(env.proved),bad=sorted(env.bad),broke=env.broke,
                     spent=env.spent,paused=env.paused,ahead=env.ahead)
        env.open_groups()
        assert env.kept==env.ahead==[] and not env.proved and not env.bad and env.groups
        assert all(getattr(env,k,0)==0 for k in ("grouped","unused"))
        return dict(outputs=results,trace=trace,dispatches=sent,state=state),counters
    finally:
        module._env = old


def ask(agent,kind):
    answers = ["Black.","Wool."]
    if kind=="undelivered":
        answers[0] = dict(reply="Black.",delivered=False)
    if kind=="no_contact":
        answers = []
    ep,store = D["D"]["setup"](agent,"Buy one cardigan.",[],answers,limit=len(answers))
    ep.set_lanes({1:["color","material"]})
    ep.follow_up = [(1,["color"],False),(1,["material"],False)]
    ep.hear = lambda *a:{}
    ep.probe_first("early")
    if kind=="single":
        ep.lists_off(1)
    states = []
    for _ in range(2):
        sent = ep.ask_next([],1)
        states.append(dict(batch=sent,mode=ep.ask_mode,contacts=ep.msg_used,failed=ep.reply_failed,
                           lane=ep.lane_spent.copy(),remaining=ep.msgs_free()))
    count = getattr(ep,"list_asks",None)
    assert ep.run_cart({D["D"]["BROWN"]:1},[],1)
    ep.act(ep.role("buy"),{})
    if not ep.finished:
        ep.finish()
    assert ep.finished and not ep.cost and not ep.model_rows
    assert len(store.calls)==ep.step<=ep.max_steps
    assert ep.msg_used==len(store.messages)<=len(answers)
    return dict(states=states,telemetry=list(ep.trace),actions=store.calls,questions=store.messages,
                customer=ep.shopper_words,final=store.ended,step=ep.step,requests=ep.env.count,
                models=len(ep.model_rows),cost=ep.cost),count


def routes(path,complete=True):
    agent = F["load"](str(path))
    module = agent[0]
    before = module.time
    module.time = FIXED
    try:
        groups,asks = {},{}
        counters = {}
        for case in ("consume","skip","partial","finished","substitute","unsupported","billing"):
            groups[case],counters[case] = batch(module,case)
        for case in ("normal","undelivered","single","no_contact"):
            asks[case],counters[case] = ask(agent,case)
    finally:
        module.time = before
    loops = {}
    if complete:
        entry = module.agent_main
        emitted = []
        def capture(data):
            answer = entry(data)
            emitted.append(deepcopy(answer))
            return answer
        module.agent_main = capture
        try:
            for name,(request,_) in D["SPECS"].items():
                row = D["episode"](agent,request)
                row["emitted"] = emitted.pop()
                loops[name] = row
        finally:
            module.agent_main = entry
    return dict(groups=groups,questions=asks,loops=loops),counters


def main(source):
    assert sha256(source.encode()).hexdigest()==C["PIN"]
    proof = C["verify"](source)
    trial = C["change"](source)
    reserve = R["change"](source)
    combined = C["change"](reserve)
    assert combined==R["change"](trial)
    signal = "            self.log({'kind': 'ahead_unused', 'steps': len(gone)})"
    transition = "    def count_ask(self) -> None:\n        if self.ask_mode == 'probe':\n            self.ask_mode = 'lists'"
    assert trial.count(signal)==trial.count(transition)==1
    broken = trial.replace(signal,"            pass").replace(transition,transition.replace("= 'lists'","= 'probe'"))
    records = {}
    with tempfile.TemporaryDirectory() as tmp:
        for label,text in (("current",source),("counter",trial),("limits",reserve),("combined",combined),("negative",broken)):
            path = Path(tmp)/(label+".py")
            path.write_text(text)
            rows,metrics = routes(path,label!="negative")
            if label=="current":
                original = rows
                assert metrics["consume"]=={"grouped":1,"unused":0}
                assert metrics["finished"]=={"grouped":1,"unused":2}
                assert metrics["normal"]==2
                assert rows["groups"]["partial"]["trace"]==[dict(kind="ahead_unused",steps=1)]*2
                assert rows["groups"]["finished"]["trace"]==[dict(kind="ahead_unused",steps=2)]
                assert rows["questions"]["normal"]["states"][0]["mode"]=="lists"
            if label=="negative":
                negative = dict(
                    telemetry=[k for k,v in rows["groups"].items() if v["trace"]!=original["groups"][k]["trace"]],
                    mode=[k for k,v in rows["questions"].items() if v["states"]!=original["questions"][k]["states"]])
                assert "skip" in negative["telemetry"] and "normal" in negative["mode"]
                continue
            assert rows==original
            if label in ("counter","combined"):
                assert all(x is None or isinstance(x,dict) and set(x.values())=={None} for x in metrics.values())
            records[label] = dict(sha256=sha256(text.encode()).hexdigest(),bytes=len(text.encode()),
                                   trace_digest=digest(rows),private_counters=metrics)
    return dict(proof=proof,arms=records,bad_control_detected=negative,
                batches=len(original["groups"]),interviews=len(original["questions"]),
                public_loops=len(original["loops"]),identical_observations=original)


if __name__=="__main__":
    path = Path(sys.argv[1]) if len(sys.argv)>1 else C["FORK"]/"agent.py"
    print(json.dumps(main(path.read_text()),indent=2))
