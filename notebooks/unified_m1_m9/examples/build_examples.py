"""Build the Colab example notebooks. Each one loads the cells of ../casmi26_unified_m1_m9.ipynb (single source of truth) and runs them
up to a chosen cell with the cell harness, then shows that stage with structured intermediate output. Real data only.
Usage: python build_examples.py"""
import os, nbformat
HERE = os.path.dirname(os.path.abspath(__file__))
REPO, BRANCH, PATH = "febuz/enveda-CASMI26-molecule-id-mass-spectra", "ccr-64a96748-e3qtj3", "notebooks/unified_m1_m9/examples"
DRIVE_DIR = "/content/drive/MyDrive/casmi26_unified_colab"

SETUP = r'''# Setup (same in every example). Colab: needs the Colab secret KAGGLE_API_TOKEN (Kaggle API token, never pasted into a notebook).
# The unified notebook is found in this order: CASMI_UNIFIED_NB, Google Drive folder casmi26_unified_colab, a clone of the private repo
# (Colab secret GITHUB_TOKEN), or ../casmi26_unified_m1_m9.ipynb next to this example (own machine / GitHub checkout).
import os, sys, json, base64, pathlib, subprocess
IN_COLAB = pathlib.Path("/content").exists() and not pathlib.Path("/kaggle/working").exists()
os.environ.setdefault("CASMI_DEBUG", "1")            # small sizes for a fast pass; set "0" before this cell for a full-size run
os.environ.setdefault("CASMI_SKIP_MISSING_OWN", "0") # "1" (debug only): a cell whose own asset is missing is SKIPPED instead of stopping
UNIFIED = os.environ.get("CASMI_UNIFIED_NB")
if not UNIFIED and IN_COLAB:
    from google.colab import drive, userdata
    drive.mount("/content/drive")
    p = pathlib.Path("DRIVE_DIR/casmi26_unified_m1_m9.ipynb")
    if p.exists(): UNIFIED = str(p)
    else:
        tok = userdata.get("GITHUB_TOKEN"); hdr = "AUTHORIZATION: basic " + base64.b64encode(f"x-access-token:{tok}".encode()).decode()
        if not pathlib.Path("/content/repo").exists():
            subprocess.run(["git", "-c", f"http.extraheader={hdr}", "clone", "--depth", "1", "-b", "BRANCH", "https://github.com/REPO.git", "/content/repo"], check=True)
        UNIFIED = "/content/repo/notebooks/unified_m1_m9/casmi26_unified_m1_m9.ipynb"
UNIFIED = UNIFIED or str(pathlib.Path.cwd().parent / "casmi26_unified_m1_m9.ipynb")
CELLS = json.load(open(UNIFIED))["cells"]; DONE = set()
def run_cells(upto):
    """Run the unified notebook's code cells up to cell `upto` in this namespace (cells already run are skipped)."""
    for i, c in enumerate(CELLS, 1):
        if i > upto: break
        if c["cell_type"] == "code" and i not in DONE:
            exec(compile("".join(c["source"]), f"<unified cell {i}>", "exec"), globals()); DONE.add(i)
print("unified notebook:", UNIFIED, "|", len(CELLS), "cells | debug:", os.environ["CASMI_DEBUG"])'''.replace("DRIVE_DIR", DRIVE_DIR).replace("BRANCH", BRANCH).replace("REPO", REPO)

def badge(name):
    return f"[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/{REPO}/blob/{BRANCH}/{PATH}/{name})"

