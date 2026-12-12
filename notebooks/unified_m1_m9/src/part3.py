# Cells 30-45: M7 (generative engine), M8 (SNAS) and M9 (top-100 candidate construction + energy chemistry)
CELLS = []
def md(s): CELLS.append(("markdown", s.strip("\n")))
def code(s): CELLS.append(("code", s.strip("\n")))

# =============================================================== M7 (30-37)
md(r"""
## M7 Generative Chemical Space Engine (cells 30-37)
**Constraint-driven molecular discovery**: generate candidate graphs inside a declared domain and reduce that domain with seven frameworks.
Every concrete test has **one rule ID in exactly one framework**, so no test is counted twice (the frameworks overlap conceptually; the rules do not).

| # | Framework | Rules here (hard = may remove a candidate) |
|---|---|---|
| 1 | chemical | CHEM-1 sanitisation/valence (hard), CHEM-2 one component (soft: a salt is a representation), CHEM-3 net charge (soft; a permanent charge such as quaternary N or flavylium is UNKNOWN), CHEM-4 elements (hard; allowed = base set plus every element of a visible training identity) |
| 2 | physical | PHYS-1 3D embeddable (hard, failure = UNKNOWN), PHYS-2 adduct/protonation plausibility (soft) |
| 3 | quantum-mechanical | QM-1 GFN2-xTB HOMO-LUMO gap below `qm_min_gap_ev` (soft); no tblite, over budget, no embedding or no SCF convergence = UNKNOWN |
| 4 | electronic-structure | EL-1 no unpaired electrons in a neutral parent (hard) |
| 5 | stoichiometric | STOICH-1 neutral mass within `ppm_hard` of the query (hard), STOICH-2 isotope pattern (NOT_APPLICABLE: no MS1 in the data) |
| 6 | stability/energy | STAB-1 strained small-ring load (soft) |
| 7 | spectral consistency | SPEC-1 fragment explanation, SPEC-2 neutral-loss support (soft: incomplete fragmentation must never become FAIL) |

Statuses: `HARD_PASS`, `HARD_FAIL`, `SOFT_PENALTY`, `UNKNOWN`, `NOT_APPLICABLE`. Only an applicable hard `HARD_FAIL` removes a candidate.
Biosynthetic/taxonomic plausibility stays in M3 (not repeated here, to avoid double counting).

**Reduction measurement (cell 37).** One population at a time: N0 = its unique (query, structure) pairs; Nj = N(j-1) ∩ Cj in a fixed order.
Reported: per-framework FAIL counts, sequential Nj with conditional survival Nj/N(j-1) (undefined when the denominator is 0), union F = N0 - N7,
unresolved U (no FAIL but an applicable hard rule UNKNOWN), reduction R = 100(1 - N7/N0)% and the deterministic range [F/N0, (F+U)/N0]
(not a confidence interval), order dependence of marginal attribution, and the symmetric 1/k (Shapley) attribution of the union.
Populations are never mixed: retrieved catalogue lists and generated candidates are reported separately, with truth retention where truth is known.
""")
code(r"""
# Cell 31: rule registry (one rule ID -> one framework) and evaluation
def formula_counts_raw(key): return {e: int(n or 1) for e, n in re.findall(r"([A-Z][a-z]?)(\d*)", MOL[key]["formula"])}
FRAMEWORKS = ("chem", "phys", "quantum", "electronic", "stoich", "stability", "spectral")
M7_RULES: Dict[str, dict] = {}
def rule(rule_id, framework, hard):
    assert framework in FRAMEWORKS
    def deco(fn):
        assert rule_id not in M7_RULES, "duplicate rule id"; M7_RULES[rule_id] = dict(framework=framework, hard=hard, fn=fn); return fn
    return deco
def col(res, name):
    return res.X[:, res.names.index(name)].toarray().ravel() if res is not None and name in res.names else None
def const(P, st, pen=0.0): return np.full(P, int(st), np.int8), np.full(P, pen, np.float32)
def evaluate_rules(pairs, upstream):
    ids = list(M7_RULES); S, Pn = [], []
    for rid in ids:
        st, pen = M7_RULES[rid]["fn"](pairs, upstream or {})
        if not M7_RULES[rid]["hard"]: assert not (st == int(Status.HARD_FAIL)).any(), f"soft rule {rid} returned HARD_FAIL"
        S.append(st); Pn.append(pen)
    return ids, np.stack(S), np.stack(Pn)
ALLOWED_ELEMENTS = {"C", "H", "N", "O", "P", "S", "F", "Cl", "Br", "I", "Se", "B", "Si"}
if DATA:                                   # data-driven: every element of a visible training identity (never a dev truth) is allowed (e.g. As in arsenosugars)
    for _k in dict.fromkeys(LIB.keys[exclusion_mask(DEV_KEYS)].tolist()): ALLOWED_ELEMENTS |= set(formula_counts_raw(_k))
    print("allowed elements:", sorted(ALLOWED_ELEMENTS))
_UNCH31 = rdMolStandardize.Uncharger()
def charge_class(m):
    # 0 neutral; 1 charged but neutralisable (a representation: carboxylate, protonated amine); 2 permanently charged (quaternary N, flavylium)
    if sum(a.GetFormalCharge() for a in m.GetAtoms()) == 0: return 0
    try: u = _UNCH31.uncharge(Chem.Mol(m))
    except Exception: return 2
    return 1 if sum(a.GetFormalCharge() for a in u.GetAtoms()) == 0 else 2
""")
code(r"""
# Cell 32: chemical and electronic-structure rules (hard)
def _per_mol(pairs, test):
    st = np.array([int(Status.HARD_FAIL) if test(MOL[k]["mol"]) else int(Status.HARD_PASS) for k in pairs.mol_key], np.int8); return st, np.zeros(len(st), np.float32)
def _sanitize_fails(m):
    try: Chem.SanitizeMol(Chem.Mol(m)); return False
    except Exception: return True
rule("CHEM-1-sanitize-valence", "chem", True)(lambda p, u: _per_mol(p, _sanitize_fails))
@rule("CHEM-2-single-component", "chem", False)
def _chem2(pairs, up):
    # soft: a salt or solvate is a representation of the measured parent, not an impossible molecule (real data contains such truths)
    n = np.array([len(Chem.GetMolFrags(MOL[k]["mol"])) for k in pairs.mol_key])
    return np.where(n > 1, int(Status.SOFT_PENALTY), int(Status.HARD_PASS)).astype(np.int8), (n > 1).astype(np.float32) * 0.5
@rule("CHEM-3-net-neutral", "chem", False)
def _chem3(pairs, up):
    # soft: neutralisable charge = representation (SOFT_PENALTY); permanent charge (quaternary N, flavylium) is real chemistry (UNKNOWN)
    c = np.array([charge_class(MOL[k]["mol"]) for k in pairs.mol_key])
    st = np.select([c == 0, c == 1], [int(Status.HARD_PASS), int(Status.SOFT_PENALTY)], int(Status.UNKNOWN)).astype(np.int8)
    return st, (c == 1).astype(np.float32) * 0.5
rule("CHEM-4-allowed-elements", "chem", True)(lambda p, u: _per_mol(p, lambda m: any(a.GetSymbol() not in ALLOWED_ELEMENTS for a in m.GetAtoms())))
rule("EL-1-no-unpaired-electrons", "electronic", True)(lambda p, u: _per_mol(p, lambda m: Descriptors.NumRadicalElectrons(m) > 0))
""")
code(r"""
# Cell 33: physical, quantum-mechanical and stability rules
@rule("PHYS-1-3d-embeddable", "phys", True)
def _phys1(pairs, up):
    r = up.get("M6")
    if r is None: return const(len(pairs), Status.UNKNOWN)
    ok = col(r, "conf_ok"); return np.where(ok > 0, int(Status.HARD_PASS), int(Status.UNKNOWN)).astype(np.int8), np.zeros(len(pairs), np.float32)   # an embedding failure is UNKNOWN, never FAIL
@rule("PHYS-2-adduct-protonation", "phys", False)
def _phys2(pairs, up):
    r = up.get("M6")
    if r is None: return const(len(pairs), Status.UNKNOWN)
    ok = col(r, "adduct_ok"); return np.where(ok > 0, int(Status.HARD_PASS), int(Status.SOFT_PENALTY)).astype(np.int8), (ok == 0).astype(np.float32)
@rule("QM-1-gfn2-homo-lumo-gap", "quantum", False)
def _qm1(pairs, up):
    # soft: a near-degenerate frontier gap is unusual for a stable closed-shell neutral parent, but not proof of impossibility
    q = quantum_batch(pairs.mol_key.tolist()); st = np.zeros(len(pairs), np.int8); pen = np.zeros(len(pairs), np.float32)
    for i, k in enumerate(pairs.mol_key):
        d = q.get(k)
        if d is None or d.get("gap_ev") is None: continue
        if d["gap_ev"] < CFG["qm_min_gap_ev"]: st[i] = Status.SOFT_PENALTY; pen[i] = 1.0 - d["gap_ev"] / CFG["qm_min_gap_ev"]
        else: st[i] = Status.HARD_PASS
    return st, pen
_SMALL_RING = Chem.MolFromSmarts("[r3,r4]")
@rule("STAB-1-small-ring-strain", "stability", False)
def _stab1(pairs, up):
    n = np.array([len(MOL[k]["mol"].GetSubstructMatches(_SMALL_RING)) for k in pairs.mol_key])
    return np.where(n > 4, int(Status.SOFT_PENALTY), int(Status.HARD_PASS)).astype(np.int8), np.minimum(n / 8.0, 1.0).astype(np.float32) * (n > 4)
""")
code(r"""
# Cell 34: stoichiometric and spectral-consistency rules
@rule("STOICH-1-precursor-mass", "stoich", True)
def _st1(pairs, up):
    e = col(up.get("M1"), "abs_ppm")
    if e is None: return const(len(pairs), Status.UNKNOWN)
    return np.where(e > CFG["ppm_hard"], int(Status.HARD_FAIL), int(Status.HARD_PASS)).astype(np.int8), np.zeros(len(pairs), np.float32)
rule("STOICH-2-isotope-pattern", "stoich", True)(lambda p, u: const(len(p), Status.NOT_APPLICABLE))   # no MS1 isotope pattern in the competition data
@rule("SPEC-1-fragment-explanation", "spectral", False)
def _sp1(pairs, up):
    r = up.get("M5")
    if r is None: return const(len(pairs), Status.UNKNOWN)
    st = r.status.copy(); st[st == int(Status.HARD_FAIL)] = int(Status.SOFT_PENALTY); return st, r.penalty.copy()
@rule("SPEC-2-neutral-loss-support", "spectral", False)
def _sp2(pairs, up):
    u = col(up.get("M5"), "loss_unsupported")
    if u is None: return const(len(pairs), Status.UNKNOWN)
    return np.where(u >= 2, int(Status.SOFT_PENALTY), np.where(col(up["M5"], "loss_observed") > 0, int(Status.HARD_PASS), int(Status.UNKNOWN))).astype(np.int8), np.minimum(u / 3.0, 1.0).astype(np.float32)
""")
code(r"""
# Cell 35: generation operators (biochemical tailoring as reaction SMARTS)
OPS = {
 "hydroxylation_aromatic": "[cH:1]>>[c:1]O",
 "hydroxylation_aliphatic": "[CX4;H2,H3:1]>>[C:1]O",
 "O_methylation": "[OX2H:1]>>[O:1]C",
 "N_methylation": "[NX3;H2,H1;!$(NC=O):1]>>[N:1]C",
 "O_acetylation": "[OX2H:1]>>[O:1]C(C)=O",
 "O_glucosylation": "[OX2H:1]>>[O:1]C1OC(CO)C(O)C(O)C1O",
 "O_demethylation": "[OX2:1][CH3]>>[OH:1]",
 "deacetylation": "[OX2:1]C(C)=O>>[OH:1]",
 # added for M9 channel D (alcohol/phenol OH only for conjugations; acyl conjugates are left to the catalogue)
 "O_glucuronidation": "[OX2H;!$(OC=O):1]>>[O:1]C1OC(C(=O)O)C(O)C(O)C1O",
 "O_sulfation": "[OX2H;!$(OC=O):1]>>[O:1]S(=O)(=O)O",
 "O_rhamnosylation": "[OX2H;!$(OC=O):1]>>[O:1]C1OC(C)C(O)C(O)C1O",
 "O_pentosylation": "[OX2H;!$(OC=O):1]>>[O:1]C1OCC(O)C(O)C1O",
 "O_malonylation": "[OX2H;!$(OC=O):1]>>[O:1]C(=O)CC(=O)O",
 "C_prenylation_aromatic": "[cH:1]>>[c:1]CC=C(C)C",
 "alkene_reduction": "[C;!a:1]=[C;!a:2]>>[C:1][C:2]",
 "dehydrogenation": "[CX4;H1,H2:1]-[CX4;H1,H2:2]>>[C:1]=[C:2]",
}
_RXN = {k: AllChem.ReactionFromSmarts(v) for k, v in OPS.items()}
GENERATED: Dict[str, Tuple[str, tuple]] = {}            # key -> (seed key, operator chain)

def apply_ops_mol(mol):
    out = []
    for name, rxn in _RXN.items():
        seen = set()
        for prods in rxn.RunReactants((mol,)):
            try:
                p = prods[0]; Chem.SanitizeMol(p); s = Chem.MolToSmiles(p)
            except Exception: continue
            if s in seen: continue
            seen.add(s); out.append((name, s, p))
    return out
def apply_ops(key): return [(n, s) for n, s, _ in apply_ops_mol(MOL[key]["mol"])]
""")
code(r"""
# Cell 36: generate-and-filter loop under a mass constraint (budgeted, deterministic)
def generate(seed_keys, target_mass, tol_ppm=None, max_steps=2, max_frontier=300):
    # cheap exact-mass check first; only products inside the window get a metric identity (tautomer canonicalisation is the expensive step).
    # The frontier keeps the products closest in mass to the target (deterministic tie-break on SMILES).
    tol = CFG["ppm_hard"] if tol_ppm is None else tol_ppm; seeds = sorted(set(seed_keys))
    frontier = [(MOL[k]["mol"], k, ()) for k in seeds]; seen = {MOL[k]["smiles"] for k in seeds}; hits = []
    for _ in range(max_steps):
        nxt = []
        for mol, root, chain in frontier:
            for op, smi, pm in apply_ops_mol(mol):
                if smi in seen: continue
                seen.add(smi); mass = Descriptors.ExactMolWt(pm); ch = chain + (op,)
                if abs(ppm(mass, target_mass)) <= tol:
                    nk = register_molecule(smi)
                    if nk is not None and nk not in seeds: hits.append(nk); GENERATED.setdefault(nk, (root, ch))
                nxt.append((abs(mass - target_mass), smi, pm, root, ch))
        nxt.sort(key=lambda x: (x[0], x[1])); frontier = [(pm, root, ch) for _, _, pm, root, ch in nxt[:max_frontier]]
    return sorted(set(hits))

def expand_pairs(pairs, upstream_m1=None, n_seeds=3, max_new=10):
    # add generated candidates to every list (label from truth_key when known)
    rows = []
    for sid in pairs.spectra():
        ix = np.where(pairs.spec_id == sid)[0]; rec = SPECTRA[sid]; tm = neutral_mass(rec.precursor_mz, rec.adduct)
        have = set(pairs.mol_key[ix].tolist())
        seeds = sorted(have, key=lambda k: abs(MOL[k]["mass"] - tm))[:n_seeds]
        new = [k for k in generate(seeds, tm) if k not in have][:max_new]
        truth = pairs.truth_key[ix[0]] if pairs.truth_key is not None else None
        rows += [(sid, k, int(k == truth) if truth is not None else 0, truth) for k in new]
    if not rows: return pairs
    df = pd.DataFrame(rows, columns=["spec_id", "mol_key", "label", "truth_key"])
    cat = lambda a, b: np.concatenate([a, b.astype(object)])
    out = PairTable(cat(pairs.spec_id, df.spec_id.values), cat(pairs.mol_key, df.mol_key.values),
                    np.concatenate([pairs.label, df.label.values]) if pairs.label is not None else None,
                    cat(pairs.truth_key, df.truth_key.values) if pairs.truth_key is not None else None)
    o = np.argsort(out.spec_id.astype(str), kind="stable"); return out.take(o)
""")
code(r"""
# Cell 37: M7 module, seven-framework reduction funnel, self-test and generator check
class M7Constraints(Module):
    name = "M7"
    def feature_names(self): return [f"fw_{f}_pen" for f in FRAMEWORKS] + ["n_hard_fail_rules", "n_soft_rules", "n_unknown_hard", "generated", "n_stereo_unspec"]
    def transform(self, pairs, upstream=None):
        ids, S, Pn = evaluate_rules(pairs, upstream); hard = np.array([M7_RULES[r]["hard"] for r in ids])
        fw = np.array([M7_RULES[r]["framework"] for r in ids]); pen = np.stack([Pn[fw == f].max(0) if (fw == f).any() else np.zeros(len(pairs)) for f in FRAMEWORKS])
        stereo = np.array([len(Chem.FindMolChiralCenters(MOL[k]["mol"], includeUnassigned=True, useLegacyImplementation=False)) for k in pairs.mol_key], np.float32)
        gen = np.array([k in GENERATED for k in pairs.mol_key], np.float32)
        F = np.column_stack([pen.T, (S == Status.HARD_FAIL).sum(0), (S == Status.SOFT_PENALTY).sum(0), ((S == Status.UNKNOWN) & hard[:, None]).sum(0), gen, stereo])
        return make_result(self.name, F, self.feature_names(), combine_status(S), Pn.max(0), real_assets=True)
register(M7Constraints())

def funnel_from_fails(fail, unknown, order=FRAMEWORKS):
    # fail: {framework: bool[P]} (any hard rule of that framework FAILs); unknown: bool[P] (an applicable hard rule is UNKNOWN). Pure arithmetic.
    P = len(unknown); anyf = np.zeros(P, bool); alive = np.ones(P, bool); seq = []
    for f in order: anyf |= fail[f]
    for f in order:
        prev = int(alive.sum()); alive &= ~fail[f]; now = int(alive.sum())
        seq.append(dict(framework=f, removed_here=prev - now, N=now, conditional_survival=(now / prev if prev else None)))
    k = sum(fail[f].astype(int) for f in order); F = int(anyf.sum()); U = int((~anyf & unknown).sum())
    return dict(N0=P, N7=P - F, F=F, U=U, reduction_pct=(100 * F / P if P else None),
                reduction_range_pct=((100 * F / P, 100 * (F + U) / P) if P else None), excluded_abs=F,
                marginal_fail={f: int(fail[f].sum()) for f in order}, sequential=seq,
                shapley_1_over_k={f: float((fail[f] / np.maximum(k, 1)).sum()) for f in order})

def funnel(pairs, upstream, label):
    ids, S, _ = evaluate_rules(pairs, upstream); hard = [M7_RULES[r]["hard"] for r in ids]
    fail = {f: np.zeros(len(pairs), bool) for f in FRAMEWORKS}; unk = np.zeros(len(pairs), bool)
    for r, h, st in zip(ids, hard, S):
        if not h: continue
        fail[M7_RULES[r]["framework"]] |= st == int(Status.HARD_FAIL); unk |= st == int(Status.UNKNOWN)
    out = funnel_from_fails(fail, unk); rev = funnel_from_fails(fail, unk, order=FRAMEWORKS[::-1])
    assert rev["N7"] == out["N7"], "the union cannot depend on order"
    out.update(population=label, unique_structures=len(set(pairs.mol_key.tolist())), queries=len(set(pairs.spec_id.tolist())),
               order_dependence={f"{a['framework']}": (a["removed_here"], b["removed_here"]) for a in out["sequential"] for b in rev["sequential"] if a["framework"] == b["framework"]})
    if pairs.label is not None and pairs.label.sum():
        t = pairs.label == 1; anyf = np.zeros(len(pairs), bool)
        for f in FRAMEWORKS: anyf |= fail[f]
        out["truth_pairs"] = int(t.sum()); out["truth_retained"] = int((t & ~anyf).sum())
    return out

def upstream_for(pairs, fit_pairs=None):
    up = {}
    for n in ("M1", "M3", "M5", "M6"):
        m = copy.deepcopy(MODULES[n]); m = m.fit(fit_pairs) if fit_pairs is not None else m; up[n] = m.transform(pairs)
    return up

M7_FUNNEL = {}
if DATA:
    up = upstream_for(SPLIT[1], SPLIT[0]); rep, r = run_selftest(MODULES["M7"], *SPLIT, upstream=up)
    # population A: retrieved catalogue lists of the held-out queries (truth known)
    M7_FUNNEL["retrieved"] = funnel(SPLIT[1], up, "retrieved catalogue candidates (held-out dev queries)")
    # population B: ONLY the newly generated structures for a subset of held-out queries (never mixed with A)
    qs = SPLIT[1].spectra()[: CFG.get("m7_funnel_queries", 200)]; sub = SPLIT[1].take(np.where(np.isin(SPLIT[1].spec_id, qs))[0])
    orig = set(zip(sub.spec_id.tolist(), sub.mol_key.tolist())); ex = expand_pairs(sub)
    gi = np.array([(s_, k_) not in orig for s_, k_ in zip(ex.spec_id.tolist(), ex.mol_key.tolist())])
    if gi.any():
        gp = ex.take(np.where(gi)[0]); M7_FUNNEL["generated"] = funnel(gp, upstream_for(gp, SPLIT[0]), "generated candidates only")
    for k_, v_ in M7_FUNNEL.items(): CELL.note(**{f"funnel_{k_}": {x: v_[x] for x in ("N0", "N7", "F", "U", "reduction_pct", "reduction_range_pct", "truth_retained", "truth_pairs") if x in v_}})
    (WORK / "m7_funnel.json").write_text(json.dumps(M7_FUNNEL, indent=1, default=str))
# generator check on real molecules: a methylation of 4-(hydroxymethyl)phenol must be recoverable from its mass
_seed = register_molecule("Oc1ccc(CO)cc1"); _want = register_molecule("COc1ccc(CO)cc1")
assert _want in generate([_seed], MOL[_want]["mass"], tol_ppm=5, max_steps=1) and GENERATED[_want][1] == ("O_methylation",)
""")

