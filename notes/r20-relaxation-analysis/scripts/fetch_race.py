import json, sys, time, urllib.request, os, gzip
BASE = "https://api.oroagents.com/v1/public"
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "analysis-client/1.0", "Accept": "application/json", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
        return data
out = sys.argv[1]; vid = sys.argv[2]; races = sys.argv[3:]
for rid in races:
    p = os.path.join(out, f"problems-{vid[:8]}-{rid[:8]}.json")
    if os.path.exists(p) and os.path.getsize(p) > 0: continue
    time.sleep(0.7)
    try:
        open(p, "wb").write(get(f"{BASE}/agent-versions/{vid}/problems?race_id={rid}"))
    except Exception as e:
        print("ERR", rid, e)
print("done")
