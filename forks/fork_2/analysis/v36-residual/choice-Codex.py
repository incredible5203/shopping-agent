"""Independent disposable choice and compound-width controls after the v36 planning proposal."""
from hashlib import sha256
from pathlib import Path
import runpy

HERE=Path(__file__).resolve().parent
P=HERE.parent/"v36-plan"
S=runpy.run_path(str(P/"sources-Codex.py"))
PIN="7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2"
OLD=r"i (?:prefer|like|want) [\w-]+(?: [\w-]+){0,3}\. (leave"
CHANGES={
    "x":("slate|ceramic|glass|marble|pine|oak|walnut|","slate|ceramic|glass|marble|brass|granite|mahogany|pine|oak|walnut|"),
    "m":("bamboo|cork)","bamboo|cork|spruce|maple|ash|cedar|birch|teak|beech)"),
    "f":("explicit and key=='finish'","explicit and key in ('finish','color','colour','material')"),
    "w":(OLD,OLD.replace("{0,3}","{0,4}"))
}


def control():
    data=S["apply"](S["B"]["compact"](S["B"]["control"]()),S["FINAL"])
    assert len(data.encode())==899916 and sha256(data.encode()).hexdigest()==PIN
    assert data.encode()==(HERE.parents[1]/"agent_v36.py").read_bytes()
    return data


def apply(text,parts="mfw"):
    for part in parts:
        old,new=CHANGES[part]
        assert text.count(old)==1,part
        text=text.replace(old,new)
    return text


def variants(text):
    out={"qrsec":text}
    for key in ("m","f","w","mf","mw","fw","mfw"):
        value=apply(text,key)
        assert value==apply(text,reversed(key))
        out[key]=value
    # A wider negative control allows any exact answer without a physical property.
    new=apply(text,"mfw")
    start=new.index("ordinal or explicit and key in ('finish','color','colour','material') and re.fullmatch(")
    end=new.index(r"re.fullmatch(r'(?:i (?:prefer|like|want) )?'+re.escape(hits[0])",start)
    out["labels"]=new[:start]+"ordinal or "+new[end:]
    assert all(len(v.encode())<900000 for v in out.values())
    return out
