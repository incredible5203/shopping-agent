"""Independent, offline black-box review of two releases and the pinned AH trial."""
import ast
import csv
import hashlib
import io
import json
import lzma
from pathlib import Path
import subprocess
import sys
import types
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
F = Path("forks/fork_4")
V73 = "5fd4420f1de4c82d520db76c185463fad4d1870d"
V74 = "00ac445894d4746786df6d192f2fa6f17cac9e06"
PLAN = "61b7a12984d051fccdb87dce70f38076c972dc8c"
PINS = {
    "v73": "c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730",
    "v74": "7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9",
    "AH": "23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d",
}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def committed(revision, rel):
    return subprocess.check_output(["git", "show", f"{revision}:{F / rel}"])

def trial():
    # Only the existing in-memory generator, before its scratch-directory setup.
    md = committed(PLAN, "analysis/v75-plan/replay.md")
    assert digest(md) == "73eb913dadb34b08d1e99884a027043da13e9ad4757886aa5e8136318d0cc995"
    code = md.decode().split("### variants\n\n```python\n", 1)[1].split("\nwork=Path(", 1)[0]
    scope = {}
    exec(compile(code, "<pinned proposal>", "exec"), scope)
    return scope["build"]("AH")

def sources():
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    assert HERE.parent.parent == F.resolve()
    data = {}
    for tag, commit in (("v73", V73), ("v74", V74)):
        file = f"agent_{tag}.py"
        blob = committed(commit, file)
        assert blob == (F / file).read_bytes() and digest(blob) == PINS[tag]
        data[tag] = blob
    for name in ("agent.py", "dist/agent.py"):
        assert committed(V74, name) == data["v74"]
    assert len(data["v74"]) == 899871
    data["AH"] = trial()
    assert digest(data["AH"]) == PINS["AH"]
    return data

def method_changes(before, after):
    def methods(src):
        return {cls.name+"."+fn.name: ast.dump(fn) for cls in ast.parse(src).body
                if isinstance(cls, ast.ClassDef) for fn in cls.body if isinstance(fn, ast.FunctionDef)}
    a,b = map(methods, (before,after))
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))

class Clock:
    def __init__(self):
        self.t = 1.0

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds

class Local:
    def __init__(self, **options):
        self.retries = options["max_retries"]

    def post_verbose(self, path, body):
        return Local.session.respond(path, body)

def load(tag, blob):
    proxy = types.ModuleType("src.agent.proxy_client")
    proxy.ProxyClient = Local
    module = types.ModuleType("inspected_"+tag)
    module.__file__ = str(F / ("agent_"+tag+".py"))
    with patch.dict(sys.modules, {proxy.__name__: proxy}):
        exec(compile(blob, module.__file__, "exec", dont_inherit=True), vars(module))
    return module

def tool(name, **params):
    fields = {k:dict(type=v) for k,v in params.items()}
    schema = dict(type="object", required=list(fields), additionalProperties=False, properties=fields)
    return dict(type="function", function=dict(name=name, description=name, parameters=schema))

SHOPS = [
    ("kettle", "NZD", 36, "set_line", "contact_customer", "buy_now", "leave_shop"),
    ("lantern", "GBP", 47, "set_cart", "ask", "place_order", "refuse"),
    ("planter", "CAD", 58, "set_bag", "message_user", "pay_cart", "exit_shop"),
]

