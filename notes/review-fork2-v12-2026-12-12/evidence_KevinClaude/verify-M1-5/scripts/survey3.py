"""Sample product-attribute containers per detail tool (read-only)."""
import json, gzip, glob, collections
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
DET = {'DataProperties','ExaminePage','itemRead','WeighItems','inspectOffer','offerRead','examine_offer','optionsLineUp','match_up_items',
       'listingsLineUp','itemInspect','read','TechnicalData','DescribeItem','ItemInspect'}
for race, raw in RAWS.items():
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    shown = collections.Counter()
    for a in sel[:6]:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for g in doc.get('generated_results') or []:
            for it in g['items']['items'][:30]:
                eid = it['episode_result_id']
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                body = json.load(gzip.open(p[0]))['body']
                for s in body.get('interaction') or []:
                    for c in s.get('calls') or []:
                        tn = c.get('tool_name')
                        if tn in DET and shown[tn] < 1:
                            shown[tn] += 1
                            print(race, tn, 'OBS', json.dumps(c.get('observation'))[:900])
