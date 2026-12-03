# Suite 146, race 1

Competition type: ORO Bench: composed TF8 shopper situations (historical contract v3). See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `08bd64e6-c5e1-4c46-9fec-7594bd6decaa`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-10-02T19:00:24.139813. Completed (UTC): 2026-10-03T00:29:41.642184.

[Official race endpoint](https://api.oroagents.com/v1/public/races/08bd64e6-c5e1-4c46-9fec-7594bd6decaa). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **K.YOUTUBE**, version `06abf83a-e4b3-76e0-8000-cd9c842d9dbf`; recorded score `0.285`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06abf83a-e4b3-76e0-8000-cd9c842d9dbf/agent.py), [version metadata and checksum](../agents/06abf83a-e4b3-76e0-8000-cd9c842d9dbf/metadata.json), [detailed source weakness notes](../agents/06abf83a-e4b3-76e0-8000-cd9c842d9dbf/analysis.md).

Priority review surfaces from this exact source:

- Judge verification errors remain advisory after retry or near deadline. Evidence: Judge.verify (line 1635), Judge.decide (line 1662).
- No-fit model decisions can become first-candidate purchases. Evidence: Reader.candidates (line 1529), Reader.candidates (line 1537).
- Last-resort checkout retries unorderable cart items without required justification. Evidence: Checkout.bare_order (line 1805), Checkout.bare_order (line 1809).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: question (line 1066).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