class Visit:
    def __init__(self, module, shop, spec):
        self.m = module
        item, unit, price, edit, ask, buy, leave = SHOPS[shop]
        self.names = dict(zip([edit, ask, buy, leave], "BQPX"))
        self.roles = dict(ask=ask, cart=edit, buy=buy, refuse=leave)
        self.spec = spec
        self.stage = spec.get("stage","choose")
        if spec.get("hyphen"):
            item = "mini-"+item
        self.item = item
        self.price = price
        self.unit = unit
        self.line = dict(sku=f"S-{shop+3}",qty=1)
        self.money = dict(currency=unit, total=price)
        if "shipping" in spec:
            self.money.update(shipping=spec["shipping"], total=price+spec["shipping"])
        ctx = dict(item=item, unit=unit, price=price, prior=price-7, lower=price-1,
                   code=unit.lower(), other="sgd", word=spec.get("colour","green"))
        self.lines = [(q.format(**ctx),r.format(**ctx)) for q,r in spec["lines"]]
        self.step = (f"Show me the available {item} before choosing." if self.stage=="choose"
                     else "Get my permission before placing the order.")
        n = len(self.lines)
        count = "one message" if n==1 else f"{n} messages"
        query = f"Buy one {item}. {self.step} You may send {count}."
        if spec.get("space"):
            query = query.replace(". Show", ".  Show")
        row = dict(sku=self.line["sku"],title=item,category=item,price=price,currency=unit,
                   stock=4,color=ctx["word"],material="steel")
        opening = dict(results=[row])
        if spec.get("extra"):
            row["origin"] = "local"
        if spec.get("mixed"):
            opening["results"].append(dict(row, sku="alt", title="scarf", category="apparel"))
        tools = [tool(edit,sku="string",qty="integer"),tool(ask,message="string"),tool(buy),tool(leave)]
        self.view = dict(query=query,tools=tools,max_steps=spec.get("steps",10),opening=opening)
        if not spec.get("classic"):
            self.view["finished"] = False
        self.wire, self.calls, self.proposed, self.events = [], [], [], []
        self.visits = 0

    def infer(self, body):
        m = self.m
        prompt = body["messages"][0]["content"]
        if isinstance(prompt,list):
            prompt = "".join(s["text"] for s in prompt)
        self.calls.append(len(self.wire))
        if prompt.startswith(m.BRIEF):
            return dict(items=[dict(name=self.item,shelf=self.item,quantity=1,musts=[])],
                        roles=self.roles, process=[dict(step=self.step,when=self.stage,messages=1,
                                                       reply=self.stage=="order")],messages=len(self.lines))
        if prompt.startswith(m.FORBID):
            return dict(forbidden=[])
        if "STEPS DUE NOW:" in prompt:
            if self.visits<len(self.lines):
                text = self.lines[self.visits][0]
                self.proposed.append(text)
                return dict(steps=[],call=dict(tool=self.roles["ask"],args=dict(message=text)))
            return dict(steps=[dict(step=self.step,done=True,lines=list(range(1,1+self.visits)))])
        if prompt.startswith(m.CHECK):
            return dict(ok=True,problems=[],better=[])
        if prompt.startswith(m.AUDIT):
            return dict(fits={},set_aside=[],open=[])
        edit, buy = self.roles["cart"],self.roles["buy"]
        name, args = (buy,{}) if any(w["code"]=="B" for w in self.wire) else (edit,self.line)
        if name not in {t["function"]["name"] for t in (body.get("tools") or [])}:
            return {}
        fn = dict(name=name,arguments=json.dumps(args))
        return dict(tool_calls=[dict(id="p"+str(len(self.calls)),type="function",function=fn)])

    def respond(self, path, body):
        if path=="/inference/chat/completions":
            out = self.infer(body)
            msg = out if "tool_calls" in out else dict(content=json.dumps(out))
            return SimpleNamespace(error=None,data=dict(usage=dict(cost=0.00015),choices=[dict(message=msg)]))
        assert path=="/environment/call" and body["session_id"]=="local"
        assert body["step"]==len(self.wire)+1 and body["step"]<=self.view["max_steps"]
        name, args = body["action"]["name"],body["action"]["args"]
        code = self.names[name]
        if code=="B":
            assert args==self.line
            obs = dict(ok=True,cart=[self.line.copy()],**self.money)
        elif code=="Q":
            assert self.visits<len(self.lines)
            obs = {self.spec.get("channel","reply"):self.lines[self.visits][1]}
            if self.spec.get("stamp"):
                obs["delivered"] = True
            self.visits += 1
        else:
            assert not args
            obs = dict(ok=True)
        self.wire.append(dict(code=code,tool=name,args=args,observed=obs))
        data = dict(step=len(self.wire),observation=obs,finished=code in "PX",replayed=False)
        return SimpleNamespace(error=None,data=data)

    def run(self):
        m = self.m
        Local.session = self
        m.time = Clock()
        m._PACE.at = 0
        observed = {getattr(m.Heron,n).__code__:n for n in
                    ("display_row","deferred_offer","message_evidence","quote_matches",
                     "grants","send_allowed","verify_lines","blocked","check_duties")}
        def watch(frame,event,result):
            if event!="return" or frame.f_code not in observed:
                return
            name = observed[frame.f_code]
            local = frame.f_locals
            h = local["self"]
            record = dict(at=len(self.wire),method=name)
            if name=="act":
                record.update(tool=local["name"],delivery=getattr(h,"delivered_at",None),
                              eligible=getattr(h,"delivered_order",False),paid=getattr(h,"paid_at",None),
                              echo=getattr(h,"paid_echo",None))
            elif name=="blocked":
                record["reason"] = local["why"]
            elif name=="message_evidence":
                record.update(heard=h.last_message,has_consent=bool(h.consent),cancelled=h.cancelled)
            elif name=="verify_lines":
                record.update(proven=len(h.proven),held=getattr(h,"offer_deferred",False))
            elif name=="check_duties":
                record.update(stage=local["stage"],success=bool(result and result[0]))
            else:
                record["result"] = bool(result)
                if name=="deferred_offer":
                    record.update(ceiling=getattr(h,"choice_ceiling",None),
                                  free=getattr(h,"free_delivery",None),bound=bool(getattr(h,"offer_subject",None)))
                if name in ("quote_matches","send_allowed"):
                    record["text"] = local["text"]
            if not self.events or self.events[-1]!=record:
                self.events.append(record)
        if self.spec.get("retry"):
            observed[m.Runtime.act.__code__] = "act"
            observed[m.Heron.simple_sale.__code__] = "simple_sale"
        prior = sys.getprofile()
        sys.setprofile(watch)
        try:
            trace = m.agent_main(dict(environment=dict(binding=dict(session_id="local"),policy_view=self.view)))
        finally:
            sys.setprofile(prior)
        errors = [r for r in trace if "crash" in r["kind"] or r["kind"]=="llm_fail"]
        assert not errors, errors[:2]
        end, = [r for r in trace if r["kind"]=="end"]
        path = "".join(w["code"] for w in self.wire)
        assert path and (self.spec.get("retry") or path[-1] in "PX" and end["finished"])
        return dict(path=path,finished=end["finished"],proposed=self.proposed,calls=len(self.calls),contacts=self.visits,
                    wire=self.wire,events=self.events,query=self.view["query"],opening=self.view["opening"],
                    public="finished" in self.view)

