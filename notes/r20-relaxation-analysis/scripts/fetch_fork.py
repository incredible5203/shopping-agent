import json, sys, time, urllib.request, os, gzip
BASE = "https://api.oroagents.com/v1/public"
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "analysis-client/1.0", "Accept": "application/json", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
        return data
def fetch_feedback(ids_path, outdir):
    ids = json.load(open(ids_path))
    os.makedirs(outdir, exist_ok=True)
    for row in ids:
        eid = row[-1]
        p = os.path.join(outdir, eid + ".json")
        if os.path.exists(p) and os.path.getsize(p) > 0: continue
        time.sleep(0.6)
        try:
            data = get(f"{BASE}/episode-results/{eid}/feedback")
            open(p, "wb").write(data)
        except Exception as e:
            print("ERR", eid, e, flush=True)
if __name__ == "__main__":
    fetch_feedback(sys.argv[1], sys.argv[2])
    print("done")