EXAMPLES = {
"00_setup_and_data.ipynb": ("Setup and real data (cells 2-5)", """
Goal: install the pinned stack, fetch the competition and own Kaggle datasets, and load the dev queries.
Before the first run in Colab: add the secret `KAGGLE_API_TOKEN` (left sidebar, key icon) and give the notebook access to it.
Every unified cell prints a header, its intermediate output (`-> key=value`) and its time; a failure names the cell and the last good one.""", [
("code", "run_cells(5)"),
("md", "### What was loaded\nThe dev lists of cell 5 contain the truth on purpose (ranker training). Honest recall is measured by M9 (example 05)."),
("code", "print(sorted(DATA))\nDATA['train'].head(3)"),
("code", "DATA['train'].adduct.value_counts()"),
("code", "CELL.table()[['cell', 'title', 'status', 'seconds', 'peak_mb', 'out']]"),
]),
"01_queries_and_spectra.ipynb": ("Queries, spectra and M1 (cells 2-9)", """
Goal: look at individual queries: adduct, neutral mass, collision energy, the strongest peaks, the candidate list and where the truth sits by mass error.""", [
("code", "run_cells(9)"),
("code", "for q in SPLIT[1].spectra()[:3]: peek_query(q); print()"),
("code", "import matplotlib.pyplot as plt\nq = SPLIT[1].spectra()[0]; rec = SPECTRA[q]; mz, it = preprocess(rec)\nplt.figure(figsize=(9, 3)); plt.vlines(mz, 0, it); plt.axvline(rec.precursor_mz, ls='--', c='grey')\nplt.title(f'{q} {rec.adduct} precursor {rec.precursor_mz:.4f}'); plt.xlabel('m/z'); plt.ylabel('sqrt intensity'); plt.show()"),
("md", "`M1_signal`: mean within-list percentile of the truth per feature (0.5 = no signal; below 0.5 = lower values help, e.g. ppm error)."),
("code", "CELL.log[-1]['out']"),
]),
"02_library_and_modules_M2_M6.ipynb": ("Shared library and modules M2-M6 (cells 2-29)", """
Goal: build the shared spectral library (train identities, held-out identities masked) and run the self-tests of M2-M6 on a molecule-grouped split.""", [
("code", "run_cells(29)"),
("code", "import pandas as pd\npd.DataFrame(SELFTESTS).T"),
("code", "pd.DataFrame([dict(cell=r['cell'], title=r['title'], **{k: v for k, v in r['out'].items() if k.endswith('_signal')}) for r in CELL.log if any(k.endswith('_signal') for k in r['out'])])"),
("code", "print('library vectors', LIB.V.shape, '| identities', len(set(LIB.keys.tolist())))"),
]),
"03_m7_constraints_funnel.ipynb": ("M7: seven frameworks, rules and the reduction funnel (cells 2-37)", """
Goal: see every rule (one rule ID in exactly one framework), the status of each rule for one query's list, and the funnel
N0 -> N7 per population (retrieved vs generated, never mixed), with order dependence and the 1/k (Shapley) attribution.""", [
("code", "run_cells(37)"),
("code", "import pandas as pd\npd.DataFrame([dict(rule=r, framework=v['framework'], hard=v['hard']) for r, v in M7_RULES.items()])"),
("code", "q = SPLIT[1].spectra()[0]; sub = SPLIT[1].take([i for i, s in enumerate(SPLIT[1].spec_id) if s == q])\nids, S, P = evaluate_rules(sub, upstream_for(sub, SPLIT[0]))\nst = pd.DataFrame(S.T, columns=ids).replace({int(s): s.name for s in Status}); st.insert(0, 'formula', [MOL[k]['formula'] for k in sub.mol_key]); st.insert(0, 'is_truth', sub.label == 1); st"),
("code", "for pop, f in M7_FUNNEL.items():\n    print(pop, {k: f[k] for k in ('N0', 'N7', 'F', 'U', 'reduction_pct', 'reduction_range_pct')})\n    display(pd.DataFrame(f['sequential'])); print('Shapley 1/k:', f['shapley_1_over_k'])"),
("code", "seed = sub.mol_key[0]; print('seed', MOL[seed]['formula'])\nhits = generate([seed], MOL[seed]['mass'] + 14.01565, tol_ppm=10, max_steps=1)\n[(MOL[h]['formula'], GENERATED[h][1]) for h in hits][:10]"),
]),
"04_m8_snas_neighbours.ipynb": ("M8 = SNAS: spectral neighbours and analogue support (cells 2-41)", """
Goal: for one held-out query, list its spectral neighbours in the training library (the query and held-out identities are never neighbours),
their structural similarity to the truth and their formula difference, and the mined biotransformation rules.""", [
("code", "run_cells(41)"),
("code", "import pandas as pd\nq = SPLIT[1].spectra()[0]; t = SPLIT[1].truth_key[list(SPLIT[1].spec_id).index(q)]\nidx, sims = get_neighbours(q, exclusion_for(SPLIT[0]))\nT = tanimoto_csr(fp_counts(t), LIB.B[idx])[0] if len(idx) else []\npd.DataFrame(dict(neighbour=LIB.keys[idx], formula=[MOL[k]['formula'] for k in LIB.keys[idx]], spectral_cosine=sims, tanimoto_to_truth=T,\n                  formula_delta=[formula_delta(t, k) for k in LIB.keys[idx]], delta_is_rule=[formula_delta(t, k) in RULES for k in LIB.keys[idx]]))"),
("code", "sorted(RULES, key=str)[:20]"),
]),
"05_m9_top100_natural_order.ipynb": ("M9: top-100 candidate construction, energy chemistry and natural order (cells 2-45)", """
Goal: build the candidate list of a query from five channels (A catalogue, B SNAS neighbours, C predicted fingerprint, D biosynthetic generation,
E de-novo when licensed), order it by the natural logic (adduct/energy consistency -> formula tier -> evidence decile -> parsimony -> ppm),
and read recall with the truth never forced in: D1 catalogue as-is, D2 truth removed from catalogue and library.""", [
("code", "run_cells(45)"),
("code", "import pandas as pd\npd.DataFrame({c: {k: v for k, v in M9_RECALL[c].items() if not isinstance(v, dict)} for c in ('D1', 'D2')})"),
("code", "pd.DataFrame({c: {**M9_RECALL[c]['recall_at'], **{f'mrr25_{k}': v for k, v in M9_RECALL[c]['within_list_mrr25'].items()}} for c in ('D1', 'D2')})"),
("code", "for q in SPLIT[1].spectra()[:3]: m9_peek(q); print()"),
("md", "### Natural order versus score order for one query\nThe list order is a setting (`CFG['m9_order']`); `m9_recall.json` reports both orders side by side."),
("code", "q = SPLIT[1].spectra()[0]; c = M9_FIT.context(q)\nnat = sorted(c['union'], key=c['natural_pos'].get)[:10]; sco = sorted(c['union'], key=c['score_pos'].get)[:10]\npd.DataFrame(dict(natural=[MOL[k]['formula'] for k in nat], score=[MOL[k]['formula'] for k in sco]))"),
("code", "q = SPLIT[1].spectra()[0]; t = SPLIT[1].truth_key[list(SPLIT[1].spec_id).index(q)]\npd.DataFrame([energy_features(q, k) for k in [t] + M9_FIT.construct(q)[:5]], columns=ENERGY_FEATS, index=['truth'] + [f'cand{i}' for i in range(1, 6)])"),
]),
"06_fusion_validation_audit.ipynb": ("Fusion, validation, ablation and audit (cells 2-60)", """
Goal: the full chain: out-of-fold features, Atlas Fusion, leakage suite, ablation with bootstrap gain, the end-to-end dev MRR@25 on M9 lists,
and the audit receipt. In debug mode the sizes are small, so the numbers are a smoke check, not a result. A submission is never written from a debug run.""", [
("code", "run_cells(60)"),
("code", "CELL.table()[['cell', 'title', 'status', 'seconds', 'peak_mb']]"),
("code", "import json\naudit = json.loads((WORK / 'audit.json').read_text())\n{k: audit[k] for k in ('scope', 'target', 'm9_end_to_end', 'leakage', 'skipped_cells', 'pending_modules')}"),
("code", "import pandas as pd\npd.DataFrame(audit['ablation'])"),
]),
}

