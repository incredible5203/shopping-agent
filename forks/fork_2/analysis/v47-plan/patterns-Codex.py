"""Sensitivity of repeated-field counts and terminal approval to spelling and cart edits."""
from collections import Counter
import json,re,runpy,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
load=runpy.run_path(str(HERE/"paid-Codex.py"))["load"]


def normalized(s):
    return " "+" ".join(re.findall(r"[^\W_]+",s.casefold()))+" "


def main(raw,pref):
    cases,_,tasks=load()
    rows=raw["tasks"]
    initial=pref["current"]["rows"]
    parts={}
    history={}
    races={}
    for c in cases:
        k=c["task"]
        r=rows[k]
        cohort=r["verdict"]
        full=cohort=="false_decline" and r["last"]=="correct_order"
        labels=[cohort]+(["complete"] if full else [])
        race=races.setdefault(r["race"],Counter())
        race[cohort]+=1
        race["complete_decline"]+=int(full)
        if r["stage"]=="authorized" and not full:
            assert cohort=="false_decline"
            history[k]=dict(terminal=r["last"],first=r["events"]["authorized"],edits_after=[
                j for j in r["changes"] if j>r["events"]["authorized"]],resets=r["resets"],same_as_last=r["same_as_last"])
            assert history[k]["edits_after"]
        if c["hidden"] is None:continue
        field=c["lines"][c["hidden"]]["criterion"]["field"]
        after=r["events"].get("answer",100)
        queries={j:a["args"]["note_text"] for j,a in enumerate(tasks[k]["actions"],1)
                 if j>after and a["name"]=="contact_customer"}
        literal=[j for j,q in queries.items() if field.casefold() in q.casefold()]
        assert literal==initial[k]["field_again"]
        tokens=[j for j,q in queries.items() if normalized(field) in normalized(q)]
        for label in labels:
            parts.setdefault(label,{})[k]=dict(literal=literal,tokens=tokens)
    affected={k for k,r in rows.items() if r["verdict"]=="false_decline" and r["last"]=="correct_order"}
    approval={k for k in affected if rows[k]["approval"]}
    out={}
    for method in ("literal","tokens"):
        repeated={k for k,r in parts["complete"].items() if r[method]}
        out[method]=dict(approval_only=sorted(approval-repeated),repeat_only=sorted(repeated-approval),
                         both=sorted(repeated & approval),neither=sorted(affected-(repeated|approval)))
    return dict(by_race=races,regressed=history,mentions=parts,complete=out)


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:])),sort_keys=True,indent=1))
