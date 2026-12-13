import json,gzip,os,glob,sys
raw='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
p=glob.glob(f'{raw}/race/*/06b1d546-b2a6-7e6d-8000-5092ead76fef/problems.json.gz')[0]
d=json.load(gzip.open(p))['body']
print(sum(os.path.exists(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz") for g in d['generated_results'] for it in g['items']['items']))
