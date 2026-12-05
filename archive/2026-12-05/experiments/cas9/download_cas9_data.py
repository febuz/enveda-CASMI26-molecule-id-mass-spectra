"""CAS9 data collection (Claude 29-11; owner: CAS9 must handle new skeletons; collect the datasets and Bruker data).
Sequential, one connection at a time, retries, SHA-256 manifest. Primary public sources only."""
import hashlib, json, time, urllib.request
from pathlib import Path
D = Path("/mnt/pmem1/casmi26/research_ext/cas9_data")
HF = "https://huggingface.co/datasets/roman-bushuiev/MassSpecGym/resolve/main/"
FILES = [
    ("gnps/ALL_GNPS_NO_PROPOGATED.json", "https://external.gnps2.org/gnpslibrary/ALL_GNPS_NO_PROPOGATED.json", "CC0 (GNPS deposited spectra), propagated libraries excluded by GNPS"),
    ("msg/MassSpecGym.tsv", HF + "data/MassSpecGym.tsv", "MIT (compilation); per-record source licences to check before training use"),
    ("msg/MassSpecGym1.5.tsv", HF + "data/MassSpecGym1.5.tsv", "MIT (compilation)"),
    ("msg/MassSpecGym_classyfire_all.tsv", HF + "data/auxiliary/MassSpecGym_classyfire_all.tsv", "MIT"),
    ("msg/MassSpecGym_molecules_MCES2_disjoint_with_test_fold_4M.tsv", HF + "data/molecules/MassSpecGym_molecules_MCES2_disjoint_with_test_fold_4M.tsv", "MIT"),
    ("msg/MassSpecGym1.5_retrieval_candidates_formula.json", HF + "data/molecules/MassSpecGym1.5_retrieval_candidates_formula.json", "MIT"),
    ("msg/MassSpecGym1.5_retrieval_candidates_mass.json", HF + "data/molecules/MassSpecGym1.5_retrieval_candidates_mass.json", "MIT"),
    ("lotus/lotus_frozen.zip", None, "CC BY 4.0 (Zenodo 7534062)"),
    ("npatlas/NPAtlas_download.json", "https://www.npatlas.org/static/downloads/NPAtlas_download.json", "CC BY 4.0"),
    ("gems/GeMS_A10.hdf5", HF + "data/spectra/GeMS_A10.hdf5", "MIT (GeMS via MassSpecGym repo); owner: conditional GO, A10 only, self-supervised use"),
]
def get_json(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=60) as r: return json.load(r)
man = {}
for rel, url, lic in FILES:
    if url is None:   # LOTUS frozen: resolve the largest file of the Zenodo record
        rec = get_json("https://zenodo.org/api/records/7534062"); f = max(rec["files"], key=lambda x: x["size"]); url = f["links"]["self"]; rel = "lotus/" + f["key"]
    dst = D / rel; dst.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(4):
        try:
            if not dst.exists():
                req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
                with urllib.request.urlopen(req, timeout=120) as r, open(str(dst) + ".part", "wb") as fh:
                    while True:
                        b = r.read(1 << 22)
                        if not b: break
                        fh.write(b)
                Path(str(dst) + ".part").rename(dst)
            break
        except Exception as e:
            print(json.dumps({"retry": rel, "err": str(e)[:120]}), flush=True); time.sleep(20)
    h = hashlib.sha256()
    with open(dst, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 24), b""): h.update(b)
    man[rel] = {"url": url, "licence": lic, "bytes": dst.stat().st_size, "sha256": h.hexdigest(), "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    (D / "MANIFEST.json").write_text(json.dumps(man, indent=1)); print(json.dumps({"file": rel, "MB": round(dst.stat().st_size / 1e6, 1)}), flush=True); time.sleep(3)
print("done", flush=True)
