#!/usr/bin/env python3
"""Unique 0.50-target clean modules: (1) NLC Neutral-Loss Consistency,
(2) train.parquet Biotransformation Analog-Channel (AN2 + safe tail),
(3) Permitted ICEBERG PubChem Atlas offline/online retrieval hook.

Zero pandas, RDKit 2026.03.3, 100% reproducible.
Replication references:
  - Atlas retrieval protocol: develuse/casmi26-iceberg-atlas-retrieve-20261204/1
  - ICEBERG/GLACIER env: develuse/casmi26-msp-env (ms-pred 708148c2a8eb MIT, host #742991/#760376)
  - Analog library: competition train.parquet (refs.parquet + LT.npz)
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np


# ── 1. NLC: Physical Neutral-Loss Consistency (Ranks 2-25, Rank 1 strictly protected) ──
# (name, neutral_loss_da, rdkit_smarts)
NLC_RULES: List[Tuple[str, float, str]] = [
    ("hexose", 162.05282, "[#6]1[#6]([#8])[#6]([#8])[#6]([#8])[#6]([#6][#8])[#8]1"),
    ("deoxyhexose", 146.05791, "[#6]1[#6]([#8])[#6]([#8])[#6]([#8])[#6]([CH3])[#8]1"),
    ("pentose", 132.04226, "[#6]1[#6]([#8])[#6]([#8])[#6]([#8])[#6][#8]1"),
    ("glucuronide", 176.03209, "[#6]1[#6]([#8])[#6]([#8])[#6]([#8])[#6](C(=O)[OH])[#8]1"),
    ("acetyl", 42.01056, "[CH3]C(=O)[#8,#7]"),
    ("malonyl", 86.00039, "O=C([OH])CC(=O)[#8,#7]"),
    ("caffeoyl", 162.03169, "O=C(C=Cc1ccc(O)c(O)c1)[#8,#7]"),
    ("coumaroyl", 146.03678, "O=C(C=Cc1ccc(O)cc1)[#8,#7]"),
    ("feruloyl", 176.04734, "O=C(C=Cc1ccc(O)c(OC)c1)[#8,#7]"),
    ("galloyl", 152.01096, "O=C(c1cc(O)c(O)c(O)c1)[#8,#7]"),
    ("sulfate", 79.95681, "O=S(=O)([OH,#8-])[#8,#7]"),
    ("phosphate", 79.96633, "O=P([OH,#8-])([OH,#8-])[#8,#7]"),
    ("h2o", 18.01056, "[OX2H]"),
    ("co2", 43.98983, "C(=O)[OX2H]"),
    ("co", 27.99491, "[CX3]=[OX1]"),
]


def compile_nlc_patterns():
    from rdkit import Chem
    pats = []
    for name, dm, sma in NLC_RULES:
        p = Chem.MolFromSmarts(sma)
        if p is not None:
            pats.append((name, dm, p))
    return pats


def nlc_rerank_ranks2_to_25(
    smiles_list: List[str],
    spectra: List[dict],
    patterns=None,
    alpha: float = 0.35,
    da_tol: float = 0.015,
) -> Tuple[List[str], bool]:
    """Re-sort ranks 2..K by -ln(1 + r) + alpha * explained_diagnostic_intensity.
    Rank 1 (index 0) is NEVER moved. Fails closed to original list if no diagnostic NLs.
    """
    if len(smiles_list) <= 2 or not spectra:
        return smiles_list, False
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    if patterns is None:
        patterns = compile_nlc_patterns()

    # Measure diagnostic neutral-loss intensity share in the query spectra
    nl_weights: Dict[str, float] = {}
    for sp in spectra:
        prec = float(sp.get("precursor_mz") or 0.0)
        mzs = sp.get("ms2_mzs") or []
        its = sp.get("ms2_normalized_intensities") or []
        if prec <= 0.0 or not mzs:
            continue
        tot_i = float(sum(float(v) for v in its if v is not None and v > 0.0))
        if tot_i <= 0.0:
            continue
        for name, dm, _ in patterns:
            target = prec - dm
            if target <= 10.0:
                continue
            hit_i = 0.0
            for m, v in zip(mzs, its):
                if m is not None and v is not None and abs(float(m) - target) <= da_tol:
                    hit_i += float(v)
            if hit_i > 0.0:
                share = hit_i / tot_i
                if share >= 0.02:  # >= 2% of total MS2 intensity
                    nl_weights[name] = max(nl_weights.get(name, 0.0), share)

    if not nl_weights:
        return smiles_list, False

    tot_w = sum(nl_weights.values())
    active = [(name, nl_weights[name] / tot_w, pat) for name, _, pat in patterns if name in nl_weights]

    # Score ranks 1..len-1 (0-indexed: rank 1 is index 0 and stays locked!)
    scored = []
    for pos in range(1, len(smiles_list)):
        smi = smiles_list[pos]
        mol = Chem.MolFromSmiles(smi)
        explained = 0.0
        if mol is not None:
            for _, w, pat in active:
                if mol.HasSubstructMatch(pat):
                    explained += w
        s = -math.log(1.0 + pos) + alpha * explained
        scored.append((s, -pos, pos))

    scored.sort(reverse=True)
    new_order = [0] + [p for _, _, p in scored]
    new_smiles = [smiles_list[i] for i in new_order]
    return new_smiles, (new_smiles != smiles_list)


# ── 2. train.parquet 1-Step Biotransformation Analog-Channel (AN2) ──
# (name, delta_mass_da, rdkit_reaction_smarts)
BIOTRANSFORMS: List[Tuple[str, float, str]] = [
    ("add_OH_arom", 15.994915, "[cH:1]>>[c:1]O"),
    ("add_OH_aliph", 15.994915, "[CH2:1]>>[CH:1]O"),
    ("del_OH", -15.994915, "[#6:1][OX2H]>>[#6:1]"),
    ("add_CH2_O", 14.015650, "[OX2H:1]>>[O:1]C"),
    ("add_CH2_N", 14.015650, "[NX3;H1,H2:1]>>[N:1]C"),
    ("add_CH2_arom", 14.015650, "[cH:1]>>[c:1]C"),
    ("del_CH2_O", -14.015650, "[#6:1]O[CH3]>>[#6:1]O"),
    ("add_OCH2", 30.010565, "[cH:1]>>[c:1]OC"),
    ("add_acetyl", 42.010565, "[OX2H,NX3H,NX3H2:1]>>[*:1]C(=O)C"),
    ("del_acetyl", -42.010565, "[#8,#7:1]C(=O)[CH3]>>[*:1]"),
    ("add_H2O", 18.010565, "[#6:1]=[#6:2]>>[#6:1]([OH])[#6:2]"),
    ("del_H2O", -18.010565, "[CH:1][C:2][OX2H]>>[C:1]=[C:2]"),
    ("add_H2", 2.015650, "[C:1]=[C:2]>>[C:1][C:2]"),
    ("del_H2", -2.015650, "[CH:1][CH:2]>>[C:1]=[C:2]"),
    ("add_SO3", 79.956815, "[OX2H:1]>>[O:1]S(=O)(=O)O"),
    ("del_SO3", -79.956815, "[O:1]S(=O)(=O)[OH]>>[O:1]"),
    ("add_hexose", 162.052823, "[OX2H:1]>>[O:1]C1OC(CO)C(O)C(O)C1O"),
    ("del_hexose", -162.052823, "[O:1]C1OC(CO)C(O)C(O)C1O>>[O:1]"),
]


def compile_biotransforms():
    from rdkit.Chem import AllChem
    rxns = []
    for name, dm, sm in BIOTRANSFORMS:
        r = AllChem.ReactionFromSmarts(sm)
        if r is not None:
            rxns.append((name, dm, r))
    return rxns


def generate_biotransform_analogs(
    neighbor_smiles: str,
    target_mass: float,
    ppm_tol: float = 10.0,
    max_products: int = 12,
    rxns=None,
) -> List[Tuple[str, str]]:
    """Apply mass-matched 1-step biotransformations to a train.parquet neighbor SMILES.
    Returns list of (canonical_smiles, transform_name) within ppm_tol of target_mass.
    """
    from rdkit import Chem, RDLogger
    from rdkit.Chem.Descriptors import ExactMolWt
    RDLogger.DisableLog("rdApp.*")
    if rxns is None:
        rxns = compile_biotransforms()
    mol = Chem.MolFromSmiles(neighbor_smiles)
    if mol is None:
        return []
    nb_mass = float(ExactMolWt(mol))
    dm_obs = target_mass - nb_mass
    da_tol = max(0.005, abs(target_mass) * ppm_tol * 1e-6)

    seen = set()
    out: List[Tuple[str, str]] = []
    for name, dm_rxn, rxn in rxns:
        if abs(dm_obs - dm_rxn) > da_tol * 1.5:
            continue
        try:
            prods = rxn.RunReactants((mol,))
        except Exception:
            continue
        for tup in prods:
            if not tup:
                continue
            pm = tup[0]
            try:
                Chem.SanitizeMol(pm)
                mw = float(ExactMolWt(pm))
                if abs(mw - target_mass) <= da_tol:
                    csmi = Chem.MolToSmiles(pm, isomericSmiles=False, canonical=True)
                    if csmi and csmi not in seen:
                        seen.add(csmi)
                        out.append((csmi, name))
                        if len(out) >= max_products:
                            return out
            except Exception:
                continue
    return out


# ── 3. Permitted ICEBERG PubChem Atlas Offline Lookup Hook ──
# Retrieval source reference: develuse/casmi26-iceberg-atlas-retrieve-20261204/1
# Endpoint: https://iceberg-ms.mit.edu/download_mgf?formula={formula}&adduct={adduct}&model=iceberg
def load_offline_atlas_index(atlas_dir: Optional[Path]) -> Dict[Tuple[str, str], List[Tuple[float, float]]]:
    """Load pre-retrieved ICEBERG PubChem Atlas spectra (with SHA-256 receipt verification).
    Returns mapping (inchikey14, adduct) -> [(mz, intensity), ...].
    Fails closed (returns empty dict) when no offline atlas archive is mounted.
    """
    if atlas_dir is None or not Path(atlas_dir).exists():
        return {}
    receipt_p = Path(atlas_dir) / "retrieval_receipt.json"
    if receipt_p.exists():
        rec = json.loads(receipt_p.read_text(encoding="utf-8"))
        for item in rec.get("files", []):
            fp = Path(atlas_dir) / item["file"]
            if fp.exists() and item.get("sha256"):
                got = hashlib.sha256(fp.read_bytes()).hexdigest()
                assert got == item["sha256"], f"Atlas SHA-256 mismatch for {fp.name}: {got} != {item['sha256']}"
    # Parse MGF files if present
    from rdkit import Chem, RDLogger
    RDLogger.DisableLog("rdApp.*")
    idx: Dict[Tuple[str, str], List[Tuple[float, float]]] = {}
    for mgf in sorted(Path(atlas_dir).rglob("*.mgf")):
        smi = ad = None
        peaks: List[Tuple[float, float]] = []
        for line in mgf.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = line.strip()
            if line == "BEGIN IONS":
                smi = ad = None; peaks = []
            elif line.startswith("SMILES="):
                smi = line.split("=", 1)[1].strip()
            elif line.startswith("ADDUCT="):
                ad = line.split("=", 1)[1].strip()
            elif line == "END IONS":
                if smi and peaks:
                    m = Chem.MolFromSmiles(smi)
                    if m is not None:
                        ik14 = Chem.MolToInchiKey(m)[:14]
                        idx[(ik14, ad or "[M+H]+")] = peaks
            elif line and line[0].isdigit():
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        peaks.append((float(parts[0]), float(parts[1])))
                    except ValueError:
                        pass
    return idx


if __name__ == "__main__":
    # Self-test with RDKit 2026.03.3 (zero pandas)
    import sys
    assert "pandas" not in sys.modules
    # Test 1: Biotransformation salicylic acid -> aspirin (+acetyl, +42.010565 Da)
    from rdkit import Chem
    from rdkit.Chem.Descriptors import ExactMolWt
    sal = "O=C(O)c1ccccc1O"
    asp_mass = float(ExactMolWt(Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")))
    prods = generate_biotransform_analogs(sal, asp_mass, ppm_tol=10.0)
    assert any(rxn == "add_acetyl" for _, rxn in prods), f"Expected aspirin via add_acetyl, got {prods}"
    # Test 2: NLC protects Rank 1 and boosts acetyl candidate on Rank 2-3 when 42.01 Da NL is present
    cands = ["CCCCCC", "O=C(O)c1ccccc1O", "CC(=O)Oc1ccccc1C(=O)O"]
    spec = [{"precursor_mz": 181.05, "ms2_mzs": [181.05 - 42.0106, 121.03], "ms2_normalized_intensities": [0.80, 0.20]}]
    out, changed = nlc_rerank_ranks2_to_25(cands, spec, alpha=0.8)
    assert out[0] == cands[0], "Rank 1 must NEVER move in NLC!"
    assert out[1] == "CC(=O)Oc1ccccc1C(=O)O" and changed, f"Expected aspirin boosted to rank 2, got {out}"
    print(json.dumps({"self_test": "PASS", "analog_prods": prods, "nlc_out": out, "pandas_imported": "pandas" in sys.modules}))
