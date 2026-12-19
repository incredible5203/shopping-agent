"""Reproduce the exact histories before accepting instrumented state evidence."""
from pathlib import Path
import runpy,sys,json
L=runpy.run_path(str(Path(__file__).with_name("loomshop-Codex.py")))
TRACE=runpy.run_path("forks/fork_2/analysis/v61-plan/trace-Codex.py")["inspect"]
TRACE.__globals__.update(TRACE=("take_note","tell_total","approval_hold","reply_holds","inactive_notice","after_total",
                   "note_reply","quiet","purchase_hold","code_gate","decline_now"),
               FIELDS=("step","msg_used","msg_limit","notes","mandate","pay_term","total_told","checkout_permission",
                       "held_call","reply_failed","pending_write","cart_lines"))
KEYS={"sewing":["1/18/price/veto","2/18/reverse/stop","2/10/spare/veto","2/10/last/allow",
                "1/18/stock/allow","1/18/failed/allow","1/18/inactive/author","2/18/inactive/failed",
                "2/18/blind/allow","1/18/late/allow","2/18/spare/allow","1/15/quote_event/veto",
                "2/15/stale_note/allow","2/15/unrelated/amend"],
      "plain":["1/19/price/veto","1/19/price/stop","1/19/price/quote","1/19/plain/amend","1/19/late/allow"],
      "strict":["1/19/price/veto","1/19/price/stop","1/19/price/quote","1/19/plain/amend","1/19/late/allow"]}


def main(root):
    data={}
    for shop,keys in KEYS.items():
        db=json.loads((root/(shop+".json")).read_bytes())
        run=L["Y"]["play"] if shop=="strict" else L["fixture"](False,shop=="sewing")
        for arm in (("u61","a","am","note","amnote") if shop=="sewing" else ("u61","am")):
            pair=L["Y"]["L"]["load"](str(root/"arms"/(arm+".py")))
            raw=db["u61"]["changes"]|db[arm]["changes"]
            for key in keys:
                r=TRACE(pair,run,key)
                assert r["result"]==raw[key],(shop,arm,key)
                data[shop+"/"+arm+"/"+key]=r["trace"]
    return data


if __name__=="__main__":
    if not __debug__:raise SystemExit("Require assertions")
    print(json.dumps(main(Path(sys.argv[1])),sort_keys=True))