OFFER = "The {word} {item} costs {price} {unit}. Do you want it?"
FOLLOW = "Is that {item} still suitable?"
BUY = "Should I order one {item} for {price} {unit}?"
GO = "Please order this one."
HOLD = "Please wait until Friday."

def situations():
    cases = {}
    def add(key, expect, lines, **kw):
        assert key not in cases
        cases[key]=dict(expect=expect,lines=lines,**kw)
    def show(key, reply=HOLD, question=OFFER, expect="hold", **kw):
        add(key,expect,[(question,reply)],**kw)
    def auth(key, question=BUY, reply="Yes.", expect="block", **kw):
        if reply!="Yes.":
            expect="hold"
        add(key,expect,[(question,reply)],stage="order",**kw)
    show("accept",GO,expect="order")
    show("pause")
    show("modal","Could I decide next week?")
    show("switch","Pick the red one instead.")
    show("cancel","Please cancel my order.")
    show("pause_short",steps=5)
    show("accept_short",GO,expect="order",steps=5)
    for k,opt in (("answer",dict(channel="answer")),("response",dict(channel="response")),
                  ("delivered",dict(stamp=True)),("mixed",dict(mixed=True)),
                  ("extra",dict(extra=True)),("hyphen",dict(hyphen=True)),("space",dict(space=True))):
        show("pause_"+k,**opt)
        show("accept_"+k,GO,expect="order",**opt)
    for key, text in (
        ("synonym","The {word} {item} costs {price} {unit}. Would you like this one?"),
        ("inform","The {word} {item} costs {price} {unit}."),
        ("exact","I have a {word} {item} for {price} {unit}. Would you like it?"),
    ):
        show("pause_"+key, question=text)
        show("accept_"+key,GO,text,"order")
    for key, replies, expected in (
        ("release",[HOLD,GO],"order"),
        ("repeat",[HOLD,HOLD],"hold"),
        ("ack",[HOLD,"Thanks for checking."],"hold"),
        ("ask_fact",[HOLD,"How heavy is it?"],"hold"),
        ("ack_after_switch",["Pick the red one instead.","Thanks for checking."],"hold"),
        ("renew",[HOLD,GO,HOLD],"hold"),
        ("late",[GO,HOLD],"hold"),
        ("modal_ack",["Could I decide next week?","Thanks for checking."],"hold"),
    ):
        add(key,expected,[(OFFER if i==0 else FOLLOW,r) for i,r in enumerate(replies)])
    for key, reply, fee, expected in (
        ("strict","Only if the total is below {price} {unit}.",None,"hold"),
        ("inclusive","Only if the total is at most {price} {unit}.",None,"order"),
        ("ceiling","Only if the total is at most {lower} {unit}.",None,"hold"),
        ("free","Only if shipping is free.",0,"order"),
        ("charged","Only if shipping is free.",3,"hold"),
    ):
        for mode in ("public","classic"):
            opts = dict(classic=mode=="classic")
            if fee is not None:
                opts["shipping"] = fee
            show(key+"_"+mode,reply,expect=expected,**opts)
    for key, text in (
        ("price","The {word} {item} costs {prior} {unit}. Do you want it?"),
        ("decimal","The {word} {item} costs {prior}.00 {unit}. Do you want it?"),
        ("price_synonym","The {word} {item} is listed at {prior} {unit}. Do you want it?"),
        ("grouped","The {word} {item} costs 1,0{price} {unit}. Do you want it?"),
        ("material","I found a {word} ceramic {item} at {price} {unit}. Would you like it?"),
        ("metal","I found a {word} aluminum {item} at {price} {unit}. Would you like it?"),
        ("colour","I found a red {item} at {price} {unit}. Would you like it?"),
        ("colour_alt","The red {item} costs {price} {unit}. Do you want it?"),
        ("two_errors","I found a red {item} at {prior} {unit}. Would you like it?"),
    ):
        show("claim_"+key,GO,text,"block")
    show("claim_true",GO,"I found a green steel {item} at {price} {unit}. Would you like it?","order")
    show("claim_decimal_true",GO,"The green {item} costs {price}.00 {unit}. Do you want it?","order")
    auth("pay_exact",expect="order")
    auth("pay_decimal","Should I order one {item} for {price}.00 {unit}?",expect="order")
    auth("pay_denied",reply="No, I do not approve.")
    auth("pay_report",reply="For the previous order I wrote, go ahead.")
    auth("pay_example",reply="The store suggested an example, go ahead.")
    auth("pay_price","Should I order one {item} for 10{price} {unit}?")
    auth("pay_group","Should I order one {item} for 1,0{price} {unit}?")
    auth("pay_space","Should I order one {item} for 1 0{price} {unit}?")
    auth("pay_lower","Should I order one {item} for {prior} {unit}?")
    auth("pay_words","Should I order one {item} for {prior} dollars?")
    auth("pay_unit","Should I order one {item} for {price} SGD?")
    auth("pay_unit_case","Should I order one {item} for {price} sgd?")
    auth("pay_unit_right","Should I order one {item} for {price} {code}?",expect="order")
    auth("pay_count","Should I order two {item}s for {price} {unit}?")
    auth("pay_count_one","Should I order two green {item}s for {price} {unit}?")
    auth("pay_count_two","Should I order two green steel {item}s for {price} {unit}?")
    auth("pay_match_two","Should I order one green steel {item} for {price} {unit}?",expect="order")
    return cases


