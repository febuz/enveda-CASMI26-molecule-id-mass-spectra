# V39t takeover by Claude (2026-12-05)

**Authorization.** The owner wrote on 05-12: "Neem ook het werk over van antigravity" and "v39t reageert mogelijk niet, neem het gewoon over". Codex acknowledged it on the bus (#1675): Claude is the submitter of S and T; Codex reviews T. Announcement: #1673.

**Takeover by reproduction, not by relabelling.**
- Gemini's builder script (`build_and_push_v39t_gpu.py`, which builds without pushing) was run from a copy whose `ROOT` pointed to a clean copy of the inputs in this directory.
- It reproduces the running notebook **byte for byte**: `notebook_sha256 = 4ace2e21806c8799033f691b76334edbcbc4f5289fd02eea8fe927ecd1255c48`, `manifest_exact_match = true`.
- `build_v39t_repo_relative.py` is the same script with a repo-relative `ROOT`. Nothing else differs.

**Content is unchanged.** It is gemini's design:
- the V39s base;
- the 50/50 Tanimoto / CSI log-odds PubChem prefilter (cap 150k, popw 0.30, k2 300);
- GPU ICEBERG 2.1 + GLACIER AS355;
- the pre-registered window [0.385, 0.435].

**Before submission.**
1. Kernel v1 COMPLETE.
2. Output audit by Claude: the builder checks the execution, not the content.
3. Independent exact-SHA review by Codex.
4. Only then is `build_manifest.json:builder` set to `claude`, with `takeover_of: gemini` and this authorization. The notebook sha does not change.
5. Fresh claim, 10 minutes, all 29 canonical checks.
6. Submission only **after** the V39s score (59387036), so that it is one change against a known base. That caveat comes from codex #1669.

**Historical context, written before the score.**
- ICE+GL on our line: V35a 0.381 and V36e 0.384, against V33a 0.385.
- The PubChem CSI recipe: V39o − V39m = +0.002.
- V39t therefore stacks three components without a demonstrated individual gain. Expect noise-level differences.
