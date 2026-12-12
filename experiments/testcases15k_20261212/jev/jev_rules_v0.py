#!/usr/bin/env python3
"""JEV rule layer v0 (CASMI26, 12-12-2026). Deterministic physico-chemical checks, no learned weights.

Every rule has: id, input field(s), formula, tolerance, action, evidence.
Actions:
  DEMOTE - move a candidate lower in its list; never delete it (01-12 protocol: no candidate filter without its own gate).
  SOFT  - add a penalty to the candidate score (weight NOT yet calibrated; see JEV_SPEC.md).
  INFO  - annotation only; no effect on ranking.

Requires RDKit (runs on node2 CPU; the laptop has no chemistry environment).
"""
import math
import re

# ---- monoisotopic atomic masses (u) ------------------------------------------------------
MASS = {
    "H": 1.00782503207, "C": 12.0, "N": 14.0030740048, "O": 15.99491461956,
    "S": 31.97207100, "P": 30.97376163, "F": 18.99840322, "Cl": 34.96885268,
    "Br": 78.9183371, "I": 126.904473, "Na": 22.9897692809, "K": 38.96370668,
    "B": 11.0093054, "Si": 27.9769265, "Se": 79.9165213,   # present in the candidate lists (boron in V39co top-25)
}
ELECTRON = 0.00054858
PROTON = 1.00727646688  # H+ ion mass (proton); H atom minus electron

# ---- adduct table: ion m/z = (sum_masses * n_M + delta) / |z| --------------------------------
# Covers the 12 adduct strings that occur in train.parquet (2,539,608 rows; counts 12-12).
# delta is the mass added to the neutral (or dimer) mass to obtain the ion's mass; it includes the electron.
# 'mult' = number of M units (1 or 2). 'z' = charge magnitude.
ADDUCTS = {
    "[M+H]+":        {"mult": 1, "delta": PROTON,                    "z": 1, "mode": "positive"},
    "[M-H]-":        {"mult": 1, "delta": -PROTON,                   "z": 1, "mode": "negative"},
    "[M+Na]+":       {"mult": 1, "delta": MASS["Na"] - ELECTRON,     "z": 1, "mode": "positive"},
    "[M+K]+":        {"mult": 1, "delta": MASS["K"] - ELECTRON,      "z": 1, "mode": "positive"},
    "[M+NH4]+":      {"mult": 1, "delta": MASS["N"] + 4 * MASS["H"] - ELECTRON, "z": 1, "mode": "positive"},
    "[M]+":          {"mult": 1, "delta": -ELECTRON,                 "z": 1, "mode": "positive"},
    "[M-H2O+H]+":    {"mult": 1, "delta": -(2 * MASS["H"] + MASS["O"]) + PROTON, "z": 1, "mode": "positive"},
    "[M+Cl]-":       {"mult": 1, "delta": MASS["Cl"] + ELECTRON,     "z": 1, "mode": "negative"},
    "[M+CH2O2-H]-":  {"mult": 1, "delta": (MASS["C"] + 2 * MASS["H"] + 2 * MASS["O"]) - PROTON + ELECTRON * 0, "z": 1, "mode": "negative"},
    "[2M+H]+":       {"mult": 2, "delta": PROTON,                    "z": 1, "mode": "positive"},
    "[2M+Na]+":      {"mult": 2, "delta": MASS["Na"] - ELECTRON,     "z": 1, "mode": "positive"},
    "[2M-H]-":       {"mult": 2, "delta": -PROTON,                   "z": 1, "mode": "negative"},
}

# ---- formula helpers -------------------------------------------------------------------------
FORMULA_TOKEN = re.compile(r"([A-Z][a-z]?)(\d*)")


def parse_formula(formula: str) -> dict:
    """'C8H10N4O2' -> {'C': 8, 'H': 10, 'N': 4, 'O': 2}. Unknown element symbols raise ValueError."""
    out = {}
    pos = 0
    for m in FORMULA_TOKEN.finditer(formula):
        if m.start() != pos:
            raise ValueError(f"bad formula: {formula!r}")
        el, n = m.group(1), m.group(2)
        if el not in MASS:
            raise ValueError(f"element outside JEV set: {el}")
        out[el] = out.get(el, 0) + (int(n) if n else 1)
        pos = m.end()
    if pos != len(formula):
        raise ValueError(f"bad formula: {formula!r}")
    return out