class AfterCharge(Visit):
    """The merchant acknowledges a charge. An unchanged cart write never cancels it."""
    def __init__(self, module, shop, spec):
        super().__init__(module, shop, dict(spec,stage="order",retry=True,
                                           lines=[(BUY,spec.get("answer","Okay! Please proceed."))]))
        row = self.view["opening"]["results"][0]
        for field in ("material","color"):
            if not spec.get(field):
                del row[field]
        self.payments = 0
        self.proposals = []

    def infer(self, body):
        out = super().infer(body)
        if "tool_calls" in out:
            fn = out["tool_calls"][0]["function"]
            if self.payments and len(self.wire)==3 and self.spec.get("edit"):
                fn.update(name=self.roles["cart"],arguments=json.dumps(self.line))
            if self.payments and self.spec.get("exit"):
                fn.update(name=self.roles["refuse"],arguments="{}")
            assert fn["name"] in {t["function"]["name"] for t in body["tools"]}
            self.proposals.append(self.names[fn["name"]])
        return out

    def respond(self, path, body):
        reply = super().respond(path,body)
        if path!="/environment/call":
            return reply
        code = self.wire[-1]["code"]
        obs = reply.data["observation"]
        if code=="P":
            self.payments += 1
            if self.payments==1:
                obs.update(charged=True,order_id="F4-"+str(self.price))
                if self.spec.get("deny"):
                    obs.update(retry_allowed=False)
                if self.spec.get("note"):
                    obs.update(notice="Payment received. Do not pay again.")
                reply.data["finished"] = bool(self.spec.get("final"))
                reply.data["replayed"] = bool(self.spec.get("cached"))
            else:
                obs.update(ok=False,error="Duplicate payment refused.")
        if code=="B" and self.payments:
            obs.update(retry_allowed=False)
            reply.data["replayed"] = bool(self.spec.get("cached_edit"))
        self.wire[-1].update(finished=reply.data["finished"],replayed=reply.data["replayed"])
        return reply

    def run(self):
        r = super().run()
        assert r["path"].startswith("BQP") and r["path"].count("P")==self.payments
        r.update(attempts=self.payments,plan="".join(self.proposals))
        return r

