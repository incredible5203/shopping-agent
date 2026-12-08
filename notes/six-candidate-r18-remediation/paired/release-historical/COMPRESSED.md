# comparison.json is stored compressed

`comparison.json` of this run is 115954071 bytes, above GitHub's 100 MB file limit, so it is committed as `comparison.json.gz` (gzip -9 -n). Decompress it before using the paired tools on this run:

```
gunzip -k comparison.json.gz
```

SHA-256 of the uncompressed `comparison.json`: `c4fd2bf575345c28e79cc0f3388e1be26ff4b2e8b00ea3b0979a575ac6579c56`.
