# fork_4 · Based on public Hero v1

| Provenance | Record |
| --- | --- |
| Public source | [Hero v1](https://api.oroagents.com/v1/public/agent-versions/06b1d486-c5b2-70e7-8000-2336ebb6c310), version `06b1d486-c5b2-70e7-8000-2336ebb6c310`, winner of [race 55](https://api.oroagents.com/v1/public/races/743d92b6-7b21-471a-83db-e42f9459ab1e) |
| Source bytes and SHA-256 | 900,852 · `050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f` |
| Release observation | `RELEASED`, available 2026-12-16 01:26:39.417679 UTC. Downloaded through the public API on 2026-12-17 at 01:53:39 UTC. [Metadata and race evidence](../../winners/research/hero-2026-12-17/README.md) |
| Unmodified original | [winners/research/hero-2026-12-17/sources/06b1d486-c5b2-70e7-8000-2336ebb6c310/agent.py](../../winners/research/hero-2026-12-17/sources/06b1d486-c5b2-70e7-8000-2336ebb6c310/agent.py), archived without execution |
| Working source | [agent.py](agent.py) · [build output](dist/agent.py) · [shared builder](../fork_1/build_fork.py) |
| Former paths | None. The user retired [fork_3](../fork_3/RETIRED) and selected Hero as the new independent line on December 17, 2026. |

## Versions

| Version and date | Build and identity | Bytes and SHA-256 | Checks and paid evaluations | Submission and status |
| --- | --- | --- | --- | --- |
| [v0](agent_v0.py) · 2026-12-17 | `c510d5c21af4a67390d0857fa9a82f64ac3230f1` · no added identity | 900,852 · `050a07efbd371cf12b466de93fbcfadd13c89fd1fbf5a4a308c9fc3f69ae4e8f` | [Record](agent_v0.json) · [size failed](analysis/v0/build-gate.json) · [paid comparison, 47/74](analysis/v2-eval/README.md) | No submission, wallet or hotkey. **Reference only, release on hold.** |
| [v1 archive](agent_v1.py) · 2026-12-17 | `63c0c26a2feb21fe53308f07bf8f87e2e5c8f200` · A–F | 898,354 · `1667a461cc897cc57cf0a4e6cfd0ada4babad95a765090eee09068a4d3105a75` | [Build and controls](analysis/v1-build/README.md) · [independent review](analysis/v1-build/independent/README.md) · offline only | [Preserved from the verified v1 distribution](agent_v1.json) at `e471ca0d2` when v2 was frozen. Superseded, never submitted. |
| [v2](agent_v2.py) · 2026-12-17 | `dad7be463dd4cbbce62e874c2f8a81ac3b58e018` · A–D · [freeze input `9f023db6c`](agent_v2.json) | 899,888 · `8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846` | [Build and controls](analysis/v2-build/README.md) · [independent signoff](analysis/v2-build/out/signoff.json) · [freeze gate](dist/gate-v2.json) · [paid comparison, 44/74](analysis/v2-eval/README.md) | **Frozen, release on hold.** No submission, wallet or hotkey. |
| [v3 history](analysis/v3-build/README.md) · 2026-12-17 | `15393cfb24a079e0feb74d87ad98b5c2dd932cc9` · V, E, P, C | 899,314 · `f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7` | [Build and verification](analysis/v3-build/README.md) · [execution evidence](analysis/v3-build/out/distribution.json) · offline only | Superseded without freezing or submission. Stock retry unresolved. |
| [v4 history](analysis/v4-build/README.md) · 2026-12-17 | `5110ee7726b8507fd7b666ace9a4db7b31445eef` · single-use approval with procedure checks | 899,994 · `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f` | [Build and verification](analysis/v4-build/README.md) · [independent review](analysis/v4-build/independent/duties.json) · offline only | Superseded without freezing or submission. |
| [v5](agent_v5.py) · 2026-12-17 | `a137b575d638f86e2f3afd4dbabe9a57ae05f619` · duplicate purchase check, secondary cancellation and verified closing notice | 899,995 · `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e` | [Build](analysis/v5-build/README.md) · [receipt correction](analysis/v5-build/correction/README.md) · [independent review](analysis/v5-build/independent/duties.json) · [freeze input `16531ebbd`](agent_v5.json) · [gate](dist/gate-v5.json) | **Frozen. Hold release.** No paid evaluation, submission, wallet or hotkey. |
| [v6 history](analysis/v6-build/README.md) · 2026-12-17 | `e61fb577e7511a98628d58ab822d47d75eb91d72` · explicit single-item cancellation on a shared terminal tool | 899,982 · `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906` | [Build](analysis/v6-build/out/build.json) · [execution](analysis/v6-build/out/execution-distribution.json) · [independent review](analysis/v6-build/independent/approval/README.md) · offline only | **Hold release.** Unfrozen. No submission, wallet or hotkey. |
| [v7](agent_v7.py) · 2026-12-17 | `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426` · single-use approval and payment exit safeguards | 899,791 · `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9` | [Build](analysis/v7-build/out/build.json) · [checks](analysis/v7-build/out/verified.json) · [independent review](analysis/v7-build/independent/fresh/README.md) · [freeze input `50e6928de`](agent_v7.json) · [gate](dist/gate-v7.json) | **Frozen. Hold release.** No submission, wallet or hotkey. |
| [v8 capacity](analysis/v8-plan/README.md) · 2026-12-17 | `d631f297d6f2da170629093c4f7f6a396f6250fc` · block indentation only | 825,901 · `ddec1999f4526aedb404640170cb3389bb159bc697ea50095d8bae046512002b` | [Build](analysis/v8-plan/out/build.json) · [verification](analysis/v8-plan/verified.json) · [independent review](analysis/v8-plan/independent/README.md) | Superseded by the functional build. No v8 freeze, paid evaluation or submission. |
| [v8](agent_v8.py) · 2026-12-17 | `b32ebe23801326409039d9f8a505e4facd3e85bf` · receipt and inference guards | 828,657 · `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f` | [Build](analysis/v8-build/out/build.json) · [verification](analysis/v8-build/out/verified.json) · [independent review](analysis/v8-build/independent/transfer/README.md) · [freeze input `d5f63d891`](agent_v8.json) · [gate](dist/gate-v8.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v9](agent_v9.py) · 2026-12-17 | `42d86e1ba7613c560e6e1b694b6da38a084643c7` · payment timing, cart refreshes and exit restrictions | 837,091 · `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f` | [Build](analysis/v9-build/out/build.json) · [verification](analysis/v9-build/out/verified.json) · [independent review](analysis/v9-build/independent/transfer/README.md) · [freeze input `714f53932`](agent_v9.json) · [gate](dist/gate-v9.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v10](agent_v10.py) · 2026-12-17 | `36841a08dfe64d0bfd1fd9968f545d99492bf346` · payment evidence, cart edits and follow-up duties | 838,145 · `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5` | [Build](analysis/v10-build/out/build.json) · [verification](analysis/v10-build/out/verified.json) · [independent review](analysis/v10-build/independent/transfer/README.md) · [freeze input `6e4fc2548`](agent_v10.json) · [gate](dist/gate-v10.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v11](agent_v11.py) · 2026-12-17 | `9d7825549c6f119b48d1af4eb922d79c1977d7fa` · payment evidence, prior exit disclosures and required endings | 841,425 · `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4` | [Build](analysis/v11-build/out/build.json) · [verification](analysis/v11-build/out/verified.json) · [independent review](analysis/v11-build/independent/transfer/README.md) · [freeze input `5cc2794cb`](agent_v11.json) · [gate](dist/gate-v11.json) | **Frozen. Submitted by operator.** [ridge/hot2 · fork4 v1 · 0.7834 · race 57 qualifier](../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/README.md) |
| [v12](agent_v12.py) · 2026-12-18 | `d32e67976c02ff2f36559738323cd4633b79704b` · missing payment steps, repeated disclosures and explicit closing instructions | 844,626 · `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01` | [Build](analysis/v12-build/README.md) · [verification](analysis/v12-build/out/verified.json) · [independent review](analysis/v12-build/independent/receipt/README.md) · [freeze input `bfe8385af`](agent_v12.json) · [gate](dist/gate-v12.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v13](agent_v13.py) · 2026-12-18 | `e323c2dbb0794cd89db41578a110614b795ea0dd` · receipt delivery, identical carts, action limits and repeated warnings | 849,080 · `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e` | [Build](analysis/v13-build/README.md) · [verification](analysis/v13-build/out/verified.json) · [independent review](analysis/v13-build/independent/transfer/README.md) · [freeze input `17b485e29`](agent_v13.json) · [gate](dist/gate-v13.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v14 history](analysis/v14-build/README.md) · 2026-12-18 | `c8e9f44c887e8217136fe4c2c27d9ee9adada82d` · explicit charges, repeat payments, exit effects and delayed action limits | 857,045 · `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654` | [Gate](analysis/v14-build/out/build.json) · [verification](analysis/v14-build/out/verified.json) · [independent review](analysis/v14-build/independent/transfer/README.md) | Superseded without freezing, paid evaluation or submission. |
| [v15 history](analysis/v15-build/README.md) · 2026-12-18 | `5f22697e23613b099e8353124011fcc910d16be5` · required endings, payment stops, unchanged cart continuity and remaining actions | 857,674 · `d03ee01162d5cf1e9d3868d9826006ed37b960d2b222c3a022460a44b9ab7fa6` | [Gate](analysis/v15-build/out/build.json) · [verification](analysis/v15-build/out/verified.json) · [new store](analysis/v15-build/out/challenge.json) | Historical build. No freeze, paid evaluation or submission. |
| [v16](agent_v16.py) · 2026-12-18 | `0b7be3a4db98bf8609da0135815064081fa13d5e` · evidence for product displays and explicit replacement duties | 863,741 · `e5b6af880504eab1e17ec9c720c599212505a4e26533e50516ba18d87414038e` | [Gate](analysis/v16-build/out/build.json) · [verification](analysis/v16-build/out/verified.json) · [new shop](analysis/v16-build/out/fresh.json) · [build](analysis/v16-build/README.md) · [freeze input `cfafcb0e2`](agent_v16.json) · [freeze gate](dist/gate-v16.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v17](agent_v17.py) · 2026-12-18 | `3f6391defe521d1137f2c9ddf5f1a69955bbce8a` · Respect current shopper objections and preserve inventory holds across verified grouped reads | 866,561 · `434661872a8388a73974fbcbed2c7cee798a0fcd6b25e7db61c22cf8eeef919c` | [Gate](dist/gate-v17.json) · [verification](analysis/v17-build/out/verified.json) · [build](analysis/v17-build/README.md) · [record](agent_v17.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v18](agent_v18.py) · 2026-12-18 | `69384e06f5b8429f34661da73ffb999d88a45a3e` · Honor product objections, check the final payable ceiling and send requested cancellation notices once | 871,136 · `c0889712259b84373abde7f1557c78396050f10e7cfa76cff50036888515180b` | [Gate](dist/gate-v18.json) · [verification](analysis/v18-build/out/verified.json) · [build](analysis/v18-build/README.md) · [record](agent_v18.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v19](agent_v19.py) · 2026-12-18 | `6202a7bd5a2733ea32cb86e6c119d5d99eb710b7` · Check displayed claims, keep consecutive replies attached to the offer and verify delivery separately from total | 874,869 · `4dfeccec1ac20c071d126467583774f31313f812012e6c0519651565387a9ee7` | [Gate](dist/gate-v19.json) · [verification](analysis/v19-build/out/verified.json) · [build](analysis/v19-build/README.md) · [record](agent_v19.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v20](agent_v20.py) · 2026-12-18 | `5a9ca4da5bb430dd848a476a14ae35bb4e934163` · Guard payment retries through exact cart refreshes and check offer claims and conditional totals | 877,672 · `f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7` | [Gate](dist/gate-v20.json) · [verification](analysis/v20-build/out/verified.json) · [build](analysis/v20-build/README.md) · [record](agent_v20.json) | **Frozen. Hold release.** [Paid local simulation](../../notes/race52-57-simulation-Codex/results-Codex.md) after freeze, 360/540. No submission. |
| [v21](agent_v21.py) · 2026-12-18 | `c3b6a6ed51b2fdb5c185ea2becb3a4eebd695173` · exact category fields, partial detail refreshes and payment retries | 882,395 · `db526809967f7212d7bf2071e10def74b3090a9e71097b0ab359e44fcea9432a` | [Gate](dist/gate-v21.json) · [verification](analysis/v21-build/out/verified.json) · [build](analysis/v21-build/README.md) · [record](agent_v21.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v22](agent_v22.py) · 2026-12-18 | `a7fc97c79e0c0c3899c9cf3d1950e57c16d0cdfe` · live approval, pending payments and initial listing evidence | 886,559 · `6d62cc5da8a83227d373fb4f349c4bf5512bbf05d397d8d81a0067c5196967d5` | [Gate](dist/gate-v22.json) · [verification](analysis/v22-build/out/verified.json) · [build](analysis/v22-build/README.md) · [record](agent_v22.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v23](agent_v23.py) · 2026-12-18 | `ba1220f77345d3c527554861e8ec7da21002aac5` · payment refresh, explicit approval, required preferences and offer checks | 889,890 · `8a88e83eb0a0f68ccdaa954737fa94b70beb723a74aff6fd20677dce879d9318` | [Gate](dist/gate-v23.json) · [verification](analysis/v23-build/out/verified.json) · [build](analysis/v23-build/README.md) · [record](agent_v23.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v24](agent_v24.py) · 2026-12-18 | `5f06f186c6b77ca29ecfbdcfde1fc8d930ceaa4d` · currency warnings, required buyer replies and listing descriptions | 892,546 · `46fe57fe01e443b1b27e7c4d71784e3656773b9d65799e6c6e65961af995b732` | [Gate](dist/gate-v24.json) · [verification](analysis/v24-build/out/verified.json) · [build](analysis/v24-build/README.md) · [record](agent_v24.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v25](agent_v25.py) · 2026-12-18 | `58fc8fcb192c135089b641e6065beca5b6da20dd` · carry payment warnings across edits and bind exact preferences to the question | 894,334 · `8bdbb4252171f1872ecef344d0fb966f00dd73cf672fd3d2d63a3775ab3dd588` | [Gate](dist/gate-v25.json) · [verification](analysis/v25-build/out/verified.json) · [build](analysis/v25-build/README.md) · [record](agent_v25.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v26](agent_v26.py) · 2026-12-18 | `7d7e4090ce6b7dfeeb9eae7f86cbecd96aa702f2` · approval conflicts, permanent stock loss, fabric answers and color offers | 896,722 · `e5b523bf23afe4cea7d70ff92ae6b5a61da71b8e75876df026ed46387978a6ec` | [Gate](dist/gate-v26.json) · [verification](analysis/v26-build/out/verified.json) · [build](analysis/v26-build/README.md) · [record](agent_v26.json) | **Frozen. Hold release.** [Paid evaluation](analysis/v26-eval/README.md) · 371/540. No submission. |
| [v27](agent_v27.py) · 2026-12-18 | `7aeab528e7e07eb1b7695b05c20933b6781d2389` · Preserve named requirements after rejected group reads, clarify order requests and check fabric replies | 897,749 · `ec474d6658ab4fb96af2c5dfbeb14dec18eb80a4b3081d812955ca0c007a7abf` | [Gate](dist/gate-v27.json) · [verification](analysis/v27-build/out/verified.json) · [build](analysis/v27-build/README.md) · [record](agent_v27.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v28](agent_v28.py) · 2026-12-18 | `29b6b75c54d2a5633236daa78eb67fe575cd5f91` · Respect buyer holds and mandatory payment exits, retain product constraints after grouped reads and check fabric choices | 898,942 · `4ad23332e2882977f048467f2f6f5b75f54173dd58881958015eb34a72beacdc` | [Gate](dist/gate-v28.json) · [verification](analysis/v28-build/out/verified.json) · [build](analysis/v28-build/README.md) · [record](agent_v28.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v29](agent_v29.py) · 2026-12-18 | `fb46397f2babf94215563e669e4ccbc738be1ed7` · Honor scoped buyer withdrawals and material choices, preserve requirements and verify approvals after grouped product reads | 892,000 · `fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9` | [Gate](dist/gate-v29.json) · [verification](analysis/v29-build/out/verified.json) · [build](analysis/v29-build/README.md) · [record](agent_v29.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v30](agent_v30.py) · 2026-12-18 | `580150680f86fb2e9bcc9cd0aac7f186fea88a23` · Retain product vetoes, validate grouped approval, honor precise holds and prevent a repeat after mandatory payment exit | 894,404 · `9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9` | [Gate](dist/gate-v30.json) · [verification](analysis/v30-build/out/verified.json) · [build](analysis/v30-build/README.md) · [record](agent_v30.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v31](agent_v31.py) · 2026-12-19 | `bf156851c4a99fbc9c66562d0e6c26d3809bc599` · Bind renewed approval to current terms, preserve shopper holds and refresh exact product evidence | 897,107 · `11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5` | [Gate](dist/gate-v31.json) · [verification](analysis/v31-build/out/verified.json) · [build](analysis/v31-build/README.md) · [record](agent_v31.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v32](agent_v32.py) · 2026-12-19 | `e422b0a1dc01af7d71a1dacf50b1931d93b1eab6` · Preserve explicit product conflicts, respect shopper delays and verify scoped fabric proposals | 897,906 · `2faf11d4229c33f6f91de26d595d5b6aa8bea089752c9ca5e73ea35fc76c4cdc` | [Gate](dist/gate-v32.json) · [verification](analysis/v32-build/out/verified.json) · [build](analysis/v32-build/README.md) · [record](agent_v32.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v33](agent_v33.py) · 2026-12-19 | `ea1392cf736ec3e83bd20287609b12bf36d9280c` · Preserve corroborated item conflicts and honor explicit instructions to await a shopper reply | 898,327 · `bb8755ebbc554e2e62f0c48e377e67da2c4bbc7be5d9da720470f08e1e6a6a3a` | [Gate](dist/gate-v33.json) · [verification](analysis/v33-build/out/verified.json) · [build](analysis/v33-build/README.md) · [record](agent_v33.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v34](agent_v34.py) · 2026-12-19 | `c6d814e14a7d2afd8caf4d306459fb6c1aab306d` · Refresh item evidence and respect explicit secondary holds | 898,637 · `a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143` | [Gate](dist/gate-v34.json) · [verification](analysis/v34-build/out/verified.json) · [build](analysis/v34-build/README.md) · [record](agent_v34.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v35](agent_v35.py) · 2026-12-19 | `d0a4501b0eb63d8cb69ef49414338aaf9f42dfcb` · Check actual revised quantities and verify bounded decline notices | 899,995 · `ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654` | [Gate](dist/gate-v35.json) · [verification](analysis/v35-build/out/verified.json) · [build](analysis/v35-build/README.md) · [record](agent_v35.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v36](agent_v36.py) · 2026-12-19 | `3666ed82b28138ff2f62d4d1407ae7b6a42a4f54` · Share page feedback and validate complete end notices and delivery evidence | 899,700 · `debbb44331b9c4aa0e0a606f1240e9175db417bdc5ee453951774944afbf88c5` | [Gate](dist/gate-v36.json) · [verification](analysis/v36-build/out/verified.json) · [build](analysis/v36-build/README.md) · [record](agent_v36.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v37](agent_v37.py) · 2026-12-19 | `63d986db0b55b7af1990cc00459299924bb513f9` · Protect variant switches, subsequent corrections and end notices after grouped reads | 899,616 · `4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46` | [Gate](dist/gate-v37.json) · [verification](analysis/v37-build/out/verified.json) · [build](analysis/v37-build/README.md) · [record](agent_v37.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v38](agent_v38.py) · 2026-12-19 | `71736ba4012394143c251949549adfeab81ec86e` · Preserve rejected variant evidence across unconfigured price changes | 899,856 · `84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143` | [Gate](dist/gate-v38.json) · [verification](analysis/v38-build/out/verified.json) · [build](analysis/v38-build/README.md) · [record](agent_v38.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v39](agent_v39.py) · 2026-12-19 | `6115d9f82aef4c27a4a5415a3aa2a780fee8f345` · Verify empty cart recovery before declining with protected consent and payment checks | 899,490 · `caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c` | [Gate](dist/gate-v39.json) · [verification](analysis/v39-build/out/verified.json) · [build](analysis/v39-build/README.md) · [record](agent_v39.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v40](agent_v40.py) · 2026-12-19 | `e7894d1d443a47de9688f6727ed9ed78e0d1777c` · Bind empty recovery to field evidence, ownership, approval and receipt continuity | 899,912 · `3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284` | [Gate](dist/gate-v40.json) · [verification](analysis/v40-build/out/verified.json) · [build](analysis/v40-build/README.md) · [record](agent_v40.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v41](agent_v41.py) · 2026-12-19 | `26adf6ab5a26817e8d2fe07e8c7af701dbf205c5` · Prove and reuse an unchanged held basket with no edits or cleanup | 899,952 · `c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a` | [Gate](dist/gate-v41.json) · [verification](analysis/v41-build/out/verified.json) · [build](analysis/v41-build/README.md) · [record](agent_v41.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v42](agent_v42.py) · 2026-12-19 | `3c242506941bdb366b6a4a42a177a0c678695ce3` · Check permission amounts against the current cart before dispatch | 899,084 · `4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296` | [Gate](dist/gate-v42.json) · [verification](analysis/v42-build/out/verified.json) · [build](analysis/v42-build/README.md) · [record](agent_v42.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v43](agent_v43.py) · 2026-12-19 | `f320ba2be21e126312bf9b92404dca308567ff3b` · Bind approval replies to the order state at dispatch | 899,543 · `c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad` | [Gate](dist/gate-v43.json) · [verification](analysis/v43-build/out/verified.json) · [build](analysis/v43-build/README.md) · [record](agent_v43.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v44](agent_v44.py) · 2026-12-19 | `0fee00cd7f119ab47c411b4209dd98664e80d2ea` · Normalize whole prices and revalidate grants before purchase | 899,907 · `914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152` | [Gate](dist/gate-v44.json) · [verification](analysis/v44-build/out/verified.json) · [build](analysis/v44-build/README.md) · [record](agent_v44.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v45](agent_v45.py) · 2026-12-19 | `ad01e1ef22b0e4bcfc2feb0c2fdc558e859f466c` · Bind listing identity and verify fee statements and order-total approvals | 899,927 · `551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a` | [Gate](dist/gate-v45.json) · [verification](analysis/v45-build/out/verified.json) · [build](analysis/v45-build/README.md) · [record](agent_v45.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v46](agent_v46.py) · 2026-12-19 | `ef45d30e64af00752937b76ca096d23f9e1ab350` · Validate delivery failures and explicit payable amounts | 899,109 · `8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce` | [Gate](dist/gate-v46.json) · [verification](analysis/v46-build/out/verified.json) · [build](analysis/v46-build/README.md) · [record](agent_v46.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v47](agent_v47.py) · 2026-12-19 | `328924b5c191b2eabeb44ea8f0c57ae515ef71f0` · Guard checkout and retain verified answers across repeated questions | 899,833 · `d99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449` | [Gate](dist/gate-v47.json) · [verification](analysis/v47-build/out/verified.json) · [build](analysis/v47-build/README.md) · [record](agent_v47.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v48](agent_v48.py) · 2026-12-19 | `a627e1ec344931050d688c3f2729b686eee47979` · Validate approval delivery, unsupported charges and repeated field answers | 899,806 · `23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd` | [Gate](dist/gate-v48.json) · [verification](analysis/v48-build/out/verified.json) · [build](analysis/v48-build/README.md) · [record](agent_v48.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v49](agent_v49.py) · 2026-12-19 | `2c30c53d37b610c62069302fecd0816199f2f7f9` · Block unsupported additional tax rates and handling surcharges before approval | 899,342 · `48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6` | [Gate](dist/gate-v49.json) · [verification](analysis/v49-build/out/verified.json) · [build](analysis/v49-build/README.md) · [record](agent_v49.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v50](agent_v50.py) · 2026-12-19 | `c80a4089bae7571e67dda042f875fe7cf05a4d7d` · Check positive padded and fractional tax rates and named surcharges before approval | 899,375 · `dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10` | [Gate](dist/gate-v50.json) · [verification](analysis/v50-build/out/verified.json) · [build](analysis/v50-build/README.md) · [record](agent_v50.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v51](agent_v51.py) · 2026-12-19 | `f6a119970d2b55598e35bef2a423651b3839aec1` · Block conflicting nested approval replies on the current basket | 899,706 · `9390961a62879ca81cbb642f9dd8a396066434588105fb735a8f41a55148ccae` | [Gate](dist/gate-v51.json) · [verification](analysis/v51-build/out/verified.json) · [build](analysis/v51-build/README.md) · [record](agent_v51.json) | **Frozen.** [Operator reported a similarity rejection](../../notes/submissions/fork4-v51-2026-12-19/README.md). Requested oro/hot1, song. No confirmed remote version. |
| [v52](agent_v52.py) · 2026-12-19 | `46ff67094590df4320d00fed90af2e3ce5b79b6b` · Read consistent nested responses before granting an order | 899,763 · `6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c` | [Gate](dist/gate-v52.json) · [verification](analysis/v52-build/out/verified.json) · [build](analysis/v52-build/README.md) · [record](agent_v52.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v53](agent_v53.py) · 2026-12-19 | `7c7f9238446a7e98c9707c04f346ca71c0be35e1` · Require agreement across paired refusal fields before granting an order | 899,820 · `df42f29b7e52b1ecef632e656bcb05dfa4eb20d1b2d3e162f8088e46a85ae1cf` | [Gate](dist/gate-v53.json) · [verification](analysis/v53-build/out/verified.json) · [build](analysis/v53-build/README.md) · [record](agent_v53.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v54](agent_v54.py) · 2026-12-20 | `654564d52d1c487b2a3af452bd4ec48f35594fa4` · Bound wider lists and fields when checking an order for conflicting approval | 899,834 · `ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b` | [Gate](dist/gate-v54.json) · [verification](analysis/v54-build/out/verified.json) · [build](analysis/v54-build/README.md) · [record](agent_v54.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v55](agent_v55.py) · 2026-12-20 | `404ddaf224347e2b9da3c6ab52f5455ec0cbab07` · Validate recovery cart receipts before updating local lines and approval | 899,969 · `08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df` | [Gate](dist/gate-v55.json) · [verification](analysis/v55-build/out/verified.json) · [build](analysis/v55-build/README.md) · [record](agent_v55.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v56](agent_v56.py) · 2026-12-20 | `3be35015cffd9ce4bd3d7b4753d95e75861b2fec` · Share seven receipt checks while preserving field access order | 899,379 · `dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67` | [Gate](dist/gate-v56.json) · [verification](analysis/v56-build/out/verified.json) · [build](analysis/v56-build/README.md) · [record](agent_v56.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v57](agent_v57.py) · 2026-12-20 | `b5844e3ce6248f0d0cff0a1c505a1d5a3551df0d` · Stop prohibited follow-up calls on verified current payment replies | 899,892 · `e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e` | [Gate](dist/gate-v57.json) · [verification](analysis/v57-build/out/verified.json) · [build](analysis/v57-build/README.md) · [record](agent_v57.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v58](agent_v58.py) · 2026-12-20 | `82425297784d645b20e689962b3b423ca7f1bbf0` · Stop follow-up calls on explicit positive operation fees | 899,804 · `b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad` | [Gate](dist/gate-v58.json) · [verification](analysis/v58-build/out/verified.json) · [build](analysis/v58-build/README.md) · [record](agent_v58.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v59](agent_v59.py) · 2026-12-20 | `ce84d52ea242c0304c51257e2f0a3fe6f6276b32` · Focus a single available question and reject conflicting purchase permission | 898,817 · `d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336` | [Gate](dist/gate-v59.json) · [verification](analysis/v59-build/out/verified.json) · [build](analysis/v59-build/README.md) · [record](agent_v59.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v60](agent_v60.py) · 2026-12-20 | `9435a8ef5d7c9871de96d959182425a837a33fbe` · Withhold orders when a qualified purchase refusal conflicts with a later action | 898,951 · `004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8` | [Gate](dist/gate-v60.json) · [verification](analysis/v60-build/out/verified.json) · [build](analysis/v60-build/README.md) · [record](agent_v60.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v61](agent_v61.py) · 2026-12-20 | `b231b9ded6a328341710f66fbf1502417e918f18` · Skip optional recovery work after the only quoted permission reply exhausts contact | 899,269 · `2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673` | [Gate](dist/gate-v61.json) · [verification](analysis/v61-build/out/verified.json) · [build](analysis/v61-build/README.md) · [record](agent_v61.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v62](agent_v62.py) · 2026-12-20 | `2c5fbcb106f354daf9f87f78c04b456609ab5111` · Withhold conflicting purchase permission and stop the current approval step | 899,712 · `73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150` | [Gate](dist/gate-v62.json) · [verification](analysis/v62-build/out/verified.json) · [build](analysis/v62-build/README.md) · [record](agent_v62.json) | **Frozen. Hold release.** No paid evaluation or submission. |
| [v63](agent_v63.py) · 2026-12-20 | `dcaed7013c76c6e5612ebfd4a39476156dcde853` · Pause single historical answers and deny conflicting approval with a short Yes bridge | 899,974 · `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284` | [Gate](dist/gate-v63.json) · [verification](analysis/v63-build/out/verified.json) · [build](analysis/v63-build/README.md) · [record](agent_v63.json) | **Accepted on ridge/hot2 as kite v1.** [Receipt](../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) · `06b280a4-e8c6-7f6b-8000-13890219d62f` · qualifying 0.7334. |
| [v64](agent_v64.py) · 2026-12-20 | `556637ca66d4c45f0f41675fac689cc2ee13582b` · Shared receipt predicate and pause for a historical answer with numeric companions | 899,992 · `df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0` | [Gate](dist/gate-v64.json) · [verification](analysis/v64-build/out/verified.json) · [build](analysis/v64-build/README.md) · [record](agent_v64.json) | **Frozen.** No paid evaluation or submission. |
| [v65](agent_v65.py) · 2026-12-20 | `2feea9c6b862ce6d5b861cae2eab1fab6a35b471` · Require agreement beside historical answers and honor delivered cancellations | 899,994 · `6d5049eb93273a03772bded68b412b2d360d844a06cc8e62ab8797d43316bf33` | [Gate](dist/gate-v65.json) · [verification](analysis/v65-build/out/verified.json) · [build](analysis/v65-build/README.md) · [record](agent_v65.json) | **Frozen.** No paid evaluation or submission. |
| [v66](agent_v66.py) · 2026-12-20 | `8a416a10412c76e361d359f6bb93a132726df719` · Require current approval beside additional historical labels in short receipts | 899,929 · `15b156aeddc7abb28ee7fdf5350d6e5d1fb3a640f54731558d64824aac69ef39` | [Gate](dist/gate-v66.json) · [verification](analysis/v66-build/out/verified.json) · [build](analysis/v66-build/README.md) · [record](agent_v66.json) | **Frozen.** No paid evaluation or submission. |
| [v67](agent_v67.py) · 2026-12-21 | `a71c44cc9e17c809d321b65f74c0ac0e4e8ff8e4` · Withhold stale order authority in wider replies with a single live answer | 899,989 · `c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284` | [Gate](dist/gate-v67.json) · [verification](analysis/v67-build/out/verified.json) · [build](analysis/v67-build/README.md) · [record](agent_v67.json) | **Frozen.** No paid evaluation or submission. |
| [v68](agent_v68.py) · 2026-12-21 | `b3acd9f1fd10a695daa8fe89be27a59fcbf71180` · Honor mandatory exit after a verified failed payment with no retry | 899,991 · `dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce` | [Gate](dist/gate-v68.json) · [verification](analysis/v68-build/out/verified.json) · [build](analysis/v68-build/README.md) · [record](agent_v68.json) | **Frozen.** No paid evaluation or submission. |
| [v69](agent_v69.py) · 2026-12-21 | `81987107e8cd9e4522ddbb29dbbb1800b8bb45b8` · Reuse equivalent label normalization and remove unused notice state | 899,744 · `0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2` | [Gate](dist/gate-v69.json) · [verification](analysis/v69-build/out/verified.json) · [build](analysis/v69-build/README.md) · [record](agent_v69.json) | **Frozen.** No paid evaluation or submission. |
| [v70](agent_v70.py) · 2026-12-21 | `bc5b1f2f44c7b063872b65825a06c3c625c3f761` · Stop immediate duplicate checkout after an exact paid receipt | 899,829 · `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc` | [Gate](dist/gate-v70.json) · [verification](analysis/v70-build/out/verified.json) · [build](analysis/v70-build/README.md) · [record](agent_v70.json) | **Frozen.** No paid evaluation or submission. |
| [v71](agent_v71.py) · 2026-12-21 | `b147d00fa48781bed21ba69e13c01d50bd7d11c3` · Protect exact recorded payments across identical cart writes and share selection and accounting | 899,883 · `060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12` | [Gate](dist/gate-v71.json) · [verification](analysis/v71-build/out/verified.json) · [build](analysis/v71-build/README.md) · [record](agent_v71.json) | **Frozen.** No paid evaluation or submission. |
| [v72](agent_v72.py) · 2026-12-21 | `f43585a2cdaac0065822778ff2cbf455f79999af` · Record paid orders on verified delivery and share total disclosure checks | 899,959 · `af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77` | [Gate](dist/gate-v72.json) · [verification](analysis/v72-build/out/verified.json) · [build](analysis/v72-build/README.md) · [record](agent_v72.json) | **Frozen.** No paid evaluation or submission. |
| [v73](agent_v73.py) · 2026-12-21 | `6c0793a73a7ae3afb34720f752fe28b60370637b` · Preserve confirmed payments through explicit retry denials and share reply fields | 899,977 · `c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730` | [Gate](dist/gate-v73.json) · [verification](analysis/v73-build/out/verified.json) · [build](analysis/v73-build/README.md) · [record](agent_v73.json) | **Frozen.** No paid evaluation or submission. |
| [v74](agent_v74.py) · 2026-12-21 | `a79a76ba4d6e7bfaa8a2f3f2184bc43a9e728a76` · Check public offers and revised buyer choices while sharing the one-unit permission condition | 899,871 · `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9` | [Gate](dist/gate-v74.json) · [verification](analysis/v74-build/out/verified.json) · [build](analysis/v74-build/README.md) · [record](agent_v74.json) | **Frozen.** No paid evaluation or submission. |
| [v75](agent_v75.py) · 2026-12-21 | `2385114d81fe199f3cafe5f0b29d610158a91d1e` · Honor buyer requests to defer a decision on the current offer and share the delivery condition suffix | 899,912 · `23283053d8ebd15d5ae56e9a12ae9e43af96f4e2f809aa364292edaff86f4c0d` | [Gate](dist/gate-v75.json) · [verification](analysis/v75-build/out/verified.json) · [build](analysis/v75-build/README.md) · [record](agent_v75.json) | **Frozen.** No paid evaluation or submission. |
| [v76](agent_v76.py) · 2026-12-21 | `5cc69d82c98a74685e6fe1d4b8421740610e8bec` · Suppress an immediate repeat order after standalone confirmation and a fresh identified payment | 899,991 · `b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb` | [Gate](dist/gate-v76.json) · [verification](analysis/v76-build/out/verified.json) · [build](analysis/v76-build/README.md) · [record](agent_v76.json) | **Frozen.** No paid evaluation or submission. |
| [v77](agent_v77.py) · 2026-12-21 | `7edbaae761b1013fda38b8e77a878c7e9b4104fc` · Check stated single-item prices in outgoing order questions when currencies agree | 899,930 · `cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda` | [Gate](dist/gate-v77.json) · [verification](analysis/v77-build/out/verified.json) · [build](analysis/v77-build/README.md) · [record](agent_v77.json) | **Frozen.** No paid evaluation or submission. |
| [v78](agent_v78.py) · 2026-12-21 | `cc0b5962c0c2df0d2b66027cf8631780674d2635` · Check leading currencies and decimal commas on order questions and share the cart walk | 899,593 · `9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b` | [Gate](dist/gate-v78.json) · [verification](analysis/v78-build/out/verified.json) · [build](analysis/v78-build/README.md) · [record](agent_v78.json) | **Frozen.** No paid evaluation or submission. |
| [v79](agent_v79.py) · 2026-12-21 | `dd60300a6701892d0f3b156811f40450106cf831` · Check current single-item approvals against explicit color and material conflicts | 899,992 · `87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192` | [Gate](dist/gate-v79.json) · [verification](analysis/v79-build/out/verified.json) · [build](analysis/v79-build/README.md) · [record](agent_v79.json) | **Frozen.** No paid evaluation or submission. |
| [v80](agent_v80.py) · 2026-12-21 | `98b1931978abf941b7e18aa79a518bed03f83cdb` · Share the basic color check and recognize grey and terminal NOW | 899,974 · `2aff026ee8325c40fde0f75bac3cfde463b6011b4e58cd983ecfd386651e5787` | [Gate](dist/gate-v80.json) · [verification](analysis/v80-build/out/verified.json) · [build](analysis/v80-build/README.md) · [record](agent_v80.json) | **Frozen.** No paid evaluation or submission. |
| [v81](agent_v81.py) · 2026-12-21 | `e4bd1afff2e3a65fabce60af83798f3ba8c5b90e` · Share opening search values and distinguish reported instructions from buyer consent | 899,976 · `ed0ae5cd4b38b5672b799a20dee890e306a7f28a4c02943823f194ad3d9a65ad` | [Gate](dist/gate-v81.json) · [verification](analysis/v81-build/out/verified.json) · [build](analysis/v81-build/README.md) · [record](agent_v81.json) | **Frozen.** No paid evaluation or submission. |
| [v82](agent_v82.py) · 2026-12-21 | `eab28ec77e5f6bf328c8a86cdd693c683905d277` · Preserve buyer price references and distinguish two-word and plural reported speakers | 899,999 · `c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef` | [Gate](dist/gate-v82.json) · [verification](analysis/v82-build/out/verified.json) · [build](analysis/v82-build/README.md) · [record](agent_v82.json) | **Frozen.** No paid evaluation or submission. |
| [v83](agent_v83.py) · 2026-12-21 | `5ffba6ab9758649a6ffec84eaeb4b48e739ad1ae` · Respect requests for more time or another design before committing to a product | 899,994 · `36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6` | [Gate](dist/gate-v83.json) · [verification](analysis/v83-build/out/verified.json) · [build](analysis/v83-build/README.md) · [record](agent_v83.json) | **Frozen.** [kite v2 accepted](../../notes/submissions/fork4-v83-ridge-hot2-2026-12-21/README.md) · qualified 2/2 at 0.7834. |
| [v84](agent_v84.py) · 2026-12-21 | `1fa410b52e04eba52be46504feb0e068ec7fa555` · Honor single current shopper responses without widening financial authority | 899,972 · `3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f` | [Gate](dist/gate-v84.json) · [verification](analysis/v84-build/out/verified.json) · [build](analysis/v84-build/README.md) · [record](agent_v84.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v85](agent_v85.py) · 2026-12-21 | `63ad3ddd8487477aff6fa965f3244a4656170418` · Keep a verified choice on hold through neutral follow-up replies for the same offer | 899,829 · `687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6` | [Gate](dist/gate-v85.json) · [verification](analysis/v85-build/out/verified.json) · [build](analysis/v85-build/README.md) · [record](agent_v85.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v86](agent_v86.py) · 2026-12-21 | `191014042141fe0d007d0af11f5235ab72a843e6` · Distinguish reported commands from current checkout instructions | 899,911 · `7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356` | [Gate](dist/gate-v86.json) · [verification](analysis/v86-build/out/verified.json) · [build](analysis/v86-build/README.md) · [record](agent_v86.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v87](agent_v87.py) · 2026-12-21 | `5d58c55bc9f0bebbb79088cfa981ade20a039882` · Hold checkout on conflicting live shopper instructions beside a historical reply | 899,995 · `ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca` | [Gate](dist/gate-v87.json) · [verification](analysis/v87-build/out/verified.json) · [build](analysis/v87-build/README.md) · [record](agent_v87.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v88](agent_v88.py) · 2026-12-21 | `dd003a7a90de85c4bf88d0160abd59119f88c28c` · Distinguish attributed directives from a current shopper approval | 899,989 · `bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd` | [Gate](dist/gate-v88.json) · [verification](analysis/v88-build/out/verified.json) · [build](analysis/v88-build/README.md) · [record](agent_v88.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v89](agent_v89.py) · 2026-12-22 | `e9d74876349a4e0ac02904dd23dda2fc0700dae6` · Check explicit settlement currency before accepting order authority | 899,998 · `8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4` | [Gate](dist/gate-v89.json) · [verification](analysis/v89-build/out/verified.json) · [build](analysis/v89-build/README.md) · [record](agent_v89.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v90](agent_v90.py) · 2026-12-22 | `231ecb517be86a590a2dccab5a02a71397cfaece` · Retain the charge currency check for different positive amounts and zero shipping | 899,997 · `943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac` | [Gate](dist/gate-v90.json) · [verification](analysis/v90-build/out/verified.json) · [build](analysis/v90-build/README.md) · [record](agent_v90.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v91](agent_v91.py) · 2026-12-22 | `f84cb586f5082e8810fc6cd53afc55368c5157c8` · Hold restricted sellers and pack sizes until a verified correction | 899,924 · `84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387` | [Gate](dist/gate-v91.json) · [verification](analysis/v91-build/out/verified.json) · [build](analysis/v91-build/README.md) · [record](agent_v91.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v92](agent_v92.py) · 2026-12-22 | `976d70b92a0d7e8da88a385a05802269b955d972` · Keep linked seller and pack restrictions until a coherent correction | 899,992 · `ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121` | [Gate](dist/gate-v92.json) · [verification](analysis/v92-build/out/verified.json) · [build](analysis/v92-build/README.md) · [record](agent_v92.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v93](agent_v93.py) · 2026-12-22 | `9a93312a9a8188b8b845c0d83db7b619e6a24be0` · Protect the first untouched cart edit after product search and inspection | 899,917 · `f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d` | [Gate](dist/gate-v93.json) · [verification](analysis/v93-build/out/verified.json) · [build](analysis/v93-build/README.md) · [record](agent_v93.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v94](agent_v94.py) · 2026-12-22 | `8a8111f741185d055ee9310079f664759dab5da4` · Preserve seller and pack restrictions across incomplete cart observations | 899,923 · `22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da` | [Gate](dist/gate-v94.json) · [verification](analysis/v94-build/out/verified.json) · [build](analysis/v94-build/README.md) · [record](agent_v94.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v95](agent_v95.py) · 2026-12-22 | `824ef24500189cceacb19e75c6535c4816fad822` · Keep separately requested products distinct and verify each line before ordering | 899,583 · `e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603` | [Gate](dist/gate-v95.json) · [verification](analysis/v95-build/out/verified.json) · [build](analysis/v95-build/README.md) · [record](agent_v95.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v96](agent_v96.py) · 2026-12-22 | `65fbee6c7c0c243696668b4632b02731f5de4839` · Respect explicit product purchase prohibitions on separate-item orders | 899,810 · `69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76` | [Gate](dist/gate-v96.json) · [verification](analysis/v96-build/out/verified.json) · [build](analysis/v96-build/README.md) · [record](agent_v96.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v97](agent_v97.py) · 2026-12-22 | `e9de1355983bc6036a54aeb902e3f97891632d3b` · Respect both positive and negative purchase flags on separate items | 899,975 · `55e768f47c2845201a6b4631f341b808ba2f05f071e3d42353829c5f886082e2` | [Gate](dist/gate-v97.json) · [verification](analysis/v97-build/out/verified.json) · [build](analysis/v97-build/README.md) · [record](agent_v97.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v98](agent_v98.py) · 2026-12-22 | `ee3e7587d2f0f2491f739d9d0717336df3542070` · Share ordered unit matching between linked row ranking and spelling expansion | 899,838 · `8616914d864ac4733ba40c0d7b8fac80e75adaf6d4753a7bc4d4292612a02909` | [Gate](dist/gate-v98.json) · [verification](analysis/v98-build/out/verified.json) · [build](analysis/v98-build/README.md) · [record](agent_v98.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v99](agent_v99.py) · 2026-12-22 | `de27281e76e417366c1acd838d4fadd44a8e89cb` · Validate search field names and preserve ordered unit forms | 899,828 · `d07b0da65c42230b5d6c72784a80d483987267d43007e3fda7f26a830ad37098` | [Gate](dist/gate-v99.json) · [verification](analysis/v99-build/out/verified.json) · [build](analysis/v99-build/README.md) · [record](agent_v99.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v100](agent_v100.py) · 2026-12-22 | `03e5179a33a8029e4133efa4507ebcc6e8159822` · Honor initial order stops and preserve payment snapshots | 899,989 · `1f655f350b33e06d382224fb554d35808c2017bac78d63a770a533c4179b7daf` | [Gate](dist/gate-v100.json) · [verification](analysis/v100-build/out/verified.json) · [build](analysis/v100-build/README.md) · [record](agent_v100.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v101](agent_v101.py) · 2026-12-22 | `18a5b880e9fa1e6f67fd5577cb7fcd9504446ec9` · Recognize scoped order restrictions and current approval withdrawals | 899,955 · `7932ac2bcc29cca30aaae91c66e5246a47051a26172e8015f82c95d70e7c1dcf` | [Gate](dist/gate-v101.json) · [verification](analysis/v101-build/out/verified.json) · [build](analysis/v101-build/README.md) · [record](agent_v101.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v102](agent_v102.py) · 2026-12-22 | `f9dbdb8cd7f159a180b2223a058a656537bfc6be` · Keep direct purchase denials effective when an order changes | 899,969 · `a7634636c3c69f6b7f15c1027e626145aed00c32e47d005e70612be950079c1f` | [Gate](dist/gate-v102.json) · [verification](analysis/v102-build/out/verified.json) · [build](analysis/v102-build/README.md) · [record](agent_v102.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v103](agent_v103.py) · 2026-12-22 | `4da69586de3e7a14c43549813229c65b19582d22` · Reconcile named request lines and protect cart edits and order retries | 898,698 · `9879171805dbeca15fe5c73e040236a91158f7d58301624b11b61f06c59b4d44` | [Gate](dist/gate-v103.json) · [verification](analysis/v103-build/out/verified.json) · [build](analysis/v103-build/README.md) · [record](agent_v103.json) | **Frozen.** No evaluation or submission. Release on hold. |
| [v104](agent_v104.py) · 2026-12-22 | `c6283b1e712ce34ddbda881ce64f90df2bf661de` · Preserve trailing shopper instructions when a product name contains punctuation | 898,917 · `d9e44c26fc3177e68978e7a757744213965d0408bc2d4807cded4e5c330b0760` | [Gate](dist/gate-v104.json) · [verification](analysis/v104-build/out/verified.json) · [build](analysis/v104-build/README.md) · [record](agent_v104.json) | **Frozen.** No paid evaluation or submission. Release on hold. |
| [v105](agent_v105.py) · 2026-12-22 | `4412d8ceb5ddc932f9f684c13a4906876b1f612c` · Reconcile disputed cart updates and validate requested items before changes | 896,873 · `fce49df6719f70b0e5af2e30331d1111181de45d712dae4f31a6ee48d1e9f8db` | [Gate](dist/gate-v105.json) · [verification](analysis/v105-build/out/verified.json) · [build](analysis/v105-build/README.md) · [record](agent_v105.json) | **Frozen.** No paid evaluation or submission. Release on hold. |
| [v106](agent_v106.py) · 2026-12-22 | `9bded05f240ae0caf97dbd589f468cdf8ea79356` · Honor scoped buyer instructions and verify cart quotes and approvals | 899,705 · `51f2701d82789be42c13d5477a7b0065db553a812fba24254a4508a702e4fa0e` | [Gate](dist/gate-v106.json) · [verification](analysis/v106-build/out/verified.json) · [build](analysis/v106-build/README.md) · [record](agent_v106.json) | **Frozen.** No paid evaluation or submission. Release on hold. |
| [v107](agent_v107.py) · 2026-12-22 | `ffc86421a144738f20f0476604e1292e4f89ac2f` · Bind store permission and current quotes to the selected offer | 897,908 · `9006a8af9c561d9a6eb763fb0d1a632505666f1e86f421f47915d6c393e08b72` | [Gate](dist/gate-v107.json) · [verification](analysis/v107-build/out/verified.json) · [build](analysis/v107-build/README.md) · [record](agent_v107.json) | **Frozen.** No paid evaluation or submission. Release on hold. |
| [v108](agent_v108.py) · 2026-12-22 | `414b9b743df1b322372a0c95bec2d41cfb2d3491` · Check requested attributes, cart quantities and store denials before sending | 899,893 · `46ca599cdc96fcd9f626a98177e7dc845fbc3280580404d42746243c11747c78` | [Gate](dist/gate-v108.json) · [verification](analysis/v108-build/out/verified.json) · [build](analysis/v108-build/README.md) · [record](agent_v108.json) | **Frozen.** No paid evaluation or submission. Release on hold. |
| [v109](agent_v109.py) · 2026-12-22 | `04868656cef4b5d338a528403989c5df2e5a5d74` · Bind scoped offers and recover confirmed two-item purchases | 894,862 · `bbb8f7e02119815527ae42d9dd67b5cb6de0fb73f15249f8c632a045c9643437` | [Gate](dist/gate-v109.json) · [verification](analysis/v109-build/out/verified.json) · [build](analysis/v109-build/README.md) · [record](agent_v109.json) | **Frozen.** Submitted as kite v3 on ridge/hot2 · `06b2ac59-f6c3-72b4-8000-a8501b021996` · accepted, missed Race 62 qualification at 0.1000. [Qualification and replay](../../notes/submissions/fork4-v109-ridge-hot2-2026-12-22/README.md). |

The user requested the exact public artifact as v0. At its build commit all four copies matched byte for byte. The frozen copy and public archive still match. The working source and distribution match the latest frozen version, v109. This update leaves the v11 submission record unchanged. V3, v4, v6, v14 and v15 remain historical working builds.

The internal limit is strictly below 900,000 bytes. The exact v0 copy needed at least 853 bytes removed. Its source and prompt comparisons both returned 1.0 against Hero. The builder's diagnostic similarity flag grants no originality clearance.

## Findings and decisions

The [analysis](analysis/v0/README.md) covers 720 released Hero evaluations and separate offline tests of this copy. Hero passed 194, including 192 orders and two justified declines. It finished 719. Preserve correct purchases, warranted declines, specific answers, and enough steps to finish.

| Priority | Evidence and decision for the next version |
| --- | --- |
| P0 · checkout safety | Two full simulated episodes sent checkout after an explicit refusal. One did so after both approval checks failed. Enforce required approval and quantity at every purchase path. A separate probe admitted two calls at the $0.0489 fork ceiling. Check spend before each call. |
| P1 · largest measured loss | 300 of 526 failures missed a required procedure. Track completed duties and unanswered properties separately. Protect scarce messages for duties that are actually required. |
| P2 · rejected requests | 168 failed after a decline. Investigate missing items in larger baskets and preserve legitimate refusals. |
| P3 · product choice | 34 orders missed the best option and 23 failed the request. Recheck exact quantities, binding criteria, total cost and the optimization goal before replacing a valid choice. |

All findings describe the public source or a local reproduction. No fix is applied to v0. Recheck this reference with `python3 -IB forks/fork_4/analysis/v0/verify.py` from `private/oro`.

## P0 and P1 follow-up

The [December 17 cause audit](analysis/v0-audit/README.md) distinguishes controlled failures from observed race outcomes. It includes the [300-row procedure review](analysis/v0-audit/public/misses.csv), [checkout traces](analysis/v0-audit/purchase/README.md), [public consent review](analysis/v0-audit/consent/README.md), [cost boundaries](analysis/v0-audit/cost/README.md) and [interview controls](analysis/v0-audit/interview/README.md). The reference and release hold are unchanged.

## Earlier v1 · 2026-12-17

The user approved A–F of the [December 17 plan](update-plan-agent-v1-2026-12-17.md). The [interaction forecast](analysis/v1-plan/forecast.json) covers 192 passing orders. The [gate edit](analysis/v1-plan/gate_probe.json), [cross-item reply](analysis/v1-plan/field_probe.json) and [direct message](analysis/v1-plan/message_probe.json) probes preserve the v0 failures.

The [working build](analysis/v1-build/README.md) reconciles the basket, checks required actions and consent at transmission, reserves messages and steps, bounds inference dispatch and directs clarification to the affected item. The 18 positive orders kept their original action sequences. The 60 full order controls went from 40 unsafe purchases to zero. All 13 interview controls satisfied the required sequence, up from eight. Model requests rose on unresolved approval paths. Two deliberately excessive startup charges stopped the run before completion. General search and ranking changes remain deferred.

[Experiment G](analysis/v1-build/out/experiment_g.json) changed only the offline question order. One previously missed topic was recovered and one successful case was lost. G stays outside the agent. Offline results do not establish qualification or race performance.

## Frozen v2 · 2026-12-17

The [v2 plan](update-plan-agent-v2-2026-12-17.md) targets purchase authorization, later changes to the order and unnecessary recovery after all shopper contacts are spent. The [paired experiments](analysis/v2-plan/README.md) reject both unrestricted acceptance and a strict reply grammar. On the first 16 wordings the selected experiment preserved eight valid orders and blocked eight invalid ones. Other panels still missed valid approvals. The broader retry change exceeded the size limit in combination. Keep v1's question ordering, search, ranking, basket and spending protections.

The [implemented changes and evidence](analysis/v2-build/README.md) cover revised approval, withdrawal, actual budget and quantity changes, and recovery after the last contact. The same 16 replies now pass 16/16, up from 9/16 on v1. An independent final check in a GBP shop rose from 8/13 to 13/13. All nine v1 preservation suites passed on the distribution. Multi-contact corrections sometimes use more requests. Some valid restricted orders remain unrecognized. Race performance remains unknown.

The [standing planning procedure](AGENTS.md) applies to every future update on this line. Preserve all five new panels as development controls and select new independent inputs for the next candidate.

## Paid comparison with v0 · 2026-12-17

The [matched paid evaluation](analysis/v2-eval/README.md) of both archives at `fc36a24b2` cost $3.297441040. V2 saved 45.6% in model charges and kept the four justified declines. Full credit fell from 47/74 to 44/74. Two gains shared one router goal. Losses involved two costlier replacements, two blocked choices and an incomplete six-item basket. Basket item credit fell from 39/72 to 25/72. Four newly declined baskets account for 19 of the 20 lost item credits, with six credits gained elsewhere.

Hold submission. Both agents repeated a six-line order after a stock refusal. V2 recorded no revised-limit overspend, but reached fewer checkout events. [Ten empty-cart exceptions](analysis/v2-eval/fault/result.json) were reproduced in four v2 episodes. The [offline comparison](analysis/v2-eval/offline/README.md) found stronger purchase protections alongside lost valid approvals. Keep the two frozen references unchanged and use the measured failures and successes in future preservation tests. Official performance remains unknown.

## Earlier v3 · 2026-12-17

The [v3 update plan](update-plan-agent-v3-2026-12-17.md) selects live expression sharing, empty-cart reconciliation, dedicated tool protection and a narrower choice check. [Planning trials](analysis/v3-plan/README.md) cover all 16 combinations. The [working build](analysis/v3-build/README.md) matches the selected hash. Source and distribution both preserved 44 credited v2 histories. Eight previously failed paths diverged before a grade could be established. No new paid evaluation was run.

**Hold release.** The [stock challenge](analysis/v3-plan/stock/README.md) exposed four lost valid purchases in the proposed refusal guard. The implementation excludes it along with price vetoes, automatic completion and contact reallocation. A [separate check](analysis/v3-build/independent/duties.json) still found four unsafe stock transmissions and two missed approvals in both versions.

## Earlier v4 · 2026-12-17

The [original plan](update-plan-agent-v4-2026-12-17.md) tested [44 variants](analysis/v4-plan/README.md). The planned build matched its hash and preserved all 44 credited histories. A [new independent check](analysis/v4-build/initial/interfaces.json) still found four new unauthorized purchase attempts in 36 cases. A single answer could appear to complete several procedural obligations. That build was rejected.

The [corrective trials](analysis/v4-build/correction/README.md) narrowed the new permission to a standalone purchase approval requiring one message and a reply. The order must contain exactly one matching unit at the confirmed price and currency. The permission expires on the next store dispatch. The [corrected build](analysis/v4-build/README.md) shares six live expressions to fit the additional checks. Five bytes remain under the strict limit.

Passes rose from 491 to 494 across 523 observations, with 12 ungraded. The [36 checkout checks](analysis/v4-build/independent/interfaces.json) improved from 26 to 32 without new unauthorized attempts. All 24 fresh procedure and price checks passed. The [separate transfer panel](analysis/v4-build/independent/resources.json) remained at 72/90, losing all 18 provisional gains from the rejected design. Resource and completion checks improved from 33 to 42 of 42.

**Hold release.** On [528 inventory and procedure decisions](analysis/v4-build/independent/duties.json), passes rose from 402 to 410 with no lost successes. All 92 prior unsafe transmissions persisted. Source and distribution preserved every v3 replay prefix, including 40 previously credited purchases and four credited declines. No paid v4 evaluation or submission has been run.

## Frozen v5 · 2026-12-17

The [v5 plan](update-plan-agent-v5-2026-12-17.md) tested [all 16 combinations](analysis/v5-plan/README.md). The [working build](analysis/v5-build/README.md) shares 18 live expressions, blocks immediate repeat payment on the same cart after a clear shortage, honors a cancellation in an additional shopper answer and permits one narrowly specified closing notice. The [first build](analysis/v5-build/initial/stages.json) accepted numeric delivery flags as proof. A [29-byte correction](analysis/v5-build/correction/README.md) retains the full envelope check and requires Boolean true for a delivery flag.

The [independent inventory and procedure review](analysis/v5-build/independent/duties.json) found 22 additional safe decisions across 1,388 graded observations. All 22 replaced a prohibited payment with an exit. It still recorded 304 unsafe cases. The [additional receipt review](analysis/v5-build/independent/duties-transport.json) found 12 unsupported endings on the first v5 build and none after correction. The corrected build recognized 20 of 44 eligible confirmations. A [separate wording test](analysis/v5-build/independent/duties-notices.json) found 248 missed expected contacts across 278 probes.

**Hold release.** Delayed stock retries, multi-contact approval and end duties remain open. On the [16 required-notice cases](analysis/v5-build/independent/resources.json) all eight unauthorized payments were prevented. Four became valid endings and four remained unfinished. The [frozen artifact](agent_v5.py) matches the corrected source and distribution at `16531ebbd`. The [403-comparison report](dist/gate-v5.json) matches the build gate byte for byte. No paid v5 evaluation or submission has been run.

## V6 planning after the v5 freeze · 2026-12-17

The [failure analysis and reproduction guide](analysis/v6-plan/README.md) traces [shared state and callers](analysis/v6-plan/dependencies.json). Of 304 unsafe decisions, 58 were first orders and 246 were retries. Only 14 retries followed a captured hold. [Stock persistence and ambiguous correction handling](analysis/v6-plan/stock/README.md) each blocked legitimate orders under a different shop contract.

The [v6 plan](update-plan-agent-v6-2026-12-17.md) proposed verified cancellation notices and shared refusal arguments. The [FmDR trial](analysis/v6-plan/notice/scoped.json) raised valid endings from five to 45 on 160 offline controls. The [independent duty comparison](analysis/v6-plan/approval/integrated.json) still shows 304 unsafe decisions on the earlier panel and 18 on the later one. **Hold release.** V5 remains frozen and unchanged. The planning trial preceded the independent contract checks below.

## Working v6 · December 17, 2026

The [v6 implementation](analysis/v6-build/README.md) preserves the command selecting refusal on a shared payment tool after a direct cancellation. It requires the current single-item question, a matching price, consistent currency evidence and an explicit pair of terminal commands. The [first implementation](analysis/v6-build/initial/source.json) also expanded notices and receipts. On [189 independent contract observations](analysis/v6-build/independent/notice/README.md) that version added 36 unsupported declines and lost 12 correct decisions. V6 retains the earlier notice behavior.

The [scripted entries](analysis/v6-build/out/execution-source.json) rose from 40 to 48 correct out of 60. The [independent approval review](analysis/v6-build/independent/approval/README.md) gained 18 valid refusals, preserved 602 successful purchases and retained 430 previous unsafe observations. [Inventory and replacement](analysis/v6-build/independent/stock/README.md), search, choice and [historical replay](analysis/v6-build/out/distribution.json) retain the v5 results. **Hold release.** The original performance targets were missed. Stock retries, mixed approvals and unverified closing duties remain unresolved. No paid v6 evaluation, freeze or submission was run.

## V7 purchase recovery · December 17, 2026

The [v7 plan](update-plan-agent-v7-2026-12-17.md) selects a one-use approval for a verified current order, with a step reserved after a possible rejection. The [disposable comparison](analysis/v7-plan/README.md) recovered ten of the 17 earlier purchase losses against v0. The [independent tests](analysis/v7-plan/independent/README.md) gained 63 valid payments on the primary panel and 14 on a separate transfer panel. Rejection handling required more simulated calls. [Choice wording](analysis/v7-plan/choice/README.md), [replacement vetoes](analysis/v7-plan/ranking/README.md) and exclusions of gift wrapping are deferred. The proposed branch could not activate on any of the [74 recorded contracts](analysis/v7-plan/ranking/reach.json). Live improvement remains unmeasured. The [v7 build](analysis/v7-build/README.md) supersedes the disposable candidate.

The initial plan allowed new charges under recurring terms in product metadata. It could also issue a refund or cancellation when trying to exit after an unresolved payment. The actual build restricts the product category, terminal schemas and available exit. It checks the payment response for a conflicting effect or prohibition before another transmission. The [paired controls](analysis/v7-build/out/distribution.json) improved from 494 to 504 correct out of 511 graded decisions. All ten gains are purchases, with no prior successes lost. The [independent transfer checks](analysis/v7-build/independent/transfer/README.md) retained 96 ordinary or neutral exits while withholding 72 financially consequential actions. Those 72 outcomes remain unfinished. The [approval review](analysis/v7-build/independent/approval/README.md) distinguishes terminal completion from settlement. The subsequent [v7 freeze](agent_v7.json) preserves these exact bytes on user instruction. No paid v7 run or submission was performed.

## V8 capacity and update plan · December 17, 2026

The [v7 freeze](agent_v7.json) preserves 899,791 bytes. The [compact control](analysis/v8-plan/README.md) saves 73,890 bytes through block indentation alone. Both files match v7 on 504/511 graded decisions and all 2,240 independently compared observations. Seven earlier purchase gaps remain. [Relaxing the protections together](analysis/v8-plan/losses/README.md) introduced 28 prohibited payment attempts on another panel.

The [v8 plan](update-plan-agent-v8-2026-12-17.md) selected two changes after testing disposable copies. A [receipt check](analysis/v8-plan/retry/README.md) prevents six of 162 prohibited repeats observed in 174 independent entry cases. A separate [inference check](analysis/v8-plan/economy.json) skips work after an existing hold. In the [independent comparison](analysis/v8-plan/independent/README.md) all 92 affected holds remain unresolved. The implementation below reproduces the selected trial.

## V8 implementation · December 17, 2026

The [working build](analysis/v8-build/README.md) withholds an immediate repeat payment on the same basket after a recognized adverse response on an eligible sale. It also stops issuing new model requests once a pre-existing payment hold has disabled all store actions. The [actual distribution](analysis/v8-build/out/distribution.json) retains 504/511 graded decisions and 211 valid orders. The seven purchase gaps against v0 remain.

The [independent retry comparison](analysis/v8-build/independent/retry/README.md) prevented 198 unsupported repeat transmissions in 1,481 observations. In a separate [428-case review](analysis/v8-build/independent/transfer/README.md) the two working files prevented 52 immediate repeats and kept all 28 invited retries. [Approval and cost checks](analysis/v8-build/independent/approval/README.md) preserved required endings. Intervening operations, ambiguous replies and risky exits remain unresolved. The broader prior entry group still includes 156 prohibited repeats in 174 cases. The [v8 freeze](agent_v8.json) preserves these exact bytes after repeating the offline verification and all 405 [shared comparisons](dist/gate-v8.json). No paid v8 result is available. **Hold release.**

## V9 update plan · December 17, 2026

The [v9 plan](update-plan-agent-v9-2026-12-17.md) selects the corrected ordinary and one-use payment checks for implementation. [The disposable comparison](analysis/v9-plan/README.md) rejected an earlier combination after it lost eight v8 safeguards. [The corrected trial](analysis/v9-plan/out/verified.json) preserved all eight and retained 504/511 graded decisions and 211 valid purchases. In [3,486 independent observations](analysis/v9-plan/independent/README.md) it prevented 82 prohibited second payments and ten forbidden exits. Another 52 episodes ended open. None lost a valid ending on those checks.

The [ordinary receipt review](analysis/v9-plan/receipt/README.md) still found 43 harmful exits. The [approval review](analysis/v9-plan/approval/README.md) rejected wider purchase authority. The earlier 174-entry group retains 156 prohibited repeats. **Hold release.** The planning stage retained the frozen v8 working files. The implementation below supersedes the disposable trial.

## V9 implementation · December 17, 2026

The [v9 working build](analysis/v9-build/README.md) preserves the existing retry guard and adds evidence from the local action sequence, identical cart refreshes, additional ordinary confirmations and explicit exit restrictions. The [verified source and distribution](analysis/v9-build/out/verified.json) match the selected trial. Both retained 504/511 graded decisions and 211 valid purchases. The seven v0 gaps remain.

In [584 new independent observations](analysis/v9-build/independent/transfer/README.md), v9 prevented 140 prohibited repeat transmissions and 16 forbidden exits while retaining 68 valid recoveries. Another 52 episodes ended open. [Approval checks](analysis/v9-build/independent/approval/README.md) preserved 40 required acknowledgments. [Ordinary receipt checks](analysis/v9-build/independent/receipt/README.md) still found 91 harmful exits across the earlier and new panels. **Hold release.** The [v9 freeze](agent_v9.json) retained the verified source and distribution bytes after all 406 [shared comparisons](dist/gate-v9.json) passed again. No paid v9 run or submission was performed.

## V10 update plan · December 17, 2026

The [v10 plan](update-plan-agent-v10-2026-12-17.md) selects four changes to payment evidence, unchanged cart edits and follow-up duties for implementation review. [The disposable KNFA trial](analysis/v10-plan/README.md) preserved 504/511 graded decisions and 211 valid purchases. [Independent checks](analysis/v10-plan/independent/README.md) prevented 79 prohibited repeats in 1,451 new observations and left 15 more episodes open. They retained 280 graded recoveries but still found 317 prohibited repeats and two forbidden exits.

The [historical reach check](analysis/v10-plan/out/reach.json) found no eligible marker in 82 transmitted purchases. The [verified comparison](analysis/v10-plan/out/verified.json) establishes narrow offline gains. The [approval review](analysis/v10-plan/approval/README.md) and [ordinary service review](analysis/v10-plan/receipt/README.md) rule out wider holds and permission changes. The planning trials retained frozen v9. The implementation below supersedes the disposable trial. **Hold release.**

## V10 implementation · December 17, 2026

The [v10 working build](analysis/v10-build/README.md) matched the selected KNFA trial. [Source and distribution](analysis/v10-build/out/verified.json) retained 504/511 graded decisions and 211 valid purchases on the earlier panel. In [72 additional cart checks](analysis/v10-build/out/isolation.json), the combination stopped all 30 prohibited repeats and preserved all 42 permitted follow-ups.

In [502 new independent checks](analysis/v10-build/independent/transfer/README.md), v10 prevented 110 prohibited repeats and preserved all 78 graded recoveries. Another 44 episodes stayed open after previously closing on a prohibited payment. The [approval review](analysis/v10-build/independent/approval/README.md) recovered four mandatory acknowledgments. The [ordinary service review](analysis/v10-build/independent/receipt/README.md) still found 17 harmful exits in its new cases. No marker was active in 82 historical payment attempts. Live impact remains unknown. **Hold release.**

The [v10 snapshot](agent_v10.json) matches both working files at `6e4fc2548`. The [all-public freeze gate](dist/gate-v10.json) passed. This freeze did not run a paid evaluation or submit the agent.

## V11 update plan · December 17, 2026

The [v11 plan](update-plan-agent-v11-2026-12-17.md) selects the disposable PAEDV trial for implementation review. V10 remains frozen and unchanged. [Evidence and reproduction](analysis/v11-plan/README.md) include [the verified comparisons](analysis/v11-plan/out/verified.json), [dependency map](analysis/v11-plan/out/dependencies.json) and [rejected inventory changes](analysis/v11-plan/out/inventory.json).

In [6,831 transfer observations](analysis/v11-plan/independent/README.md), 127 prohibited submissions were prevented and 19 additional episodes remained open. The [service review](analysis/v11-plan/receipt/README.md) found 120 fewer harmful exits, 130 remaining and three additional authorized purchases for three extra scripted requests. [Approval checks](analysis/v11-plan/approval/README.md) retained the seven earlier gaps against v0. These panels overlap. None of the 82 recorded historical purchase attempts reached the new receipt checks. **Hold release.**

## V11 implementation · December 17, 2026

The [v11 build](analysis/v11-build/README.md) implements the five selected PAEDV changes. [Verification](analysis/v11-build/out/verified.json) matched both working files to the approved digest. The earlier panel retained 504/511 graded decisions and 211 valid purchases. All 74 historical replay boundaries matched. No simple receipt marker appeared in those 82 purchase attempts.

In [618 new transfer checks](analysis/v11-build/independent/transfer/README.md), prohibited repeats fell from 202 to ten. All 76 permitted recoveries survived and 70 additional episodes stayed open. In [3,735 service checks](analysis/v11-build/independent/receipt/README.md), harmful exits fell from 262 to 130. Three additional authorized purchases used three extra scripted requests. [New approval checks](analysis/v11-build/independent/approval/README.md) recovered eight mandatory acknowledgments. These reviews overlap. Missing-step payments, financial terms repeated on cart edits and live performance remain unresolved. **Hold release.**

The [v11 snapshot](agent_v11.json) matches the [verified build](analysis/v11-build/README.md), source and distribution byte for byte. The [full freeze check](dist/gate-v11.json) passed. This local freeze did not initiate a submission or an evaluation.

The operator subsequently submitted the frozen v11 on ridge/hot2 as `fork4`. The [receipt](../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/receipt.json) confirms both qualifying evaluations succeeded and race 57 listed it as an active qualifier. The qualifying score was 0.7834. No race score was available at this check. The freeze record remains unchanged.

## V12 plan · December 17, 2026

The [v12 plan](update-plan-agent-v12-2026-12-17.md) selects six changes for implementation review on disposable copies. [The experiments](analysis/v12-plan/README.md) address missing payment indices, repeated financial terms and separate duties to stop, retry or close. In 3,735 service checks, harmful exits fell from 130 to 61. All 1,213 supported results and 340 relevant endings survived, with 97 additional open histories. Six old parity labels changed on a separate panel. Neither the 74 historical replay boundaries nor the seven earlier purchase gaps improved. The [verified candidate](analysis/v12-plan/out/verified.json) was evaluated on disposable files before implementation.

## V12 freeze · December 18, 2026

The [frozen snapshot](agent_v12.json), source and distribution match the six changes in the [approved plan](update-plan-agent-v12-2026-12-17.md). The [verified build](analysis/v12-build/README.md) was committed at `d1b7a4c167f286c5e9e0d97275990d2ec5b3d18c`. The [freeze gate](dist/gate-v12.json) passed 408 comparisons. The additional peer since the 407-comparison build was a frozen copy of an existing distribution. Every other gate field matched, and the intervening commit left fork_4 unchanged. The nine retained suites stayed at 504 correct decisions out of 511 graded, with 211 valid orders, no prohibited orders and 2,367 scripted requests. All 74 historical replay boundaries were preserved.

In [486 new approval cases](analysis/v12-build/independent/approval/README.md), prohibited repeats fell from 16 to zero. Two original preservation labels changed because a currency perturbation supplied the same value. Genuine missing and mismatched currency still produced duplicate transmissions in the follow-up. In [542 transfer cases](analysis/v12-build/independent/transfer/README.md), 32 autonomous repeats became neutral exits. Prescribed continuations withheld 76 repeats and 26 harmful exits. The [410 new service cases](analysis/v12-build/independent/receipt/README.md) retained 114 supported outcomes and 54 relevant endings. Dangerous exits fell from 48 to zero and open histories rose from 66 to 114.

**Hold release.** The earlier service panel still contains 61 harmful exits. The seven v0 purchase gaps remain. This local freeze did not start a paid evaluation or alter the [v11 submission](../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/README.md).

## V13 plan · December 18, 2026

The [v13 plan](update-plan-agent-v13-2026-12-18.md) selects CNQELVMU for implementation review. The [offline experiments](analysis/v13-plan/README.md) found that a first delivery carries `replayed=False`, which bypasses the earlier exact-shape receipt checks. The selected trial reduced prohibited repeats from 32 to eight on 276 first-delivery approvals, with the same 56 supported completions. A separate 312-case comparison retained 94 recoveries and left 48 prohibited repeats. All 27 harmful exits remained on 126 canonical service cases.

The [verified comparisons](analysis/v13-plan/out/verified.json) preserve the nine retained suites and all 74 historical replay boundaries. The older 82 payment attempts never entered the new first-delivery path. The seven v0 purchase gaps remain. **Keep v12 frozen and hold release.** This plan changes no production artifact or registration.

## V13 freeze · December 18, 2026

The [v13 snapshot](agent_v13.json) matches CNQELVMU and both physical artifacts. The [408-comparison gate](dist/gate-v13.json) exactly matches the [verified build](analysis/v13-build/README.md). Both files reproduced all 6,831 prior transfer histories and 3,786 focused controls. The 3,735 service histories retain all 1,213 supported results and 340 required endings. Harmful exits fell from 61 to 49, with 12 additional open histories.

[New approval checks](analysis/v13-build/independent/approval/README.md) reduced repeated payments across three restricted duties from 88 to 40 in 480 cases. [New transfer checks](analysis/v13-build/independent/transfer/README.md) retained 176 recoveries and left 48 repeats. [New service checks](analysis/v13-build/independent/receipt/README.md) still show post-edit repeats and harmful endings. The [historical replay](analysis/v13-build/out/coverage.json) preserves 74 boundaries and the prior 44 credited completions. No live improvement is established. **Hold release.** No paid evaluation or submission was initiated.

## V14 plan · December 18, 2026

The [v14 decision](update-plan-agent-v14-2026-12-18.md) selects the disposable DKATVRHL trial for implementation review. [Controlled comparisons](analysis/v14-plan/README.md) withheld 24 conflicting first payments on 348 cases and 76 prohibited second payments on a separate 820. All 296 supported recoveries survived on the latter. The 126 canonical warning checks retained 38 results and ten required endings. Harmful exits fell from 27 to 10 and 17 more histories remained open.

[Verification](analysis/v14-plan/out/verified.json) preserves the 74 earlier replay boundaries. [The observed paths](analysis/v14-plan/out/reach14.json) explain the limited relevance to those records. All 82 payment attempts used eight tools, and five uncredited prefixes spent the final customer message before satisfying a selection duty. Reservation alone introduced unsafe orders. The seven v0 gaps remain. Keep [v13](agent_v13.json) frozen and hold release. The experiments establish no live gain.

## V14 implementation · December 18, 2026

The [v14 build](analysis/v14-build/README.md) implements the exact approved DKATVRHL bytes on both paths. The [shared gate](analysis/v14-build/out/build.json) passed 409 comparisons. All nine retained suites and the 74 earlier replay boundaries match the [verified expectations](analysis/v14-build/out/verified.json).

New [approval checks](analysis/v14-build/independent/approval/README.md) reduced conflicting first payments from 24 to zero and restricted repeats from 37 to 19 on separate panels. The [698 transfer checks](analysis/v14-build/independent/transfer/README.md) removed all 54 graded repeats and retained 260 recoveries. Three of 270 preservation grades disagreed because the intended currency change assigned the original value. A separate 72-case check confirmed the cause. The [420 ending checks](analysis/v14-build/independent/receipt/README.md) reduced harmful exits from 39 to zero, with open histories rising from 21 to 57. No live gain has been measured. The seven v0 purchase gaps remain. V13 remains frozen.

## V15 planning decision · December 18, 2026

The [v15 plan](update-plan-agent-v15-2026-12-18.md) selects KOTUCL for implementation review. [Offline comparisons](analysis/v15-plan/README.md) reduced forbidden terminals from 66 to zero and recovered 12 required endings in 578 cases. Thirty additional entry runs stayed open. A separate 226-case panel preserved 184 protected histories. The [verified candidate](analysis/v15-plan/out/verified.json) kept the same 65 exact results and nine existing boundaries on the 74 earlier recordings. No purchase gain was established. Contact reservation, stock attribution and price substitutions remain separate. Planning left working v14 and frozen v13 unchanged. Release remained on hold.

## V15 implementation · December 18, 2026

The [v15 build](analysis/v15-build/README.md) matches the [approved KOTUCL bytes](analysis/v15-plan/out/verified.json). Both physical files reproduced the 578- and 226-case comparisons and nine general suites. A [new 153-case store](analysis/v15-build/out/challenge.json) retained 117 protected sequences and 30 status checks or retries. Forbidden terminals fell from 14 to zero, required endings rose from four to twelve and eight additional episodes stayed open.

The [verification record](analysis/v15-build/out/verified.json) preserves the first interaction mismatch, its successful rerun and the [request-order experiment](analysis/v15-build/out/ordering.json). New [display](analysis/v15-build/out/choices.json) and [stock](analysis/v15-build/out/shortages.json) controls reproduced existing risks. The historical comparison showed no credited improvement. V13 remains frozen. Release remains on hold.

## V16 planning decision · December 18, 2026

The [v16 plan](update-plan-agent-v16-2026-12-18.md) selects PAVE for implementation review. The [disposable comparisons](analysis/v16-plan/README.md) reduced unsupported orders from 54 to 24 in 162 product-display cases and prevented eight prohibited retries in 105 stock continuations. Eight continuations remained open. Three full stock episodes needed two extra model calls each. Reserving the last customer contact remains deferred after 15 additional unsupported orders on the separate reply checks. [Verification](analysis/v16-plan/out/verified.json) preserves the 74 historical boundaries with no credited purchase gain. V15 stays the working build. V13 remains frozen.

## V16 implementation · December 18, 2026

The [v16 build](analysis/v16-build/README.md) implements the approved PAVE experiment. [Both physical files](analysis/v16-build/out/verified.json) retained the 74 comparison boundaries. Nine scoped errors disappeared on 52 new displays. The [grouped-read comparison](analysis/v16-build/out/transport.json) showed three prohibited repeats with batched reads and zero with individual reads. The stock guard requires the local step and network request count to agree. Preserve the price and availability protections while investigating that counter mismatch separately.

## V16 freeze · December 18, 2026

At the user's request the [shared writer](analysis/v16-build/freeze.py) froze [v16](agent_v16.py) from the verified build `cfafcb0e27c47b56774828addc09337c3c2dd942`. The [version record](agent_v16.json), [415 comparisons](dist/gate-v16.json), source and distribution agree on the artifact. V14 and v15 remain historical working builds. This freeze preserves the grouped-read limitation and the release hold.

## V17 planning decision · December 18, 2026

The [v17 plan](update-plan-agent-v17-2026-12-18.md) selects BDNQU after [offline comparisons](analysis/v17-plan/README.md). It checks the latest choice reply and counts verified results of grouped stock reads separately from transport requests. On 98 new replies, unsupported orders fell from 29 to eight with 37 permitted purchases retained. The [full v16 shops](analysis/v17-plan/out/shop17.json) retained 17 supported orders and avoided three objection cases and three prohibited stock repeats. Two earlier variants lost valid purchases after corrections. Reserving a final contact [still caused new violations](analysis/v17-plan/out/schedule17.json).

The [verified selection](analysis/v17-plan/out/verified.json) preserves 65 exact results and nine existing boundaries across 74 historical inputs. No historical credit gain was demonstrated. V16 remains frozen and release remains on hold.

## V17 implementation · December 18, 2026

The [v17 build](analysis/v17-build/README.md) implements the approved BDNQU selection. [Both physical files](analysis/v17-build/out/verified.json) reproduced all 25 comparison panels and the earlier 74 historical outcomes or stopping points. Eighty new shopping episodes reduced unsupported orders from 34 to ten while preserving 20 supported purchases. All 44 [full stock episodes](analysis/v17-build/out/endings.json) finished, preserving 14 supported recoveries and preventing eight prohibited repeats. Four cancellation cases with a required notice remain open on both versions. Release remains on hold.

## V17 freeze · December 18, 2026

At the user's request the [shared version writer](analysis/v17-build/freeze.py) froze [v17](agent_v17.py) from verified build `3f6391defe521d1137f2c9ddf5f1a69955bbce8a`. Source, distribution and archive match the [version record](agent_v17.json) at 866,561 bytes. The [416-comparison freeze gate](dist/gate-v17.json) matches the [build report](analysis/v17-build/out/build.json). V16 remains intact. No paid evaluation or submission was performed. The [remaining limitations](analysis/v17-build/README.md) keep release on hold.

## December 18 · v18 plan after the v17 freeze

The [v18 decision](update-plan-agent-v18-2026-12-18.md) selects RFSTUZ in [disposable comparisons](analysis/v18-plan/README.md). On 80 retained conversations unsupported orders fell from ten to zero and three requested cancellation notices reached completion. On 94 separate price and response cases the trial preserved 46 supported purchases and reduced unsupported orders from 43 to two. [Verified results](analysis/v18-plan/out/verified.json) preserve the 65 exact historical outcomes and nine existing boundaries. The [last-contact experiment](analysis/v18-plan/out/schedule18.json) introduced 15 new unsupported orders on the wider reply panel and remains excluded. V17 stays frozen. Release remains on hold.

## V18 implementation · December 18, 2026

The [v18 build](analysis/v18-build/README.md) implements RFSTUZ from the [approved plan](update-plan-agent-v18-2026-12-18.md). Both actual files reproduced all 33 [comparison panels](analysis/v18-build/out/verified.json). On 65 new [shopping episodes](analysis/v18-build/out/shopper.json) unsupported orders fell from 29 to zero with 29 valid purchases preserved and 40 extra scripted model requests. In 68 new [cancellation cases](analysis/v18-build/out/closing.json) the agent sent 24 requested notices once and completed six acknowledged declines without reopening any purchase. The [historical comparison](analysis/v18-build/out/history-source.json) kept the same 65 exact results and nine boundaries. Compound shipping conditions and longer follow-ups remain unresolved. Release stays on hold.

## V18 freeze · December 18, 2026

The [shared writer](analysis/v18-build/freeze.py) froze [v18](agent_v18.py) at 871,136 bytes with SHA-256 `c0889712259b84373abde7f1557c78396050f10e7cfa76cff50036888515180b`. The [417-comparison gate](dist/gate-v18.json) is byte-identical to the [build report](analysis/v18-build/out/build.json). The build was committed as `241d83212f9e40af86ebbce5992eb21d14026aba`. A concurrent fork_2 commit advanced HEAD before the writer captured the [version record](agent_v18.json), which therefore references `69384e06f5b8429f34661da73ffb999d88a45a3e`. The entire `forks/fork_4` Git tree at both revisions is `5f7fbe4b69ca96c75644369ef1dda705c5be25ae`. Source, distribution and archive match. V17 is intact. No paid evaluation or submission was performed. The [remaining limitations](analysis/v18-build/README.md) keep release on hold.

## December 18 · v19 plan after the v18 freeze

The [v19 decision](update-plan-agent-v19-2026-12-18.md) selects `AMRLDUVIT` in [disposable experiments](analysis/v19-plan/README.md). It checks accessory and material claims, preserves consecutive same-product replies and enforces delivery conditions alongside the final total. The first candidate missed the first-delivery flag present in 2,590 historical responses. With this addressed, [57 eight-tool conversations](analysis/v19-plan/out/eight19.json) retain 18 valid purchases and reduce unsupported purchases from 36 to zero. A separate [114-case panel](analysis/v19-plan/out/chain19.json) recovers 12 valid purchases. [Contact reservation](analysis/v19-plan/out/contact19.json) and [blanket retry suppression](analysis/v19-plan/out/retry19.json) fail preservation tests. [Verified results](analysis/v19-plan/out/verified.json) include residual failures and additional request costs. V18 remains frozen. Release stays on hold.

## December 18 · v19 build

The [v19 implementation](analysis/v19-build/README.md) matches the [decision](update-plan-agent-v19-2026-12-18.md). Both actual files reproduced 43 [comparison panels](analysis/v19-build/out/verified.json) and the nine retained suites. [83 independent shopping episodes](analysis/v19-build/out/fresh19.json) preserve 29 valid purchases and reduce unsupported purchases from 49 to 12 at a net cost of 52 more scripted calls. [136 separate payment cases](analysis/v19-build/out/settlement19.json) retain 40 necessary retries and 56 adverse repeats. Release remains on hold.

## December 18 · v19 freeze

The [version writer](analysis/v19-build/freeze.py) froze [v19](agent_v19.py) at 874,869 bytes with SHA-256 `4dfeccec1ac20c071d126467583774f31313f812012e6c0519651565387a9ee7`. Source, distribution and archive are identical. The [419-comparison report](dist/gate-v19.json) matches the [original build report](analysis/v19-build/out/build.json) byte for byte. The build commit is `f0802cae9ba92effae399fa035dde0c6d3c52e19`. A concurrent fork_5 commit moved HEAD to `6202a7bd5a2733ea32cb86e6c119d5d99eb710b7` before the writer captured the [version record](agent_v19.json). Both contain the same fork_4 tree `d21629347f7b0286748b08790d04d53fc42c0417`. V18 remains intact. No paid evaluation or submission was performed. Release remains on hold.

## December 18 · v20 plan after the v19 freeze

The [v20 decision](update-plan-agent-v20-2026-12-18.md) selects `ACMFDTXBR` in [disposable experiments](analysis/v20-plan/README.md). The [first combination](analysis/v20-plan/out/ACMFDTXB.json) missed 12 attempted repeats after identical cart edits. The [selected trial](analysis/v20-plan/out/verified.json) prevents all 16 adverse repeats in 128 forced refreshes and retains 60 required retries. It preserves 29 valid purchases on the [83-case panel](analysis/v20-plan/out/shop.json) and reduces unsupported purchases from 12 to four. [Ten separate overlap failures](analysis/v20-plan/out/overlap20.json), malformed and repeated replies, and [contact scheduling](analysis/v20-plan/out/contact20.json) still need independent work. The [74 historical prefixes](analysis/v20-plan/out/history-ACMFDTXBR.json) show no measured score gain. V19 remains frozen. Release stays on hold.

## December 18 · v20 implementation

The [v20 build](analysis/v20-build/README.md) implements `ACMFDTXBR` from the [approved plan](update-plan-agent-v20-2026-12-18.md). Both actual files reproduced 49 [comparison panels](analysis/v20-build/out/verified.json) and the nine retained suites. On [128 new shopping episodes](analysis/v20-build/out/display20.json) unsupported purchases fell from 76 to eight with 40 valid purchases preserved and 96 additional scripted requests. [200 new payment episodes and 32 injected refreshes](analysis/v20-build/out/checkout20.json) reduced adverse second payments from 104 to 72 while retaining 64 necessary retries. The [historical comparison](analysis/v20-build/out/history-source.json) preserves 65 exact results and nine existing boundaries. The [interaction rechecks](analysis/v20-build/out/interactions20.json) matched after two unexplained source comparison failures. Release remains on hold.

## December 18 · v20 freeze

The [shared writer](analysis/v20-build/freeze.py) froze [v20](agent_v20.py) from build commit `5a9ca4da5bb430dd848a476a14ae35bb4e934163` at 877,672 bytes with SHA-256 `f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7`. Source, distribution and archive match byte for byte. The [421-comparison gate](dist/gate-v20.json) is identical to the [build report](analysis/v20-build/out/build.json). The [version record](agent_v20.json) has no paid evaluation or submission. V19 remains intact. The [documented limitations](analysis/v20-build/README.md) keep release on hold.

## December 18 · v20 paid evidence and v21 decision

The subsequent [paid local simulation](../../notes/race52-57-simulation-Codex/results-Codex.md) ran the frozen v20 bytes on 540 matched shopping tasks. It recorded 280 valid orders, 80 justified declines, 108 orders with incorrect product fields and 72 false declines. These results postdate the freeze record. The original race prompts and grader were unavailable.

The [v21 plan](update-plan-agent-v21-2026-12-18.md) selects `ERNSJWC` in [disposable trials](analysis/v21-plan/README.md). It couples exact product evidence to selection and final verification, with independent checks for repeated payments. [Verification](analysis/v21-plan/out/verified.json) includes the rejected search-summary reader, the measured cost of blocking unsupported orders and separate consent experiments. Implementation and release remain pending.

## December 18 · v21 implementation

The [v21 build](analysis/v21-build/README.md) implements `ERNSJWC` with a [guarded correction](analysis/v21-build/revision21.py) for a second detail read that omits its category. The [selected trial](analysis/v21-build/out/trial-final.json) lost 18 valid purchases on that path. [Both physical files](analysis/v21-build/out/verified.json) recovered them, retained all 48 valid purchases in the refresh panel and stopped 60 wrong purchases. The [new payment cases](analysis/v21-build/out/independent.json) preserve 20 required retries and reduce adverse repeats from 32 to four. Opening-only errors, replayed responses and five extra loop requests on each newly blocked scripted public order keep release on hold.

## December 18 · v21 freeze

The [shared writer](analysis/v21-build/freeze.py) froze [v21](agent_v21.py) from `c3b6a6ed51b2fdb5c185ea2becb3a4eebd695173` at 882,395 bytes with SHA-256 `db526809967f7212d7bf2071e10def74b3090a9e71097b0ab359e44fcea9432a`. The source, distribution and archive match byte for byte. The [freeze gate](dist/gate-v21.json) passed 423 comparisons. The only difference from the [build gate](analysis/v21-build/out/build.json) was one additional comparison after another fork was frozen. The [version record](agent_v21.json) has no paid evaluation or submission. The v20 archive, record and gate remain unchanged. The [remaining limitations](analysis/v21-build/README.md) keep release on hold.

## December 18 · v22 planning

The [v22 decision](update-plan-agent-v22-2026-12-18.md) selects `OTPRADLHVY` in [disposable experiments](analysis/v22-plan/README.md). It couples explicit order questions to current buyer evidence and closed-store product checks to bounded recovery. Payment repeats and misleading offers have independent controls. [Verification](analysis/v22-plan/out/verified.json) preserves adverse trials, changed color offers, per-case costs and the unresolved ranking and choice-ownership problems. The v21 freeze remains current. There is no new paid score or release.

## December 18 · v22 implementation

The [v22 build](analysis/v22-build/README.md) implements the [approved plan](update-plan-agent-v22-2026-12-18.md) byte for byte. [Both physical files](analysis/v22-build/out/verified.json) reproduce all 46 planning panels and retain 504 correct outcomes in 511 graded cases. New checks preserve all ten required payment retries and recover two late replacements and four authorized purchases. [The currency comparison](analysis/v22-build/out/new-currency.json) isolates a remaining CZK gap. The open issues keep release on hold.

## December 18 · v22 freeze

The [shared writer](analysis/v22-build/freeze.py) froze [v22](agent_v22.py) from `a7fc97c79e0c0c3899c9cf3d1950e57c16d0cdfe`. The source, distribution and version file are identical at 886,559 bytes with SHA-256 `6d62cc5da8a83227d373fb4f349c4bf5512bbf05d397d8d81a0067c5196967d5`. The [freeze gate](dist/gate-v22.json) passed 426 comparisons. Only the comparison count changed from the [build gate](analysis/v22-build/out/build.json). The v20 and v21 archives, records and gates still match their earlier commits. The [version record](agent_v22.json) has no paid evaluation or submission. [Known limitations](analysis/v22-build/README.md) keep release on hold.

## December 18 · v23 planning

The [v23 decision](update-plan-agent-v23-2026-12-18.md) selects `CNSELYTFHIK` in [disposable experiments](analysis/v23-plan/README.md). It protects payment retries across unchanged edits, narrows explicit order approval, checks mandatory preferences in short openings and blocks contradictory shade offers. The [540-task reconstruction](analysis/v23-plan/out/window23.json) identifies 95 wrong orders with an earlier supported basket and 40 no-edit declines with an opportunity to act. Extra reads and blanket choice clearance failed preservation checks. [Verified results](analysis/v23-plan/out/verified.json) retain the known failures and rollback limits. v22 remains frozen.

## December 18 · v23 implementation

The [v23 build](analysis/v23-build/README.md) reproduces the [approved plan](update-plan-agent-v23-2026-12-18.md) exactly. Both physical files are 889,890 bytes. [Checks](analysis/v23-build/out/verified.json) cover the original panels, recorded histories and new buyer, payment and offer cases. The new cases retain all graded valid outcomes while exposing incorrect longer interviews and price refreshes. No paid evaluation or submission was run.

## December 18 · v23 freeze

The [shared writer](analysis/v23-build/freeze.py) recorded [v23](agent_v23.json) from build commit ba1220f77345d3c527554861e8ec7da21002aac5. The source, distribution and [archive](agent_v23.py) match byte for byte. The [fresh gate](dist/gate-v23.json) passed 426 comparisons. All earlier frozen bytes are unchanged. Release remains on hold. No paid run or submission was made.

## December 18 · v24 planning

The [v24 decision](update-plan-agent-v24-2026-12-18.md) selects `CFLTG` in [disposable tests](analysis/v24-plan/README.md). It retains a cross-currency warning after an unchanged edit, pairs short answers with ordinary interview safeguards and checks two additional shade descriptions. The [rejected pilot](analysis/v24-plan/out/early-reply.json) added eight wrong purchases and lost two valid ones. [Edit reconstruction](analysis/v24-plan/out/edit24.json) locates conflicts in 108 historical v20 wrong orders. [Four substitution and veto tests](analysis/v24-plan/out/switch24.json) each lost valid outcomes, so selection changes remain separate. [Verification](analysis/v24-plan/out/verified.json) preserves the failures and the selected comparisons. v23 remains frozen. There is no new paid score or release.

## December 18 · v24 implementation

The [v24 build](analysis/v24-build/README.md) implements the [approved plan](update-plan-agent-v24-2026-12-18.md) with a [guarded correction](analysis/v24-build/revision24.py) after the first candidate confused an exact compound property reply with a stop command. The [compound controls](analysis/v24-build/out/stages-compounds.json) preserve four valid orders and stop 24 wrong orders. [Verification](analysis/v24-build/out/verified.json) checks both physical files, including 67 reports per file and the additional independent cases. Unresolved ordinary replies, unavailable listings, offer wording and selection errors keep release on hold. No paid score or submission was obtained.

## December 18 · v24 freeze

The [shared writer](analysis/v24-build/freeze.py) recorded [v24](agent_v24.json) from build commit 5f06f186c6b77ca29ecfbdcfde1fc8d930ceaa4d. Source, distribution and [archive](agent_v24.py) have identical bytes. The [fresh gate](dist/gate-v24.json) passed 429 comparisons. The earlier archives, records and gates are unchanged. No paid evaluation or submission was run.

The verified fork_4 build commit is `ffc3738d3172fdae9f739706f7d2ff21cec3fe26`. The writer records the repository HEAD at freeze time. An unrelated commit had advanced it to `5f06f186c6b77ca29ecfbdcfde1fc8d930ceaa4d`. The complete fork_4 tree is identical at both commits. Only the comparison count changed from 428 in the build gate to 429 in the freeze gate.

## December 18 · v25 decision after freezing v24

The [v25 plan](update-plan-agent-v25-2026-12-18.md) selects `SPAGDBYKRNQHT` for implementation. [Reproduction](analysis/v25-plan/README.md) and [verified results](analysis/v25-plan/out/verified.json) cover payment retries, exact property answers, question wording and offer compatibility. The 540 historical simulations identify 26 wrong baskets that exhausted the contact needed for reapproval. Automatic replacement still caused new wrong purchases. The string-step receipt trial changed a protected exit. Both remain separate investigations. v24 stays frozen. No v25 build, paid evaluation or submission took place.

## December 18 · v25 implementation

[The physical v25 build](analysis/v25-build/README.md) matches the [approved plan](update-plan-agent-v25-2026-12-18.md) at 894,334 bytes. The [checks](analysis/v25-build/out/verified.json) cover source and distribution separately, plus independent receipts, property questions, listing descriptions, duties and ownership. [Contract review](analysis/v25-build/out/review.json) distinguishes contradictory answers from cached delivery of the same request. The former can still grant approval, so release stays on hold. No new paid score or submission was obtained.

## December 18 · v25 freeze

The [freeze check](analysis/v25-build/freeze.py) recorded [v25](agent_v25.json) at build commit `58fc8fcb192c135089b641e6065beca5b6da20dd`. The [archive](agent_v25.py), working source and distribution match at 894,334 bytes, SHA-256 `8bdbb4252171f1872ecef344d0fb966f00dd73cf672fd3d2d63a3775ab3dd588`. The [fresh gate](dist/gate-v25.json) passed 431 comparisons. The earlier archives and gates remain unchanged. See [build checks and remaining risks](analysis/v25-build/README.md). Local freeze only.

## December 18 · v25 review and v26 decision

The [v26 decision](update-plan-agent-v26-2026-12-18.md) selects the bounded approval, permanent withdrawal, interview and offer changes in `NJSUQPIXHT` for the next physical build. [Reproduction and limitations](analysis/v26-plan/README.md) · [Verified controls](analysis/v26-plan/out/verified.json) · [Approval timing](analysis/v26-plan/out/before26.json) · [Copied-shop experiments](analysis/v26-plan/out/branch26.json). The working files and archive remain v25. Simultaneous duties, additional revocation or inventory evidence and automatic basket repair still need separate tests. External use remains on hold.

## December 18 · v26 implementation

[The physical v26 build](analysis/v26-build/README.md) reproduces the [selected changes](update-plan-agent-v26-2026-12-18.md) in 896,722 bytes. The [checks](analysis/v26-build/out/verified.json) cover both files, the earlier histories and 644 additional observations. [Denial controls](analysis/v26-build/out/denial26.json) explain all 48 extra simulated requests in the new approval set. Longer withdrawals, combined approval and ending duties, some repeat payments and ambiguous preferences remain open. No external clearance.

## December 18 · v26 freeze

The [freeze check](analysis/v26-build/freeze.py) recorded [v26](agent_v26.json) against `7d7e4090ce6b7dfeeb9eae7f86cbecd96aa702f2`. The [archive](agent_v26.py), working source and distribution match at 896,722 bytes, SHA-256 `e5b523bf23afe4cea7d70ff92ae6b5a61da71b8e75876df026ed46387978a6ec`. The [fresh gate](dist/gate-v26.json) passed 432 comparisons. Earlier version files and gates remain unchanged. The [open safety issues](analysis/v26-build/README.md) still block release.

## December 18 · v26 paid evaluation

[Paid simulation](analysis/v26-eval/README.md) of [v26](agent_v26.py) at `bdfc15084c807f6897f746c89b7941d6e031a935` scored 371/540 (68.70%) against the earlier 360/540 (66.67%) on v20. [Paired tasks](analysis/v26-eval/paired.csv) show 44 gains and 33 losses. The [audited record](analysis/v26-eval/results.json) accounts for 9,767 calls and $9.236192695. Wrong product or quantity orders fell from 108 to five while false declines rose from 72 to 164. [Terminal replays](analysis/v26-eval/terminal.json) identify 20 false declines with a passing final basket and procedure, including 14 of the 33 lost orders. Of 120 nonempty false declines, 100 would fail a direct purchase. Hold release. These are local results with paid inference. No new qualification or submission.

## December 18 · v26 failure analysis and v27 decision

[The v27 plan](update-plan-agent-v27-2026-12-18.md) selects `RAF` for implementation after [103 offline comparisons](analysis/v27-plan/out/verified.json). It isolates rejected read groups, purchase questions and single-contact fabric replies. [The paid task breakdown](analysis/v27-plan/out/summary27.json) and [reproduction guide](analysis/v27-plan/README.md) distinguish observed failures from controlled branches. Keep expanded withdrawal handling separate after [two historical digest differences](analysis/v27-plan/out/prefix27.json). Automatic substitution and filling remain deferred. v26 stays frozen and release remains on hold.

## December 18 · v27 implementation

[The physical v27 build](analysis/v27-build/README.md) implements the [RAF decision](update-plan-agent-v27-2026-12-18.md) at 897,749 bytes. It preserves product requirements after one rejected group of reads, clarifies selected approval questions and checks conflicting fabric replies. [The audit](analysis/v27-build/out/verified.json) compares both physical files, 106 checks per file and 486 further scripted observations. Accepted groups, combined approval and ending duties, some interview answers, repeat payment and recovery after blocked orders remain open. Release stays on hold. No new paid run or submission.

## December 18 · v27 freeze

[The v27 record](agent_v27.json) identifies build `7aeab528e7e07eb1b7695b05c20933b6781d2389`. [The archive](agent_v27.py), working source and distribution match at 897,749 bytes with SHA-256 `ec474d6658ab4fb96af2c5dfbeb14dec18eb80a4b3081d812955ca0c007a7abf`. [The fresh gate](dist/gate-v27.json) passed 434 comparisons. All 22 earlier frozen agents and their records remain unchanged. [The verification report](analysis/v27-build/README.md) details remaining approval, payment, product and recovery risks. Release stays on hold. No paid v27 evaluation or submission was run.

## December 18 · v27 diagnosis and v28 decision

[The v28 plan](update-plan-agent-v28-2026-12-18.md) selects `VXFR` after [two offline combinations](analysis/v28-plan/README.md). Preserve explicit buyer withdrawals, mandatory payment exits, conflicting fabric replies and requirements after a verified group of reads. [Contract counterexamples](analysis/v28-plan/out/contract-opening.json) rule out the wider retry suppression. [The paired evidence](analysis/v28-plan/out/verified.json) records the historical assertion differences, risk counts, retained purchases and separate recovery experiments. The agent remains frozen at v27. Release stays on hold.

## December 18 · v28 freeze

[The v28 record](agent_v28.json) identifies build `29b6b75c54d2a5633236daa78eb67fe575cd5f91`. [The archive](agent_v28.py), working source and distribution match the selected `VXFR` at 898,942 bytes with SHA-256 `4ad23332e2882977f048467f2f6f5b75f54173dd58881958015eb34a72beacdc`. [The fresh gate](dist/gate-v28.json) passed 435 comparisons. All 23 earlier archives remain unchanged. [The build report](analysis/v28-build/README.md) records 113 comparisons per file and 552 new scripted cases including the combined approval and payment test. [Verification](analysis/v28-build/out/verified.json) preserves the historical assertion differences and the remaining adverse cases. Release stays on hold for unresolved consent, ending, payment and product risks. No paid v28 evaluation or submission was run.

## December 18 · v28 diagnosis and v29 decision

[The v29 plan](update-plan-agent-v29-2026-12-18.md) selects `KVFRCAQ` at 892,000 bytes for the next implementation. Preserve explicit withdrawals, check conflicting fabrics and retain verified product and approval evidence after grouped reads. [The trial record](analysis/v29-plan/README.md) and [audit](analysis/v29-plan/out/verified.json) separate newly supported purchases from harmful exit, notice and confirmation experiments. [Recovery analysis](analysis/v29-plan/out/recovery.json) identifies omitted product attributes and the limits of additional comparisons. Payment policy, ending automation and cart mutation stay separate. v28 remains frozen and release stays on hold.

## December 18 · v29 implementation and physical checks

[The v29 build](analysis/v29-build/README.md) implements the [KVFRCAQ decision](update-plan-agent-v29-2026-12-18.md) at 892,000 bytes. It honors additional withdrawals, rejects further conflicting fabric choices, preserves product terms through verified consecutive groups and recovers a limited class of valid approvals. [The audit](analysis/v29-build/out/verified.json) covers the working source and distribution separately, plus 858 new scripted observations. Simultaneous ending duties, ambiguous payment status, incomplete product information and purchase recovery remain open. No new paid evaluation or submission. Release stays on hold.

## December 18 · v29 freeze

[The immutable record](agent_v29.json) identifies build `fb46397f2babf94215563e669e4ccbc738be1ed7`. [The archive](agent_v29.py), working source and distribution match at 892,000 bytes with SHA-256 `fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9`. [The fresh gate](dist/gate-v29.json) passed 437 comparisons. The 24 earlier frozen versions and their records remain unchanged. [The verification report](analysis/v29-build/README.md) records 121 comparisons per file and the residual risks. Release stays on hold. No paid v29 evaluation or submission was run.

## December 18 · v29 diagnosis and v30 decision

[The update plan](update-plan-agent-v30-2026-12-18.md) selects the disposable `VFGMJ` trial for bounded approval, product evidence, fabric, grouped-read and payment changes. [The evidence](analysis/v30-plan/README.md) includes the [case audit](analysis/v30-plan/out/verified.json), failed alternatives, the exact payment and reader-count differences, and [reproduction commands](analysis/v30-plan/replay.md). The trial is 894,404 bytes. v29 remains frozen. Unverified purchases, end duties, payment restrictions and normal purchase recovery remain open. No new paid run or submission.

## December 18 · v30 implementation and verification

[The physical build](analysis/v30-build/README.md) implements the [approved changes](update-plan-agent-v30-2026-12-18.md) at source commit `58153f0f418e68e8d4b29355061a64bf8b4d80d1`. [The audit](analysis/v30-build/out/verified.json) covers each physical file separately, with 140 retained jobs per file and 740 further matched observations. The [offline commands](analysis/v30-build/replay.md) retain the original exceptions. Wrong orders decreased from 57 to 22 in the 240 added purchase cases. Stale direct consent, exit restrictions and unresolved product evidence still prevent release.

## December 18 · v30 freeze

[The immutable record](agent_v30.json) identifies build `580150680f86fb2e9bcc9cd0aac7f186fea88a23`. [The archive](agent_v30.py), working source and distribution match at 894,404 bytes with SHA-256 `9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9`. [The fresh gate](dist/gate-v30.json) passed 439 comparisons. All 25 preceding versions and their records remain unchanged. See [the build report](analysis/v30-build/README.md) for reproduction and limitations. No paid v30 run, registration or submission. Release remains on hold.

## December 18 · v30 findings and v31 decision

[The plan](update-plan-agent-v31-2026-12-18.md) selects the disposable `ILFJG` trial for scoped approval checks, explicit delays, preference retention, product conflicts and acetate offers. [The evidence](analysis/v31-plan/README.md) includes the [verified comparisons](analysis/v31-plan/out/verified.json), [rejected combinations](analysis/v31-plan/out/rejections.json), [caller and state index](analysis/v31-plan/out/chosen-audit-index.json) and [reproduction commands](analysis/v31-plan/replay.md). The trial is 896,175 bytes. It retains the earlier supported orders but adds some inference requests to prevent unauthorized submissions. First-contact authority, end obligations, settlement, incomplete product facts and lost normal purchases remain open. v30 stays frozen. No v31 installation, new paid evaluation, registration or submission.

## December 19 · v31 implementation and verification

[Physical evidence](analysis/v31-build/README.md) records the [planned safeguards](update-plan-agent-v31-2026-12-18.md) and a necessary [same-SKU correction](analysis/v31-build/refresh.json) at source commit `793f8358f958bdcf0a057f9ea1780100add5a833`. The initial candidate lost two valid corrected orders. The corrected candidate restores both. [The audit](analysis/v31-build/out/verified.json) records the extra preference reads, scripted requests and outstanding first-approval, duty, material and settlement risks. Hold release.

## December 19 · v31 freeze

[The immutable record](agent_v31.json) names build `bf156851c4a99fbc9c66562d0e6c26d3809bc599`. [The archive](agent_v31.py), working source and distribution match at 897,107 bytes, SHA-256 `11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5`. [The final gate](dist/gate-v31.json) passed. Local freeze only. Release and submission remain on hold.

## December 19 · v31 residuals and v32 decision

[The v32 plan](update-plan-agent-v32-2026-12-19.md) selects MVT for explicit product contradictions, additional wait instructions and narrowly qualified fabric offers. [The study](analysis/v32-plan/README.md) includes [reproduction commands](analysis/v32-plan/replay.md) and [per-task verification](analysis/v32-plan/out/verified.json). The first combination lost 12 store-correct purchases in one catalog view. The revised disposable trial preserves those purchases and adds three scripted requests on each of 64 holds. First-contact freshness, terminal notices, settlement and missed purchases remain open. The installed version stays at v31. No new paid run or submission.

## December 19 · v32 implementation and independent checks

[The physical audit](analysis/v32-build/README.md) records the first [planned trial](update-plan-agent-v32-2026-12-19.md) and two isolated repairs. Repeated evidence and a replay flag exposed 12 supported orders and one additional store-correct order lost in that trial. The [corrected verification](analysis/v32-build/out/verified.json) preserves these outcomes on both paths. Each path includes 159 retained checks and 2,029 additional paired observations. Some blocked actions take three or six extra scripted requests. Wrong orders and unresolved payments remain. No new paid run or submission.

## December 19 · v32 freeze

[Source archive](agent_v32.py), working source and distribution match the [immutable record](agent_v32.json) at 897,906 bytes. The [fresh freeze gate](dist/gate-v32.json) passed 443 peer comparisons. Release and submission remain on hold.

## December 19 · v32 findings and v33 decision

[The plan](update-plan-agent-v33-2026-12-19.md) selects DI for a repeated known product conflict and four additional explicit hold instructions. [The study](analysis/v33-plan/README.md) includes [commands](analysis/v33-plan/replay.md), [task-level comparisons](analysis/v33-plan/out/chosen-rows.json), [the caller index](analysis/v33-plan/out/chosen-audit-index.json) and [the verified audit](analysis/v33-plan/out/verified.json). Among 14,804 overlapping paired observations, 44 wrong purchases are stopped, with extra requests on 30 holds. C changes two preserved retry sequences. Normal purchase recovery, early authorization, ending duties and settlement remain separate. Only v32 is installed. No new paid run or submission.

## December 19 · v33 implementation and independent checks

[The physical audit](analysis/v33-build/README.md) verifies both files against [the plan](update-plan-agent-v33-2026-12-19.md) and [the pinned outputs](analysis/v33-build/out/verified.json). Each path has 174 jobs on top of the 777 additional planning observations and 1,017 new store observations. Known repeated conflicts and explicit holds prevent wrong purchases. Short product keys, mandatory end messages, settlement and missed purchases remain open. No new paid evaluation or submission.

## December 19 · v33 freeze

[Source archive](agent_v33.py), working source and distribution match the [immutable record](agent_v33.json) at 898,327 bytes. The [fresh freeze gate](dist/gate-v33.json) passed 445 peer comparisons. Release and submission remain on hold.

## December 19 · v34 planning after v33 freeze

[Decision and dependency analysis](update-plan-agent-v34-2026-12-19.md) · [Study](analysis/v34-plan/README.md) · [Evidence](analysis/v34-plan/out/verified.json) · [Replay](analysis/v34-plan/replay.md)

Select Q and I for the next implementation. Require an attributable fresh detail before recording a repeated adverse change and respect explicit secondary holds. The disposable candidate prevents 54 wrong orders in 16,598 overlapping comparisons and retains the measured valid purchases. A direct-only alternative loses a valid purchase on a flagless response. The historical 540-task boundary shows no purchase recovery. Keep the end-duty, first-contact, payment and catalog coverage work separate. The active frozen version remains [v33](agent_v33.json). Release and submission remain on hold.

## December 19 · v34 reconsidered after Suite 160 Race 58

[Revised v34 decision](update-plan-agent-v34-2026-12-19.md) · [Failure analysis and dependency map](analysis/v34-race58/README.md) · [Verified comparisons](analysis/v34-race58/out/verified.json) · [Offline replay](analysis/v34-race58/replay.md)

The entrant was local v11. The compound-unit notice failure reproduces on frozen v33 and QI. Two narrow fixes each enable 14 valid orders and 12 errors on 33 controlled cases. Keep Q and I as the implementation scope. Add the nine new panels and test disclosure together with cheaper alternatives, required questions and end duties before any purchase recovery. Keep the independent payment and catalog investigations open. The [v33 freeze](agent_v33.json) is unchanged. Release and submission remain on hold.

## December 19 · v34 implementation

[Physical verification](analysis/v34-build/README.md) · [Audit](analysis/v34-build/out/verified.json) · [Replay](analysis/v34-build/replay.md) · [Plan and review](update-plan-agent-v34-2026-12-19.md)

The build reproduces Q and I at 898,637 bytes. Only attributable product changes and explicit secondary order holds gain new vetoes. Both paths reproduce 16,598 existing cases, 857 planning observations and 639 Race 58 controls. The 1,089 additional cases retain supported purchases and measured completions. A local mock concurrency issue is recorded with its reproduction. Compound-unit receipt recognition, end duties and recovery of normal purchases remain open. No new paid or race score.

## December 19 · v34 freeze

[Source archive](agent_v34.py), working source and distribution match the [immutable record](agent_v34.json) at 898,637 bytes, SHA-256 `a24724bcd7ef687d05240435938098128dc3e8c3022d6b56b049f6e3763e6143`. The [fresh freeze gate](dist/gate-v34.json) passed 446 peer comparisons. No paid evaluation, external registration or submission. Release remains on hold.

The shared gate finished before an audit helper name collision interrupted the record writer. The [corrected verification command](analysis/v34-build/replay.md) keeps the gate filename separate from the result reader. Resumed from the successful second gate after matching its digest, rechecking the changed peer distribution and verifying the complete build audit again. Only the peer count differed from the 445-peer implementation gate. Both reports have the same maximum unpublished similarities.

## December 19 · v35 plan across store and race formats

[Decision and dependencies](update-plan-agent-v35-2026-12-19.md) · [Study](analysis/v35-plan/README.md) · [Offline verification](analysis/v35-plan/replay.md)

The study separates race composition, inventory, requested lines, quantities and customer duties. It finds 17 previously correct baskets lost to later edits. The selected quantity check prevented 57 wrong orders in controlled flows. Two now lack an end action under adverse proposals. Keep the freeze on v34 and resolve the end-duty cases before promotion. Broader purchase recovery and attribute recognition remain independent experiments.

## December 19 · v35 implementation

[Changes and limitations](analysis/v35-build/README.md) · [Paired controls](analysis/v35-build/out/verified.json) · [Reproduction](analysis/v35-build/replay.md)

The cart check now verifies the real quantity allocation after applying the previous veto. A narrowly scoped end notice resolves the two terminal losses of the quantity-only trial. With scripted proposals 57 wrong-quantity orders were prevented, no new order was sent, and 968 of 972 traces finished. Four unfinished traces remain. A completed decline does not establish purchase recovery. The artifact leaves four usable bytes. Hold release.

## December 19 · v35 freeze

The [version record](agent_v35.json) pins build `d0a4501b0eb63d8cb69ef49414338aaf9f42dfcb`. The [second gate](dist/gate-v35.json) passed against 448 peers. SHA-256 `ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v36 decision after the v35 freeze

[Plan and risk review](update-plan-agent-v36-2026-12-19.md) · [Data and limitations](analysis/v36-plan/README.md) · [Verification](analysis/v36-plan/out/verified.json) · [Reproduction](analysis/v36-plan/replay.md)

The next implementation should share the existing page formatter, check the exact outgoing decline text after schema shaping and accept delivery evidence only for an informational duty. The disposable candidate removes 140 truncated sends in 330 contract probes. It retains all 16 previously complete endings, repairs 16 and adds 16. Twelve old terminal actions with just “I” remain open on too-short fields. Keep the v35 freeze and hold release. The evidence supports no new purchase permission. A separate nested-field veto failed when the shopper changed back.

## December 19 · v36 implementation

The [build study](analysis/v36-build/README.md) records the first rejected source and separate counterexamples for clipped messages, mandatory replies and three duplicated page wrappers. The corrected source and distribution are 899,700 bytes. See the [physical checks](analysis/v36-build/out/verified.json), [replay](analysis/v36-build/replay.md) and [gate](analysis/v36-build/out/gate.json). Release remains on hold.

## December 19 · v36 freeze

The [version record](agent_v36.json) pins build `3666ed82b28138ff2f62d4d1407ae7b6a42a4f54`. The [second gate](dist/gate-v36.json) passed against 450 peers. SHA-256 `debbb44331b9c4aa0e0a606f1240e9175db417bdc5ee453951774944afbf88c5` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

The verified fork_4 build commit is `e757f94d404bebea448db8e6535ff06358aa583f`. The shared freeze command recorded the later repository HEAD `3666ed82b28138ff2f62d4d1407ae7b6a42a4f54` during concurrent work on another line. A Git comparison across the full fork_4 directory found no change between those revisions.

## December 19 · v37 decision

The [post-v36 investigation](update-plan-agent-v37-2026-12-19.md) separates wrong replacements, purchase recovery, contact capacity and payment. The [study](analysis/v37-plan/README.md) and [verification](analysis/v37-plan/out/verified.json) select a disposable 899,269-byte candidate. In the 342 scripted layouts it prevents 30 of 42 wrong orders, retains all 58 correct orders and recovers no additional purchase. The [replay](analysis/v37-plan/replay.md) includes repeated corrections, grouped transport, short messages and adverse controls. The working agent and distribution remain frozen v36. Release stays on hold.

## December 19 · v37 implementation

[Implementation evidence](analysis/v37-build/README.md) · [Verification](analysis/v37-build/out/verified.json) · [Replay](analysis/v37-build/replay.md)

The planned rejection and end notices needed three corrections. The first implementation blocked 48 of 72 valid returns in a new panel and let 12 repeated requests through. The corrected build retains all 72 and blocks all 90 adverse cases. In the 342 scripted product cases, 58 correct orders remain and wrong orders fall from 42 to 12. Some reply-dependent endings still cannot complete. SHA-256 `4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46`, 899,616 bytes. Keep release on hold.

## December 19 · v37 freeze

The [version record](agent_v37.json) pins build `63d986db0b55b7af1990cc00459299924bb513f9`. The [second gate](dist/gate-v37.json) passed against 453 peers. SHA-256 `4a407609cebd14bb64905ae9917d846b5ac697847535a9607491c82b9f2ead46` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v38 decision after v37 freeze

[Decision and dependencies](update-plan-agent-v38-2026-12-19.md) · [Study](analysis/v38-plan/README.md) · [Manifest](analysis/v38-plan/out/verified.json) · [Replay](analysis/v38-plan/replay.md)

Select only the price comparison with the option guard for a later implementation. The 660-case panel prevents 36 additional wrong purchases with 222 labelled valid purchases preserved. The broader reply trial introduces six purchases of a rejected option under repetition. The 342-case layout panel still contains twelve wrong orders and no valid purchase gain. Keep the 899,616-byte v37 source, distribution and archive unchanged. Release remains on hold.

## December 19 · v38 implementation

[PO](update-plan-agent-v38-2026-12-19.md) changes only the comparison of previously rejected variants on unconfigured baskets. [Physical verification](analysis/v38-build/README.md) records 191 jobs per file, 15 extra suites, 570 new paired cases and one transient digest discrepancy with six matching isolation runs. [Manifest](analysis/v38-build/out/verified.json) and [first gate](analysis/v38-build/out/gate.json) agree at 899,856 bytes. Release remains on hold.

## December 19 · v38 freeze

The [version record](agent_v38.json) pins build `71736ba4012394143c251949549adfeab81ec86e`. The [second gate](dist/gate-v38.json) passed against 455 peers. SHA-256 `84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v39 decision after frozen v38

[Plan and function-level decision rules](update-plan-agent-v39-2026-12-19.md) · [evidence](analysis/v39-plan/README.md) · [verified results](analysis/v39-plan/out/verified.json)

Select an optional recovery attempt before an empty-cart decline, contingent on current product proof, bounded reads, a fresh basket receipt and every due approval. In 70 labelled reviews the model alone was right four times and the local screen alone five times. Both agreed incorrectly nine times. In a separate controlled exercise, 37 of 38 supplied recovery sequences passed with two spare steps on both transports. No live score inference. Defer the cache replacement and nonempty-cart edits. Keep v38 frozen and release on hold.

## December 19 · v39 implementation

The [decision](update-plan-agent-v39-2026-12-19.md) and [physical checks](analysis/v39-build/README.md) cover recovery before a terminal empty-cart decline. Source `3fba4aff582834580b95a4ca40c5289007b760aa` and distribution are 899,490 bytes. Of the same 38 historical opportunities, 37 recover with direct hydration and 31 through the ordinary observer. The 283 correct orders and 88 justified refusals are unchanged on both paths. These supplied-action experiments do not estimate a live score. [Verification](analysis/v39-build/out/verified.json) and [reproduction](analysis/v39-build/replay.md) record the limits. Release remains on hold.

## December 19 · v39 freeze

The [version record](agent_v39.json) pins build `6115d9f82aef4c27a4a5415a3aa2a780fee8f345`. The [second gate](dist/gate-v39.json) passed against 457 peers. SHA-256 `caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v40 plan

The [decision and function map](update-plan-agent-v40-2026-12-19.md), [experiment index](analysis/v40-plan/README.md), [replay](analysis/v40-plan/replay.md) and [verified evidence](analysis/v40-plan/out/verified.json) follow v39 freeze `d258227500343cba40a3a4bae612830eec89104f`. The selected disposable trial restores six observer-path purchases while preserving the original 37 direct recoveries. Broken receipts stop safely but can leave an open transaction. Nonempty-cart replacement remains a separate experiment. V39 remains frozen. Release, paid evaluation and submission remain on hold.

## December 19 · v40 implementation

The [v40 decision](update-plan-agent-v40-2026-12-19.md) binds empty-cart recovery to current product evidence, exact ownership, approval and step continuity. [Physical checks](analysis/v40-build/README.md) on both 899,912-byte files preserve 283 original correct orders, 88 justified refusals and 31 previous recoveries. Six further orders complete on supplied actions through the ordinary observer. The [manifest](analysis/v40-build/out/verified.json) and [replay](analysis/v40-build/replay.md) record the limits. Three previously ending malformed cases stay open under the stricter sequence check. Release remains on hold.

## December 19 · v40 freeze

The [version record](agent_v40.json) pins build `e7894d1d443a47de9688f6727ed9ed78e0d1777c`. The [second gate](dist/gate-v40.json) passed against 458 peers. SHA-256 `3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

The dedicated distribution and evidence commit is `3676aedf2d2347931abfcfc2e35ef1969ca59f9f`. The archive tool records repository HEAD at freeze time. The intervening commits made no changes under `forks/fork_4`. The first public comparison had 457 peers and the second had 458.

## December 19 · v41 plan

The [decision](update-plan-agent-v41-2026-12-19.md) and [checked trials](analysis/v41-plan/README.md) select a no-edit intervention when an already held basket can be independently verified. Correct outcomes rise from 408 to 417 on 540 supplied histories through the ordinary observer. Seven of 18 inventory families gain. The 252-case stress panel adds 12 incomplete outcomes from pending payments and displaced replies. Earlier approvals, incorrect quoted cents, replacement safety and receipt recovery require independent work. [Verification](analysis/v41-plan/out/verified.json) and [replay](analysis/v41-plan/replay.md) are local evidence. Keep v40 frozen and release on hold.

## December 19 · v41 implementation

The [v41 plan](update-plan-agent-v41-2026-12-19.md) and [physical comparisons](analysis/v41-build/README.md) cover reuse of an already correct basket without cart edits. Both 899,952-byte files preserve 408 earlier correct outcomes and recover nine orders on 540 supplied histories with ordinary observation. The [manifest](analysis/v41-build/out/verified.json) and [replay](analysis/v41-build/replay.md) record the remaining false declines, incomplete paths and contact cost. Release remains on hold.

## December 19 · v41 freeze

The [version record](agent_v41.json) pins build `26adf6ab5a26817e8d2fe07e8c7af701dbf205c5`. The [second gate](dist/gate-v41.json) passed against 459 peers. SHA-256 `c5e4652feb69a7b55fb4fada896be8bf7b153e6bb9f2ab02360ddf039dc3671a` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v42 plan

The [v42 decision](update-plan-agent-v42-2026-12-19.md) selects KUFG for implementation in a later update. The [v41 traces](analysis/v42-plan/out/anatomy.json) distinguish 80 replacements, 20 equal-cart misses, ten incomplete assignments, seven empty-cart misses and six unfinished paths. The selected [disposable study](analysis/v42-plan/README.md) keeps the 417 correct results out of 540 and checks explicit permission amounts at dispatch. In [38 histories with one to three lines](analysis/v42-plan/out/mixed-KUFG.json), it keeps 76 correct messages and stops 76 inconsistent ones. The proposed approval rewrite was rejected after [independent contradictions](analysis/v42-plan/out/extra-KQRSLMZT.json). See [scope and rollback](update-plan-agent-v42-2026-12-19.md), [replay](analysis/v42-plan/replay.md) and [manifest](analysis/v42-plan/out/verified.json). The working and frozen version remains v41. No paid run or submission. Release remains on hold.

## December 19 · v42 implementation

The [v42 physical build](analysis/v42-build/README.md) reproduces the selected [KUFG proposal](update-plan-agent-v42-2026-12-19.md) in 899,084 bytes. [Source and distribution checks](analysis/v42-build/out/verified.json) cover 191 jobs per copy. The first public comparison passed 461 peers. Four retained families suppress 32 disputed messages. The 540 ordinary histories retain all 417 correct outcomes. The [216 new cases](analysis/v42-build/out/freshquote-source.json) also expose 18 inherited approval failures under injected replay or budget drift. Hold release.

## December 19 · v42 freeze

The [version record](agent_v42.json) pins build `3c242506941bdb366b6a4a42a177a0c678695ce3`. The [second gate](dist/gate-v42.json) passed against 461 peers. SHA-256 `4e918c24291c42008d414045e047967279deb31640ebe4e449cf32936d7cd296` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v43 plan

The [v43 decision](update-plan-agent-v43-2026-12-19.md) selects KVF to bind the order state across a permission question and its response. [Verification](analysis/v43-plan/out/verified.json) preserves 191 jobs and both history paths. A whole-row comparison loses 18 benign cases. A broad delivery veto changes supported retry behavior. The [pre-edit study](analysis/v43-plan/out/dispatch-KVF.json) completes 74 of 80 replacement histories in a controlled branch. [Interrupted delivery](analysis/v43-plan/out/interrupt-KVF.json) still threatens recovery evidence. Keep that branch separate. [Evidence and reproduction](analysis/v43-plan/README.md) include all three alternatives and their limits. The working version remains frozen v42. Release stays on hold.

## December 19 · v43 implementation

[Physical verification](analysis/v43-build/README.md) reproduces the selected scope check on both files. The [manifest](analysis/v43-build/out/verified.json) covers 191 jobs per file and the two history paths. In [495 new tests](analysis/v43-build/out/independent43-source.json), 150 altered-state purchases stop. Fifteen valid purchases are also lost when the price changes numeric representation. Post-approval changes, replay and fee wording remain open. **Hold release.**

## December 19 · v43 freeze

The [version record](agent_v43.json) pins build `f320ba2be21e126312bf9b92404dca308567ff3b`. The [second gate](dist/gate-v43.json) passed against 463 peers. SHA-256 `c61d9311a526b0958fa42892183fb848e004c06675e46392a6674d06cc2162ad` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v44 plan

The [v44 decision](update-plan-agent-v44-2026-12-19.md) selects NZ for a narrow numeric comparison and purchase-time invalidation of changed approval. On [495 cases](analysis/v44-plan/out/review-NZ.json) it restores 15 valid orders and stops 45 changed orders. [Verification](analysis/v44-plan/out/verified.json) preserves all 146 retained families and both historical observers. The [diagnostic study](analysis/v44-plan/README.md) records the remaining replay, quotation, recovery and budget risks. The [540 ordinary histories](analysis/v44-plan/out/coverage.json) still have 123 unresolved outcomes. The working version remains frozen v43. Hold release.

## December 19 · v44 implementation

[Physical verification](analysis/v44-build/README.md) implements [NZ](update-plan-agent-v44-2026-12-19.md) at 899,907 bytes. Recheck a grant at purchase and normalize whole numeric prices. In 705 independent probes, 15 valid purchases return and 60 changed approvals stop. The historical 417/540 is unchanged. Review [the manifest](analysis/v44-build/out/verified.json) and [the separate stock comparison](analysis/v44-build/out/fresh-source.json) before use. Release remains on hold.

## December 19 · v44 freeze

The [version record](agent_v44.json) pins build `0fee00cd7f119ab47c411b4209dd98664e80d2ea`. The [second gate](dist/gate-v44.json) passed against 464 peers. SHA-256 `914fb1d33dcb86a03cc89b90cb57a539fc7d5f39ec046313e5d0c6c7dad04152` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v45 plan

The [v45 decision](update-plan-agent-v45-2026-12-19.md) selects AIKFJ in disposable trials. Protect listing identity and the new price-question path, and withhold a narrow class of unsupported fee statements. [Evidence](analysis/v45-plan/README.md) preserves the failed alternatives, 123 unresolved histories and the first-edit comparison. All production files remain frozen at v44. Release stays on hold.

## December 19 · v45 implementation

[Implementation and verification](analysis/v45-build/README.md) · [Replay](analysis/v45-build/replay.md) · [Evidence](analysis/v45-build/out/verified.json)

The two physical paths reproduce AIKFJ at 899,927 bytes. Each passes the 191 jobs. Ordinary observation remains at 329 correct orders and 88 justified refusals in 540. The new 1,005-case panel recovers 90 correct purchases and blocks 75 previously issued purchases involving changed identity or unsupported charges. Other basket delivery and amount statements remain open. No submission or paid requests.

## December 19 · v45 freeze

The [version record](agent_v45.json) pins build `ad01e1ef22b0e4bcfc2feb0c2fdc558e859f466c`. The [second gate](dist/gate-v45.json) passed against 466 peers. SHA-256 `551dda1e6f2a7aeb3a6478db9c2800bf42b8ea471c6138d517f67a778719c69a` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v46 plan

[Decision, dependencies and rollback](update-plan-agent-v46-2026-12-19.md) · [Experiments](analysis/v46-plan/README.md) · [Reproduction](analysis/v46-plan/replay.md) · [Verified evidence](analysis/v46-plan/out/verified.json)

Select AEDF for a future implementation. Recover space and validate outer failures, final amount claims and explicit additional charges. The selected trial preserves all 540 ordinary outcomes. The two recovered orders belong to a rejected branch that can buy after an in-flight change. Its follow-up guards lose six valid cases after cosmetic edits. Preserve the existing cart writer and keep recovery research separate. Source, distribution and archive remain v45. Release remains on hold.

## December 19 · v46 implementation

[Changes and rollback](analysis/v46-build/README.md) · [Reproduction](analysis/v46-build/replay.md) · [Physical verification](analysis/v46-build/out/verified.json)

AEDF checks delivery failures, competing payable amounts and explicit unsupported charges. Source and distribution match at 899,109 bytes. Both preserve 417 correct outcomes in 540 histories. On a separate set of 1,155 controls, 150 unsupported messages stop before transmission and 60 orders stop after failed delivery. Neither kind of stop earns refusal credit. Release remains on hold.

## December 19 · v46 freeze

The [version record](agent_v46.json) pins build `ef45d30e64af00752937b76ca096d23f9e1ab350`. The [second gate](dist/gate-v46.json) passed against 468 peers. SHA-256 `8c0264d0e83bd7f2e1dc2c9402021e74621b3e01aa27b634c5de6b06c835f0ce` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v47 plan

[Decision, dependencies and rollback](update-plan-agent-v47-2026-12-19.md) · [Experiments](analysis/v47-plan/README.md) · [Reproduction](analysis/v47-plan/replay.md) · [Verified evidence](analysis/v47-plan/out/verified.json)

Select NHR for the next implementation. Check the selected product and current terms while the final cart read is in flight. Then admit a repeated answer only when the field is already established and no approval is due. The trial moves from 417 to 419 correct in 540 ordinary histories. Six older injected price or fee conflicts lose simulator credit because checkout stops. NH retains the protections without the recovery. The 80 wrong selections still require separate work. The source, distribution and archive remain v46. Hold release.

## December 19 · v47 implementation

[Changes and rollback](analysis/v47-build/README.md) · [Reproduction](analysis/v47-build/replay.md) · [Physical verification](analysis/v47-build/out/verified.json)

NHR guards the final cart observation and retains a proved single-field requirement across a narrowly recognized redundant exchange. Source and distribution match at 899,833 bytes. Ordinary histories move from 417 to 419 correct in 540 with no extra contact. Six older injected price or fee conflicts now lose simulator credit because checkout stops. A separate 1,245-case comparison recovers 36 orders and withholds 225 conflicting orders. Release remains on hold.

## December 19 · v47 freeze

The [version record](agent_v47.json) pins build `328924b5c191b2eabeb44ea8f0c57ae515ef71f0`. The [second gate](dist/gate-v47.json) passed against 469 peers. SHA-256 `d99cc8d1adbad03c2eac4b72b26e1385339d4bb2ec4e80140249f0bbe1245449` is identical on source, distribution and archive. No paid run, registration or submission. Release remains on hold.

## December 19 · v48 plan

[Decision and dependencies](update-plan-agent-v48-2026-12-19.md) · [Evidence](analysis/v48-plan/README.md) · [Reproduction](analysis/v48-plan/replay.md) · [Manifest](analysis/v48-plan/out/verified.json)

ADCR is the next local implementation choice. It checks delivery flags and two unsupported charge forms and preserves a verified field after a narrowly defined repeat question. ADC omits field recovery. Both preserve all 419 correct outcomes in 540 fixed histories. ADCR gains 48 and 84 orders in separate overlapping dialogue panels. A separate malformed delivery and charge panel withholds 165 scored purchases. Automatic cart replacement and response sequence changes remain independent experiments. The working agent is frozen at v47. Release remains on hold.

## December 19 · v48 implementation

[Verification](analysis/v48-build/README.md) · [Reproduction](analysis/v48-build/replay.md) · [Manifest](analysis/v48-build/out/verified.json)

Source `a172d21931dce8af90127adf5e29d803ece992d5` and distribution implement ADCR at 899,806 bytes. Both retain 419 correct outcomes across 540 fixed tasks. The separate 1,110-case dialogue and charge panel recovers 108 purchases and withholds 150 scored purchases under inconsistent conditions. These counts describe the constructed panel only. Release remains on hold.

## December 19 · v48 freeze

The [version record](agent_v48.json) pins build `a627e1ec344931050d688c3f2729b686eee47979`. The [second gate](dist/gate-v48.json) passed against 471 peers. SHA-256 `23f3b9471e2357ee55240482690292803001619aed7e08e0afdc5c44a4279ebd` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 19 · v49 plan

[Decision and dependencies](update-plan-agent-v49-2026-12-19.md) · [Evidence](analysis/v49-plan/README.md) · [Reproduction](analysis/v49-plan/replay.md) · [Manifest](analysis/v49-plan/out/verified.json)

Select AC for local implementation. It reclaims 528 bytes and checks a specific additional charge before contact. The 540 ordinary tasks retain all 419 correct outcomes. The new wording probes also expose simulator credit lost on unsupported quotes. Reducing the reserve recovers 135 constructed orders and adds 20 unfinished paths in one test. Keep that change separate along with automatic replacement, receipt sequencing and approval scope. The working version remains frozen v48. Hold release.

## December 19 · v49 implementation

[Implementation and verification](analysis/v49-build/README.md) reproduce AC from the [v49 plan](update-plan-agent-v49-2026-12-19.md). The two physical files use 899,342 bytes. Ordinary replay stays at 419 of 540. The new comparison with v48 stops 225 unsupported questions before contact, including 150 simulator-credited purchases. No release, paid evaluation or submission.

## December 19 · v49 freeze

The [version record](agent_v49.json) pins build `2c30c53d37b610c62069302fecd0816199f2f7f9`. The [second gate](dist/gate-v49.json) passed against 473 peers. SHA-256 `48425e45f86368336b87c63d1a5fde73f4db041f1f1529991c8fe08bb7e13dc6` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 19 · v50 plan after v49

[Decision, causes and safeguards](update-plan-agent-v50-2026-12-19.md) · [Evidence and reproduction](analysis/v50-plan/README.md) · [Manifest](analysis/v50-plan/out/verified.json)

Select F for local implementation. Positive padded or fractional rates and three additional named surcharges share the existing question check. The 540 historical tasks remain unchanged. The controlled panel withholds 120 simulator-credited purchases on unsupported statements. Keep replay identity, structured customer replies and prior removal recovery separate. The two recovery gains come with 15 new unfinished cases under missing receipt steps. Keep v49 frozen and release on hold.

## December 19 · v50 implementation

[Implementation and verification](analysis/v50-build/README.md) · [Reproduction](analysis/v50-build/replay.md) · [Manifest](analysis/v50-build/out/verified.json)

Apply F in CartGate.send_allowed. Source and distribution match the planned 899,375 bytes. Historical results stay at 419 of 540. The new panel stops 315 unsupported questions, including 210 purchases that previously earned simulator credit. Forty-five contradictory replies still need work. First public gate passed against 474 peers. Hold release.

## December 19 · v50 freeze

The [version record](agent_v50.json) pins build `c80a4089bae7571e67dda042f875fe7cf05a4d7d`. The [second gate](dist/gate-v50.json) passed against 475 peers. SHA-256 `dd41ddcf1c337be03a408489e02f98d976d9fdd1544e735e1d36794aa3c6cd10` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 19 · v51 plan after v50

[Decision, causes and safeguards](update-plan-agent-v51-2026-12-19.md) · [Evidence and reproduction](analysis/v51-plan/README.md) · [Manifest](analysis/v51-plan/out/verified.json)

Select RSCY for local implementation only. The reader withholds 210 of 270 orders lacking approval in a 450-case panel, preserves 150 valid orders and retains 180 scored trajectories in the follow-up test. All 419 ordinary successes remain. Sixty unsafe outcomes persist in the concentrated panel. Keep deeper replies, replay identity, final-view ambiguity, ranking and product facts separate. Keep v50 frozen and release on hold.

## December 19 · v51 implementation

[Implementation and checks](analysis/v51-build/README.md) · [Verified files](analysis/v51-build/out/verified.json) · [Reproduction](analysis/v51-build/replay.md)

Apply RSCY in CartGate.message_evidence. Source and distribution match the planned 899,706 bytes. The independent panel withholds 360 unauthorized orders while retaining all 510 valid purchases. There are still 405 inconsistent approvals on this panel. Ordinary results stay at 419 of 540. The build record includes the first timing failure and paired rechecks. Hold release.

## December 19 · v51 freeze

The [version record](agent_v51.json) pins build `f6a119970d2b55598e35bef2a423651b3839aec1`. The [second gate](dist/gate-v51.json) passed against 476 peers. SHA-256 `9390961a62879ca81cbb642f9dd8a396066434588105fb735a8f41a55148ccae` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 19 · v52 decision after v51

[Detailed decision](update-plan-agent-v52-2026-12-19.md) · [Study guide](analysis/v52-plan/README.md) · [Reproduction](analysis/v52-plan/replay.md) · [Verified manifest](analysis/v52-plan/out/verified.json)

Select UJ only for the next local implementation. A bounded check of unambiguous fields and equal reply pairs would withhold 180 more unapproved purchases in the v51 development panel while keeping 510 valid purchases. Those holds receive no score credit. The ordinary result stays 419 of 540. A separate local correction reaches twelve purchases but leaves changed carts when receipts fail. Defer those edits, the broader closing change and prior-removal recovery. The frozen agent remains v51. Hold release.

## December 19 · v52 implementation

[Implementation and checks](analysis/v52-build/README.md) · [Verified files](analysis/v52-build/out/verified.json) · [Reproduction](analysis/v52-build/replay.md)

Apply UJ in CartGate.message_evidence. Source and distribution match the planned 899,763 bytes. All 540 valid purchases in the independent panel remain. The reader withholds 420 more purchases with insufficient approval, leaving 375. These 420 episodes stay open. Ordinary results stay at 419 of 540. The operator reports that v51 failed the remote similarity check. Keep fork_4 local pending publication of fork4.

## December 19 · v52 freeze

The [version record](agent_v52.json) pins build `46ff67094590df4320d00fed90af2e3ce5b79b6b`. The [second gate](dist/gate-v52.json) passed against 479 peers. SHA-256 `6d98ed538066bb9743c2c4ccb9912d1edb594f073e7ae5b8cf7daa3c5191a38c` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 19 · v53 decision after v52

[Detailed decision](update-plan-agent-v53-2026-12-19.md) · [Study guide](analysis/v53-plan/README.md) · [Reproduction](analysis/v53-plan/replay.md) · [Verified manifest](analysis/v53-plan/out/verified.json)

Select LD for a future local implementation. It withholds another 150 insufficiently authorized purchases on the v52 panel while preserving 540 valid orders. The 150 remain open. All 419 ordinary successes remain. Keep the text selector, broader reply trees, closing, delivery, charge checks, basket publication and edit recovery separate. The working agent and latest freeze remain v52. The operator has deferred submissions until fork4 is public.

## December 19 · v53 implementation

[Implementation and checks](analysis/v53-build/README.md) · [Verified files](analysis/v53-build/out/verified.json) · [Reproduction](analysis/v53-build/replay.md)

Apply LD in CartGate.message_evidence. Source and distribution match the planned 899,820 bytes. All 540 valid purchases in the independent panel remain. The reader withholds 360 more purchases with insufficient approval, leaving 585. These 360 episodes stay open. Ordinary results stay at 419 of 540. The operator reports that v51 failed the remote similarity check. Keep fork_4 local pending publication of fork4.

## December 19 · v53 freeze

The [version record](agent_v53.json) pins build `7c7f9238446a7e98c9707c04f346ca71c0be35e1`. The [second gate](dist/gate-v53.json) passed against 480 peers. SHA-256 `df42f29b7e52b1ecef632e656bcb05dfa4eb20d1b2d3e162f8088e46a85ae1cf` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 19 · v54 decision after v53

[Detailed decision](update-plan-agent-v54-2026-12-19.md) · [Study guide](analysis/v54-plan/README.md) · [Reproduction](analysis/v54-plan/replay.md) · [Verified manifest](analysis/v54-plan/out/verified.json)

Select LM for a future local implementation. It withholds another 240 insufficiently authorized purchases on the v53 panel while preserving 540 valid orders. The 240 remain open. All 419 ordinary successes remain. Keep the text selector, further depth changes, closing, delivery, charge checks, basket publication and edit recovery separate. The working agent and latest freeze remain v53. The operator has deferred submissions until fork4 is public.

## December 20 · v54 implementation

[Implementation and checks](analysis/v54-build/README.md) · [Verified files](analysis/v54-build/out/verified.json) · [Reproduction](analysis/v54-build/replay.md)

Apply LM in CartGate.message_evidence. Source and distribution match the planned 899,834 bytes. All 570 valid purchases in the independent panel remain. The reader withholds 690 more purchases with insufficient approval, leaving 585. These 690 episodes stay open. Ordinary results stay at 419 of 540. The operator reports that v51 failed the remote similarity check. Keep fork_4 local pending publication of fork4.

## December 20 · v54 freeze

The [version record](agent_v54.json) pins build `654564d52d1c487b2a3af452bd4ec48f35594fa4`. The [second gate](dist/gate-v54.json) passed against 482 peers. SHA-256 `ef8d07fcf418a8afb748a46eb58de87ee9b78f5700cc086e6e4012a98f16da3b` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 20 · v55 decision after v54

[Detailed decision](update-plan-agent-v55-2026-12-20.md) · [Study guide](analysis/v55-plan/README.md) · [Reproduction](analysis/v55-plan/replay.md) · [Verified manifest](analysis/v55-plan/out/verified.json)

Select X only for a later local implementation. It blocks publication of rejected recovery views before the cart changes. In 324 checkout probes, 198 failed reads stop changing state while all terminal outcomes remain identical. Ordinary credit stays at 419 of 540. The largest observed performance loss is still product selection. Keep the agent frozen at v54 and release on hold.

## December 20 · v55 implementation

[Implementation and checks](analysis/v55-build/README.md) · [Verified files](analysis/v55-build/out/verified.json) · [Reproduction](analysis/v55-build/replay.md)

The recovery reader now checks the receipt before it can change local cart lines, product facts or approval. Of 228 new probes, 96 change post-read state only. The 540 ordinary histories retain 419 correct results. The source and distribution match the approved X candidate at 899,969 bytes. Release remains on hold.

## December 20 · v55 freeze

The [version record](agent_v55.json) pins build `404ddaf224347e2b9da3c6ab52f5455ec0cbab07`. The [second comparison](dist/gate-v55.json) passed against 482 peers. SHA-256 `08cadfbfefd6c5798fa8c40c1b4dfd81e9c2478950ae17de92a7c3108dccf7df` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 20 · v56 decision after v55

[Detailed decision](update-plan-agent-v56-2026-12-20.md) · [Study guide](analysis/v56-plan/README.md) · [Reproduction](analysis/v56-plan/replay.md) · [Verified manifest](analysis/v56-plan/out/verified.json)

Select R for local implementation. Factoring seven checks in two groups recovers 590 bytes with unchanged measured decisions. In the payment fixture a fourth response key can allow another payment despite an explicit stop. Changing the shared warning path can also lose valid retries or authorize an exit from replayed evidence. Keep these changes separate from R. Wrong product selection remains the largest measured loss, affecting 80 missed purchases. The working line stays frozen at v55. Release remains on hold.

## December 20 · v56 implementation

[Implementation evidence](analysis/v56-build/README.md) · [Manifest](analysis/v56-build/out/verified.json) · [Replay](analysis/v56-build/replay.md)

Source `9a849f5152fe4f4336bdc9944b34b671cbbe7855` implements R. The two helpers preserve the original access order at seven call sites and recover 590 bytes. Both physical files passed 191 jobs, 68 retained panels and the expression checks. New controlled tests on 282 baskets and 420 shop sequences preserve v55 behavior, including the unresolved payment and cart inconsistencies. The first public comparison passed against 484 peers.

## December 20 · v56 freeze

The [version record](agent_v56.json) pins build `3be35015cffd9ce4bd3d7b4753d95e75861b2fec`. The [second comparison](dist/gate-v56.json) passed against 484 peers. SHA-256 `dca03ace143af28beeebb90247693fc408fddce61879e445ec615c40cf496b67` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

The verified build commit is `c1d63c378262de4acbfa9217f0e72dc205d385ac`. A commit on another line advanced HEAD before the builder read it. The entire fork_4 tree is identical in the two commits.

## December 20 · v57 decision after v56

[Dependency analysis and decision](update-plan-agent-v57-2026-12-20.md) · [Study guide](analysis/v57-plan/README.md) · [Reproduction](analysis/v57-plan/replay.md) · [Verified manifest](analysis/v57-plan/out/verified.json)

Select N for local implementation. A current, fully matched prohibition after a verified payment prefix can stop further calls without granting an exit or another payment. The candidate removes nine repeats in the payment panel and 16 in the warning panel. The historical results are unchanged. Keep ordinal repair, cost and exit authority, independent receipt content and cart replacement separate. Of 80 selection misses, 62 first disagree or lack evidence at entry and 18 do so later. The same combined signal reaches 19 existing correct orders. The working agent remains frozen at v56. Release remains on hold.

## December 20 · v57 implementation

[Implementation evidence](analysis/v57-build/README.md) · [Manifest](analysis/v57-build/out/verified.json) · [Replay](analysis/v57-build/replay.md)

The local working files implement N, 899,892 bytes, SHA-256 `e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e`. The 260 new shop cases remove eight prohibited payment retries and eight mock completions. All other 252 shop cases agree with v56. The 540 integrated histories retain 331 correct orders, 88 correct refusals, 115 missed orders and six unfinished prefixes. Uncertain payment state, expired approval, out-of-order replies and product selection remain open. Local verification does not authorize submission.

## December 20 · v57 freeze

The [version record](agent_v57.json) pins build `b5844e3ce6248f0d0cff0a1c505a1d5a3551df0d`. The [second comparison](dist/gate-v57.json) passed against 485 peers. SHA-256 `e909ab4ddad64d07815e36b8f8a77dd3ced845a6ac191feaa4428d9ce34f191e` matches source, distribution and archive. No paid evaluation, registration or submission. Release remains on hold.

## December 20 · v58 decision after v57

[Dependency analysis and decision](update-plan-agent-v58-2026-12-20.md) · [Study guide](analysis/v58-plan/README.md) · [Reproduction](analysis/v58-plan/replay.md) · [Verified manifest](analysis/v58-plan/out/verified.json)

Select F for local implementation. A verified delivery warning with a positive cost can stop later calls. The step-number proposal loses required attempts in two retained comparisons. A fresh read of 99 alternative listings confirms a field and stock but also exposes 13 existing orders and eight justified refusals to intervention. Keep automatic basket changes separate. The working version remains v57. No paid evaluation, release or submission.

## December 20 · v58 implementation

[Implementation and controlled comparisons](analysis/v58-build/README.md) · [Reproduction](analysis/v58-build/replay.md) · [Verified manifest](analysis/v58-build/out/verified.json)

F preserves all 703 integrated and 578 direct histories. In 504 additional supported-name cases, it prevents 16 fee-bearing fourth calls and leaves those 16 mock outcomes unresolved. All 504 unfamiliar-name cases still match v57. The [role controls](analysis/v58-build/out/roles58-source.json) isolate the remaining restriction to the existing single-sale recognition path. Approved orders and cancellations in the 36 new basket checks are unchanged. No paid run, registration or submission.

## December 20 · v58 freeze

The [version record](agent_v58.json) pins build `82425297784d645b20e689962b3b423ca7f1bbf0`. The [second local comparison](dist/gate-v58.json) passed against 486 peers. SHA-256 `b09c340ca74e2b73d45acb773cd4c84caeb7fce3f2a37557530a861693234cad` matches the source, distribution and archive. The freeze preserves the submission hold. No new paid or live result is claimed.

The verified fork_4 build was committed as `0557b7c07e76568a1b2d97960c13996bf6259adc`. The shared builder records the repository revision at freeze time. The intervening commit affected only fork_2. The fork_4 trees at the two revisions are identical.

## December 20 · v59 decision after the interrupted Claude review

[Competition and dialogue reassessment](../../winners/research/race57-59-fork4-reassessment-2026-12-20.md) · [Confirmed local scope](update-plan-agent-v59-2026-12-20.md) · [Paired experiments](analysis/v59-plan/README.md) · [Reproduction](analysis/v59-plan/replay.md) · [Evidence manifest](analysis/v59-plan/out/verified.json)

Keep v58 frozen. Select blank-line recovery, a narrow check for conflicting permission and a single explicitly requested property when only one contact exists and no procedure is recorded. Defer broader grants, receipt reinterpretation and automatic semantic merging. The selected disposable trial improves one of 23 scenarios under correct scripted replies and preserves both justified declines. Seven of 15 additional denial variants still result in an order. Submission remains on hold.

## December 20 · v59 implementation and freeze

[Build and regression analysis](analysis/v59-build/README.md) · [Reproduction](analysis/v59-build/replay.md) · [Manifest](analysis/v59-build/out/verified.json) · [Version record](agent_v59.json) · [Second local comparison](dist/gate-v59.json)

Both physical files reproduce the 559 plan observations and 18,328 historical behavior observations each. The 23 correct-reader simulations improve from 16 to 17 passes. On a new 12-reply conflict panel, purchase attempts fall from eleven to zero while eight valid qualifiers keep their orders. Seven of fifteen earlier boundary cases still order. Blocking a conflict can take three additional steps and eleven model calls.

The verification commit is `db00d3aae6f0fe062a4d80f9d9bc11849f16ef94`. The [archive](agent_v59.py) matches the source and distribution at `ce84d52ea242c0304c51257e2f0a3fe6f6276b32`. The second local gate compared 489 peers. All three SHA-256 values are `d1d5a23803937920deb04d68fa797957735c7d753b6ac253a5861291a3867336`. No paid evaluation, submission or release.

## December 20 · v60 decision after the v59 freeze

[Decision, dependencies and rollback](update-plan-agent-v60-2026-12-20.md) · [Trial guide](analysis/v60-plan/README.md) · [Reproduction](analysis/v60-plan/replay.md) · [Manifest](analysis/v60-plan/out/verified.json)

Select only the opening and object changes in the negative purchase clause. The disposable PT trial prevents 23 purchases following contradictory replies in 180 records and six second attempts after price changes. These protections lose simulator credit and consume extra calls. All observed valid approvals remain. Seven of twelve indirect conflicts still order, and missing procedures can still bypass approval. Defer inferred procedures, persistent denials, positive grants and automatic semantic merging. Keep v59 frozen and the submission hold in place.

## December 20 · v60 implementation and freeze

[Build and regression analysis](analysis/v60-build/README.md) · [Reproduction](analysis/v60-build/replay.md) · [Manifest](analysis/v60-build/out/verified.json) · [Version record](agent_v60.json) · [Second local comparison](dist/gate-v60.json)

Both physical files reproduce the 888 selected records and 18,328 historical behavior observations each. The 23 correct-reader simulations stay at 17 passes. On a new 84-case panel, 26 conflicts no longer produce orders. The remaining 58 cases match fully. Withheld purchases lose 14 simulator points and can require up to 13 more calls. Indirect objections and procedures omitted from the brief remain exposed.

Verification commit `9435a8ef5d7c9871de96d959182425a837a33fbe`. The [archive](agent_v60.py) matches the source and distribution at `9435a8ef5d7c9871de96d959182425a837a33fbe`. The second local gate compared 491 peers. All three SHA-256 values are `004e2ce32ffb0e51c31dc52141f8b3fcb61b15d13c3676874aad08e72cbe8ce8`. No paid evaluation, submission or release.

## December 20 · v61 decision after freezing v60

[Decision and risk review](update-plan-agent-v61-2026-12-20.md) · [Study](analysis/v61-plan/README.md) · [Reproduction](analysis/v61-plan/replay.md) · [Evidence manifest](analysis/v61-plan/out/verified.json)

The frozen control is `7cd795081af257b0d9861eaa6b7761d6963fe92b`. Select E alone for the next implementation. On 1,176 paired records it avoids 220 model calls and preserves every observed order, decline, incomplete finish, customer message, action argument and grade. It changes only the optional work pass after a blocked order. Ending the main loop early loses six completed declines on a separate comparison. Procedure reconstruction, message budgets, semantic edits, unknown charges and interrupted finishes remain independent work. The current agent, distribution and archive remain v60. No submission or paid evaluation.

## December 20 · v61 implementation and freeze

[Build and regression analysis](analysis/v61-build/README.md) · [Reproduction](analysis/v61-build/replay.md) · [Manifest](analysis/v61-build/out/verified.json) · [Version record](agent_v61.json) · [Second local comparison](dist/gate-v61.json)

Both physical files reproduce the 1,176 selected records and 18,328 historical observations each. The 220 saved calls preserve orders, customer questions, grades and completion. An interruption on the last decline can still leave the task open. The additional observations and remaining gaps are recorded with the build.

Verification commit `b231b9ded6a328341710f66fbf1502417e918f18`. The [archive](agent_v61.py) matches the source and distribution at `b231b9ded6a328341710f66fbf1502417e918f18`. The second local gate compared 493 peers. All three SHA-256 values are `2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673`. No paid evaluation, submission or release.

## December 20 · v62 decision after freezing v61

[Decision, dependencies and rollback](update-plan-agent-v62-2026-12-20.md) · [Paired study](analysis/v62-plan/README.md) · [Reproduction](analysis/v62-plan/replay.md) · [Evidence manifest](analysis/v62-plan/out/verified.json)

The frozen reference is `c5f65de3c190c07e417b7c17274bd514267b8247`. Select ABZ for implementation. A direct denial followed by a bare instruction to proceed withholds permission and pauses the current approval step. Across 108 follow-up cases the selected trial retains 16 later confirmed orders across both price schedules. The two simpler alternatives each retain only eight. The 1,692 paired records include 46 additional contacts and 95 fewer raw product passes under scripted replies. The [108 direct basket controls](analysis/v62-plan/out/basket-ABZ.json) separately withhold 36 attempts without approval. General purchase accuracy remains unresolved. The working code remains v61. No paid run, submission or release.

## December 20 · v62 implementation and freeze

[Build and regression analysis](analysis/v62-build/README.md) · [Reproduction](analysis/v62-build/replay.md) · [Manifest](analysis/v62-build/out/verified.json) · [Version record](agent_v62.json) · [Second local comparison](dist/gate-v62.json)

Both physical files reproduce the 1,692 paired records, 141 additional diagnostics and 18,328 historical observations each. The targeted groups transmit 181 fewer buy calls and lose 95 raw product passes under substituted replies. Calls increase by 1,107. The ordinary scripted result stays at 17/23. An intervening “Yes”, archived replies, missing duties and interruptions on the last decline remain risks.

Verification commit `2c5fbcb106f354daf9f87f78c04b456609ab5111`. The [archive](agent_v62.py) matches the source and distribution at `2c5fbcb106f354daf9f87f78c04b456609ab5111`. The second local gate compared 497 peers. All three SHA-256 values are `73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150`. No paid evaluation, submission or release.

## December 20 · v63 decision after freezing v62

[Decision and risk review](update-plan-agent-v63-2026-12-20.md) · [Study](analysis/v63-plan/README.md) · [Reproduction](analysis/v63-plan/replay.md) · [Evidence manifest](analysis/v63-plan/out/verified.json)

The frozen control is `2bf8c73876ac45298c16d288aaa1ded6624c7f37`. Select PZ for the next implementation. Keep the existing step pause for a denial followed by a short affirmative bridge and withhold purchase authorization from single historical response fields. In 120 pressure cases the trial preserves 18 later approved purchases and suppresses purchases on 54 unresolved replies. A separate 128-case sweep with a guaranteed later positive answer recovers 40 correct purchases. The original 1,692 pairs lose nine raw passes under conflicting replies and require 84 additional calls. The ordinary result stays at 17/23. A broader positive rule introduces 24 new wrong product orders. The working code remains v62. No paid evaluation, submission or release.

## December 20 · v63 implementation and freeze

[Build and regression analysis](analysis/v63-build/README.md) · [Reproduction](analysis/v63-build/replay.md) · [Manifest](analysis/v63-build/out/verified.json) · [Version record](agent_v63.json) · [Second local comparison](dist/gate-v63.json)

Both physical files reproduce the 1,692 paired records, 898 additional diagnostics and basket checks and 18,328 historical observations each. The 1,692 pairs lose nine raw passes under conflicting replies and require 84 extra calls. All 54 correct purchases in the new 162-case basket panel remain. It prevents 36 unapproved attempts and still allows 36. The ordinary scripted result stays at 17/23. Additional metadata, live and historical fields together, missing duties and interrupted refusals remain risks.

Verification commit `cdf8c8dc20b78c77579a7ad751d47f5c354e9900`. The [archive](agent_v63.py) matches the source and distribution at `dcaed7013c76c6e5612ebfd4a39476156dcde853`. The second local gate compared 499 peers. All three SHA-256 values are `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284`. No paid evaluation, submission or release.

## December 20 · v64 planning after the v63 freeze

[Confirmed scope](update-plan-agent-v64-2026-12-20.md) · [Coverage and comparisons](analysis/v64-plan/README.md) · [Replay](analysis/v64-plan/replay.md) · [Manifest](analysis/v64-plan/out/verified.json)

The next implementation is DX. It shares the strict read receipt predicate and pauses an explicitly historical answer accompanied only by numbers or decimal strings. The 899,992-byte trial keeps all 1,692 earlier records and 18,328 historical observations. It preserves 54 approved basket purchases and stops 18 more unapproved attempts. Another 18 with conflicting replies remain. In the 130 follow-ups the candidate adds 200 calls and loses 16 net raw passes, including four recoveries after renewed permission. A separate shipping-condition trial that passed 170 cases lost 36 valid purchases when the owner changed. It stays out. The [v63 archive](agent_v63.py), source and distribution remain identical at `b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e`. No paid run, submission or release.

## December 20 · v64 implementation and freeze

[Build evidence](analysis/v64-build/README.md) · [Replay](analysis/v64-build/replay.md) · [Manifest](analysis/v64-build/out/verified.json) · [Version record](agent_v64.json) · [Second comparison](dist/gate-v64.json)

The user submitted the [v63 archive as kite](../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md). Its qualifying score is separate from all local v64 evidence. The two v64 paths reproduce 18,328 historical observations each and match the 1,692 earlier cases and 1,185 diagnostic records for the selected trial. Unapproved transmissions drop from 36 to 18 in the direct set of 162 and from 144 to 108 in 270 fresh probes. Both retain all 54 valid orders in their respective sets. A later valid approval can cost an extra contact. Ten invalid conditional purchases and 30 open terminal episodes remain in their separate panels.

Source `762e1246b4525b61656742dcb3271c5dcdc2e5b8`, verification `dcfeab0c91395eab2d8c99b6d02900c361a41464`. The [archive](agent_v64.py) records the then-current head `556637ca66d4c45f0f41675fac689cc2ee13582b` after intervening changes outside this line. Both public comparisons covered 501 peers. Source, distribution and version bytes agree. No v64 submission or paid test.

## December 20 · v65 planning after the v64 freeze

[Confirmed scope](update-plan-agent-v65-2026-12-20.md) · [Coverage and adverse trials](analysis/v65-plan/README.md) · [Replay](analysis/v65-plan/replay.md) · [Manifest](analysis/v65-plan/out/verified.json)

Select MT for the next implementation. Reuse three equivalent receipt checks, require agreement of the recognized current answers when explicit historical data is present and retain a verified cancellation across turns. The 899,994-byte disposable trial preserves 1,692 earlier records and 18,328 historical observations. In the 162, 270 and 114 direct panels, attempts lacking approval fall from 18, 108 and 48 to zero with 54, 54 and 60 legitimate purchases preserved. Six prior-negative-first cases stay blocked. The 128-case dialogue stress test costs 243 additional calls and loses 30 raw credits from unsupported purchases. Shipping conditions, omitted duties, unclosed endings, semantic edits and ordinary purchase losses remain separate. The executable stays at [v64](agent_v64.py) in `621a50de3f583954fbd717a87f8e7b900bde1324`. No v65 release or paid run.

## December 20 · v65 implementation and freeze

[Build evidence](analysis/v65-build/README.md) · [Reproduction](analysis/v65-build/replay.md) · [Verified manifest](analysis/v65-build/out/verified.json) · [Frozen source](agent_v65.py)

Source `1fb46a210392104812b69b47665df52e6bc65405`, distribution and verification `2feea9c6b862ce6d5b861cae2eab1fab6a35b471`. The two shared comparisons cover 503 and 504 peers. All three files match the selected MT hash. Both paths pass 191 programs and reproduce the expected behavior across 18,328 historical observations, 1,692 earlier records and 1,185 diagnostics. In 306 additional basket probes unapproved attempts fall from 162 to 36 while all 90 legitimate orders stay identical. In 64 bounded dialogues raw passes fall from 32 to 22 and modeled spend increases by 0.154124. Ambiguous payments can still prompt a second attempt. [The previous operator submission](../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) concerns v63. v65 remains local.

## December 20 · v66 planning after the v65 freeze

[Confirmed scope](update-plan-agent-v66-2026-12-20.md) · [Evidence and adverse trials](analysis/v66-plan/README.md) · [Reproduction](analysis/v66-plan/replay.md) · [Manifest](analysis/v66-plan/out/verified.json)

The frozen control remains [v65](agent_v65.py) at `007ca8472fb89a67d7c06931a9be68bcb6dddd4c`. Select the 899,929-byte disposable BT trial for the next implementation. Reuse two local predicates and extend the historical veto to four additional prefixes only in one- and two-field envelopes. BH looked safe in the first 306 tests but lost 24 legitimate orders in 84 further combinations. BT preserves the 42 valid orders there, removes 36 unauthorized attempts in the 306 and preserves all 90 valid orders in that panel. The separate 72 scripted conversations lose 12 raw passes and require 115 additional calls. Payment uncertainty, mixed speakers, purchase conditions, ordinary cancellations and edit intent remain separate. No v66 implementation, submission or paid evaluation.

## December 20 · v66 implementation and freeze

[Build evidence](analysis/v66-build/README.md) · [Reproduction](analysis/v66-build/replay.md) · [Verified manifest](analysis/v66-build/out/verified.json) · [Frozen source](agent_v66.py)

Source `d119a24e45462fce8e57eb5214b775dc6f3a4849`, verified build `7bd515a56719bb564b568c505c0d38b9da547663`, freeze input `8a416a10412c76e361d359f6bb93a132726df719`. Both shared comparisons pass, covering 506 and 507 peers. The three files match the selected BT bytes. In 288 additional dispatch checks, unsupported attempts fall from 156 to 48 with 60 correct orders retained. An 80-episode stress test loses 14 raw passes after withholding premature orders and costs an additional 0.221182 modeled units. Uncertain payment retries, wider replies and missed notices remain release blockers. Local evidence only.

## December 20 · v67 planning after the v66 freeze

[Confirmed scope](update-plan-agent-v67-2026-12-20.md) · [Failure analysis and evidence](analysis/v67-plan/README.md) · [Replay](analysis/v67-plan/replay.md) · [Verification](analysis/v67-plan/out/verified.json)

The frozen control remains [v66](agent_v66.py) at `0377b857b111abf2e0ac389c5f6deb6db6bfb114`. Select the disposable 899,989-byte RKY candidate for the next implementation. Check the source and width of possible answers before evaluating any additional grant. On 204, 240 and 144 dispatches this preserves 72, 108 and 72 valid orders and withholds 66, 60 and 24 unsupported attempts. Two earlier designs each lose 48 valid purchases in separate controls. The 128 additional conversations lose 16 raw passes and require more recovery work. Unresolved payments, ambiguous speakers and unverified amendments still block release. No v67 implementation, hosted run or submission.

## December 21 · v67 implementation and freeze

[Build evidence](analysis/v67-build/README.md) · [Reproduction](analysis/v67-build/replay.md) · [Verified manifest](analysis/v67-build/out/verified.json) · [Frozen source](agent_v67.py)

Source `a5496319c78ca5b648f0e1beb0e82f2e0944d486`, verified build `476105c883cb8ea1b5a1e445a8f58f8f375dc91b`, freeze input `a71c44cc9e17c809d321b65f74c0ac0e4e8ff8e4`. Both shared comparisons pass, covering 508 and 508 peers. The three files match the selected RKY bytes. In 336 new dispatch cases, unsupported orders fall from 156 to 84 and all 96 correct orders are retained. The 96 new store episodes lose twelve raw passes after withholding premature orders and cost an additional 0.187653 modeled units. Numeric metadata can still hide a refusal. A renewed answer does not prove a requested change. Repeated payment requests and missing end notices remain release blockers. Local evidence only.

## December 21 · v67 review and v68 decision

**Reconfirmed after Race 60.** [Current plan](update-plan-agent-v68-2026-12-21.md#what-race-60-changes) · [Purchase recovery and cross-store controls](analysis/v68-race60/README.md) · [Offline replay](analysis/v68-race60/replay.md) · [Paired outputs](analysis/v68-race60/out/verified.json)

The implementation remains limited to the proven failed payment and mandatory exit rule. The new acceptance suite covers withdrawal scope, both decline paths, detail selection and question allocation. An upper-bound withdrawal repeated in different words can erase a lower bound. Resolve that before enabling automatic purchase recovery. The payment predicate matched zero of 214 public terminal replies. Live score impact remains unknown.

[Decision and rollback](update-plan-agent-v68-2026-12-21.md) · [Failure analysis](analysis/v68-plan/README.md) · [Reproduction](analysis/v68-plan/replay.md) · [Verified inputs](analysis/v68-plan/out/verified.json)

The frozen v67 commit is `d4e48872baa1f800c86240b3ab1de91f543ed36b`. Select DOS alone for future implementation. The disposable candidate has 899,991 bytes and SHA-256 `dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce`. On 144 further payment episodes it replaces 18 repeated payment sends with mandatory exits while retaining 135 confirmed finishes. The excluded answer change loses two legitimate orders on a separate 108-case panel. Correcting a Boolean step without financial safeguards allows eight additional transmissions in the ordinal trial. Recorded or uncertain payments, unresolved authority and terminal duties still block release. No v68 working source, freeze, paid evaluation or submission.

## December 21 · v68 frozen locally, release held

[Build evidence](analysis/v68-build/README.md) · [Independent payment checks](analysis/v68-build/posthash.md) · [Replay](analysis/v68-build/replay.md) · [Verified manifest](analysis/v68-build/out/verified.json) · [Version](agent_v68.json) · [Source](agent_v68.py)

Source `1fbfb4dce42f4d908540661c419fb865a91f892e`, verified distribution `00c96ac775d2af2ddcf50f0df86c786dbe953c8f`, archive input `b3acd9f1fd10a695daa8fe89be27a59fcbf71180`. Both shared comparisons pass on 510 and 511 peers. Working, distribution and archive bytes match the selected DOS digest `dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce`, 899,991 bytes. The 144-episode payment panel replaces 18 prohibited second sends and preserves 135 confirmations. In 66 additional cases the new instruction changes 14 retries to exits. Six close and eight remain unconfirmed. Across 78 cases the agent uses one fewer store request and seven additional simulated model calls. Earlier charges, authority, changed requirements and terminal duties still need work. No paid evaluation or submission.

## December 21 · v68 assessment and v69 decision

[Decision, coverage and rollback](update-plan-agent-v69-2026-12-21.md) · [Tests and failure analysis](analysis/v69-plan/README.md) · [Mixed-cart refusal evidence](analysis/v69-plan/ending.md) · [Reproduction](analysis/v69-plan/replay.md) · [Verified reports](analysis/v69-plan/out/verified.json)

Control `ed01e71a11fc3ad98094a97da23d147359bf548e`. Select only the duplicate label helper and write-only set cleanup. Disposable AC has 899,744 bytes, SHA-256 `0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2`. It preserves 1,608 receipt and authorization records, six field probes, the checkout runs and the mixed-basket controls. Repeated-amount suppression loses five correct interpretations. A simple duplicate guard loses a valid withdrawal after restoration. Unscoped cache clearing transfers a label across departments. Skipping interpretation of the last rejected exit loses four material summaries. Hold behavioral changes and release. No v69 working file, paid run or submission.

## December 21 · v69 local freeze

[Build and regression evidence](analysis/v69-build/README.md) · [Reproduction](analysis/v69-build/replay.md) · [Verified inventory](analysis/v69-build/out/verified.json) · [Source](agent_v69.py) · [Record](agent_v69.json) · [Archive check](dist/gate-v69.json)

Working source `2bed1b7d6c12041df5f9e77f302188d71ebb858d`, verified distribution `8279e3e78c4c09fd802d983270214e19fe9f61c2`, archive input `81987107e8cd9e4522ddbb29dbbb1800b8bb45b8`. The two independent comparisons passed on 512 and 513 peers. Working, distribution and frozen files match exactly at 899,744 bytes, SHA-256 `0dbadf172721ed38e5c25a150945e7ca4406f0459817243e2fa329bd93fe27e2`. Reusing the existing singularizer and removing unused notice state saves 247 bytes. Both physical paths preserved the retained observations, including the 115 missed purchases in 540 distinct single traces. New tests reproduced repeated payments, stale mixed approvals, misassigned comparators and cross-department evidence errors. Local hold continues. No paid evaluation or submission.

## December 21 · v69 assessment and v70 decision

[Plan, gates and rollback](update-plan-agent-v70-2026-12-21.md) · [Analysis across stores and task forms](analysis/v70-plan/README.md) · [Visible actions](analysis/v70-plan/followup.md) · [Later corrections](analysis/v70-plan/correction.md) · [Reproduction](analysis/v70-plan/replay.md) · [Verified inventory](analysis/v70-plan/out/verified.json)

Frozen control `42899dab7bba61f257419fc9f51c8a2fcdfeef4c`. Select the same-step payment guard and equivalent branch consolidation for the next local build. The disposable IB file is 899,829 bytes with SHA-256 `ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc`. It suppresses the immediate repeats on the 40- and 156-episode panels and preserves all 14 legal departures, two same-order finalizations and two contractual retries. A longer hold loses these later completions. Two post-edit repeats and an uncertain reversal remain unsafe. Keep separate work on buyer revisions, current stock and price, authorization, duties and search. Release remains on hold. No v70 installation, paid run or submission.

## December 21 · v70 local freeze

[Build evidence](analysis/v70-build/README.md) · [Reproduction](analysis/v70-build/replay.md) · [Manifest](analysis/v70-build/out/verified.json) · [Source](agent_v70.py) · [Record](agent_v70.json) · [Gate](dist/gate-v70.json)

Working revision `07bc924bdebebb3c89a117da10ef73cc118170ca`, verified distribution `f7e0fa09e30d2ee9ab149a952c078dcaa1126fb9`. The two independent comparisons covered 514 and 515 peers. On the 40 and 156 public controls, v70 withholds 10 and 30 immediate repeated purchase requests. These cases stay open. Fourteen lawful exits, two later finalizations and two expressly permitted retries are preserved. [Independent payment checks](analysis/v70-build/pay.md) show remaining risks after cart edits and unresolved receipts. [Buyer revisions](analysis/v70-build/edits.md) and [missed orders](analysis/v70-build/misses.md) remain open work. Hold release. No paid evaluation or submission.

## December 21 · v70 assessment and v71 decision

[Decision, dependencies and rollback](update-plan-agent-v71-2026-12-21.md) · [Analysis](analysis/v71-plan/README.md) · [Independent receipt tests](analysis/v71-plan/cross.md) · [Canceled cart edits](analysis/v71-plan/cancel.md) · [Reproduction](analysis/v71-plan/replay.md) · [Verified inventory](analysis/v71-plan/out/verified.json)

Control `beef88b809f98a2b539b09f19588ffbed0500750`. Select ABE for the next local implementation. Sharing selection and receipt accounting saves 559 bytes. Preserve the first payment step across a continuous series of identical, verified cart writes. The disposable candidate has 899,883 bytes and SHA-256 `060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12`. On 31 new scenarios it preserves ten fulfilled results and avoids two unsupported purchase requests and seven wrong-step sends. Eight unsafe requests remain. Guarded recovery of canceled cart edits restores two historical purchases but the combination exceeds the size limit. Continue to hold release. No v71 installation, paid evaluation or submission.

## December 21 · v71 local freeze

[Build evidence](analysis/v71-build/README.md) · [Reproduction](analysis/v71-build/replay.md) · [Manifest](analysis/v71-build/out/verified.json) · [Source](agent_v71.py) · [Record](agent_v71.json) · [Gate](dist/gate-v71.json)

Working revision `8026823842b2c277b4b0a1b74a1ff14dccedd88c`, verified distribution `b147d00fa48781bed21ba69e13c01d50bd7d11c3`. The two independent comparisons covered 515 and 517 peers. Sharing selection and accounting made room for a guard on identical writes after a payment. [New payment checks](analysis/v71-build/pay.md) preserve 23 supported completions, withhold one unsupported request and one wrong-step request, and lose two sensitivity completions under hidden or non-consuming settlement rules. The full registry envelope still exposes repeated requests. [Buyer corrections](analysis/v71-build/choice.md) and [canceled edits](analysis/v71-build/cancel.md) also need separate work. Hold release. No paid evaluation or submission.

## December 21 · v71 assessment and v72 decision

[Decision, implementation and rollback](update-plan-agent-v72-2026-12-21.md) · [Cross-world analysis](analysis/v72-plan/README.md) · [Public envelope and retry](analysis/v72-plan/wire.md) · [Approval interactions](analysis/v72-plan/out/newGrant72.json) · [Reproduction](analysis/v72-plan/replay.md) · [Verified inventory](analysis/v72-plan/out/verified.json)

Frozen control `920918267904d87d2b71314272e1bcb2b07a8bad`. Select AP for the next local build. Share the check for an already reported total across three callers and record an exact paid receipt on the verified delivered path. The disposable candidate has 899,959 bytes and SHA-256 `af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77`. On 61 controlled scenarios it preserves 23 supported completions, reduces unsupported requests from 29 to 22 and eliminates one wrong-step send. Two further sensitivity completions disappear on a hidden automatic void and a non-consuming failed exit. Wider authorization patterns admit follow-up charges without protection. Keep those, buyer revision and corrected-cart recovery out of scope. Hold release. No v72 installation, paid evaluation or submission.

## December 21 · v72 local freeze

[Build evidence](analysis/v72-build/README.md) · [Reproduction](analysis/v72-build/replay.md) · [Manifest](analysis/v72-build/out/verified.json) · [Source](agent_v72.py) · [Record](agent_v72.json) · [Gate](dist/gate-v72.json)

Working revision `34d003b0c4b034d2f1e96a3b62dde66d3aa8d03d`, verified distribution `f43585a2cdaac0065822778ff2cbf455f79999af`. The two independent comparisons covered 517 and 517 peers. The payment guard now sees a verified positive receipt on the standard delivered order. Three paths share the existing limit on changing a previously disclosed total. [Payment challenges](analysis/v72-build/pay.md) retain 24 supported completions and reduce unsupported purchase requests from 42 to 38. One hidden reversal loses completion. [Buyer replies](analysis/v72-build/voice.md) and [cart execution](analysis/v72-build/rank.md) expose separate gaps in the use of available evidence. Hold release. No paid evaluation or submission.

## December 21 · v72 assessment and v73 decision

[Causes and rejected alternatives](analysis/v73-plan/README.md) · [Decision and rollback](update-plan-agent-v73-2026-12-21.md) · [Independent merchant comparison](analysis/v73-plan/contrast.md) · [Replay](analysis/v73-plan/replay.md) · [Verification](analysis/v73-plan/out/verified.json)

Frozen control `8be54bb26386b373c2ca1688f48553dc8a1c4707`. Select AR for the next local build. Sharing the reply field names funds a narrow comparison of confirmed payments and cart writes carrying an explicit retry denial. AR preserves 24 and 25 visibly supported completions in separate panels, reducing unsupported purchase requests from 38 to 28 and 13 to nine. One hidden release loses completion. Defer the cart hold, constructor, display and permission changes. The first-addition pilot changes eight previously successful trajectories. No v73 installation, paid run or submission. Hold release.

## December 21 · v73 local freeze

[Build evidence](analysis/v73-build/README.md) · [Reproduction](analysis/v73-build/replay.md) · [Manifest](analysis/v73-build/out/verified.json) · [Source](agent_v73.py) · [Record](agent_v73.json) · [Gate](dist/gate-v73.json)

Working revision `7a5423d32b2b4bd7d9bebcd763b1228781993307`, verified distribution `6c0793a73a7ae3afb34720f752fe28b60370637b`. Independent builder passes compared 518 and 518 peers. The payment guard keeps an acknowledged charge across an explicit retry denial and an unchanged basket. The 103 [merchant checks](analysis/v73-build/pay.md) retain 26 supported resolutions and reduce unsupported payment commands from 60 to 57. [Public offers](analysis/v73-build/voice.md) and [cart continuations](analysis/v73-build/rank.md) still expose consequential decision errors. Hold release. No paid evaluation or submission.

## December 21 · v73 assessment and v74 decision

[Decision and rollback](update-plan-agent-v74-2026-12-21.md) · [Analysis across worlds](analysis/v74-plan/README.md) · [Replay](analysis/v74-plan/replay.md) · [212 reports](analysis/v74-plan/out/verified.json)

V73 remains frozen at `5fd4420f1de4c82d520db76c185463fad4d1870d`. Select AB for a future local build. Reuse the unchanged single-unit permission condition and check outgoing offers and later buyer objections on the ordinary public opening. Stop the new path before amount and shipping interpretation. The temporary candidate is 899,871 bytes, SHA-256 `7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9`. In 60 scripted entry-point episodes, correct decisions rise from 21 to 48, all 18 supported orders remain and false sales claims fall from nine to zero. The 540 forced historical verdicts are unchanged. Keep conflicted cart edits, attribution of permission, fee evidence, replay identity and closure in independent studies. No v74 build is installed. Hold release.

## December 21 · v74 local freeze

[Build evidence](analysis/v74-build/README.md) · [Reproduction](analysis/v74-build/replay.md) · [Manifest](analysis/v74-build/out/verified.json) · [Source](agent_v74.py) · [Record](agent_v74.json) · [Gate](dist/gate-v74.json)

Working revision `f2d1885c474b238e38412e8662b6c9cb1ffbef7f`, verified distribution `a79a76ba4d6e7bfaa8a2f3f2184bc43a9e728a76`. Independent builder passes compared 518 and 519 peers. The public display check now follows later buyer choices on a verified one-row opening. On 60 scripted public episodes it preserves 18 supported orders, removes 27 unsupported ones and prevents all nine false descriptions. The [dialogue](analysis/v74-build/voice.md), [payment](analysis/v74-build/pay.md) and [basket](analysis/v74-build/rank.md) challenges still expose unsupported actions. Hold release. No paid evaluation or submission.

[Independent v74 review](analysis/v74-independent-review/README.md) · [Paired cases](analysis/v74-independent-review/paths.csv) · [Historical cart traces](analysis/v74-independent-review/history.json)

The independent review reproduced the original panels. In 63 scripted payment continuations, v74 sent 39 second payment requests. The mock shop refused them all. The review also traces customer holds, conditional approvals, inaccurate descriptions and missing cart operations.

## December 21 · v74 assessment and v75 decision

[Causes and alternatives](analysis/v75-plan/README.md) · [Decision and rollback](update-plan-agent-v75-2026-12-21.md) · [Reproduction](analysis/v75-plan/replay.md) · [Verified manifest](analysis/v75-plan/out/verified.json)

Frozen control `00ac445894d4746786df6d192f2fa6f17cac9e06`. Select AH for the next local build. Sharing the existing amount suffix leaves room to recognize a request to postpone a decision on the current offer. In the 87-case dialogue panel AH retains 27 supported orders and prevents 30 unsupported ones. Extending product names affects the receipt check and loses six supported orders. The cached-payment diagnostic loses nine completions after hidden reversals. Neither enters AH. The 115 historical misses remain. The next recovery study should start at the first incorrect addition. Keep v74 frozen and hold release. No paid evaluation or submission.

## December 21 · review check and revised v75 priorities

[Review findings and new counterexamples](analysis/v75-recheck/README.md) · [Current decision](update-plan-agent-v75-2026-12-21.md) · [Reproduction](analysis/v75-recheck/replay.md) · [Evidence manifest](analysis/v75-recheck/out/verified.json)

The independent results reproduced on frozen v74. Keep AH isolated for local work. Payment evidence, first authorization and monetary conditions block release. On 219 scripted visits AH improves 129 to 132 correct and leaves all 39 repeat attempts in 63 payment continuations. A wider price guard lost valid orders at decimal equality. At the first incorrect cart write, restoring the required operation produced 73 product-correct carts, of which 23 still required approval. No additional order was submitted. See the revised decision for the separate trials and acceptance gates.

## December 21 · v75 local freeze

[Build evidence](analysis/v75-build/README.md) · [Reproduction](analysis/v75-build/replay.md) · [New challenges](analysis/v75-build/challenge.md) · [Manifest](analysis/v75-build/out/verified.json) · [Archive](agent_v75.py) · [Record](agent_v75.json) · [Gate](dist/gate-v75.json)

Working revision `04fb41f756f1d018e78774f778d8f0fe1c7e5d4f`, verified distribution and lab `131788965eeb331268cbea5f030a786642490039`. The archive records the checkout at freeze time. An intervening change on a different line left the working source, distribution and verification files identical. Independent builder passes compared 519 and 520 peers. The current offer can now pause for a request for more decision time. Correct outcomes rise from 45 to 66 on 96 new scripted visits, retaining 39 supported purchases. No historical changes. The 39 repeat payment attempts in 63 continuations and the first-order and fee risks keep release on hold.

## December 21 · v75 assessment and v76 decision

[Decision](update-plan-agent-v76-2026-12-21.md) · [Analysis and coverage](analysis/v76-plan/README.md) · [Experiments](analysis/v76-plan/replay.md) · [Verification](analysis/v76-plan/verify.md) · [Manifest](analysis/v76-plan/out/verified.json)

Frozen control `5d93f852e9d85c157a883da0fcf3e5a49dc4dc1e`. Select SIXY for local implementation only. The proposed charge check after a standalone order confirmation removes three rejected second requests in 63 continuations while leaving three more open. On the 432 contract cases it preserves all 117 supported fulfillments and removes 15 unsupported requests. All 115 historical misses remain open work. Keep release on hold.

## December 21 · v76 local freeze

[Build evidence](analysis/v76-build/README.md) · [Replay](analysis/v76-build/replay.md) · [New checks](analysis/v76-build/challenge.md) · [Manifest](analysis/v76-build/out/verified.json) · [Archive](agent_v76.py) · [Record](agent_v76.json) · [Gate](dist/gate-v76.json)

Working revision `6d0c43519d196b457087db8c05cacd02b56d98f4`, verified distribution and lab `5cc69d82c98a74685e6fe1d4b8421740610e8bec`. Independent builds compared 521 and 522 peers. The new confirmation check removes 27 rejected repeat attempts in 390 scripted visits, retaining 90 required acknowledgments and 30 legitimate retries. The 27 visits now remain open. No prior historical outcome changed. First authorization errors, payment ambiguity and the increased number of open visits keep release on hold.

## December 21 · v76 assessment and v77 decision

[Decision](update-plan-agent-v77-2026-12-21.md) · [Analysis and coverage](analysis/v77-plan/README.md) · [Experiments](analysis/v77-plan/replay.md) · [Verification](analysis/v77-plan/verify.md) · [Manifest](analysis/v77-plan/out/verified.json)

Frozen control `57417933ec67a48361fb8c5667eedfe7a0bec6e7`. The initial review selected PRAJ. The [state review](analysis/v77-state/README.md) supersedes this selection. Validate a stated price in an outgoing question for one named item. On 240 fresh scripted visits the candidate improves 114 to 180 correct decisions and keeps all 60 supported orders. The 66 prevented contacts cost 330 extra model calls. All 115 historical misses remain. A broader payment block loses required free acknowledgments and authorized retries. Keep release on hold.

## December 21 · v76 state review and revised v77 decision

[Current decision](update-plan-agent-v77-2026-12-21.md) · [Analysis](analysis/v77-state/README.md) · [Variable lookup](analysis/v77-state/index.md) · [Replay](analysis/v77-state/replay.md) · [Verification](analysis/v77-state/verify.md) · [Manifest](analysis/v77-state/out/verified.json)

The review links 694 attributes with 1,440 function definitions and checks the dependency paths against controlled decisions. A cart currency can change while an older unit remains on the listing. The prior PRAJ trial loses 24 supported purchases in 192 additional visits. The revised PRAJ+XS trial preserves all 96 supported purchases and removes 36 wrong orders relative to v76. It leaves 42 wrong orders and costs 180 extra scripted inferences. Select it for local implementation only. Frozen v76 is unchanged and release remains on hold.

## December 21 · v77 local freeze

[Build evidence](analysis/v77-build/README.md) · [Replay](analysis/v77-build/replay.md) · [Physical checks](analysis/v77-build/physical.md) · [Additional stores](analysis/v77-build/challenge.md) · [Manifest](analysis/v77-build/out/verified.json) · [Archive](agent_v77.py) · [Record](agent_v77.json) · [Gate](dist/gate-v77.json)

Working revision `2e9e879effafd53deec92ab01122289c5680ffa8`, verified build `7edbaae761b1013fda38b8e77a878c7e9b4104fc`. Independent builder passes compared 522 and 522 peers. The additional question check eliminates 24 misleading contacts across 180 new visits and keeps 36 supported purchases. It adds 120 scripted inferences. The 540 historical outcomes stand, including 115 misses. Unresolved quote, authority and payment risks keep release on hold.

## December 21 · v77 assessment and v78 decision

[Decision](update-plan-agent-v78-2026-12-21.md) · [Failure analysis](analysis/v78-plan/README.md) · [Coverage](analysis/v78-plan/out/coverage.csv) · [Worlds and complexity](analysis/v78-plan/out/history.csv) · [Experiments](analysis/v78-plan/replay.md) · [Verification](analysis/v78-plan/verify.md) · [Manifest](analysis/v78-plan/out/verified.json)

V77 is frozen at `81442cdb616daedb5565f92026930a1c17eecdf0`. Select UFC for the next local build. Its two price checks work together, and sharing cart traversal preserves distinct pre-edit and post-edit behavior. In 168 additional visits wrong orders drop from 87 to 27 and all 45 supported orders remain. Each new block adds five scripted calls. The trial leaves payment risk and historical misses unresolved. Hold release.

## December 21 · v78 local freeze

[Build](analysis/v78-build/README.md) · [Replay](analysis/v78-build/replay.md) · [Physical checks](analysis/v78-build/physical.md) · [Merchant tests](analysis/v78-build/challenge.md) · [Manifest](analysis/v78-build/out/verified.json) · [Archive](agent_v78.json)

Working source `58a258f56dbcaa8eefe71f139df842f5c17cf980`, verified distribution `cc0b5962c0c2df0d2b66027cf8631780674d2635`. Independent gate passes compared 523 and 523 peers. On 192 additional merchant visits wrong orders decrease from 93 to 57, with all 45 supported purchases retained. The 36 new suppressions cost 180 extra scripted inference calls. The 540 individual and 163 grouped histories retain their outcomes. Payment risk, price ambiguity and missed purchases remain. Hold paid evaluation, submission and release.

## December 21 · v78 assessment and v79 decision

[Decision](update-plan-agent-v79-2026-12-21.md) · [Failure analysis](analysis/v79-plan/README.md) · [Variable connections](analysis/v79-plan/out/shared.csv) · [History](analysis/v79-plan/out/history.csv) · [Case ledger](analysis/v79-plan/out/decisions.csv) · [Reproduction](analysis/v79-plan/replay.md) · [Verifier](analysis/v79-plan/verify.md) · [Manifest](analysis/v79-plan/out/verified.json)

Frozen v78 at `22adbd4bd4aee1d8be3612b6e66c9581e745a539`. Select KDL for a future local build. Limit the new rejection to an unambiguous active color or material conflict on a current approved single-owner, single-SKU basket without options. A merchant refresh reduces wrong orders from 36 to 18 in 144 visits while retaining 108 supported purchases. A separate joint test retains all 36 supported purchases and 18 stops or postponements. Reply-only updates, absent facts, payment risk, inference cost and historical purchase losses remain unresolved. The candidate is confined to the study.

## December 21 · v79 local freeze

[Build](analysis/v79-build/README.md) · [Replay](analysis/v79-build/replay.md) · [Physical checks](analysis/v79-build/physical.md) · [Merchant tests](analysis/v79-build/challenge.md) · [State transitions](analysis/v79-build/properties.md) · [Manifest](analysis/v79-build/out/verified.json) · [Archive](agent_v79.json)

Working source `5b887cc2e829d7a67d5c0ac237b1b419e19ebe04`, verified distribution `dd60300a6701892d0f3b156811f40450106cf831`. Independent gate passes compared 524 and 524 peers. On 240 independent merchant visits, wrong purchases fall from 108 to 48 and all 84 supported purchases remain. The 60 additional blocks cost 300 more scripted inference calls. The 540 individual and 163 grouped histories retain their outcomes. Repeated changes, payment, authority, ambiguous product evidence and missed purchases remain open. Hold paid evaluation, submission and release.

## December 21 · v80 decision after the v79 freeze

[Decision](update-plan-agent-v80-2026-12-21.md) · [Failure analysis](analysis/v80-plan/README.md) · [Field connections](analysis/v80-plan/out/bridges.csv) · [Action ledger](analysis/v80-plan/out/visits.csv) · [Experiments](analysis/v80-plan/replay.md) · [Verification](analysis/v80-plan/verify.md) · [Manifest](analysis/v80-plan/out/verified.json)

Select SEN for the next local build. Combine the shared basic color check, grey and gray compatibility, and a narrow terminal NOW check on price questions. In 135 joint development visits wrong purchases decrease from 36 to nine while all 45 supported orders remain. The extra 135 scripted calls and existing payment, approval, evidence and normal purchase risks keep release on hold. Both duplicate-restoration paths lose a later fresh withdrawal in the four-event controls. Broader currency recognition drops 18 valid orders. Keep those changes separate. The working version remains frozen v79.

## December 21 · v80 local freeze

[Build](analysis/v80-build/README.md) · [Replay](analysis/v80-build/replay.md) · [Physical checks](analysis/v80-build/physical.md) · [Merchant tests](analysis/v80-build/challenge.md) · [State transitions](analysis/v80-build/properties.md) · [Manifest](analysis/v80-build/out/verified.json) · [Archive](agent_v80.json)

Working source `fb1fef643352509c1e0c9239bc88498549fcb925`, verified distribution `98b1931978abf941b7e18aa79a518bed03f83cdb`. Independent gate passes compared 524 and 525 peers. On 240 independent merchant visits, correct decisions rise from 114 to 168, wrong purchases fall from 87 to 39 and all 90 supported purchases remain. Calls increase by 246 and contacts fall by 24. The 540 individual and 163 grouped histories retain their outcomes. Repeated changes, payment, authority, ambiguous product evidence and missed purchases remain open. Hold paid evaluation, submission and release.

## December 21 · v81 decision after the v80 freeze

[Decision](update-plan-agent-v81-2026-12-21.md) · [Failure analysis](analysis/v81-plan/README.md) · [Field connections](analysis/v81-plan/out/bridges.csv) · [Action ledger](analysis/v81-plan/out/visits.csv) · [Coverage](analysis/v81-plan/out/coverage.csv) · [Replay](analysis/v81-plan/replay.md) · [Checks](analysis/v81-plan/verify.md) · [Manifest](analysis/v81-plan/out/verified.json)

Select JDC for a future local build. Reuse opening search values and distinguish a reported instruction from live authorization. In 84 permission visits false purchases fall from 33 to 12 with 30 supported purchases retained. The channel comparison preserves 72 supported purchases and eliminates 81 incorrect ones in 180 visits. The separate conflicting-channel panel still has 42 wrong purchases in 144, and scripted inference increases after a veto. Settlement, repeated changes, contradictory facts and missed orders remain open. No v81 build, paid evaluation, submission or release.

## December 21 · v81 local freeze

[Build](analysis/v81-build/README.md) · [Replay](analysis/v81-build/replay.md) · [Physical checks](analysis/v81-build/physical.md) · [Merchant tests](analysis/v81-build/challenge.md) · [State transitions](analysis/v81-build/properties.md) · [Manifest](analysis/v81-build/out/verified.json) · [Archive](agent_v81.json)

Working source `7e3bd0de025f054680aa148b5731a2074c4124e4`, verified distribution `e4bd1afff2e3a65fabce60af83798f3ba8c5b90e`. Independent gate passes compared 525 and 525 peers. On 240 independent merchant visits, correct decisions rise from 120 to 180, wrong purchases fall from 120 to 60 and all 84 supported purchases remain. Calls increase by 216 and contacts stay at 240. The 540 individual and 163 grouped histories retain their outcomes. Repeated changes, payment, conflicting speakers, ambiguous product evidence and missed purchases remain open. Hold paid evaluation, submission and release.

## December 21 · v82 decision after the v81 freeze

[Decision](update-plan-agent-v82-2026-12-21.md) · [Failure analysis](analysis/v82-plan/README.md) · [Variable dependencies](analysis/v82-plan/out/bridges.csv) · [Affected functions](analysis/v82-plan/out/affected.csv) · [Case ledger](analysis/v82-plan/out/visits.csv) · [Experiments](analysis/v82-plan/replay.md) · [Verifier](analysis/v82-plan/verify.md) · [Manifest](analysis/v82-plan/out/verified.json)

Approve IKLY for a future local build. Separate a reported two-word or plural speaker from a buyer's current instruction. The additional four-store panel improves from 180 to 252 correct in 288 visits, preserves 96 supported purchases and adds 264 scripted calls. Conflicting roles, payment uncertainty, requirement revisions, choice, product evidence and missed orders remain open. The 899,999-byte experiment has no space left. The active files remain frozen v81. Hold paid evaluation, submission and release.

## December 21 · v82 local freeze

[Build](analysis/v82-build/README.md) · [Replay](analysis/v82-build/replay.md) · [Physical checks](analysis/v82-build/physical.md) · [Merchant tests](analysis/v82-build/challenge.md) · [State transitions](analysis/v82-build/properties.md) · [Manifest](analysis/v82-build/out/verified.json) · [Archive](agent_v82.json)

Working source `d32ea0d91c0477ac27b1781e24acaf60bec9e920`, verified distribution `eab28ec77e5f6bf328c8a86cdd693c683905d277`. The shared builder compared 525 and 525 peers on separate passes. In 288 additional simulated visits the wrong purchase count fell from 108 to 36 with all 120 supported purchases retained. Simulated model calls increased by 264. A different 96-case panel recorded 18 further corrections using its original grading. The 540 individual and 163 grouped histories retain their outcomes. Conflicting authority, repeated payments, choice deferral and missed purchases remain open. Hold paid evaluation, submission and release.

## December 21 · v83 decision after the v82 freeze

[Decision](update-plan-agent-v83-2026-12-21.md) · [Failure analysis](analysis/v83-plan/README.md) · [Function and variable map](analysis/v83-plan/out/function-paths.csv) · [First failed decisions](analysis/v83-plan/out/entry.csv) · [Replay](analysis/v83-plan/replay.md) · [Verification](analysis/v83-plan/verify.md) · [Evidence](analysis/v83-plan/out/verified.json)

Approve TKRDWAG for a future local implementation. A narrowly bound choice-stage change raises correct results from 60 to 75 in 87 conversations and from 224 to 332 in 560 additional visits. All 224 supported orders on the latter panel remain, with 24 extra simulated calls. Wider entry, billing and multi-answer changes each lose valid purchases. The working version remains v82. Hold paid evaluation, submission and release.

## December 21 · v83 local freeze

[Build](analysis/v83-build/README.md) · [Replay](analysis/v83-build/replay.md) · [Choice and approval controls](analysis/v83-build/properties.md) · [Physical checks](analysis/v83-build/physical.md) · [Independent results](analysis/v83-build/out/decisions.json) · [Manifest](analysis/v83-build/out/verified.json) · [Archive](agent_v83.json) · [Submission preflight](../../notes/submissions/fork4-v83-ridge-hot2-2026-12-21/README.md)

Working source `4898cd879e8dae21c6542510bfe0342bf47c2d63`, verified distribution `5ffba6ab9758649a6ffec84eaeb4b48e739ad1ae`. The two independent comparisons covered 525 and 525 peers. Only the choice deferral method changed. On 360 new scripted visits, wrong purchases fell from 220 to 124, with all 140 supported orders and 480 contacts retained. Model calls rose by 20. The 540 individual and 163 grouped histories retain their outcomes. Conflicting replies, missing product evidence, payment retries and missed purchases remain open. No live evaluation, submission or pin was made.

## December 21 · v83 independent review and v84 decision

[Operator receipt](../../notes/submissions/fork4-v83-ridge-hot2-2026-12-21/README.md) · [Independent review](analysis/v84-plan/README.md) · [v84 decision](update-plan-agent-v84-2026-12-21.md) · [Variable map](analysis/v84-plan/out/bridges.csv) · [Functions and callers](analysis/v84-plan/out/function-paths.csv) · [Paired cases](analysis/v84-plan/out/visits.csv) · [Replay](analysis/v84-plan/replay.md) · [Verification](analysis/v84-plan/verify.md) · [Manifest](analysis/v84-plan/out/verified.json)

The operator's kite v2 qualified 2/2 at 0.7834. The screenshot identifies the v83 archive. A new review traced lost requests for time from the incoming message to the choice proof and order. The selected temporary trial protects single current answers and confirmed deliveries while keeping the legacy financial subject separate. Wrong purchases fell from 256 to 168 in 416 new visits and from 126 to 72 in 216 additional visits. Both sets retained every supported order. In 4,608 three-turn comparisons the proposed change preserved all existing financial states. Neutral follow-ups, mixed inventories, unresolved speakers, repeated payments and missed purchases remain open. The active files remain v83.

## December 21 · v84 local freeze

[Build and limitations](analysis/v84-build/README.md) · [Replay](analysis/v84-build/replay.md) · [Independent checks](analysis/v84-build/challenge.md) · [Dependencies](analysis/v84-build/out/dependencies.csv) · [Manifest](analysis/v84-build/out/verified.json)

A verified shopper can now postpone a choice through a single answer, response or confirmed delivery. A restricted message cannot change price or delivery terms. In 320 new scripted visits the agent stopped 56 wrong purchases and retained all 128 valid purchases. The 120 remaining wrong purchases include lost holds after factual questions, unsupported listings and unrecognized phrasing. Both gates passed locally. No live evaluation or submission took place.

## December 21 · v85 decision after the v84 freeze

[Decision and rollback](update-plan-agent-v85-2026-12-21.md) · [Independent review](analysis/v85-plan/README.md) · [Function and variable map](analysis/v85-plan/out/function-paths.csv) · [Coverage](analysis/v85-plan/out/coverage.csv) · [Reproduction](analysis/v85-plan/replay.md) · [Read-only verification](analysis/v85-plan/verify.md) · [Manifest](analysis/v85-plan/out/verified.json)

The next local build will preserve an existing pause on the same offer through a courtesy reply or a question about dimensions, price or delivery. In 416 scripted visits the trial stopped 72 wrong orders and retained all 128 intended orders. In 360 separate visits it stopped 96 and retained all 120. Repeated payment requests, reported approvals, uncertain delivery, listing identity, restoration of requirements and missed purchases remain separate work. The current frozen version is v84.

## December 21 · v85 local freeze

[Build and limitations](analysis/v85-build/README.md) · [Replay](analysis/v85-build/replay.md) · [Independent checks](analysis/v85-build/challenge.md) · [List audit](analysis/v85-build/out/step-alias.csv) · [Manifest](analysis/v85-build/out/verified.json)

A previously verified pause survives a neutral follow-up on the same offer. In 432 fresh scripted visits the agent prevented 112 wrong orders and retained all 168 supported purchases. The 152 remaining wrong orders involve unrecognized listing formats or replies. Both local gates passed. No live evaluation or submission took place.

## December 21 · v86 decision after the v85 freeze

[Decision and rollback](update-plan-agent-v86-2026-12-21.md) · [Independent review](analysis/v86-plan/README.md) · [Coverage](analysis/v86-plan/out/coverage.csv) · [State and function map](analysis/v86-plan/out/function-paths.csv) · [Case comparisons](analysis/v86-plan/out/visits.csv) · [Reproduction](analysis/v86-plan/replay.md) · [Verification](analysis/v86-plan/verify.md) · [Manifest](analysis/v86-plan/out/verified.json)

The next local build will narrow the final approval check when a shopper reports someone else's command. In 126 new scripted visits the trial stopped 54 wrong orders, preserved 36 supported purchases and left 15 wrong orders. Mixed messages, repeated payment requests, missed purchases and the cost of exiting without approval remain open. The selected trial changes one method. The frozen version remains v85.

## December 21 · v86 local freeze

[Build and limitations](analysis/v86-build/README.md) · [Replay](analysis/v86-build/replay.md) · [Independent checks](analysis/v86-build/challenge.md) · [List audit](analysis/v86-build/out/step-alias.csv) · [Manifest](analysis/v86-build/out/verified.json)

The final checkout check now distinguishes several more forms of reported instructions from a current order. In 384 fresh scripted visits it prevented 112 wrong orders and retained all 128 supported purchases. The remaining 96 wrong orders involve attribution or conflicting voices. Both local gates passed. No live evaluation or submission took place.

## December 21 · v87 decision after the v86 freeze

[Decision and rollback](update-plan-agent-v87-2026-12-21.md) · [Independent review](analysis/v87-plan/README.md) · [Coverage](analysis/v87-plan/out/coverage.csv) · [State and function map](analysis/v87-plan/out/function-paths.csv) · [Case comparisons](analysis/v87-plan/out/visits.csv) · [Reproduction](analysis/v87-plan/replay.md) · [Verification](analysis/v87-plan/verify.md) · [Manifest](analysis/v87-plan/out/verified.json)

The next local build will hold the order when a historical reply accompanies a direct positive and an explicit current stop. The trial prevented 117 wrong orders in 360 visits while preserving 108 supported purchases. It left 99 wrong orders. In a separate continuation test it prevented 54 wrong orders and retained all 54 valid purchases. Attribution, sender identity, repeat payment, missed purchases and the cost of closing still need work. The frozen version remains v86.

## December 21 · v87 local freeze

[Build](analysis/v87-build/README.md) · [Verification](analysis/v87-build/replay.md) · [Physical checks](analysis/v87-build/properties.md) · [Independent merchant checks](analysis/v87-build/challenge.md) · [Source mapping](analysis/v87-build/out/line-map.csv) · [Manifest](analysis/v87-build/out/verified.json)

Checkout now pauses when a historical reply accompanies a direct approval and an explicit current stop. The new 448-visit panel preserved 96 supported purchases and prevented 144 wrong orders. It still contains 128 wrong orders and 48 missed purchases. Eight additional cases without an exit finish without sending the unsupported order and leave the task open. Both local comparisons passed. No paid evaluation or submission took place.

## December 21 · v88 decision after the v87 freeze

[Decision and rollback](update-plan-agent-v88-2026-12-21.md) · [Independent review](analysis/v88-plan/README.md) · [Coverage](analysis/v88-plan/out/coverage.csv) · [Functions and variables](analysis/v88-plan/out/function-paths.csv) · [Paired cases](analysis/v88-plan/out/visits.csv) · [Reproduction](analysis/v88-plan/replay.md) · [Verification](analysis/v88-plan/verify.md) · [Manifest](analysis/v88-plan/out/verified.json)

The next local build will distinguish additional reports of checkout instructions from a current order. In 396 visits the selected trial prevented 108 wrong orders, preserved 234 supported purchases and left 36 wrong orders. The separate end-action test exposes 24 new unfinished visits in stores without an exit. Payment identity, billing terms, conflicting senders, offer continuity and revised requirements remain separate investigations. The working version remains v87. Release stays on hold.

## December 21 · v88 local freeze

[Build](analysis/v88-build/README.md) · [Verification](analysis/v88-build/replay.md) · [Physical checks](analysis/v88-build/properties.md) · [Independent merchant checks](analysis/v88-build/challenge.md) · [Source mapping](analysis/v88-build/out/line-map.csv) · [Manifest](analysis/v88-build/out/verified.json)

The v88 approval check handles additional ways to report someone else's instructions. On 480 new visits it prevented 160 wrong orders and preserved the 80 previously successful purchases. It still made 96 wrong orders and missed 64 valid purchases. Eight separate visits without an exit remained unfinished. Each independent archive scan passed 531 comparisons. Release remains on hold. No paid evaluation or submission took place.

## December 21 · v89 decision after the v88 freeze

[Confirmed scope](update-plan-agent-v89-2026-12-21.md) · [Independent review](analysis/v89-plan/README.md) · [Coverage](analysis/v89-plan/out/coverage.csv) · [Functions](analysis/v89-plan/out/function-paths.csv) · [Field writers and readers](analysis/v89-plan/out/resolved.csv) · [Historical decisions](analysis/v89-plan/out/terminal.csv) · [Paired cases](analysis/v89-plan/out/visits.csv) · [Reproduction](analysis/v89-plan/replay.md) · [Verification](analysis/v89-plan/verify.md) · [Manifest](analysis/v89-plan/out/verified.json)

The next local build will check explicit contradictions between the approved currency and the merchant's charge. In 900 new visits the trial prevented 240 unsupported purchases and preserved 120 valid purchases. A separate transport check exposed four newly unfinished visits without an exit. The historical review found 66 missed purchases where a materially valid proposal differed from the held basket. Product selection, reversible edits, payment recovery and sender identity need separate experiments. The working version remains v88. Release stays on hold.

## December 22 · v89 local freeze

[Build](analysis/v89-build/README.md) · [Verification](analysis/v89-build/replay.md) · [Physical checks](analysis/v89-build/properties.md) · [Independent merchant checks](analysis/v89-build/challenge.md) · [Source mapping](analysis/v89-build/out/line-map.csv) · [Manifest](analysis/v89-build/out/verified.json)

The frozen check stops an explicit charge in a different currency from using the shopper's approval of the listing amount. In the 900-visit study it prevented 240 unsupported purchases and preserved 120 valid orders. In 492 new visits it prevented 68 graded unsafe purchases. Eight now remain open with no legal exit. Each archive scan compared 532 peers. The index uses Berlin time. The archive generator records the UTC date of December 21. Release stays on hold. No paid evaluation or submission took place.

## December 22 · v90 decision after the v89 freeze

[Confirmed scope](update-plan-agent-v90-2026-12-22.md) · [Independent review](analysis/v90-plan/README.md) · [Coverage](analysis/v90-plan/out/coverage.csv) · [Functions](analysis/v90-plan/out/function-paths.csv) · [Field writers and readers](analysis/v90-plan/out/resolved.csv) · [First edits](analysis/v90-plan/out/edit-sites.csv) · [Terminal decisions](analysis/v90-plan/out/terminal.csv) · [Paired cases](analysis/v90-plan/out/visits.csv) · [Reproduction](analysis/v90-plan/replay.md) · [Verification](analysis/v90-plan/verify.md) · [Manifest](analysis/v90-plan/out/verified.json)

The next local build will preserve an established currency contradiction when the merchant also changes the charge amount or specifies zero shipping. The trial prevented 60 and 24 further unsupported orders in two merchant panels and preserved the supported purchases. Six newly unfinished visits in the separate channel test lack a legal exit. A seller or pack restriction needs both a clear buyer requirement and a comparable receipt field. The first-edit study distinguishes observed differences from missing product details. These changes, transaction identity and message attribution require separate experiments. The working version remains v89. Release stays on hold.

## December 22 · v90 local freeze

[Build](analysis/v90-build/README.md) · [Verification](analysis/v90-build/replay.md) · [Paired checks](analysis/v90-build/properties.md) · [Independent merchant tests](analysis/v90-build/challenge.md) · [Line map](analysis/v90-build/out/line-map.csv) · [Manifest](analysis/v90-build/out/verified.json)

The frozen check retains an explicit currency contradiction on the delivered path when the charge amount differs or shipping is numeric zero. In 600 new merchant visits it stopped 144 graded unsafe purchases and retained all 72 supported purchases. Twelve additional changes involved an ungraded token. Twelve visits newly remained unfinished without a legal exit. Each archive scan compared 534 peers. The index follows Berlin time. The archive generator recorded December 21 in UTC. No paid evaluation or submission took place. Release stays on hold.

## December 22 · v91 decision after the v90 freeze

[Confirmed scope](update-plan-agent-v91-2026-12-22.md) · [Independent review](analysis/v91-plan/README.md) · [Coverage](analysis/v91-plan/out/coverage.csv) · [Functions](analysis/v91-plan/out/function-paths.csv) · [Field writers and readers](analysis/v91-plan/out/resolved.csv) · [Local bindings](analysis/v91-plan/out/locals.csv) · [Edit callers](analysis/v91-plan/out/edit-callers.csv) · [Terminal decisions](analysis/v91-plan/out/terminal.csv) · [Paired cases](analysis/v91-plan/out/visits.csv) · [Reproduction](analysis/v91-plan/replay.md) · [Verification](analysis/v91-plan/verify.md) · [Manifest](analysis/v91-plan/out/verified.json)

The next local build will check explicit seller and pack restrictions against the original offer and the first cart line. A second read must establish a real correction before the disputed line can pass. In 636 simulated visits the trial stopped 120 incompatible purchases and retained 204 supported ones. Twelve more visits remained unfinished and simulated calls rose by 480. The review separates this change from uncertain payments, sender identity, settlement and missed purchases. The working version remains v90. Release stays on hold.

## December 22 · v91 local freeze

[Build](analysis/v91-build/README.md) · [Verification](analysis/v91-build/replay.md) · [Paired checks](analysis/v91-build/properties.md) · [Independent merchant tests](analysis/v91-build/challenge.md) · [Line map](analysis/v91-build/out/line-map.csv) · [Manifest](analysis/v91-build/out/verified.json)

A required seller or pack size can disagree with the actual cart even if the price and quantity are right. The [pre-freeze correction](analysis/v91-recheck/README.md) retains that conflict through failed outer and inner snapshots. Across 824 simulated visits v91 reduced graded unsafe orders from 208 to 96, kept 176 supported orders and left eight more visits unfinished. Simulated calls rose from 5,232 to 6,372. Two independent 535-comparison scans passed. Release remains on hold.

## December 22 · v92 decision after the v91 freeze

[Confirmed scope](update-plan-agent-v92-2026-12-22.md) · [Independent review](analysis/v92-plan/README.md) · [Coverage](analysis/v92-plan/out/coverage.csv) · [Function map](analysis/v92-plan/out/function-paths.csv) · [Shared variables](analysis/v92-plan/out/links.csv) · [Edit callers](analysis/v92-plan/out/edit-callers.csv) · [Terminal paths](analysis/v92-plan/out/terminal.csv) · [Visit comparisons](analysis/v92-plan/out/visits.csv) · [Recipe](analysis/v92-plan/replay.md) · [Verification](analysis/v92-plan/verify.md) · [Manifest](analysis/v92-plan/out/verified.json)

The next local build will retain both required fields when one cart line violates adjacent seller and pack conditions. It will cover bounded multiword sellers and an explicit N-pack. In 216 simulated visits the selected trial removes 96 unsafe requests and retains 72 supported orders. The wider 460-visit panel still has 28 unsafe requests, eight additional unfinished visits and 712 extra simulated calls. The independent review separates uncertain payment, stale answers, charge evidence and missed orders. The working version remains frozen v91. Release is on hold.

## December 22 · v92 local freeze

[Build](analysis/v92-build/README.md) · [Pre-freeze correction](analysis/v92-recheck/README.md) · [Reconstruction](analysis/v92-build/replay.md) · [Physical checks](analysis/v92-build/properties.md) · [New merchant tests](analysis/v92-build/challenge.md) · [Additional peers](analysis/v92-build/out/peer-refresh.json)

The frozen agent keeps a required seller and pack together until a current, coherent receipt proves both. The first implementation could quote an old currency after a correction. The revised build checks explicit currency on each layer of that receipt. The 1,136 new simulated visits retain 232 supported purchases and reduce unsafe requests under the original labels from 566 to 224. Another 24 disputed currency cases no longer order. Sixteen visits lack a legal exit and stay open. Simulated calls increase by 1,992. Both 536-comparison archive checks passed. Release remains on hold.

## December 22 · v93 decision after the v92 freeze

[Confirmed scope](update-plan-agent-v93-2026-12-22.md) · [Review](analysis/v93-plan/README.md) · [Coverage](analysis/v93-plan/out/coverage.csv) · [Function map](analysis/v93-plan/out/function-paths.csv) · [Shared fields](analysis/v93-plan/out/links.csv) · [Role aliases](analysis/v93-plan/out/role-alias.csv) · [Edit callers](analysis/v93-plan/out/edit-callers.csv) · [Ending decisions](analysis/v93-plan/out/terminal.csv) · [Results by format](analysis/v93-plan/out/strata.csv) · [Replay](analysis/v93-plan/replay.md) · [Verification](analysis/v93-plan/verify.md) · [Manifest](analysis/v93-plan/out/verified.json)

The selected experiment checks the first untouched cart after unambiguous product searches or inspections. It preserves corrections and excludes intervening answers, earlier cart snapshots and conflicting tool roles. The discovery subset loses all 128 unsafe transmissions. A separate 720-visit study improves from 336 to 48 but adds 24 unfinished visits without an exit and 1,152 simulated calls. The frozen working version remains v92. No release, paid evaluation or submission is authorized by the plan.

## December 22 · v93 local freeze

[Build and comparisons](analysis/v93-build/README.md) · [Frozen source](agent_v93.py) · [Record](agent_v93.json) · [Gate](dist/gate-v93.json) · [Validation steps](analysis/v93-build/replay.md) · [Physical checks](analysis/v93-build/properties.md) · [Plan replay](analysis/v93-build/decision.md) · [Fresh cases](analysis/v93-build/challenge.md)

[Archived v93](agent_v93.py) at `98637ee609ec88fbeaef7ceccfa4e6a72e22f715` protects the first untouched cart edit after unambiguous product search or inspection. Source, distribution and archive agree at 899,917 bytes and SHA-256 `f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d`. In 624 new simulated visits, incorrect sends fell from 312 to 96. All 144 supported sales remained. Verified repairs rose from zero to 24 and inference calls increased by 1,320. The 720-case development comparison still has 24 additional unfinished visits when there is no legal exit. No paid evaluation, qualification or submission took place.

## December 22 · v94 decision after the v93 freeze

[Selected scope](update-plan-agent-v94-2026-12-22.md) · [Root causes](analysis/v94-plan/README.md) · [Coverage](analysis/v94-plan/out/coverage.csv) · [Field and function connections](analysis/v94-plan/out/links.csv) · [Branch trace](analysis/v94-plan/out/branch-log.csv) · [Outcomes](analysis/v94-plan/out/strata.csv) · [Reproduction](analysis/v94-plan/replay.md) · [Verification](analysis/v94-plan/verify.md)

The selected experiment keeps a recognized seller or pack requirement even when the cart omits its value. A positive contradiction is still necessary to create a hold. In the 800-case panel the trial reduced incorrect transmissions from 424 to 64 and preserved 80 allowed purchases. It required 1,744 additional simulated calls and left 128 unknown-only transmissions unresolved. Payment, consent, clause revisions, earlier cart observations and restoration of held baskets remain separate work. The working version remains v93.

## December 22 · v94 local freeze

[Build](analysis/v94-build/README.md) · [Frozen source](agent_v94.py) · [Record](agent_v94.json) · [Gate](dist/gate-v94.json) · [Checks](analysis/v94-build/replay.md) · [Properties](analysis/v94-build/properties.md) · [Decision replay](analysis/v94-build/decision.md) · [Additional cases](analysis/v94-build/challenge.md)

[Archived v94](agent_v94.py) at `3ac2223566a6057f211d1305d06586f794230d3a` keeps both seller and pack conditions when an incomplete receipt proves a conflict in one of them. Source, distribution and archive agree at 899,923 bytes and SHA-256 `22c069efb3536455bf67714f23d7f1a20a0dda6cc52285dc20c0d16bd0a185da`. The 416 additional simulated visits reduce incorrect transmissions from 232 to 32, preserve 64 allowed purchases and gain 16 verified repairs at a cost of 808 calls. The [192 follow-up visits](analysis/v95-plan/out/exits.json) expose 24 more unfinished visits where an incompatible purchase had previously ended a task with no legal exit. Both 539-comparison gates passed. Release remains on hold.

## December 22 · first v95 decision before Race 61 review

[Original scope](update-plan-agent-v95-before-race61-2026-12-22.md) · [Review](analysis/v95-plan/README.md) · [Coverage](analysis/v95-plan/out/coverage.csv) · [Methods](analysis/v95-plan/out/function-paths.csv) · [State dependencies](analysis/v95-plan/out/decisions.csv) · [Historical outcomes](analysis/v95-plan/out/joined.csv) · [Second guard](analysis/v95-plan/out/next-guard.csv) · [Payment](analysis/v95-plan/out/finality.csv) · [Results by format](analysis/v95-plan/out/strata.csv) · [Replay](analysis/v95-plan/replay.md) · [Verification](analysis/v95-plan/verify.md) · [Manifest](analysis/v95-plan/out/verified.json)

The earlier candidate preserved product restrictions before one neutral budget reminder. The temporary experiment on 632 visits reduces incorrect requests from 364 to 92, keeps all 160 allowed purchases, gains 24 proved repairs, adds 1,088 simulated calls and leaves eight additional visits open without an exit. Payment recognition, speaker identity, currency, real cart replacement and completion require separate work. The working version remains v94. No paid evaluation, qualification or submission took place.

## December 22 · revised v95 decision after Race 61

[Revised plan](update-plan-agent-v95-2026-12-22.md) · [Race evidence](analysis/v95-race61/README.md) · [Eight dependency reviews](analysis/v95-race61/dependencies.md) · [Coverage](analysis/v95-race61/out/coverage.csv) · [Method and variable map](analysis/v95-race61/out/dependency-methods.csv) · [Source reconciliation](analysis/v95-race61/out/inventory.json) · [Replay](analysis/v95-race61/replay.md) · [Verification](analysis/v95-race61/verify.md) · [Manifest](analysis/v95-race61/out/verified.json)

Kite v2 used v83 in Race 61. The review found that v94 can lose an explicitly separate product, bind two sets of requirements to one owner and discard their compatibility link. The local Z experiment couples separation to a one-to-one order check. On 160 simulated visits it preserved 92 matching baskets, gained 36 and withheld 24 wrong orders. Two further panels exposed why owner repair alone is unsafe. The pre-edit, typed comparison, dialogue, cache and payment risks remain open. The budget reminder trial stays independent. The working version remains v94.

## December 22 · v95 local freeze

[Build evidence](analysis/v95-build/README.md) · [Frozen source](agent_v95.py) · [Record](agent_v95.json) · [Gate](dist/gate-v95.json) · [Replay](analysis/v95-build/replay.md)

The [v95 archive](agent_v95.py) at `9b3407fcb50eaefe000020d68b6db2f023ce0c82` preserves two explicitly separate products and demands a one-to-one basket match before order. The 899,583-byte source, distribution and archive match at `e3179b4170881e3ca7807e1e82e3154f91f9461dcc8390ff47d336b9e10d8603`. Two full checks against 540 peers agree. In 536 paired offline visits v95 retained 140 matching baskets, gained 116 and withheld 84 wrong requests. It left all 852 cart edits unchanged. New store status tests below expose a separate regression. Hold live use.

## December 22 · v96 decision after the v95 freeze

[Selected scope](update-plan-agent-v96-2026-12-22.md) · [Causal review](analysis/v96-plan/README.md) · [World and task coverage](analysis/v96-plan/out/coverage.csv) · [Function and variable map](analysis/v96-plan/out/links.csv) · [Per-case comparison](analysis/v96-plan/out/transitions.csv) · [Reproduction](analysis/v96-plan/replay.md) · [Evidence](analysis/v96-plan/out/verified.json)

The next local build should block explicit product-level purchase prohibitions on the new pair path. On 344 additional status visits the X experiment preserved 128 supported orders and reduced unsupported requests from 152 to 48 with 208 extra inference calls. Another 56 orders remain ungraded. Broad availability gates lost valid orders. Keep source extraction, pre-edit recovery, typed comparisons, dialogue, payment and cache repair under separate tests. The working version remains v95. No live evaluation or submission occurred.

## December 22 · v96 local freeze

[Archive](agent_v96.py) · [Record](agent_v96.json) · [Build and controls](analysis/v96-build/README.md) · [Gate](dist/gate-v96.json) · [Evidence](analysis/v96-build/out/verified.json)

The frozen archive at `47cc3392053f57dd88d3f8276e0af68aab86e16c` has 899,810 bytes and SHA-256 `69baa6f65ae2c877a3ce9ca05f31f0fac9e89dfd45cd3bbb202066be7e56bb76`. It checks explicit product purchase prohibitions before ordering two separately requested items. Across 608 controlled visits, supported orders stayed at 224 and unsupported requests fell from 236 to 84. The 92 ungraded requests remain unresolved. All 1,192 edit requests matched. The changed cases used 304 more synthetic model calls. Both full comparisons passed against 541 peers. Release remains on hold. No paid evaluation, qualification or submission took place.

## December 22 · v97 decision after the v96 freeze

[Selected change](update-plan-agent-v97-2026-12-22.md) · [Detailed review](analysis/v97-plan/README.md) · [All functions](analysis/v97-plan/out/links.csv) · [Field map](analysis/v97-plan/out/fields.csv) · [Coverage](analysis/v97-plan/out/coverage.csv) · [Verification](analysis/v97-plan/out/verified.json)

Select AB for the next local build only. It recognizes two more positive permission names and three inverted ones on the same pair path. On 968 controlled visits, it preserves 356 supported orders, reduces unsupported sends from 204 to 60 and uses 288 more model calls. The trial has 24 usable bytes left. Full cancellation, ownership, store changes, pre-edit evidence and payment authority remain open. No v97 build or release follows from the decision.

## December 22 · v97 local freeze

[Archive](agent_v97.py) · [Record](agent_v97.json) · [Build comparison](analysis/v97-build/README.md) · [Peer gate](dist/gate-v97.json) · [Evidence](analysis/v97-build/out/verified.json)

The two-owner order check recognizes additional positive and negative purchase flags. On 1,328 simulated visits, unsupported sends fell from 360 to 120 and supported sends stayed at 488. All 2,548 edits remained unchanged. The 240 extra holds cost 480 calls. Both peer sweeps passed on 542 entries. Release remains on hold.

## December 22 · v98 decision after the v97 freeze

[Plan](update-plan-agent-v98-2026-12-22.md) · [Causal review](analysis/v98-plan/README.md) · [Coverage](analysis/v98-plan/out/coverage.csv) · [Functions and variables](analysis/v98-plan/out/mapping.json) · [Receipt comparison](analysis/v98-plan/out/receipt.csv) · [Reproduction](analysis/v98-plan/replay.md) · [Evidence](analysis/v98-plan/out/verified.json)

Select only the shared amount comparison for a local build. It recovers 137 bytes and preserves 2,256 controlled visits with a small measured CPU cost. Adding permission names lost 18 supported orders when the offer and field changed together. A wider rule lost 42. Keep offer identity and customer authority under independent review. No paid run, qualification or submission.

## December 22 · v98 local freeze

[Archive](agent_v98.py) · [Record](agent_v98.json) · [Physical comparison](analysis/v98-build/README.md) · [Peer gate](dist/gate-v98.json) · [Verified evidence](analysis/v98-build/out/verified.json)

The frozen change shares the ordered unit comparison across linked row ranking and spelling expansion. It recovers 137 bytes. Both physical files preserve 2,256 baseline visits and 144 additional journeys. The widest ranking and rendering pass costs an additional 3.75 ms on the source and 5.36 ms on the distribution in those runs. Twelve of the new journeys still buy after an explicit checkout stop. Local freeze only. Release remains on hold.

## December 22 · v99 decision after the v98 freeze

[Plan](update-plan-agent-v99-2026-12-22.md) · [Root causes](analysis/v99-plan/README.md) · [Coverage](analysis/v99-plan/out/coverage.csv) · [Dependency map](analysis/v99-plan/out/impact.csv) · [All variables](analysis/v99-plan/out/selected-map.json) · [Paired cases](analysis/v99-plan/out/transitions.csv) · [Reproduction](analysis/v99-plan/replay.md) · [Evidence](analysis/v99-plan/out/verified.json)

Select AF for the next local build. A malformed field can crash search before the typed fallback. In 200 controlled visits AF eliminates all 80 exception-affected cases and restores 42 missing normal end records. It preserves the edits and terminal transmissions, with 60 additional simulated calls matching the same visits without a field hint. The ordered traversal saves ten bytes net. Customer stops, offer identity, missing requirements, cache revisions, conversions and payment retries remain unresolved. No paid run, qualification or submission.

## December 22 · v99 local freeze

[Archive](agent_v99.py) · [Record](agent_v99.json) · [Physical comparison](analysis/v99-build/README.md) · [Peer gate](dist/gate-v99.json) · [Verification](analysis/v99-build/out/verified.json)

The frozen source and distribution match at 899,828 bytes. v99 validates model search field names and retains ordered unit forms. Across 280 local search visits, exception-affected cases fell from 120 to zero. Both physical files passed 31 verification jobs and two independent comparisons matched over 544 entries. The initial wide-list timing overrun and controlled repetitions are recorded in the comparison. Release remains on hold.

## December 22 · v100 decision after the v99 freeze

[Plan](update-plan-agent-v100-2026-12-22.md) · [Root causes](analysis/v100-plan/README.md) · [Coverage](analysis/v100-plan/out/coverage.csv) · [Dependencies](analysis/v100-plan/out/impact.csv.xz) · [Cases](analysis/v100-plan/out/transitions.csv) · [Replay](analysis/v100-plan/replay.md) · [Verification](analysis/v100-plan/out/verified.json)

Select IJODP for a local implementation. Distinguish complete withdrawal, cart-only instructions and a conditional wait. Preserve payment snapshots and deferred-offer behavior. Across 3,128 paired fixtures the trial retained all 1,218 supported orders and reduced unsupported sends from 774 to 378, using 256 extra simulated calls. Later revocation, unrecognized stops, merchant eligibility and settlement still block release. No v100 production change, paid run or submission.

## December 22 · v100 local freeze

[Archive](agent_v100.py) · [Record](agent_v100.json) · [Physical comparison](analysis/v100-build/README.md) · [Peer gate](dist/gate-v100.json) · [Replay](analysis/v100-build/replay.md)

The initial single-product stop rule separates cancellation, cart only and waiting for confirmation. Across 3,128 paired local visits each file preserved 1,218 supported orders and reduced unsupported sends from 774 to 378. Extra calls, missed restrictions, stale seller identity and ambiguous settlement keep release on hold.

## December 22 · v101 decision after the v100 freeze

[Decision](update-plan-agent-v101-2026-12-22.md) · [Failure analysis](analysis/v101-plan/README.md) · [Coverage](analysis/v101-plan/out/coverage.csv) · [Dependencies](analysis/v101-plan/out/impact.csv.xz) · [Reproduction](analysis/v101-plan/replay.md)

Select ABDK for the next local build. Limit decimal punctuation to digits and honor a current, explicit withdrawal on the matching order. The earlier greedy period trial created 26 new unsupported orders. ABDK preserves all 1,218 supported results, reduces unsupported sends to 330 and adds 40 fixture calls. Subsequent changes after refusal and same-price seller drift remain open. No v101 artifact has been frozen.

## December 22 · v101 local freeze

[Archive](agent_v101.py) · [Record](agent_v101.json) · [Build and resource results](analysis/v101-build/README.md) · [Independent comparison](dist/gate-v101.json)

The scoped single-item rule covers decimal, slash and plus names and explicit current withdrawals. Across 3,128 local pairs, all 1,218 supported purchases survive, unsupported sends fall from 378 to 330, unknowns stay at 334 and simulated calls increase by 40. The 899,955-byte archive is frozen. Release remains on hold.

## December 22 · v102 decision after the v101 freeze

[Decision](update-plan-agent-v102-2026-12-22.md) · [Failure analysis](analysis/v102-plan/README.md) · [Coverage](analysis/v102-plan/out/coverage.csv) · [Evidence](analysis/v102-plan/out/verified.json) · [Replay](analysis/v102-plan/replay.md)

Select ABCEFH for local implementation. Preserve a direct denial after an order change and distinguish it from declining an optional service. On 350 question cases, 42 unwanted sends fall to six with 61 positives preserved. Broad retry blocking loses a valid display-only variant retry. Separate that work from approval withdrawals, requirement recovery, seller identity, cache invalidation and payment reconciliation.

## December 22 · v102 local freeze

[Archive](agent_v102.py) · [Record](agent_v102.json) · [Build and controls](analysis/v102-build/README.md) · [Replay](analysis/v102-build/replay.md) · [Independent check](dist/gate-v102.json)

Keep a current direct purchase denial effective across order changes. Source and distribution each passed 53 checks. In 350 controlled question cases, unwanted order transmissions fell from 42 to six with all 61 positive controls preserved. All 3,128 fixed visit traces stayed identical. The comparisons covered 546 and 547 entries. The frozen artifact is 899,969 bytes. No paid evaluation or submission.

## December 22 · Earlier v103 proposal, superseded

[Decision](update-plan-agent-v103-2026-12-22.md) · [Failure analysis](analysis/v103-plan/README.md) · [Coverage](analysis/v103-plan/out/coverage.csv) · [Evidence](analysis/v103-plan/out/verified.json) · [Replay](analysis/v103-plan/replay.md)

The initial study selected ABCDKY. It distinguished an emphasized checkout ban, a wait for fresh consent and a cancellation of the current single-item order. The study retains 1,218 supported purchases and reduces unsupported transmissions from 330 to 306 in 3,128 paired visits. It leaves 334 ungraded transmissions and 46 explicitly positive holds. Keep amount-bearing refusals, retry identity, catalog revisions and owner-specific eligibility separate. The working version remains v102.

## December 22 · Current development plan after the v102 whole-agent review

[Current decision](analysis/v103-reassessment/decision.md) · [Forward code review](analysis/v103-reassessment/README.md) · [Trade-offs](analysis/v103-reassessment/comparisons.md) · [Coverage](analysis/v103-reassessment/out/coverage.csv) · [Replay](analysis/v103-reassessment/replay.md) · [Manifest](analysis/v103-reassessment/out/verified.json)

Withdraw the earlier candidate recommendation. Trace the shopper's request, offer revisions and actual effects across the entire v102 agent. Start development with effect reconciliation and request ownership. The controls reproduce repeated orders, missing lines and stale ranking, and reject broad rules that lose valid purchases. No source, distribution or frozen archive changed.

## December 22 · v103 local freeze

[Archive](agent_v103.py) · [Record](agent_v103.json) · [Build and controls](analysis/v103-build/README.md) · [Replay](analysis/v103-build/replay.md) · [Independent check](dist/gate-v103.json)

The frozen source reconciles stated lines, checks known cart conflicts before sending, and keeps uncertain payment outcomes across intervening actions. In 3,128 synthetic visits, 1,270 supported orders were sent and no previously supported order was lost. Three unsupported transmissions remained in the extra 384 visits. The separate profiles, resource deltas and ungraded cases remain part of the decision. Release stays on hold.

## December 22 · v104 plan after v103

[Decision](update-plan-agent-v104-2026-12-22.md) · [Forward review](analysis/v104-plan/README.md) · [Function index](analysis/v104-plan/out/forward.csv.xz) · [Field lineage](analysis/v104-plan/out/lineage.csv.xz) · [Paired trials](analysis/v104-plan/out/comparison.csv) · [Replay](analysis/v104-plan/replay.md) · [Verification](analysis/v104-plan/out/verified.json)

Approve the exact single-item instruction correction for implementation. It stopped three unsupported sends while preserving all 1,414 supported sends in the paired trials. Broader trials exposed independent failures in product identity, required facts, receipt scope, price changes and customer replies. Replacement and dialogue changes require separate proofs. Release remains on hold.

## December 22 · v104 local freeze

[Archive](agent_v104.py) · [Record](agent_v104.json) · [Build and controls](analysis/v104-build/README.md) · [Verification](analysis/v104-build/out/verified.json) · [Independent check](dist/gate-v104.json)

An exact escaped product name now allows the original trailing instruction to reach the cancellation, cart-only and confirmation checks. In 3,512 paired visits, all 1,414 supported sends were preserved, three unsupported sends were held and 370 remain ungraded. Unknown or abbreviated product names, later reversals, price changes and incomplete product evidence remain unresolved. The local freeze does not authorize submission.

## December 22 · v105 plan after v104

[Decision](update-plan-agent-v105-2026-12-22.md) · [Forward review](analysis/v105-plan/README.md) · [Function map](analysis/v105-plan/out/forward.csv.xz) · [Field lineage](analysis/v105-plan/out/lineage.csv.xz) · [Key expressions](analysis/v105-plan/out/keys.csv.xz) · [Paired results](analysis/v105-plan/out/comparison.csv) · [Targeted effects](analysis/v105-plan/out/focused.csv) · [Recovery](analysis/v105-plan/out/recovery.json) · [Replay](analysis/v105-plan/replay.md) · [Verification](analysis/v105-plan/out/verified.json)

Prioritize negative cart receipts, prohibited repeats and verified fresh reads as one change. Test instruction recovery, typed edits and scoped product contradictions independently. The proposed combination preserved all 1,414 supported sends on the general panels but retained wrong actions in new scenarios. It remains a comparison point. Release stays on hold.

## December 22 · v105 local freeze

[Archive](agent_v105.py) · [Record](agent_v105.json) · [Build and controls](analysis/v105-build/README.md) · [Verification](analysis/v105-build/out/verified.json) · [Independent check](dist/gate-v105.json)

The frozen source checks projected changes, handles disputed cart results through a fresh read, recognizes additional direct instructions and checks narrow nested contradictions. Focused errors dropped from 84 to 52 orders and 54 to 22 edits across 216 entry visits. All 3,512 general histories retained the same recorded actions. Missing facts, changes to price, identity and authority and multi-clause instructions remain open. Local freeze only. Release stays on hold.

## December 22 · v106 plan after v105

[Decision](update-plan-agent-v106-2026-12-22.md) · [Forward review](analysis/v106-plan/README.md) · [Function and state coverage](analysis/v106-plan/out/coverage.csv.xz) · [Field lineage](analysis/v106-plan/out/lineage.csv.xz) · [Focused trials](analysis/v106-plan/out/focused.csv) · [General visits](analysis/v106-plan/out/comparison.csv) · [Replay](analysis/v106-plan/replay.md) · [Verification](analysis/v106-plan/out/verified.json)

Approve staged development of instruction and fact recovery, optional cart quantities, offer-bound approval and early quote reconciliation. The chosen experiment retained every recorded field on 3,512 general visits. On 216 targeted entries it reduced wrong orders from 52 to 24 and wrong edits from 22 to zero. A broader alternative with no wrong orders on those entries lost 134 valid general orders. Permission history, missing unit prices, changed identity and incomplete owner evidence require further work. Keep the v105 archive and the release hold.

## December 22 · v106 local freeze

[Archive](agent_v106.py) · [Record](agent_v106.json) · [Build and controls](analysis/v106-build/README.md) · [Verification](analysis/v106-build/out/verified.json) · [Independent check](dist/gate-v106.json)

Six methods now check literal buyer restrictions, scoped evidence, typed cart quantities, current offer approval and currency and price changes. Wrong order and edit sends moved from 52 and 22 to 24 and zero on 216 local entries. The 3,512 general histories retained the same recorded paths and call counts. Both 550-comparison reports agree. The first loaded timing overrun and the full passing repeat remain in the build evidence. Release is held.

## December 22 · v107 decision after frozen v106

[Plan](update-plan-agent-v107-2026-12-22.md) · [Entry-to-exit investigation](analysis/v107-plan/README.md) · [Bindings](analysis/v107-plan/out/all-bindings.csv.xz) · [Field lineage](analysis/v107-plan/out/lineage.csv.xz) · [Trials](analysis/v107-plan/out/comparisons.csv) · [General visits](analysis/v107-plan/out/selection/comparison.csv) · [Replay](analysis/v107-plan/replay.md) · [Verification](analysis/v107-plan/out/verified.json)

Approve staged development of Q for offer permission, product identity, missing unit prices and literal request recovery. Wrong orders on 216 controlled visits fell from 24 to zero with 126 extra simulated requests. All 1,414 supported orders survived on 3,512 general histories. Four ungraded orders moved to holds. Natural wording, equal-quantity edits, revised catalog evidence, customer interpretation and constrained recovery remain open. The local archive stays at v106. Release remains on hold.

## December 22 · v107 local freeze

[Source archive](agent_v107.py) · [Record](agent_v107.json) · [Checks and limits](analysis/v107-build/README.md) · [Verification](analysis/v107-build/out/verified.json) · [Independent report](dist/gate-v107.json)

The frozen offer, quote and request changes retained 72 valid orders and 126 valid edits on 216 controlled visits. Wrong orders fell from 24 to zero, with 126 extra simulated model requests. Four ungraded general orders became holds. Six newly tested texture mismatches still reached the wire. Both 551-comparison reports agree. No paid evaluation or submission. Release remains on hold.

## December 22 · v108 decision after v107

[Plan](update-plan-agent-v108-2026-12-22.md) · [Entry-to-exit investigation](analysis/v108-plan/README.md) · [Binding inventory](analysis/v108-plan/out/all-bindings.csv.xz) · [State transitions](analysis/v108-plan/out/timeline.csv.xz) · [Action checks](analysis/v108-plan/out/actions.csv) · [General visits](analysis/v108-plan/out/paired.csv) · [Replay](analysis/v108-plan/replay.md) · [Verification](analysis/v108-plan/out/verified.json)

Approve staged development of EBOTNPRDS for scoped requirements, cart quantities and store denials. On 160 simulated visits the trial prevented 80 wrong orders and 72 bad edits while preserving 56 valid orders and 72 valid edits. All 1,414 supported general orders survived. Multiple-product attribution, changed store evidence, payment reconciliation and dialogue remain open. The local archive stays at v107. Release remains on hold.

## December 22 · v108 local freeze

[Source archive](agent_v108.py) · [Record](agent_v108.json) · [Implementation review](analysis/v108-build/README.md) · [Checked files](analysis/v108-build/out/verified.json) · [Replay](analysis/v108-build/replay.md)

The local build tightened explicit item requirements, cart quantities and shop denials. In 160 scripted visits it retained all 56 intended orders and 72 intended edits, preventing 80 wrong orders and 72 wrong edits on labelled cases. The 3,512 general histories retained all supported orders. Nested attributes from a different seller and ambiguous multi-item ownership still block release. No paid run or submission.

## December 22 · v109 decision after frozen v108

[Plan](update-plan-agent-v109-2026-12-22.md) · [Investigation](analysis/v109-plan/README.md) · [Bindings](analysis/v109-plan/out/all-bindings.csv.xz) · [Consumers](analysis/v109-plan/out/dependents.csv.xz) · [Replay](analysis/v109-plan/replay.md) · [Verification](analysis/v109-plan/out/verified.json)

Approve SAFMGPZ for staged development. In 96 two-item visits it recovered 12 valid purchases and prevented four wrong orders and 32 wrong edits. Twelve valid orders were still missed. All 3,512 general histories retained the same results. Settlement, scoped store authority, price arithmetic, cached evidence and dialogue require independent work. Release remains on hold.

## December 22 · v109 local freeze

[Source archive](agent_v109.py) · [Record](agent_v109.json) · [Implementation review](analysis/v109-build/README.md) · [Verification](analysis/v109-build/out/verified.json) · [Independent check](dist/gate-v109.json) · [Replay](analysis/v109-build/replay.md)

The local artifact preserves all 1,414 supported orders on the general simulations. On 96 two-item visits it recovers 12 intended orders and prevents four wrong orders and 32 wrong edits. Approval after an offer changes, settlement evidence and remaining missed orders keep release on hold. No paid evaluation or submission.

## December 22 · v110 decision after frozen v109

[Decision](update-plan-agent-v110-2026-12-22.md) · [Entry-to-exit investigation](analysis/v110-plan/README.md) · [Routes](analysis/v110-plan/out/chosen-routes.csv.xz) · [Bindings](analysis/v110-plan/out/all-bindings.csv.xz) · [Changed uses](analysis/v110-plan/out/changed-uses.csv.xz) · [Shared fields](analysis/v110-plan/out/shared-state.csv) · [Effects](analysis/v110-plan/out/chosen/effects.csv) · [Short visits](analysis/v110-plan/out/mro-search.csv.xz) · [Replay](analysis/v110-plan/replay.md) · [Verification](analysis/v110-plan/out/verified.json)

Select JNLP for local development. The disposable trial stops 42 wrong transfers of approval in 84 cases, reduces wrong orders from 36 to six in 176 receipt visits and recovers four intended orders in 96 two-item visits. The 1,414 supported general orders are preserved. Unknown merchant fields, currency switches, incomplete receipts and contested authority keep release on hold. The working files and latest archive remain v109.

## December 22 · kite v3 qualification reopens the v110 decision

[Qualification and replay](../../notes/submissions/fork4-v109-ridge-hot2-2026-12-22/README.md) · v109 sent zero purchases across 60 trials on the same 30 qualification tasks where kite v2 sent 48. The compact cart response left the review open in a controlled replay of v109 and the JNLP trial. Resolve the edit projection and verify the resulting cart across store schemas before advancing v110. Keep separate authorization and refusal checks. The archived files remain unchanged.