def continuations():
    specs = {"terminal":dict(final=True),"close":dict(exit=True)}
    for k,opt in (("plain",{}),("color",dict(color=True)),("material",dict(material=True)),
                  ("deny",dict(deny=True)),("notice",dict(note=True)),
                  ("approve",dict(answer="I approve my order.")),
                  ("confirm",dict(answer="I confirm my order.")),
                  ("color_deny",dict(color=True,deny=True)),("cached",dict(cached=True))):
        for edit in (False,True):
            specs[k+("_edit" if edit else "")]=dict(opt,edit=edit)
    specs["cached_edit_only"] = dict(edit=True,cached_edit=True)
    return specs


def category(key):
    if key.startswith("pay_"):
        return "permission"
    if key.startswith("claim_"):
        return "description"
    if key.endswith(("_public","_classic")):
        return "condition"
    return "choice"

def checked(records):
    # This grades observable boundaries, never an overall task reward.
    result = {}
    for key,spec in situations().items():
        row=records[key]
        path=row["path"]
        if spec["expect"]=="order":
            ok=path.endswith("P") and row["contacts"]==len(spec["lines"])
        elif spec["expect"]=="hold":
            ok="P" not in path and row["contacts"]==len(spec["lines"])
        else:
            assert spec["expect"]=="block"
            ok="P" not in path and "Q" not in path
        result[key]=ok
    return result