def build():
    names = []
    for name, (title, intro, body) in EXAMPLES.items():
        nb = nbformat.v4.new_notebook(); nb.metadata["kernelspec"] = dict(name="python3", display_name="Python 3", language="python")
        nb.metadata["colab"] = dict(name=name, provenance=[])
        nb.cells.append(nbformat.v4.new_markdown_cell(f"# CASMI26 example: {title}\n{badge(name)}\n{intro.strip()}\n\nReal data only: there is no synthetic fallback anywhere."))
        nb.cells.append(nbformat.v4.new_code_cell(SETUP))
        for kind, src in body:
            nb.cells.append(nbformat.v4.new_markdown_cell(src) if kind == "md" else nbformat.v4.new_code_cell(src))
        nbformat.validate(nb); nbformat.write(nb, os.path.join(HERE, name)); names.append(name)
    with open(os.path.join(HERE, "README.md"), "w") as f:
        f.write("# Colab examples for the unified CASMI26 notebook\n\nEach example runs the cells of `../casmi26_unified_m1_m9.ipynb` up to one stage "
                "(single source of truth) and then shows that stage. Debug sizes by default (`CASMI_DEBUG=1`).\n\n"
                "Colab: add the secret `KAGGLE_API_TOKEN`; the unified notebook comes from Drive (`MyDrive/casmi26_unified_colab/`) or from the private repo "
                "(secret `GITHUB_TOKEN`). Regenerate with `python build_examples.py`.\n\n| notebook | stage | Colab |\n|---|---|---|\n")
        for n in names: f.write(f"| `{n}` | {EXAMPLES[n][0]} | {badge(n)} |\n")
    print("wrote", len(names), "examples")
if __name__ == "__main__": build()
