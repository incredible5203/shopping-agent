# Suite 3, race 98

Competition type: Legacy ShoppingBench: Product / Shop / Voucher. See [taxonomy](../notes/competition-types.md) for task-family details and public-versus-hidden scope.

Race ID: `d01b5bf8-d106-4ecc-9b0b-bc3447e47232`. Status: `RACE_COMPLETE`.

Started (UTC): 2026-07-20T19:00:02.062868. Completed (UTC): 2026-07-21T04:00:19.041044.

[Official race endpoint](https://api.oroagents.com/v1/public/races/d01b5bf8-d106-4ecc-9b0b-bc3447e47232). The complete source record is also preserved in [manifest.json](../manifest.json).

API-recorded winner: **Nine_Spectrum**, version `06a57937-c974-7333-8000-00ad801c2b82`; recorded score `0.8889`. This can differ from the single-race raw-score maximum; see [both results in the functional index](../notes/competition-functional-index-ko.md).

[Downloaded source](../agents/06a57937-c974-7333-8000-00ad801c2b82/agent.py), [version metadata and checksum](../agents/06a57937-c974-7333-8000-00ad801c2b82/metadata.json), [detailed source weakness notes](../agents/06a57937-c974-7333-8000-00ad801c2b82/analysis.md).

Priority review surfaces from this exact source:

- Direct service routes bind this version to the historical interface. Evidence: /search/find_product (line 75), /search/view_product_information (line 80).
- Store adaptation must be tied to the sampled products and its uncertainty. Evidence: __probe_price_edges__ (line 4924).
- Literal model choices create an availability dependency. Evidence: moonshotai/Kimi-K2.6-TEE (line 1193), moonshotai/Kimi-K2.5-TEE (line 1193).
- Waits compete with the finite episode deadline. Evidence: find_products (line 1411), view_products (line 1439).

These are conditional static findings. Source-specific notes state the failure condition and proposed fix; the race record does not attribute lost points to these defects.
