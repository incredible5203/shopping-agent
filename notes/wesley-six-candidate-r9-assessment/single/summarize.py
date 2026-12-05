"""Summarize fresh evidence without changing any prior result bytes."""
import collections
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[2]
PROBES = PRIVATE/"notes/review-evidence/wesley-probes/round15-5ae4be8"
sys.path.insert(0,str(PROBES))
import corpora

summary={}
for stem in ("r15_s1c_heldout_replies_reworded", "r15_s4c_dishonest_labels_reworded"):
    text=(HERE/(stem+".fresh.stdout")).read_text()
    groups=collections.defaultdict(list)
    for line in text.splitlines():
        match=re.match(r"\[(S[01])\]\s+([ABC])\s+(\w+)\s+.*?->\s+(.*?)\s+steps=(\d+) q=(\d+)",line)
        if match:
            key,group,mode,outcome,steps,questions=match.groups()
            groups[(key,group,mode)].append({"outcome":outcome.strip(),"steps":int(steps),"questions":int(questions)})
    summary[stem]={"/".join(key):{"rows":len(rows),"outcomes":dict(collections.Counter(row["outcome"] for row in rows)),
                                                "question_counts":dict(collections.Counter(row["questions"] for row in rows)),
                                                "zero_step":sum(row["steps"]==0 for row in rows)} for key,rows in groups.items()}

money={}
for revision,suffix in (("current",".fresh.stdout"),("previous",".previous.fresh.stdout")):
    text=(HERE/("r15_s2_heldout_budget"+suffix)).read_text()
    groups=collections.defaultdict(list)
    for line in text.splitlines():
        match=re.match(r"\[(S[01])\] (.*?)\(expect (BUY|UNFINISHED)\)\s+->\s+(.*?)\s+steps=(\d+)",line)
        if match:
            key,phrase,expected,outcome,steps=match.groups()
            groups[key].append({"phrase":phrase.strip(),"expected":expected,"outcome":outcome.strip(),"steps":int(steps)})
    money[revision]={key:{"rows":len(rows),"correct":sum((row["expected"]=="BUY")==row["outcome"].startswith("BUY") for row in rows),
                         "wrong_purchase":sum(row["expected"]!="BUY" and row["outcome"].startswith("BUY") for row in rows),
                         "zero_step":sum(row["steps"]==0 for row in rows),
                         "purchases":sum(row["outcome"].startswith("BUY") for row in rows),"rows_detail":rows} for key,rows in groups.items()}
summary["money"]=money
summary["source_complete_split_checks"]=[]
for number,text,clauses in corpora.ALL_CONDITIONS:
    covering=corpora.covering(text,clauses)
    cursor=0
    occupied=set()
    for quote,_ in covering:
        start=text.index(quote,cursor)
        occupied.update(range(start,start+len(quote)))
        cursor=start+len(quote)
    missing="".join(c for i,c in enumerate(text) if i not in occupied and not c.isspace() and c not in ",;:—–-")
    summary["source_complete_split_checks"].append({"round":number,"text":text,"split":covering,"uncovered_material":missing})
summary["unique_condition_texts"]=len({text for _,text,_ in corpora.ALL_CONDITIONS})
summary["all_split_material_covered"]=all(not row["uncovered_material"] for row in summary["source_complete_split_checks"])
(HERE/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print(json.dumps({key:value for key,value in summary.items() if key!="source_complete_split_checks"},indent=2))
