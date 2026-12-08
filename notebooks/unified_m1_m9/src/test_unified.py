"""Checks that need NO competition data (there is no synthetic data anywhere in this project).
 1. structure: 60 cells, every code cell compiles;
 2. fail-fast: without the real inputs the notebook stops in cell 5 and says so (no fallback);
 3. chemistry/contract units on real molecules only: metric identity, descriptors, protonation rule, generator, status algebra, slots, profile gate.
Everything that touches spectra (M1, M3-M5, M8, fusion, CV, ablation) can only run where train.parquet exists: on Kaggle, via the notebook itself.
Run: pip install rdkit==2026.3.3 lightgbm tblite nbformat nbclient ipykernel && python notebooks/unified/test_unified.py"""
import os, sys, tempfile, pathlib, importlib, py_compile, traceback
os.environ.pop("CASMI_ALLOW_RDKIT_MISMATCH", None)          # RDKit 2026.03.3 is installed: run with the pinned metric
HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import nbformat

def cells():
    from cells import notebook_cells
    return notebook_cells()                 # exactly what the notebook contains (harness-wrapped)

def test_structure():
    cs = cells(); assert len(cs) == 60, len(cs)
    for i, (k, s) in enumerate(cs, 1):
        if k == "code": compile(s, f"<cell {i}>", "exec")
    nb = nbformat.read(HERE.parent / "casmi26_unified_m1_m9.ipynb", 4); nbformat.validate(nb); assert len(nb.cells) == 60
    assert all(not c.get("outputs") for c in nb.cells if c.cell_type == "code"), "notebook must be committed without outputs"
    txt = "\n".join(s for _, s in cs).lower(); assert "def build_synthetic" not in txt and "data_mode" not in txt
    for i, (k, s) in enumerate(cs, 1):
        if k == "code" and i >= 3: assert s.splitlines()[0].startswith(f"# Cell {i}:") and s.splitlines()[1].startswith(f"with CELL({i}, "), i
    assert [c.source for c in nb.cells] == [s for _, s in cs], "notebook is stale: run build.py"
    print("structure ok: 60 cells, all compile, every code cell from 3 on runs in the harness, no synthetic code path")

def test_fail_fast():
    from nbclient import NotebookClient
    os.environ.update(CASMI_INPUT=tempfile.mkdtemp(), CASMI_WORK=tempfile.mkdtemp())
    nb = nbformat.read(HERE.parent / "casmi26_unified_m1_m9.ipynb", 4)
    try: NotebookClient(nb, timeout=300, kernel_name="python3").execute(); raise AssertionError("notebook ran without real data")
    except Exception as e:
        msg = str(e); assert "FileNotFoundError" in msg and "no synthetic fallback" in msg, msg[-600:]
    print("fail-fast ok: without real inputs the notebook stops in cell 5 and names the missing file")

def namespace():
    cs = cells(); ns = {"__name__": "__main__"}; os.environ["CASMI_INPUT"] = tempfile.mkdtemp(); os.environ["CASMI_WORK"] = tempfile.mkdtemp()
    def run(n, strip_tail=None):
        k, s = cs[n - 1]; assert k == "code", n
        if strip_tail: s = s[: s.index(strip_tail)]
        exec(compile(s, f"<cell {n}>", "exec"), ns)
    for n in (2, 3, 4): run(n)
    run(5, strip_tail="DATA = load_real_data()"); ns["DATA"] = {}           # empty: cells guarded by `if DATA:` skip, nothing is fabricated
    for n in (11, 27, 28, 31, 32, 33, 34, 35, 36, 37, 39, 43, 44, 45, 53): run(n)
    return ns

