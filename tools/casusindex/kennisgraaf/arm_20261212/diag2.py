import glob, json, polars as pl
from kg_arm import O, B, chem_all
d=json.loads((O/"uitslag/K_diagnose.json").read_text())
for k in ("L0","L1","LC","L1 alleen buren","L1 alleen bereik"): print(k, d[k]["mrr25"], d[k].get("tegen L0"), d[k].get("tegen B0"))
sch=pl.scan_parquet("/home/knight2/casmi26/data/train.parquet").collect_schema().names(); print([c for c in sch if "instr" in c or "lib" in c])
U=pl.read_parquet(B/"testcases15k_20261212/U/U_labels.parquet",columns=["inchikey14_raw"])["inchikey14_raw"].to_list(); ids=set(pl.read_parquet(O/"kandidaten_U0.parquet",columns=["molecule_id"])["molecule_id"]); t=pl.scan_parquet("/home/knight2/casmi26/data/train.parquet")
lab=pl.read_parquet(B/"testcases15k_20261212/U/U_labels.parquet",columns=["molecule_id","smiles_truth"]).filter(pl.col("molecule_id").is_in(list(ids)))["smiles_truth"].to_list()
ic=next(c for c in sch if "instrument" in c); tt=t.filter(pl.col(ic).cast(pl.String).str.to_lowercase().str.contains("tims")).select("inchikey14","normalized_smiles").unique("inchikey14",keep="any").collect(); tt=tt.filter(~pl.col("inchikey14").is_in(U)).sample(20000,seed=4)
can=lambda S:{v[2] for v in chem_all(S,p=6).values() if v[2]}
A,C=can(lab),can(tt["normalized_smiles"].to_list()); W=pl.DataFrame({"smiles":sorted(A|C)}); seen=set()
for f in glob.glob("/mnt/pmem1/casmi26/runs/L350F/gen?/part_*.parquet"): seen|=set(pl.read_parquet(f,columns=["smiles"]).join(W,on="smiles",how="semi")["smiles"])
print("waarheden U",len(A),len(A&seen),"| andere timsTOF",len(C),len(C&seen))
