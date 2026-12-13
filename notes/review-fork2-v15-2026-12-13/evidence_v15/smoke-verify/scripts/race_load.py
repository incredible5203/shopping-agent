import gzip, json, glob, os, collections
def load_race(root, agents):
    """root: raw dir; agents: dict name->agent_version_id. Returns list of runs: dict(agent, item_id, family, verdict, validator, eid, steps)."""
    out=[]
    for name, av in agents.items():
        ps=glob.glob(f'{root}/race/*/{av}/problems.json.gz')
        for p in ps:
            b=json.load(gzip.open(p)); b=b.get('body',b)
            for g in b['generated_results']:
                for it in g['items']['items']:
                    eid=it.get('episode_result_id')
                    fb=f'{root}/feedback/{eid[:2]}/{eid}.json.gz' if eid else None
                    steps=None; fbody=None
                    if fb and os.path.exists(fb):
                        fbody=json.load(gzip.open(fb)); fbody=fbody.get('body',fbody)
                        steps=fbody.get('interaction') or []
                    out.append(dict(agent=name, item=it['item_id'], family=it.get('family'), verdict=it.get('verdict_status'),
                                    validator=it.get('validator_hotkey'), eid=eid, steps=steps, fb=fbody))
    return out