# =============================================================== M8 (38-41)
md(r"""
## M8 Analogue support via spectral neighbours (cells 38-41)
Definition from the project monograph (ch. 120 section 4, ch. 122): per query take the top-k **spectral neighbours among the training library**
(cosine on sqrt-intensity fragment + neutral-loss bins; the query is never its own neighbour; held-out identities are masked) and score each candidate by its
structural similarity to those neighbours: `snas_w` (cosine²-weighted mean Tanimoto), `snas_max`, and `snas_rule` (best `s*T` among neighbours whose formula
difference is a mined biotransformation rule, Delta != 0, top-200 rules from library pairs with T >= 0.4; rules are mined with all dev identities excluded).
No licence risk: the source is already in the competition data. Status `UNKNOWN` (evidence only).

**Name confirmed by the owner (8 Dec 2026): M8 = SNAS.** The automatic decision layer (routing/abstention) is a separate policy, not M8. M9 (cell 44) reuses the
same neighbours as candidate channel B.
""")
code(r"""
# Cell 39: PendingModule (slot for modules without assets, e.g. BIO4/BIO5), define_module() hot-swap, formula-difference helpers
DEFINITIONS: Dict[str, dict] = {"M8": dict(class_="M8AnalogSupport", note="owner 2026-12-08: M8 = SNAS (monograph ch.120 section 4)")}
def define_module(name, mod, note=""):
    # contract check + registration for a replacement module (same slot name); used for future backends without touching the integration layer
    assert name in MODULES or name.startswith("BIO"), "unknown slot"; assert mod.name == name, "module name must equal slot name"
    for a in ("fit", "transform", "feature_names", "ablate"): assert callable(getattr(mod, a, None)), f"missing {a}"
    if DATA: run_selftest(mod, *SPLIT)
    MODULES[name] = mod; DEFINITIONS[name] = dict(class_=type(mod).__name__, note=note, time=time.strftime("%Y-%m-%dT%H:%M:%S")); return mod
class PendingModule(Module):
    defined = False
    def __init__(self, name, note): self.name = name; self.note = note
    def feature_names(self): return []
    def transform(self, pairs, upstream=None):
        P = len(pairs); return ModuleResult(self.name, sparse.csr_matrix((P, 0), dtype=np.float32), [], np.zeros(P, np.int8), np.zeros(P, np.float32),
                                            dict(pending=True, note=self.note)).validate(P)
_FORMULA = re.compile(r"([A-Z][a-z]?)(\d*)")
_FC: Dict[str, dict] = {}
def formula_counts(key):
    if key not in _FC: _FC[key] = {e: int(n or 1) for e, n in _FORMULA.findall(MOL[key]["formula"])}
    return _FC[key]
def formula_delta(a, b):
    ca, cb = formula_counts(a), formula_counts(b); return tuple(sorted((e, ca.get(e, 0) - cb.get(e, 0)) for e in set(ca) | set(cb) if ca.get(e, 0) != cb.get(e, 0)))
RULES: set = set()
def mine_rules(n_sample=2000, exclude=frozenset()):
    # library-vs-library neighbours (never dev identities): most frequent non-zero formula differences between related pairs (T >= snas_rule_tani)
    ok = np.where(exclusion_mask(exclude))[0]; Vok = LIB.V[ok]; pos = {int(j): n for n, j in enumerate(ok)}
    rng = np.random.default_rng(SEED); pick = rng.choice(ok, size=min(n_sample, len(ok)), replace=False); cnt = collections.Counter()
    for i in pick:
        sim = Vok @ LIB.V[i].T.toarray().ravel(); sim[pos[int(i)]] = -1; nn = ok[np.argsort(-sim)[: CFG["snas_k"]]]
        T = tanimoto_csr(LIB.B[i], LIB.B[nn])[0]
        for n_, t in zip(nn, T):
            if t >= CFG["snas_rule_tani"] and LIB.keys[n_] != LIB.keys[i]:
                d = formula_delta(LIB.keys[i], LIB.keys[n_])
                if d: cnt[d] += 1
    return {d for d, _ in cnt.most_common(CFG["snas_rule_top"])}, cnt.most_common(8)
""")
code(r"""
# Cell 40: M8 module (SNAS) and rule mining with all dev identities excluded
class M8AnalogSupport(Module):
    name = "M8"; _names = ["snas_w", "snas_max", "snas_rule", "n_neighbours", "top_neighbour_sim"]
    def __init__(self): self.exclude = frozenset()
    def feature_names(self): return self._names
    def fit(self, pairs): self.exclude = exclusion_for(pairs); return self
    def transform(self, pairs, upstream=None):
        F = np.zeros((len(pairs), 5), np.float32); nb = {}
        for i, (sid, key) in enumerate(zip(pairs.spec_id, pairs.mol_key)):
            if sid not in nb: idx, sims = get_neighbours(sid, self.exclude); nb[sid] = (idx, sims, LIB.keys[idx], LIB.B[idx])
            idx, sims, nkeys, nB = nb[sid]
            if not len(idx): continue
            T = tanimoto_csr(fp_counts(key), nB)[0]; w = sims ** 2
            rule = max([float(s * t) for s, t, nk in zip(sims, T, nkeys) if formula_delta(key, nk) in RULES] or [0.0])
            F[i] = [float((w * T).sum() / w.sum()), float(T.max()), rule, len(idx), float(sims[0])]
        return make_result(self.name, F, self._names, real_assets=True)
register(M8AnalogSupport())
_t = time.time(); RULES, _top = mine_rules(exclude=DEV_KEYS); CELL.note(rules_mined=len(RULES), seconds=round(time.time() - _t, 1), most_frequent=_top[:5])
""")
code(r"""
# Cell 41: M8 self-test + leakage guard (neighbours of test queries never contain test identities, nor the query itself)
rep, r = run_selftest(MODULES["M8"], *SPLIT); list_percentile(r, SPLIT[1])
_ex = exclusion_for(SPLIT[0]); _test_truth = set(SPLIT[1].truth_key.tolist())
for _q in SPLIT[1].spectra()[:25]:
    _idx, _ = get_neighbours(_q, _ex); _nk = set(LIB.keys[_idx].tolist()); assert not (_nk & _test_truth), "held-out identity leaked into neighbours"; assert _q not in _nk
CELL.note(neighbour_leakage_check="passed", queries_checked=min(25, len(SPLIT[1].spectra())))
""")

