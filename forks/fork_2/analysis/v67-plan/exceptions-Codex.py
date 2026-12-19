"""Verify the outstanding delay, revision and affirmative-bit failures against successful purchases."""
from pathlib import Path
import runpy,sys,json
from hashlib import sha256
D=Path(__file__).resolve().parent
T=runpy.run_path(str(D/"trace-Codex.py"))
CASES=("sign/failed-plain-change","sign/failed-plain-restore","sign/failed-reply-delay","sign/failed-reply-simple",
       "strict/failed-reply-restore","strict/failed-reply-simple","strict/failed-reply-word",
       "contact/failed-reply-both","sign/failed-reply-both","custom/failed-reply-but","sign/failed-reply-method")


def main(root):
    data=json.loads((root/"kitchen.json").read_bytes())
    output={}
    for arm in ("u66","bfp"):
        path=root/"arms"/(arm+".py")
        assert sha256(path.read_bytes()).hexdigest()==json.loads((root/"sources.json").read_bytes())["trials"][arm]["sha256"]
        pair=T["S"]["H"]["L"]["load"](str(path))
        play=T["X"]["fixture"]()
        rows=data["u66"]["changes"]|data[arm]["changes"]
        out=output[arm]={}
        for n in (1,3):
            for case in CASES:
                k=f"{n}/24/{case}"
                row,log=T["trace"](pair,play,k)
                assert rows[k]==row
                note=[e for e in log if e["method"]=="note_reply"][-1]
                flag=note.get("checkout_permission")
                out[k]=dict(allowed=row["allowed"],errors=row["errors"],paid=bool(row["bills"]),
                            bit=flag[-1] if flag else None,marker=note["held_call"],body=note["answer"],
                            holds=[e.get("out") for e in log if e["method"] in ("reply_holds","approval_hold") and e.get("out")],
                            decisions=[e["proceed"] for e in log if e["method"]=="code_gate"])
    assert {k for k,v in output["u66"].items() if v!=output["bfp"][k]}=={f"{n}/24/sign/failed-reply-both" for n in (1,3)}
    return output


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
