"""Stereo audit on a sample (Claude 06-12 ~21:05 UTC). Train labels: normalized_smiles (host) + inchikey/inchikey14 (host).
Checks: (1) share of original structures with stereo (inchikey block 2 != UHFFFAOYSA); (2) our key IK14(Taut(RemoveStereo(m)))
and the official metric key IK14(Taut(m)) on the host label vs the host inchikey14."""
import json, polars as pl
from rdkit import Chem, RDLogger, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize
RDLogger.DisableLog("rdApp.*"); T = rdMolStandardize.TautomerEnumerator()
d = pl.read_parquet("/media/knight2/claude-data/knight1/casmi26/data/train.parquet", columns=["normalized_smiles","inchikey","inchikey14"]).unique("normalized_smiles")
blk2 = d["inchikey"].str.split("-").list.get(1)
n_stereo_orig = int((blk2 != "UHFFFAOYSA").sum())
s = d.sample(n=4000, seed=20261206)
def k_metric(smi):
    m = Chem.MolFromSmiles(smi); 
    if m is None: return None
    k = Chem.MolToInchiKey(T.Canonicalize(m)); return k[:14] if k else None
def k_ours(smi):
    m = Chem.MolFromSmiles(smi)
    if m is None: return None
    Chem.RemoveStereochemistry(m); k = Chem.MolToInchiKey(T.Canonicalize(m)); return k[:14] if k else None
km = [k_metric(x) for x in s["normalized_smiles"]]; ko = [k_ours(x) for x in s["normalized_smiles"]]
host = s["inchikey14"].to_list()
out = {"rdkit": rdBase.rdkitVersion, "train_unique_smiles": d.height, "orig_inchikey_with_stereo_block": n_stereo_orig,
       "orig_stereo_share": n_stereo_orig/d.height, "sample": s.height,
       "metric_key_eq_ours": sum(a==b for a,b in zip(km,ko)), "metric_key_eq_host_ik14": sum(a==b for a,b in zip(km,host)),
       "ours_eq_host_ik14": sum(a==b for a,b in zip(ko,host)),
       "examples_metric_ne_host": [[x,a,b] for x,a,b in zip(s["normalized_smiles"],km,host) if a!=b][:5]}
print(json.dumps(out, indent=1))