# =============================================================== M9 (42-45)
md(r"""
## M9 Top-100 candidate construction with energy-aware chemistry (cells 42-45)
Owner's definition (8 Dec 2026). Design: `notebooks/unified_m1_m9/TOP100_KANDIDAATCONSTRUCTIE.md`. The ceiling is `MRR@25 = recall(C) x conditional MRR`,
so M9 is a **recall** stage measured by recall@k with the truth **never** forced into the list.

| step | what | where |
|---|---|---|
| 1 | MS2-only molecular formula: enumeration within `ppm_hard` (C,H,N,O,S,P + one halogen type), RDBE/Senior/Kind-Fiehn filters, fragment sub-formula explanation, known-structure count, listwise ranker | cell 43 |
| 2 | channels: **A** catalogue (mass window, formula-ordered), **B** spectral neighbours (SNAS), **C** predicted fingerprint (M4 ridge) over catalogue + visible library, **D** biosynthetic generation (cell 35 operators) from B/C seeds, **E** de-novo (gated; no backend attached = empty, reported) | cell 44 |
| 3 | validity and SMILES gate: largest fragment, uncharge, no isotopes, the hard chemical/electronic rules of M7, export round-trip `metric_identity(export) == metric_key` | cell 44 |
| 4 | quota per channel + listwise pre-ranker to `m9_k` (100); pre-ranker trained on honest lists (each half of the fit queries built with only the other half visible) | cell 44 |
| 4b | **natural logic order within the list** (`m9_order="natural"`): adduct/energy consistency, then formula tier, then evidence decile of the pre-ranker, then parsimony (known before generated, fewer steps), then ppm; `m9_recall.json` reports within-list MRR@25 for the natural and the score order side by side | cell 44 |
| 5 | energy/adduct chemistry (theory chapter `docs/theory_20261208` sections 2-4): centre-of-mass energy `E_com = CE * m_N2 / (m_N2 + m_ion)`, labile bonds x E_com and x precursor survival, water-loss capacity for the dehydrated adducts, acid sites for formate/chloride/[M-H]-, basic N for [M+H]+, O-donors for Na/K | cell 43 |
| 6 | measurement: formula recall@k, recall per channel, unique contribution, union recall, recall@25/50/100/200, list sizes; D1 catalogue as-is and D2 truth removed from catalogue and library | cell 45 |

**Exported fusion features** are provenance-free (formula score/rank and energy chemistry). Channel flags stay inside M9's own pre-ranker, because the
dev lists of cell 5 force the truth in: a "not from the catalogue" flag would mark it (leak). Status: `SOFT_PENALTY` only for a water-loss adduct whose
candidate cannot lose that much water; everything else `UNKNOWN`. Nothing here removes a candidate from the fusion lists.
""")
code(r"""
# Cell 43: M9 part 1 - MS2-only formula engine, listwise linear ranker, energy/adduct chemistry
FORM_ELEMS = ("C", "H", "N", "O", "S", "P", "F", "Cl", "Br", "I")
ELEM_MASS = dict(C=12.0, H=1.00782503223, N=14.00307400443, O=15.99491461957, S=31.9720711744, P=30.97376199842,
                 F=18.99840316273, Cl=34.968852682, Br=78.9183376, I=126.9044719)
_EM = np.array([ELEM_MASS[e] for e in FORM_ELEMS]); _HSLACK = np.array([0, 1, 0, 0, 0, 0, 0, 0, 0, 0], np.int16)
CFG.update(m9_k=100, m9_top_formulas=10, m9_quota=dict(A=30, B=15, C=25, D=15, E=0), m9_gen_seeds=4, m9_gen_frontier=60,
           m9_fit_queries=int(os.environ.get("CASMI_M9_FIT_QUERIES", 150)), m9_eval_queries=int(os.environ.get("CASMI_M9_EVAL_QUERIES", 300)),
           m9_order="natural",                                                  # order of the M9 list: "natural" (natural_key) or "score" (pre-ranker)
           m9_window_cap=1500, m9_frag_peaks=12, m9_frag_abs_da=0.003, n2_mass=28.006148,
           m9_bounds=dict(C=80, N=12, O=30, S=4, P=3, F=6, Cl=4, Br=3, I=2))      # defaults; fit() replaces them by the visible library's maxima + margin

def fkey(key):
    c = formula_counts(key)
    return None if set(c) - set(FORM_ELEMS) else tuple(int(c.get(e, 0)) for e in FORM_ELEMS)
def formula_str(v): return "".join(f"{e}{'' if n == 1 else n}" for e, n in zip(FORM_ELEMS, v) if n)
def rdbe(V):
    V = np.asarray(V, float); return V[:, 0] - (V[:, 1] + V[:, 6:].sum(1)) / 2.0 + (V[:, 2] + V[:, 5]) / 2.0 + 1.0

_GRID: Dict[tuple, tuple] = {}
def _hetero_grid(bounds):
    ck = tuple(sorted(bounds.items()))
    if ck not in _GRID:
        nosp = np.array(np.meshgrid(*[np.arange(bounds[e] + 1) for e in ("N", "O", "S", "P")], indexing="ij")).reshape(4, -1).T
        hal = [np.zeros(4, int)] + [np.eye(4, dtype=int)[j] * n for j, e in enumerate(("F", "Cl", "Br", "I")) for n in range(1, bounds[e] + 1)]
        hal = np.array(hal); G = np.concatenate([np.repeat(nosp, len(hal), 0), np.tile(hal, (len(nosp), 1))], 1).astype(np.int16)   # N O S P F Cl Br I
        _GRID[ck] = (G, G @ _EM[2:])
    return _GRID[ck]

def formula_filters(V, golden=True, integer_rdbe=True):
    V = np.asarray(V); C, H, N, O, S, P, F, Cl, Br, I = V.T.astype(float); R = rdbe(V)
    ok = R >= (0 if integer_rdbe else -0.5)
    if integer_rdbe: ok &= np.abs(R - np.round(R)) < 1e-6
    atoms = V.sum(1); ok &= (4 * C + H + 3 * N + 2 * O + 2 * S + 3 * P + F + Cl + Br + I) >= 2 * (atoms - 1)          # Senior
    if golden:                                                                                                     # Kind & Fiehn ratios (no isotope rule: no MS1)
        Cs = np.maximum(C, 1); ok &= (C >= 1) & (H / Cs <= 3.1) & (N / Cs <= 1.3) & (O / Cs <= 1.2) & (P / Cs <= 0.3) & (S / Cs <= 0.8)
        ok &= (F / Cs <= 6) & (Cl / Cs <= 0.8) & (Br / Cs <= 0.8) & (I / Cs <= 0.8)
    return ok

def enumerate_formulas(nm, tol_ppm, bounds=None, abs_da=0.0, golden=True, integer_rdbe=True):
    bounds = bounds or CFG["m9_bounds"]; G, m = _hetero_grid(bounds); tol = max(nm * tol_ppm * 1e-6, abs_da)
    keep = m <= nm + tol; G, m = G[keep], m[keep]; out = []
    for c in range(1 if golden else 0, bounds["C"] + 1):
        r = nm - m - 12.0 * c
        if not (r >= -tol).any(): break
        h = np.rint(r / ELEM_MASS["H"]); ok = (h >= 0) & (np.abs(r - h * ELEM_MASS["H"]) <= tol)
        if ok.any(): out.append(np.column_stack([np.full(int(ok.sum()), c, np.int16), h[ok].astype(np.int16), G[ok]]))
    if not out: return np.zeros((0, 10), np.int16)
    V = np.concatenate(out); return V[formula_filters(V, golden, integer_rdbe)]

_FRAGF: Dict[tuple, np.ndarray] = {}
def frag_formulas(neutral_eq_mass, bounds):
    ck = (round(neutral_eq_mass, 3), tuple(sorted(bounds.items())))
    if ck not in _FRAGF: _FRAGF[ck] = enumerate_formulas(neutral_eq_mass, CFG["frag_ppm"], bounds, abs_da=CFG["m9_frag_abs_da"], golden=False, integer_rdbe=False)
    return _FRAGF[ck]

WATER_REQ = {"[M-H2O+H]+": 1, "[M-2H2O+H]+": 2, "[M-H2O-H]-": 1}
FORM_FEATS = ["abs_ppm", "rdbe", "h_c", "het_c", "n_halogen", "has_s_or_p", "frag_expl_int", "frag_expl_n", "o_minus_water_req"]
_FT: Dict[tuple, tuple] = {}
def formula_table(qid, bounds):
    # candidate formulas of one query + features that need no catalogue (cached: independent of folds and exclusions)
    ck = (qid, tuple(sorted(bounds.items())))
    if ck in _FT: return _FT[ck]
    rec = SPECTRA[qid]; nm = neutral_mass(rec.precursor_mz, rec.adduct); pol = polarity(rec.adduct)
    V = enumerate_formulas(nm, CFG["ppm_hard"], bounds)
    if not len(V): _FT[ck] = (V, np.zeros((0, len(FORM_FEATS)), np.float32)); return _FT[ck]
    mz, it = preprocess(rec); s = mz < rec.precursor_mz - 1.5; mz, it = mz[s], it[s]; top = np.argsort(-it, kind="stable")[: CFG["m9_frag_peaks"]]
    offs = [PROTON if pol > 0 else -PROTON] + ([ADDUCTS[rec.adduct][0]] if rec.adduct in ("[M+Na]+", "[M+K]+", "[M+Cl]-") else [])
    expl = np.zeros(len(V)); nexp = np.zeros(len(V)); tot = float(it[top].sum()) + 1e-9
    for j in top:
        hit = np.zeros(len(V), bool)
        for o in offs:
            Fv = frag_formulas(float(mz[j] - o), bounds) if mz[j] - o > 2.0 else np.zeros((0, 10), np.int16)
            for a in range(0, len(V), 256) if len(Fv) else ():
                hit[a:a + 256] |= (Fv[None, :, :] <= (V[a:a + 256, None, :] + _HSLACK)).all(-1).any(1)
        expl += hit * it[j]; nexp += hit
    Vf = V.astype(float); Cs = np.maximum(Vf[:, 0], 1)
    F = np.column_stack([np.abs(1e6 * ((Vf @ _EM) - nm) / nm), rdbe(V), Vf[:, 1] / Cs, Vf[:, 2:].sum(1) / Cs, Vf[:, 6:].sum(1), (Vf[:, 4] + Vf[:, 5] > 0),
                         expl / tot, nexp, Vf[:, 3] - WATER_REQ.get(rec.adduct, 0)]).astype(np.float32)
    _FT[ck] = (V, F); return _FT[ck]

class ListwiseLinear:
    # ListNet-style softmax cross-entropy per query on a linear score; deterministic full-batch gradient descent, no extra dependency
    def __init__(self, l2=1e-3, iters=400, lr=0.3): self.l2, self.iters, self.lr = l2, iters, lr; self.w = None
    def fit(self, X, y, groups):
        X = np.asarray(X, float); y = np.asarray(y, float); _, gi = np.unique(np.asarray(groups, object).astype(str), return_inverse=True)
        pos = np.bincount(gi, y)[gi] > 0; X, y = X[pos], y[pos]; _, gi = np.unique(gi[pos], return_inverse=True)
        self.mu = X.mean(0) if len(X) else 0.0; self.sd = X.std(0) if len(X) else 1.0
        if len(X): self.sd = np.where(self.sd > 0, self.sd, 1.0)
        self.w = np.zeros(X.shape[1]); self.n_groups = int(gi.max() + 1) if len(gi) else 0
        if not self.n_groups: return self
        Z = (X - self.mu) / self.sd; G = self.n_groups; t = y / np.bincount(gi, y, G)[gi]
        for _ in range(self.iters):
            s = Z @ self.w; mx = np.full(G, -np.inf); np.maximum.at(mx, gi, s); e = np.exp(s - mx[gi]); p = e / np.bincount(gi, e, G)[gi]
            self.w -= self.lr * (Z.T @ (p - t) / G + self.l2 * self.w)
        return self
    def score(self, X):
        X = np.asarray(X, float)
        return np.zeros(len(X)) if self.w is None or not self.n_groups else ((X - self.mu) / self.sd) @ self.w

# ---- energy and adduct chemistry (theory chapter sections 2-4): features per (query, candidate)
_E_SMARTS = {n: Chem.MolFromSmarts(s) for n, s in dict(
    oh_aliph="[CX4][OX2H]", cooh="[CX3](=O)[OX2H1]", phenol="c[OX2H]", so3h="[SX4](=O)(=O)[OX2H1]",
    glycosidic="[OX2;R][CX4;R][OX2;!R][#6]", ester="[#6][CX3](=O)[OX2][#6]", sulfate_ester="[#6][OX2][SX4](=O)(=O)",
    phosphate_ester="[#6][OX2][PX4](=O)", carbonyl_o="[OX1]=[#6,#16,#15]", ether_o="[OX2]([#6])[#6]",
    basic_n="[NX3;!$(N-C=[O,S,N]);!$(N-a);!$(N-[SX4]);!$(N#*);!$(N=*)]").items()}
ENERGY_FEATS = ["ce_known", "e_com", "labile", "labile_x_ecom", "labile_x_survival", "dehydratable", "water_deficit", "acid_sites",
                "acid_on_cl_fa", "acid_on_neg_h", "basic_on_pos_h", "o_donor_on_metal", "rot_bonds_per_heavy"]
def query_energy(qid):
    rec = SPECTRA[qid]; ce = [c for c in rec.meta.get("ce", []) if c is not None]
    e_com = float(np.mean(ce)) * CFG["n2_mass"] / (CFG["n2_mass"] + rec.precursor_mz) if ce else 0.0      # singly charged ions
    mz, it = preprocess(rec); j = np.abs(mz - rec.precursor_mz) < 0.02 if len(mz) else np.zeros(0, bool)
    return dict(ce_known=float(bool(ce)), e_com=e_com, survival=float(it[j].max()) if j.any() else 0.0)
_MOL_E: Dict[str, dict] = {}
def mol_energy_counts(key):
    if key not in _MOL_E:
        m = MOL[key]["mol"]; n = {k: len(m.GetSubstructMatches(p)) for k, p in _E_SMARTS.items()}
        n["rot_per_heavy"] = rdMolDescriptors.CalcNumRotatableBonds(m) / max(m.GetNumHeavyAtoms(), 1); _MOL_E[key] = n
    return _MOL_E[key]
def energy_features(qid, key, qe=None):
    qe = qe or query_energy(qid); ad = SPECTRA[qid].adduct; n = mol_energy_counts(key)
    labile = n["glycosidic"] + n["ester"] + n["sulfate_ester"] + n["phosphate_ester"]; dehyd = n["oh_aliph"] + n["cooh"]
    acid = n["cooh"] + n["so3h"] + n["phenol"]
    return [qe["ce_known"], qe["e_com"], labile, labile * qe["e_com"], labile * qe["survival"], dehyd, max(0, WATER_REQ.get(ad, 0) - dehyd), acid,
            acid * (ad in ("[M+Cl]-", "[M+CH2O2-H]-")), acid * (ad == "[M-H]-"), n["basic_n"] * (ad == "[M+H]+"),
            (n["carbonyl_o"] + n["ether_o"]) * (ad in ("[M+Na]+", "[M+K]+")), n["rot_per_heavy"]]
""")
code(r"""
# Cell 44: M9 part 2 - validity/SMILES gate, catalogue, channels A-E, quota + pre-ranker, the M9 module
_UNCHARGER = rdMolStandardize.Uncharger(); _LFC = rdMolStandardize.LargestFragmentChooser()
def standardize_smiles(smiles):
    try:
        m = Chem.MolFromSmiles(smiles)
        if m is None: return None
        m = _UNCHARGER.uncharge(_LFC.choose(m))
        for a in m.GetAtoms(): a.SetIsotope(0)
        return Chem.MolToSmiles(m)
    except Exception: return None
_GATE: Dict[str, bool] = {}
def gate_key(key):
    # the hard chemical + electronic rules of M7, evaluated directly, plus the export round-trip (never submit a SMILES the metric reads as another key)
    if key not in _GATE:
        m = MOL[key]["mol"]
        _GATE[key] = bool(len(Chem.GetMolFrags(m)) == 1 and charge_class(m) != 1 and not _sanitize_fails(m)
                          and all(a.GetSymbol() in ALLOWED_ELEMENTS for a in m.GetAtoms()) and Descriptors.NumRadicalElectrons(m) == 0
                          and (metric_identity(MOL[key]["export_smiles"]) or (None,))[0] == key)
    return _GATE[key]
def admit(smiles):
    s = standardize_smiles(smiles); k = register_molecule(s) if s else None
    return k if k is not None and gate_key(k) else None

class Catalog:
    def __init__(self): self.parts = []
    def add(self, name, path, source):
        require_source(source); df = pd.read_parquet(path)
        if not {"smiles", "mass"} <= set(df.columns): print(f"catalogue {name}: needs columns smiles, mass; has {list(df.columns)[:8]} -> skipped"); return
        df = df[["smiles", "mass"]].dropna().sort_values("mass").reset_index(drop=True)
        self.parts.append((name, df.mass.to_numpy(float), df.smiles.to_numpy(object))); print(f"catalogue {name}: {len(df)} rows")
    def window(self, nm, tol_ppm, cap):
        w = nm * tol_ppm * 1e-6; out = []
        for name, m, s in self.parts:
            lo, hi = np.searchsorted(m, nm - w), np.searchsorted(m, nm + w)
            out += [(name, s[i]) for i in lo + np.argsort(np.abs(m[lo:hi] - nm), kind="stable")[:cap]]
        return out
EXTRA_CATALOGUES = [("*coconut*.parquet", "public:coconut"), ("*lotus*.parquet", "public:lotus"), ("*npatlas*.parquet", "public:npatlas")]
CATALOG = None
def get_catalog():
    global CATALOG
    if CATALOG is None:
        CATALOG = Catalog(); CATALOG.add("competition", _find("training_candidate_catalog.parquet"), "own:competition")
        for pat, src in EXTRA_CATALOGUES:
            p = _find(pat, required=False)
            if p is None: continue
            try: CATALOG.add(src, p, src)
            except PermissionError as e: print("catalogue blocked by profile:", e)
    return CATALOG
_LIB_MASS = None
def lib_mass():
    global _LIB_MASS
    if _LIB_MASS is None: _LIB_MASS = np.array([MOL[k]["mass"] for k in LIB.keys], float)
    return _LIB_MASS
_GEN_CACHE: Dict[tuple, list] = {}
def generate_cached(seeds, nm):
    ck = (tuple(sorted(set(seeds))), round(nm, 4))
    if ck not in _GEN_CACHE: _GEN_CACHE[ck] = generate(list(ck[0]), nm, max_frontier=CFG["m9_gen_frontier"]) if ck[0] else []
    return _GEN_CACHE[ck]
DENOVO_BACKENDS: Dict[str, Callable] = {}       # channel E: formula-conditioned generators (MSNovelist/DiffMS/MADGEN) register here once licensed and attached

M9_CH = ("A", "B", "C", "D", "E"); _RMAX = math.log1p(1000.0)
PRE_FEATS = ["abs_ppm", "formula_score", "formula_rank_log", "in_top_formulas"] + [f"in_{c}" for c in M9_CH] + [f"rank_{c}_log" for c in M9_CH] + \
            ["tani_pred", "nbr_sim", "n_channels", "gen_steps"]
EXPORT_FEATS = ["formula_score", "formula_rank_log", "in_top_formulas"] + ENERGY_FEATS

class M9CandidateEnergy(Module):
    name = "M9"
    def __init__(self):
        self.exclude = frozenset(); self.bounds = dict(CFG["m9_bounds"]); self.fr = ListwiseLinear(); self.pre = None; self.ridge = None; self._ctx = {}; self.fit_report = {}
    def feature_names(self): return EXPORT_FEATS
    # -- pools: catalogue window (A) and the visible training library window, both without `blind` identities
    def _pools(self, qid, blind):
        rec = SPECTRA[qid]; nm = neutral_mass(rec.precursor_mz, rec.adduct); A = []; seen = set()
        for _, s in get_catalog().window(nm, CFG["ppm_hard"], CFG["m9_window_cap"]):
            k = admit(s)
            if k is None or k in seen or k in blind or abs(ppm(MOL[k]["mass"], nm)) > CFG["ppm_hard"]: continue
            seen.add(k); A.append(k)
        ok = exclusion_mask(self.exclude) & (np.abs(1e6 * (lib_mass() - nm) / nm) <= CFG["ppm_hard"])
        L = [k for k in dict.fromkeys(LIB.keys[ok].tolist()) if k not in blind and gate_key(k)]
        return nm, A, L
    def _formulas(self, qid, known):
        V, F = formula_table(qid, self.bounds)
        X = np.column_stack([F, np.log1p([known.get(tuple(int(x) for x in v), 0) for v in V])]) if len(V) else np.zeros((0, len(FORM_FEATS) + 1))
        s = self.fr.score(X) if self.fr.w is not None else (-X[:, 0] if len(X) else np.zeros(0))
        o = np.argsort(-s, kind="stable"); keys = [tuple(int(x) for x in V[i]) for i in o]
        return {k: r for r, k in enumerate(keys)}, {k: float(s[i]) for k, i in zip(keys, o)}, X
    def fctx(self, qid, blind=frozenset()):
        # formula context only (what transform() needs): pools -> known-structure counts per formula -> ranked formulas
        ck = ("f", qid, blind)
        if ck not in self._ctx:
            nm, A0, L = self._pools(qid, blind); known = collections.Counter(fkey(k) for k in set(A0) | set(L)); frank, fscore, X = self._formulas(qid, known)
            self._ctx[ck] = dict(nm=nm, A0=A0, L=L, X=X, frank=frank, fscore=fscore, fmin=min(fscore.values(), default=0.0) - 1.0,
                                 top={f for f, r in frank.items() if r < CFG["m9_top_formulas"]}, qe=query_energy(qid))
        return self._ctx[ck]
    def context(self, qid, blind=frozenset()):
        ck = (qid, blind)
        if ck in self._ctx: return self._ctx[ck]
        fc = self.fctx(qid, blind); nm, A0, L, frank, fscore, fmin, top = (fc[x] for x in ("nm", "A0", "L", "frank", "fscore", "fmin", "top"))
        A = sorted(A0, key=lambda k: (-fscore.get(fkey(k), fmin), abs(ppm(MOL[k]["mass"], nm)), k))
        bits = self.ridge.predict_bits(qid); tani = {}
        def T(k):
            if k not in tani: b = (fp_counts(k) > 0).toarray()[0].astype(np.float32); tani[k] = float(np.minimum(bits, b).sum() / (np.maximum(bits, b).sum() + 1e-9))
            return tani[k]
        C = sorted(set(A0) | set(L), key=lambda k: (-T(k), k))
        idx, sims = get_neighbours(qid, self.exclude | blind); nb = [(LIB.keys[i], float(x)) for i, x in zip(idx, sims)]
        nbr = {}
        for k, x in nb: nbr.setdefault(k, x)
        B = [k for k in dict.fromkeys(k for k, _ in nb) if abs(ppm(MOL[k]["mass"], nm)) <= CFG["ppm_hard"] and gate_key(k)]
        seeds = [k for k, _ in nb[: CFG["m9_gen_seeds"]]] + C[: CFG["m9_gen_seeds"]]
        D = sorted({k for k in generate_cached(seeds, nm) if gate_key(k)}, key=lambda k: (-T(k), k))       # generation may legitimately recover a blinded identity
        E = []
        for nm_, fn in DENOVO_BACKENDS.items(): E += [k for k in (admit(s) for s in fn(qid, [formula_str(f) for f in top])) if k is not None]
        ranks = {c: {k: r for r, k in enumerate(dict.fromkeys(lst))} for c, lst in zip(M9_CH, (A, B, C, D, E))}
        ctx = dict(fc, qid=qid, T=T, nbr=nbr, ranks=ranks, steps={k: len(GENERATED.get(k, (None, ()))[1]) for k in D})
        union = sorted(set().union(*[set(r) for r in ranks.values()]))
        Fp = np.array([self._pre_feats(ctx, k) for k in union], np.float32) if union else np.zeros((0, len(PRE_FEATS)), np.float32)
        sc = self.pre.score(Fp) if self.pre is not None else -np.array([min(ranks[c].get(k, 1e9) for c in M9_CH) for k in union], float)
        order = [union[i] for i in np.argsort(-sc, kind="stable")]; pos = {k: i for i, k in enumerate(order)}; sel = []
        for c in M9_CH:                                               # guaranteed slots per channel, then the pre-ranker fills
            sel += [k for k in list(ranks[c])[: CFG["m9_quota"].get(c, 0)] if k not in sel]
        sel = set(sel[: CFG["m9_k"]]); sel |= set([k for k in order if k not in sel][: max(0, CFG["m9_k"] - len(sel))])
        ctx.update(union=union, F=Fp, channels={c: list(ranks[c]) for c in M9_CH}, score_pos=pos)
        nat = self.natural_order(ctx, union, sc)                  # natural logic order (see natural_key); CFG m9_order picks the list order
        rank_of = nat if CFG["m9_order"] == "natural" else {k: pos[k] for k in union}
        keys = sorted(sel, key=lambda k: rank_of[k]); rest = sorted((k for k in union if k not in sel), key=lambda k: rank_of[k])
        ctx.update(keys=keys, ranked=keys + rest, natural_pos=nat); self._ctx[ck] = ctx; return ctx
    @staticmethod
    def formula_tier(r): return 3 if r is None else (0 if r == 0 else (1 if r < 3 else (2 if r < CFG["m9_top_formulas"] else 3)))
    def natural_key(self, ctx, k, evidence_bucket):
        # Natural logic order, most fundamental first:
        #  1 physics/adduct: a candidate that cannot lose the water its adduct implies goes behind every consistent one
        #  2 chemistry: the tier of its molecular formula (top-1, top-3, top-k, other)
        #  3 spectrum: evidence bucket of the learned pre-ranker score (deciles within the list; ties inside a bucket are real)
        #  4 parsimony: a known structure (catalogue/library) before a generated one, fewer tailoring steps first
        #  5 mass error, then the key (deterministic)
        wd = energy_features(ctx["qid"], k, ctx["qe"])[ENERGY_FEATS.index("water_deficit")]
        known = any(k in ctx["ranks"][c] for c in ("A", "B", "C"))
        return (int(wd > 0), self.formula_tier(ctx["frank"].get(fkey(k))), evidence_bucket, int(not known), ctx["steps"].get(k, 0),
                round(abs(ppm(MOL[k]["mass"], ctx["nm"])), 1), k)
    def natural_order(self, ctx, union, sc):
        if not union: return {}
        q = np.argsort(np.argsort(-np.asarray(sc), kind="stable"), kind="stable") / max(len(union), 1); buckets = np.minimum((q * 10).astype(int), 9)
        o = sorted(range(len(union)), key=lambda i: self.natural_key(ctx, union[i], int(buckets[i]))); return {union[i]: r for r, i in enumerate(o)}
    def _pre_feats(self, ctx, k):
        f = fkey(k); r = ctx["frank"].get(f); R = ctx["ranks"]
        return [abs(ppm(MOL[k]["mass"], ctx["nm"])), ctx["fscore"].get(f, ctx["fmin"]), math.log1p(r) if r is not None else _RMAX, float(f in ctx["top"])] + \
               [float(k in R[c]) for c in M9_CH] + [math.log1p(R[c][k]) if k in R[c] else _RMAX for c in M9_CH] + \
               [ctx["T"](k), ctx["nbr"].get(k, 0.0), float(sum(k in R[c] for c in M9_CH)), float(ctx["steps"].get(k, 0))]
    def construct(self, qid, blind=frozenset()): return self.context(qid, blind)["keys"]
    def fit(self, pairs):
        self.exclude = exclusion_for(pairs); self._ctx = {}
        vis = list(dict.fromkeys(LIB.keys[exclusion_mask(self.exclude)].tolist())); cnt = {e: np.array([formula_counts(k).get(e, 0) for k in vis]) for e in CFG["m9_bounds"]}
        q = {e: (int(np.ceil(np.quantile(v, 0.999))) if len(v) else CFG["m9_bounds"][e]) for e, v in cnt.items()}
        self.bounds = {e: min(CFG["m9_bounds"][e], q[e] + (5 if e == "C" else (1 if q[e] else 0))) for e in CFG["m9_bounds"]}   # data-driven, capped by the default grid
        self.ridge = RidgeFPBackend().fit_library(self.exclude)
        truth = {} if pairs.truth_key is None else dict(zip(pairs.spec_id.tolist(), pairs.truth_key.tolist()))
        qs = sorted(truth); qs = sorted(np.random.default_rng(SEED).choice(qs, size=min(CFG["m9_fit_queries"], len(qs)), replace=False).tolist()) if qs else []
        Xs, ys, gs = [], [], []                                      # 1) formula ranker (label = the truth's formula)
        for q in qs:
            X = self.fctx(q)["X"]; V, _ = formula_table(q, self.bounds); t = fkey(truth[q]); y = [tuple(int(x) for x in v) == t for v in V]
            if len(X) and any(y): Xs.append(X); ys += y; gs += [q] * len(y)
        self.fr = ListwiseLinear().fit(np.vstack(Xs), ys, gs) if Xs else ListwiseLinear()
        # 2) pre-ranker on honest lists: each half of the fit queries is built with only the other half's identities visible
        Xp, yp, gp = [], [], []; halves = (qs[0::2], qs[1::2])
        for h, other in ((halves[0], halves[1]), (halves[1], halves[0])):
            sub = copy.copy(self); sub._ctx = {}; sub.pre = None; sub.exclude = frozenset(DEV_KEYS - {truth[q] for q in other}); sub.ridge = RidgeFPBackend().fit_library(sub.exclude)
            for q in h:
                c = sub.context(q); y = [k == truth[q] for k in c["union"]]
                if any(y): Xp.append(c["F"]); yp += y; gp += [q] * len(y)
        self.pre = ListwiseLinear().fit(np.vstack(Xp), yp, gp) if Xp else None
        self.fit_report = dict(fit_queries=len(qs), formula_groups=self.fr.n_groups, pre_groups=0 if self.pre is None else self.pre.n_groups, bounds=self.bounds)
        self._ctx = {}; return self
    def transform(self, pairs, upstream=None):
        F = np.zeros((len(pairs), len(EXPORT_FEATS)), np.float32); st = np.zeros(len(pairs), np.int8); pen = np.zeros(len(pairs), np.float32)
        wd = ENERGY_FEATS.index("water_deficit")
        for i, (sid, key) in enumerate(zip(pairs.spec_id, pairs.mol_key)):
            c = self.fctx(sid); f = fkey(key); r = c["frank"].get(f)
            e = energy_features(sid, key, c["qe"])
            F[i] = [c["fscore"].get(f, c["fmin"]), math.log1p(r) if r is not None else _RMAX, float(f in c["top"])] + e
            if e[wd] > 0: st[i] = Status.SOFT_PENALTY; pen[i] = min(e[wd] / 2.0, 1.0)
        return make_result(self.name, F, EXPORT_FEATS, st, pen, real_assets=True)
register(M9CandidateEnergy()); DEFINITIONS["M9"] = dict(class_="M9CandidateEnergy", note="owner 2026-12-08: top-100 candidate construction + energy chemistry")
""")
code(r"""
# Cell 45: M9 measurement (truth never forced): formula recall, per-channel recall and unique contribution, recall@k, list sizes; D1 and D2
def m9_recall(m9, test_pairs, n_queries=None, blind=False):
    truth = dict(zip(test_pairs.spec_id.tolist(), test_pairs.truth_key.tolist())); qs = test_pairs.spectra()[: n_queries or len(truth)]; rows = []
    for q in qs:
        t = truth[q]; c = m9.context(q, frozenset([t]) if blind else frozenset()); fr = c["frank"].get(fkey(t))
        inch = {ch: t in c["channels"][ch] for ch in M9_CH}; rk = c["ranked"].index(t) + 1 if t in c["ranked"] else None
        rows.append(dict(q=q, formula_rank=None if fr is None else fr + 1, rank=rk, n_union=len(c["union"]),
                         rank_natural=c["natural_pos"][t] + 1 if t in c["natural_pos"] else None, rank_score=c["score_pos"][t] + 1 if t in c["score_pos"] else None,
                         **{f"in_{ch}": v for ch, v in inch.items()}))
    df = pd.DataFrame(rows); n = len(df)
    if not n: return dict(n_queries=0)
    out = dict(n_queries=n, condition="D2 truth removed from catalogue and library" if blind else "D1 catalogue as-is",
               formula_recall={f"@{k}": round(float((df.formula_rank.fillna(1e9) <= k).mean()), 4) for k in (1, 3, 5, 10)},
               channel_recall={ch: round(float(df[f"in_{ch}"].mean()), 4) for ch in M9_CH},
               channel_unique={ch: int((df[f"in_{ch}"] & ~df[[f"in_{o}" for o in M9_CH if o != ch]].any(axis=1)).sum()) for ch in M9_CH},
               union_recall=round(float(df[[f"in_{ch}" for ch in M9_CH]].any(axis=1).mean()), 4),
               recall_at={f"@{k}": round(float((df["rank"].fillna(1e9) <= k).mean()), 4) for k in (25, 50, 100, 200)},
               order=CFG["m9_order"],
               within_list_mrr25={o: round(float(np.where(df[c].fillna(1e9) <= 25, 1.0 / df[c].fillna(1e9), 0.0).mean()), 4) for o, c in (("natural", "rank_natural"), ("score", "rank_score"))},
               union_size=dict(median=float(df.n_union.median()), p95=float(df.n_union.quantile(0.95)), max=int(df.n_union.max())))
    cum, hit = {}, np.zeros(n, bool)
    for ch in ("A", "C", "B", "D", "E"): hit |= df[f"in_{ch}"].values; cum[ch] = round(float(hit.mean()), 4)
    out["cumulative_recall_A_C_B_D_E"] = cum; return out

M9_RECALL = {}
if DATA:
    _t = time.time(); M9_FIT = copy.deepcopy(MODULES["M9"]).fit(SPLIT[0]); CELL.note(m9_fit=M9_FIT.fit_report, seconds=round(time.time() - _t, 1))
    for _blind in (False, True):
        _r = m9_recall(M9_FIT, SPLIT[1], CFG["m9_eval_queries"], blind=_blind); M9_RECALL["D2" if _blind else "D1"] = _r
        CELL.note(**{("D2" if _blind else "D1"): {x: _r.get(x) for x in ("formula_recall", "channel_recall", "channel_unique", "recall_at", "within_list_mrr25", "union_size")}})
    M9_RECALL["note"] = "D3 (scaffold hold-out) not implemented yet; numbers are measurements on held-out dev identities, not forecasts"
    (WORK / "m9_recall.json").write_text(json.dumps(M9_RECALL, indent=1, default=str))
    _r1 = M9_FIT.transform(SPLIT[1]); _r2 = M9_FIT.transform(SPLIT[1]); _r1.validate(len(SPLIT[1])); assert (_r1.X != _r2.X).nnz == 0, "M9 non-deterministic"
    SELFTESTS["M9"] = dict(module="M9", n_features=len(_r1.names), status_counts={Status(k).name: int(v) for k, v in zip(*np.unique(_r1.status, return_counts=True))}, real_assets=True)
    list_percentile(_r1, SPLIT[1])

def m9_peek(qid, m9=None, blind=False, top=10):
    # debug view of M9 for one query: formula ranking, channel sizes, where the truth is, and the natural-order top of the list
    m9 = m9 or M9_FIT; t = dict(zip(SPLIT[1].spec_id.tolist(), SPLIT[1].truth_key.tolist())).get(qid) if DATA else None
    c = m9.context(qid, frozenset([t]) if (blind and t) else frozenset()); fr = sorted(c["frank"], key=c["frank"].get)[:5]
    out = dict(query=qid, top_formulas=[formula_str(f) for f in fr], truth=t, truth_formula_rank=(c["frank"].get(fkey(t), -2) + 1) if t else None,
               channels={ch: len(c["channels"][ch]) for ch in M9_CH}, union=len(c["union"]), list_len=len(c["keys"]),
               truth_rank_natural=(c["natural_pos"].get(t, -2) + 1) if t else None, truth_rank_score=(c["score_pos"].get(t, -2) + 1) if t else None,
               top=[(k, MOL[k]["formula"], [ch for ch in M9_CH if k in c["ranks"][ch]]) for k in c["keys"][:top]])
    for k, v in out.items(): print(f"   {k}: {v}")
    return out
# real-molecule check that needs no data: caffeine's formula is enumerated and survives the filters
_v = enumerate_formulas(194.080376, 5.0); assert (8, 10, 4, 2, 0, 0, 0, 0, 0, 0) in {tuple(int(x) for x in r) for r in _v}, "caffeine formula lost"
""")