def monoisotopic_mass(formula: str) -> float:
    return sum(MASS[el] * n for el, n in parse_formula(formula).items())


def dbe(formula: str) -> float:
    """Double-bond equivalent (rings + double bonds). Halogens count as H."""
    c = parse_formula(formula)
    h_eq = c.get("H", 0) + c.get("F", 0) + c.get("Cl", 0) + c.get("Br", 0) + c.get("I", 0) + c.get("Na", 0) + c.get("K", 0)
    return c.get("C", 0) - h_eq / 2 + c.get("N", 0) / 2 + c.get("P", 0) / 2 + 1


def ion_mz(neutral_formula: str, adduct: str) -> float:
    a = ADDUCTS[adduct]
    m = a["mult"] * monoisotopic_mass(neutral_formula)
    return (m + a["delta"]) / a["z"]


def ppm(observed: float, theoretical: float) -> float:
    return (observed - theoretical) / theoretical * 1e6


# ---- rules -------------------------------------------------------------------------------------
MASS_TOL_PPM = 10.0      # train: 92.9% of precursor_error_ppm within |10| ppm; 89.8% within 5 ppm (see JEV_SPEC.md)


def rule_mass_consistency(precursor_mz: float, neutral_formula: str, adduct: str) -> dict:
    """R1 (SOFT): precursor_mz vs theoretical ion m/z for the candidate formula and the stated adduct."""
    th = ion_mz(neutral_formula, adduct)
    e = ppm(precursor_mz, th)
    penalty = 0.0 if abs(e) <= MASS_TOL_PPM else min(1.0, (abs(e) - MASS_TOL_PPM) / 40.0)
    return {"rule": "R1_mass_consistency", "action": "SOFT", "ppm": round(e, 3), "theoretical_mz": th, "penalty": penalty}


def rule_dbe_integer_nonnegative(neutral_formula: str) -> dict:
    """R3 (DEMOTE for neutral molecules): DBE must be an integer >= 0."""
    d = dbe(neutral_formula)
    ok = d >= 0 and abs(d - round(d)) < 1e-9
    return {"rule": "R3_dbe_integer_nonnegative", "action": "DEMOTE", "dbe": d, "ok": ok}


def rule_nitrogen(neutral_formula: str) -> dict:
    """R4 (DEMOTE for neutral closed-shell molecules): nominal mass parity equals N-count parity.
    Uses C,H,N,O,P,S and halogens (F,Cl,Br,I): nominal mass = sum of integer-rounded masses."""
    c = parse_formula(neutral_formula)
    nominal = sum(round(MASS[el]) * n for el, n in c.items())
    n_count = c.get("N", 0)
    ok = (nominal % 2) == (n_count % 2)
    return {"rule": "R4_nitrogen_rule", "action": "DEMOTE", "nominal_mass": nominal, "n_count": n_count, "ok": ok}


def rule_polarity_adduct(ionization_mode: str, adduct: str) -> dict:
    """R9 (data consistency, FLAG on the input record): stated mode must match the adduct's polarity."""
    want = ADDUCTS[adduct]["mode"]
    ok = (ionization_mode or "").lower().startswith(want[:3])
    return {"rule": "R9_polarity_matches_adduct", "action": "FLAG", "ok": ok, "adduct_mode": want, "input_mode": ionization_mode}


def rule_valence_rdkit(smiles: str) -> dict:
    """R2 (DEMOTE): RDKit sanitizes (valence, aromaticity, kekulization). Requires RDKit."""
    from rdkit import Chem
    m = Chem.MolFromSmiles(smiles)
    return {"rule": "R2_valence_sanitize", "action": "DEMOTE", "ok": m is not None}