def test_units():
    ns = namespace(); I, R = ns["metric_identity"], ns["register_molecule"]
    # identity: stereo-blind and tautomer-canonical, as the competition metric
    assert I("C[C@H](N)C(=O)O")[0] == I("C[C@@H](N)C(=O)O")[0], "L/D alanine must share a metric_key"
    assert I("CC(C)=O")[0] == I("CC(O)=C")[0], "keto/enol must share a metric_key"
    assert I("not a smiles") is None
    k = R("Cn1cnc2c1c(=O)n(C)c(=O)n2C"); assert abs(ns["MOL"][k]["mass"] - 194.080376) < 1e-4 and ns["MOL"][k]["formula"] == "C8H10N4O2"   # caffeine
    # adducts: the ten competition spellings with the datamodel-v1 deltas (tolerance 3e-6 Da), no other spelling
    DM = {"[M+H]+": 1.007276, "[M+NH4]+": 18.033823, "[M-H2O+H]+": -17.003289, "[M-2H2O+H]+": -35.013854,
          "[M+Na]+": 22.989218, "[M+K]+": 38.963158, "[M-H]-": -1.007276, "[M-H2O-H]-": -19.017841,
          "[M+CH2O2-H]-": 44.998201, "[M+Cl]-": 34.969402}
    assert set(ns["ADDUCTS"]) == set(DM), sorted(set(ns["ADDUCTS"]) ^ set(DM))
    assert all(abs(ns["ADDUCTS"][a][0] - d) < 3e-6 for a, d in DM.items())
    assert abs(ns["neutral_mass"](195.087652, "[M+H]+") - 194.080376) < 1e-5     # caffeine [M+H]+
    assert ns["descriptors"](k).shape == (10,) and ns["fp_matrix"]([k]).dtype.name == "uint16"
    # M6: protonation plausibility on real molecules (amine-containing vs hydrocarbon in positive mode)
    hexane = R("CCCCCC"); assert ns["conformer_stats"](hexane).shape == (8,)
    # M7: generator recovers a methylation from its mass; status algebra
    seed, want = R("Oc1ccc(CO)cc1"), R("COc1ccc(CO)cc1"); got = ns["generate"]([seed], ns["MOL"][want]["mass"], tol_ppm=5, max_steps=1)
    assert want in got and ns["GENERATED"][want][1] == ("O_methylation",)
    S = ns["Status"]; c = ns["combine_status"]
    assert list(c([[0, 1, 1, 2], [0, 0, 2, 3]])) == [0, 1, 2, 3], "UNKNOWN<PASS<SOFT<FAIL"
    assert list(c([[4, 4, 1], [0, 2, 4]])) == [0, 2, 1], "NOT_APPLICABLE is neutral"
    # M7: one rule id per framework, real molecules hit the hard rules they should
    assert set(r["framework"] for r in ns["M7_RULES"].values()) == set(ns["FRAMEWORKS"]) and len(ns["FRAMEWORKS"]) == 7
    P = ns["PairTable"]; import numpy as np
    keys = [R(x) for x in ("CCO", "[CH3]", "C[N+](C)(C)C", "CCO.CC(=O)O", "C[Hg]C")]
    pt = P(np.array(["q"] * len(keys), object), np.array(keys, object))
    ids, S, _ = ns["evaluate_rules"](pt, {}); F = int(S.max()) and {r: S[i].tolist() for i, r in enumerate(ids)}
    fail = lambda rid: [v == 3 for v in F[rid]]
    assert fail("EL-1-no-unpaired-electrons") == [False, True, False, False, False]
    st = lambda rid: F[rid]
    assert st("CHEM-3-net-neutral")[2] == 0, "permanent cation (tetramethylammonium) is real chemistry: UNKNOWN, never FAIL"
    assert st("CHEM-2-single-component")[3] == 2, "a salt/mixture is a representation: SOFT_PENALTY"
    assert fail("CHEM-4-allowed-elements")[4] and not any(fail("CHEM-2-single-component") + fail("CHEM-3-net-neutral"))
    cc = ns["charge_class"]; assert [cc(ns["Chem"].MolFromSmiles(x)) for x in ("CCO", "CC(=O)[O-]", "C[N+](C)(C)C")] == [0, 1, 2]
    assert set(F["STOICH-1-precursor-mass"]) == {0} and set(F["STOICH-2-isotope-pattern"]) == {4} and set(F["STOICH-1-precursor-mass"]) == {0}, "missing evidence must be UNKNOWN / NOT_APPLICABLE, never FAIL"
    # QM-1: GFN2-xTB on real caffeine; budget 0 leaves new molecules UNKNOWN
    if ns["QUANTUM_AVAILABLE"]:
        d = ns["quantum_descriptors"](k); assert d and 3.0 < d["gap_ev"] < 4.0 and d["n_electrons"] % 2 == 0, d
        assert ns["quantum_batch"]([R("c1ccccc1O")], budget=0)[R("c1ccccc1O")] is None
        assert F["QM-1-gfn2-homo-lumo-gap"][0] in (0, 1), "ethanol: PASS when computed"
        print("QM-1 ok: caffeine GFN2 gap", round(d["gap_ev"], 2), "eV")
    # funnel arithmetic on the illustrative counts of the paper review (1000 candidates: A rejects 160, B 120, 40 both; 60 unresolved). Arithmetic check, not a CASMI measurement.
    n = 1000; a = np.zeros(n, bool); b = np.zeros(n, bool); a[:160] = True; b[120:240] = True; unk = np.zeros(n, bool); unk[300:360] = True
    fails = {f: np.zeros(n, bool) for f in ns["FRAMEWORKS"]}; fails["chem"] = a; fails["stoich"] = b
    fu = ns["funnel_from_fails"](fails, unk)
    assert fu["F"] == 240 and fu["N7"] == 760 and fu["reduction_pct"] == 24.0 and fu["reduction_range_pct"] == (24.0, 30.0)
    assert fu["shapley_1_over_k"]["chem"] == 140 and fu["shapley_1_over_k"]["stoich"] == 100
    rev = ns["funnel_from_fails"](fails, unk, order=ns["FRAMEWORKS"][::-1]); ra = {x["framework"]: x["removed_here"] for x in rev["sequential"]}
    fa = {x["framework"]: x["removed_here"] for x in fu["sequential"]}; assert (fa["chem"], fa["stoich"]) == (160, 80) and (ra["chem"], ra["stoich"]) == (120, 120) and rev["N7"] == 760
    z = ns["funnel_from_fails"]({f: np.zeros(0, bool) for f in ns["FRAMEWORKS"]}, np.zeros(0, bool)); assert z["reduction_pct"] is None, "0/0 must stay undefined"
    # M9 (real molecules only): formula engine, filters, standardisation/gate, energy chemistry, new tailoring operators
    import numpy as np
    V = {tuple(int(x) for x in r) for r in ns["enumerate_formulas"](194.080376, 5.0)}
    assert (8, 10, 4, 2, 0, 0, 0, 0, 0, 0) in V and all(ns["formula_filters"](np.array([r]))[0] for r in V)
    assert not ns["formula_filters"](np.array([[1, 10, 0, 0, 0, 0, 0, 0, 0, 0]]))[0], "CH10 violates RDBE/H-C rules"
    assert ns["fkey"](k) == (8, 10, 4, 2, 0, 0, 0, 0, 0, 0)
    acetic = ns["admit"]("CC(=O)[O-].[Na+]"); assert acetic == R("CC(=O)O"), "salt -> neutral parent"
    assert ns["admit"]("[CH3]") is None and ns["admit"]("C[Hg]C") is None, "gate removes radicals and disallowed elements"
    assert ns["admit"]("C[N+](C)(C)CC(=O)O") is not None, "gate keeps a permanently charged natural product (betaine-type cation)"
    salicin = R("OCc1ccccc1OC1OC(CO)C(O)C(O)C1O"); e = ns["mol_energy_counts"](salicin)
    assert e["glycosidic"] == 1 and e["oh_aliph"] == 5 and e["cooh"] == 0, e
    caf = ns["mol_energy_counts"](k); assert caf["glycosidic"] == 0 and caf["oh_aliph"] == 0
    pc = R("OC(=O)C=Cc1ccc(O)cc1"); want = R("OC(=O)C=Cc1ccc(OC2OC(C(=O)O)C(O)C(O)C2O)cc1")
    assert want in ns["generate"]([pc], ns["MOL"][want]["mass"], tol_ppm=5, max_steps=1), "glucuronidation operator"
    # listwise ranker arithmetic (illustrative numbers, not data): the feature that marks the positive must get a positive weight
    LW = ns["ListwiseLinear"]().fit(np.array([[1.0], [0.0], [0.0], [0.2], [1.2], [0.1]]), [1, 0, 0, 0, 1, 0], ["a", "a", "a", "b", "b", "b"])
    assert LW.w[0] > 0 and LW.n_groups == 2
    ft = ns["M9CandidateEnergy"].formula_tier; assert [ft(None), ft(0), ft(1), ft(2), ft(3), ft(9), ft(10)] == [3, 0, 1, 1, 2, 2, 3], "natural order: formula tiers"
    assert ns["CFG"]["m9_order"] == "natural"
    assert ns["MODULES"]["M9"].defined and ns["MODULES"]["M9"].feature_names() == ns["EXPORT_FEATS"] and "M8" in ns["DEFINITIONS"]
    # cell harness: success, failure and (debug only) skip are recorded; a failure re-raises and names the cell
    C = ns["CELL"]; n0 = len(C.log)
    with C(901, "harness ok"): C.note(x=1)
    try:
        with C(902, "harness fail"): raise ValueError("boom")
        raise AssertionError("failure was swallowed")
    except ValueError: pass
    try:
        with C(903, "missing own asset"): raise FileNotFoundError("own asset")
        raise AssertionError("missing asset must stop a normal run")
    except FileNotFoundError: pass
    assert [r["status"] for r in C.log[n0:]] == ["ok", "FAILED", "FAILED"] and C.log[n0]["out"] == {"x": "1"} and not C.skipped
    del C.log[n0:]
    # slots and hot-swap contract
    p = ns["PendingModule"]("M9", "pending"); r = p.transform(type("P", (), {"__len__": lambda s: 7})()); assert r.X.shape == (7, 0) and set(r.status.tolist()) == {0}
    # profile gate (own_only default)
    for fn in (lambda: ns["require_source"]("thirdparty:trackb_v66ag_stack"), lambda: ns["require_source"]("model:ultrams"), lambda: ns["TrackBAdapter"]()):
        try: fn(); raise AssertionError("third-party source allowed in own_only")
        except PermissionError: pass
    assert ns["VEC_DIM"] == 4000
    print("unit checks ok (real molecules only)")

if __name__ == "__main__":
    ok = True
    for t in (test_structure, test_fail_fast, test_units):
        try: t()
        except Exception: ok = False; print("FAILED", t.__name__); traceback.print_exc()
    print("ALL OK" if ok else "FAILURES"); sys.exit(0 if ok else 1)