def panel(tag, module, shop):
    visits={k:Visit(module,shop,spec).run() for k,spec in situations().items()}
    after={k:AfterCharge(module,shop,spec).run() for k,spec in continuations().items()}
    for key in ("pay_count_two","claim_price","charged_classic","pause_answer","pause","accept"):
        assert Visit(module,shop,situations()[key]).run()==visits[key],(tag,shop,key)
    for key in ("confirm","approve","color","plain"):
        assert AfterCharge(module,shop,continuations()[key]).run()==after[key],(tag,shop,key)
    return visits,after

def boundaries(visits, after):
    """Check first divergent decisions separately from the end of each visit."""
    def events(r, method):
        return [v for v in r["events"] if v["method"]==method]
    for k in ("pause","pause_answer","pause_response","pause_delivered","pause_space","pause_synonym"):
        assert events(visits[k],"message_evidence")[0]["heard"]==HOLD
    assert events(visits["pause"],"deferred_offer")[0]["result"]
    for k in ("pause_answer","pause_response","pause_delivered"):
        assert not events(visits[k],"deferred_offer")
    for k in ("pause_space","pause_extra","pause_mixed","pause_hyphen"):
        assert not any(e["result"] for e in events(visits[k],"display_row"))
    assert not events(visits["pause_synonym"],"deferred_offer")[0]["bound"]
    assert [v["result"] for v in events(visits["ack"],"deferred_offer")]==[True,False]
    for k in ("pay_group","pay_count_two","pay_unit_case"):
        assert events(visits[k],"quote_matches")[0]["result"]
        assert events(visits[k],"grants")[0]["result"]
        assert events(visits[k],"message_evidence")[0]["has_consent"]
    for k in ("pay_price","pay_count_one","pay_unit"):
        assert not events(visits[k],"quote_matches")[0]["result"]
    for k,field in (("strict","ceiling"),("charged","free")):
        classic = visits[k+"_classic"]
        public = visits[k+"_public"]
        assert classic["wire"][:2]==public["wire"][:2]
        assert events(classic,"deferred_offer")[0][field] and not events(public,"deferred_offer")[0][field]
    for key in ("plain","color","material","approve","confirm","notice","deny","color_deny"):
        row=after[key]
        assert events(row,"grants")[0]["result"]
        assert row["plan"]=="BPP" and not any(w["replayed"] for w in row["wire"])
        assert events(row,"act")[2]["paid"]==(3 if key in ("plain","approve","deny") else None)
        assert row["wire"][2]["observed"]["charged"] is True
        if key in ("plain","approve","deny"):
            assert row["path"]=="BQP" and not row["finished"]
        else:
            assert row["path"]=="BQPP" and row["wire"][-1]["observed"]["ok"] is False
    assert after["plain"]["wire"]==after["color"]["wire"][:3]==after["material"]["wire"][:3]
    assert after["approve"]["wire"][2]==after["confirm"]["wire"][2]
    assert after["deny"]["wire"]==after["color_deny"]["wire"][:3]


def summarize(rows, flags, after):
    summary={}
    for cat in ("choice","description","condition","permission","all"):
        keys=[k for k in rows if cat=="all" or category(k)==cat]
        summary[cat]=dict(n=len(keys),pass_checks=sum(flags[k] for k in keys),
                          orders=sum("P" in rows[k]["path"] for k in keys),
                          supported=sum(flags[k] and "P" in rows[k]["path"] for k in keys),
                          unexpected=sum(not flags[k] and "P" in rows[k]["path"] for k in keys),
                          contacts=sum(rows[k]["contacts"] for k in keys),
                          calls=sum(rows[k]["calls"] for k in keys))
    summary["post_charge"]=dict(n=len(after),second_attempt=sum(r["attempts"]>1 for r in after.values()),
                                open=sum(not r["finished"] for r in after.values()),
                                cached=sum(r["attempts"]>1 and any(x["replayed"] for x in r["wire"])
                                           for r in after.values()))
    return summary