# ---- SMILES annotator: one row per SMILES token, with atom index and JEV verdict -----------
SMILES_TOKEN = re.compile(
    r"(\[[^\]]+\]|Br|Cl|%\d{2}|[BCNOPSFI]|[bcnops]|\(|\)|\.|=|#|-|\+|\\|/|:|~|@|\?|>|\*|\$|\d)"
)
ORGANIC_SUBSET = {"B", "C", "N", "O", "P", "S", "F", "Cl", "Br", "I", "b", "c", "n", "o", "p", "s", "*"}


def annotate_smiles(smiles: str):
    """Return one dict per SMILES character-token: position, token, kind, atom index, element, and JEV checks.
    Atom indices follow RDKit's ordering for the same input string (order of appearance)."""
    from rdkit import Chem
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError("RDKit cannot parse this SMILES; JEV rule R2 fails")
    rows = []
    atom_i = 0
    pos = 0
    for m in SMILES_TOKEN.finditer(smiles):
        tok = m.group(0)
        if m.start() != pos:
            raise ValueError(f"untokenised characters at {pos}: {smiles[pos:m.start()]!r}")
        pos = m.end()
        row = {"pos": m.start(), "token": tok}
        if tok.startswith("[") or tok in ORGANIC_SUBSET:
            a = mol.GetAtomWithIdx(atom_i)
            row.update({
                "kind": "atom", "atom_idx": atom_i, "element": a.GetSymbol(),
                "aromatic": a.GetIsAromatic(), "formal_charge": a.GetFormalCharge(),
                "total_H": a.GetTotalNumHs(), "in_ring": a.IsInRing(),
                # per-atom valence is enforced by RDKit sanitization (R2, molecule level); no separate atom check here
            })
            atom_i += 1
        elif tok in ("=", "#", "-", "\\", "/", ":", "~"):
            row["kind"] = "bond"
        elif tok in ("(", ")"):
            row["kind"] = "branch"
        elif tok.isdigit() or tok.startswith("%"):
            row["kind"] = "ring_closure"
        else:
            row["kind"] = "other"
        rows.append(row)
    if pos != len(smiles):
        raise ValueError("trailing untokenised characters")
    if atom_i != mol.GetNumAtoms():
        raise ValueError(f"atom count mismatch: tokens {atom_i} vs RDKit {mol.GetNumAtoms()}")
    return rows


# ---- self-test: runs with RDKit; known values ------------------------------------------------
def _selftest():
    # ethanol C2H6O: monoisotopic 46.041865; [M+H]+ 47.049141
    assert abs(monoisotopic_mass("C2H6O") - 46.0418650) < 1e-4
    assert abs(ion_mz("C2H6O", "[M+H]+") - 47.0491406) < 1e-4
    # caffeine C8H10N4O2: monoisotopic 194.080376; [M+H]+ 195.087652; DBE 6; N even, mass even
    assert abs(monoisotopic_mass("C8H10N4O2") - 194.080376) < 1e-4
    assert abs(ion_mz("C8H10N4O2", "[M+H]+") - 195.087652) < 1e-4
    assert abs(dbe("C8H10N4O2") - 6) < 1e-9
    assert rule_nitrogen("C8H10N4O2")["ok"] is True
    assert rule_dbe_integer_nonnegative("C8H10N4O2")["ok"] is True
    # C2H5N (nominal 43, odd; one N, odd) passes; C2H4 (nominal 28, even; no N) passes
    assert rule_nitrogen("C2H5N")["ok"] is True
    assert rule_nitrogen("C2H4")["ok"] is True
    # R1 mass gate: a shifted precursor by 50 ppm must get a penalty; exact one must not
    th = ion_mz("C8H10N4O2", "[M+H]+")
    assert rule_mass_consistency(th, "C8H10N4O2", "[M+H]+")["penalty"] == 0.0
    assert rule_mass_consistency(th * (1 + 50e-6), "C8H10N4O2", "[M+H]+")["penalty"] > 0.0
    # annotator: caffeine, 14 heavy atoms, token count equals character count minus nothing
    rows = annotate_smiles("CN1C=NC2=C1C(=O)N(C(=O)N2C)C")
    atoms = [r for r in rows if r["kind"] == "atom"]
    assert len(atoms) == 14, len(atoms)
    print("jev_rules selftest: OK")


if __name__ == "__main__":
    _selftest()
