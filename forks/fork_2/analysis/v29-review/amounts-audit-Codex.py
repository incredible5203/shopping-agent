"""Quick checks on the measured local evidence. No model or store is loaded."""
from pathlib import Path
import json

doc=json.loads(Path(__file__).with_name("amounts-check-Codex.json").read_bytes())
rows=doc["trials"]
state=json.loads(Path(__file__).with_name("amounts-state-Codex.json").read_bytes())
assert rows["combined"]["sha256"]=="2abd3723cf22901a9aaeb15f71c47c0dab7c4505ec6c584c7a6aaf3c91278f19"
assert rows["later"]["sha256"]=="4aa833eef70d1cdf324b56303e4e0d3abc572861b7900083db45e274899caefc"
for arm,trial in rows.items():
    g=trial["groups"]
    changes=[f for r in g.values() for f in r["changes"].values()]
    gains=sum("gain" in x for x in changes)
    losses=sum("loss" in x for x in changes)
    print(arm,dict(paths=sum(x["counts"]["cases"] for x in g.values()),
                   correct=sum(x["counts"]["passed"] for x in g.values()),
                   state_only=sum(len(x["internal_only"]) for x in g.values())+len(state[arm]),gains=gains,losses=losses))
    if arm in ("unbound","ignore_unknown"):
        assert losses>0
        continue
    for group,r in g.items():
        for key,flags in r["changes"].items():
            if group=="mixed" and key in state[arm]:
                assert flags==["other","changed_success"] and state[arm][key]["paid"]
            else:
                assert flags==["gain"]
    assert g["orders"]["counts"]["passed"]==20
    assert all(not v["changes"] for k,v in g.items() if k.startswith("dialogue."))
    assert g["orders"]["digest"]==rows["p"]["groups"]["orders"]["digest"]
    assert g["decisions"]["counts"]["steps"]==40
    assert g["decisions"]["counts"]["attempts"]==80
    if arm in ("combined","later"):
        assert g["mixed"]["counts"]["passed"]==64
        assert g["decisions"]["counts"]["passed"]==8
        sample=doc["examples"][arm]["decisions"]
        for k in ("no","direct","allowed total","verified"):
            assert sample[k]==sample["held"]
        assert sample["delivery failed"]["paid"]==1100
        assert g["fresh"]["missed"] and "foreign amount/direct" in g["fresh"]["missed"]