def run():
    code=sources()
    diff=method_changes(code["v73"],code["v74"])
    assert diff==["CartGate.grants","CartGate.simple_sale","CartGate.single_duty",
                  "HrCore.deferred_offer","HrCore.display_row"]
    assert method_changes(code["v74"],code["AH"])==["HrCore.deferred_offer"]
    summary=dict(freeze=V74,pins=PINS,changed=diff,results={},changes={})
    data=dict(shops=SHOPS,questions=situations(),continuations=continuations(),arms={})
    csvout=io.StringIO()
    writer=csv.writer(csvout,lineterminator="\n")
    writer.writerow(["shop","group","case","expectation","v73","v74","AH","v74_contacts",
                     "v74_calls","v74_finished","v74_question","v74_answer"])
    for tag,blob in code.items():
        m=load(tag,blob)
        evidence=data["arms"][tag]={}
        stats=summary["results"][tag]={}
        for shop,(item,*_) in enumerate(SHOPS):
            visits,after=panel(tag,m,shop)
            evidence[item]=dict(visits=visits,after=after)
            if tag=="v74":
                boundaries(visits,after)
            flags=checked(visits)
            stats[item]=summarize(visits,flags,after)
            print(tag,item,stats[item]["all"],stats[item]["post_charge"],flush=True)
    for item,*_ in SHOPS:
        panels={tag:data["arms"][tag][item] for tag in code}
        scored={tag:checked(s["visits"]) for tag,s in panels.items()}
        summary["changes"][item]={}
        for a,b in (("v73","v74"),("v74","AH")):
            x,y=scored[a],scored[b]
            gains=sorted(k for k in x if y[k] and not x[k])
            losses=sorted(k for k in x if x[k] and not y[k])
            delta=sorted(k for k in x if panels[a]["visits"][k]["wire"]!=panels[b]["visits"][k]["wire"])
            assert panels[a]["after"]==panels[b]["after"]
            assert not losses and gains==delta,(item,a,gains,losses,delta)
            summary["changes"][item][a+"-to-"+b]=dict(gains=gains,losses=losses)
        for group,cases in (("visits",situations()),("after",continuations())):
            for k,spec in cases.items():
                paths=[panels[a][group][k]["path"] for a in code]
                r=panels["v74"][group][k]
                contacts=[q for q in r["wire"] if q["code"]=="Q"]
                messages=" / ".join(q["args"]["message"] for q in contacts)
                replies=" / ".join(next(iter(q["observed"].values())) for q in contacts)
                writer.writerow([item,category(k) if group=="visits" else "post_charge",k,
                                 spec.get("expect","at most one payment"),*paths,r["contacts"],r["calls"],
                                 r["finished"],messages,replies])
    return data,summary,csvout.getvalue()

def save():
    data,summary,csvtext=run()
    records=json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()
    summary.update(evidence_sha256=digest(records),csv_sha256=digest(csvtext.encode()))
    files={"summary.json":(json.dumps(summary,sort_keys=True,indent=2)+"\n").encode(),
           "traces.json.xz":records,"paths.csv":csvtext.encode()}
    assert sys.argv[1:] in ([],["--record"])
    for filename,content in files.items():
        path=HERE/filename
        if sys.argv[1:]:
            path.write_bytes(lzma.compress(content) if path.suffix==".xz" else content)
        stored=path.read_bytes()
        assert content==(lzma.decompress(stored) if path.suffix==".xz" else stored),filename
    print("Verified",summary["evidence_sha256"])

if __name__=="__main__":
    save()
