# Engine fusion (main V33a-line + engine 2): pre-registration (Claude, 2026-12-04, before any engine-2 output; mission 0.45, issue #15)

**Basis.**
- The public 0.521 line: alexchilton's 78-arm history and obstacledeveloper V1.1.
- From a single-engine 0.385, the largest structural steps came from fusing independent engines.
- Their weighted RRF: score = 1/(3 + r_main) + 0.6/(3 + r_engine2).

**Fixed now, before engine 2 exists:**
- `fuse_rrf.fuse` with **K = 3, W2 = 0.6**. No tuning of K or W2 on any panel or on the LB.
- Identity is the official metric key (`numeric_contract.identity`), first occurrence per list, top 25 distinct keys.
- Representation: the main engine's SMILES when it has one.
- Deterministic tie-breaks: main rank, then engine-2 rank, then key.

**Engine 2.**
- Codex's own FP/ranker engine (#56): own weights trained from the official train set, no third-party weights or prepared files.
- It must run inside the same submission notebook on the hidden test. It outputs ranked lists of at least 25 SMILES per molecule.

**Probe.**
- The best LB base (V33a 0.385, or V39r if it scores higher), plus engine 2, plus this fusion.
- One change: the second engine's list enters through RRF.
- LB window: [base − 0.010, base + 0.040]. Engine fusion moved the public line by +0.007 to +0.029 at our level.

**Pre-check before the LB.**
- On the visible test (execution only): 400 molecules, 25 per row, 0 short lists.
- Report how often rank 1 comes from engine 2 only.
- No dev-panel weight selection, so no selection bias. The LB decides.
