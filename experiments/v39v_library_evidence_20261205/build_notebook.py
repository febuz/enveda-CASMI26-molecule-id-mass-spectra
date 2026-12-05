"""Build the complete V39v Kaggle notebook from frozen V39s and local sources."""
import ast
import copy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / "experiments/c10_library_all_20261205/kaggle/casmi26-v39s-v33a-library-hybrid"
SLUG = "casmi26-v39v-v39s-external-evidence"
CANDIDATE = "V39v-V39s-ExternalEvidence"
GNPS = "taeyangg4/casmi26-extlib-gnps-full"
MASSBANK = "samartalwar/casmi-2026-spectral-library-massbankharmonized"


def markdown(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.splitlines(True)}


def code(text):
    ast.parse(text)
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [], "source": text.splitlines(True)}


def build_notebook():
    notebook = json.loads((BASE / "notebook.ipynb").read_text())
    metadata = json.loads((BASE / "kernel-metadata.json").read_text())
    base_hash = hashlib.sha256((BASE / "notebook.ipynb").read_bytes()).hexdigest()
    assert base_hash.startswith("0b50013f"), base_hash
    cells = copy.deepcopy(notebook["cells"])
    for cell in cells:
        cell["source"] = "".join(cell["source"]).replace("V39s-V33a-LibHybrid", CANDIDATE).splitlines(True)
    metadata.update(id="develuse/" + SLUG, title="CASMI26 V39v V39s External Evidence", builder_agent="codex")
    metadata["dataset_sources"] += [GNPS, MASSBANK]
    setup = "".join(cells[3]["source"])
    setup = setup.replace("and p.name!='develuse'", "and p.name not in ('develuse', 'taeyangg4', 'samartalwar')")
    setup += "MASSBANK=next(p.parent for p in INPUT.rglob('spectra.parquet') if 'massbankharmonized' in str(p))\n"
    setup += "GNPS=next(p.parent for p in INPUT.rglob('ext_meta.parquet') if 'extlib-gnps' in str(p))\n"
    cells[3] = code(setup)
    policy_text = "".join(cells[4]["source"])
    tree = ast.parse(policy_text)
    assignment = next(node for node in tree.body if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "source_registry" for target in node.targets))
    registry = ast.literal_eval(assignment.value)
    registry["source:gnps"] = {"dependencies": [], "evidence": "Public GNPS spectral libraries with accession and record-level provenance. Host rulings 760376 and 763616. Runtime excludes GNPS-NIST14-MATCHES under the current project allowlist.", "nist_status": "excluded_by_documented_lineage"}
    registry["source:massbank"] = {"dependencies": [], "evidence": "MassBank-data public releases with per-record licences. Runtime retains MS2 ESI/APCI/APPI and the reviewed licence allowlist. ND records excluded.", "nist_status": "excluded_by_documented_lineage"}
    registry[GNPS] = {"dependencies": ["source:gnps", "source:massbank"], "evidence": "Pinned ext_meta.parquet, ext_mz.npy, ext_in.npy checked against SHA256SUMS and reviewed fixed hashes. Source filtering matches V27a. BUILD.json and record provenance supplied upstream.", "nist_status": "excluded_by_documented_lineage"}
    registry[MASSBANK] = {"dependencies": ["source:massbank"], "evidence": "spectra.parquet SHA256 6ebb46b32ddd344d988c3bdb90e7160d4ce46e6d0b900a1217607aa2234c9477; MassBank rebuild script included alongside this candidate. Bit-identical reconstruction from the original release remains unverified.", "nist_status": "excluded_by_documented_lineage"}
    references = metadata["dataset_sources"] + metadata["kernel_sources"] + ["competition:" + ref for ref in metadata["competition_sources"]]
    lines = policy_text.splitlines(True)
    lines[assignment.lineno - 1:assignment.end_lineno] = ["source_registry = " + repr(registry) + "\n"]
    policy_text = "".join(lines)
    begin = policy_text.index("source_policy_report = sp.validate_sources(")
    end = policy_text.index("\n", begin)
    policy_text = policy_text[:begin] + "source_policy_report = sp.validate_sources(" + repr(references) + ", source_registry)" + policy_text[end:]
    cells[4] = code(policy_text)
    embedded = ""
    sources = {}
    for name in ("library_helpers.py", "library_evidence.py"):
        text = (HERE / name).read_text()
        ast.parse(text)
        sources[name] = hashlib.sha256(text.encode()).hexdigest()
        embedded += "(PROJECT/" + repr(name) + ").write_text(" + repr(text) + ")\n"
    packages = ["scipy", "lightgbm", "torch", "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "filelock", "fsspec", "nvidia", "triton", "functorch", "torchgen"]
    retrieve = "evidence_started=time.time()\n"
    retrieve += "evidence_runtime=[sys.executable,str(PROJECT/'isolated_catalog_runtime.py'),'--worker',str(PROJECT/'library_evidence.py'),'--pinned',str(PINNED),'--extra-packages-json'," + repr(json.dumps(packages)) + ",'--timeout-seconds','3600']\n"
    retrieve += "evidence_args=['--phase','retrieve','--test',str(TEST),'--out',str(WORK),'--massbank',str(MASSBANK),'--gnps',str(GNPS)]\n"
    retrieve += "subprocess.run(evidence_runtime+['--args-json',json.dumps(evidence_args)],check=True,timeout=3660)\n"
    fuse = "subprocess.run(evidence_runtime+['--args-json',json.dumps(['--phase','fuse','--out',str(WORK)])],check=True,timeout=3660)\n"
    fuse += "audit=json.loads((WORK/'submission_audit.json').read_text())\naudit['wall_seconds']=time.time()-evidence_started\n(WORK/'submission_audit.json').write_text(json.dumps(audit,indent=2))\n"
    fuse += "manifest=json.loads((WORK/'source_manifest.json').read_text())\nmanifest.update(" + repr(sources) + ")\n(WORK/'source_manifest.json').write_text(json.dumps(manifest,indent=2))\nprint(json.dumps(audit['external_fusion'],indent=2))\n"
    notebook["cells"] = [
        markdown("# V39v — volledige bibliotheken en spectraal bewijs\n\nDeze kandidaat bouwt op V39s, officieel 0,385. Eerst worden GNPS en MassBank doorzocht. Daarna draait de volledige V39s-keten op de actuele testinvoer. De laatste stap voegt kandidaten samen per metriekidentiteit. De drempels zijn vooraf vastgelegd. De run levert uitvoerbewijs. De nieuwe leaderboardscore volgt na inzending.\n"),
        markdown("## Software en metriek\n\nDe broncode van de V39s-engines wordt hieronder uitgepakt. RDKit 2026.03.3 bepaalt de identiteit. De productieprocessen gebruiken een geïsoleerde Python-omgeving met Polars en Arrow.\n"),
        cells[1], cells[2], cells[3],
        markdown("## Herkomst en vaste invoerbestanden\n\nDe bronregistratie omvat de bestaande modellen en de twee externe spectrale bibliotheken. GNPS-bestanden moeten hun vaste hashes en SHA256SUMS halen. MassBank wordt gecontroleerd tegen de eerder vastgelegde SHA256. De bestaande regel over de 117 GNPS-NIST14-MATCHES-records blijft toegepast.\n"),
        cells[4], code(embedded),
        markdown("## Externe kandidaten ophalen\n\nVoor elke neutrale massa zoeken beide bibliotheken binnen 10 ppm, met 0,003 Da als ondergrens. Overeenkomsten vereisen dezelfde polariteit en minstens zes fragmentparen binnen 0,01 Da. Dubbele bibliotheekrecords tellen één keer per queryspectrum en molecuulidentiteit. De audit telt werkelijk geladen spectra en gevonden kandidaten.\n"),
        code(retrieve),
        markdown("## Volledige basisrangschikking\n\nDe directe zoekstap gebruikt alle trainingsspectra uit V39s. Analoge buren en de CSI-achtergrondprior gebruiken dezelfde selectie als V39s. Alle testmoleculen doorlopen de volledige ensembleketen met FULL_LIMIT=0.\n"),
        cells[5],
        markdown("## Fusie op basis van extern bewijs\n\nEen externe kandidaat mag bovenaan komen vanaf cosinus 0,85 en een marge van 0,03 ten opzichte van de volgende externe identiteit. De bestaande library lock beschermt sterke trainingsmatches. Maximaal twee nieuwe kandidaten kunnen vanaf rang vijf worden ingevoegd, bij cosinus 0,78 en steun uit minstens twee queryspectra of beide bronnen.\n"),
        code(fuse),
        markdown("## Experimenten en controleerbare uitkomsten\n\n`fusion_stages.jsonl` bevat per molecuul de basis, MassBank alleen, GNPS alleen en de gezamenlijke uitkomst. De bronvarianten beperken ondersteuning conservatief tot één query om overdracht van gezamenlijke bewijskracht te voorkomen. `external_retrieval_audit.json` telt de gelezen data. `submission_audit.json` telt rang-1-wijzigingen en nieuwe top-25-identiteiten. Klassenscores en MRR blijven onbekend zonder labels. De zichtbare testmoleculen bepalen geen drempels.\n")
    ]
    for cell in notebook["cells"]:
        if cell["cell_type"] == "code":
            ast.parse("".join(cell["source"]))
            cell.update(outputs=[], execution_count=None)
    out = HERE / "kaggle" / SLUG
    out.mkdir(parents=True, exist_ok=True)
    (out / "notebook.ipynb").write_text(json.dumps(notebook, indent=1) + "\n")
    (out / "kernel-metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    (out / "source_registry.json").write_text(json.dumps(registry, indent=2) + "\n")
    sys.path.insert(0, str(ROOT / "experiments/final_notebook"))
    from source_policy import validate_sources
    from submission_policy_snapshot import validate_snapshot_policy
    policy = validate_sources(references, registry)
    check = validate_snapshot_policy(out / "notebook.ipynb", references, registry, policy)
    assert check["matches_logged_snapshot"] and check["reachable_approvals_unchanged"]
    digest = hashlib.sha256((out / "notebook.ipynb").read_bytes()).hexdigest()
    manifest = {"candidate": CANDIDATE, "builder_agent": "codex", "generated_notebook_sha256": digest, "notebook_sha256": digest,
                "base_notebook_sha256": base_hash, "sources": sources, "policy": policy, "snapshot": check,
                "validation": "source generation and AST parsing only; complete Kaggle execution pending"}
    (out / "build_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps({"directory": str(out), "notebook_sha256": digest, "cells": len(notebook["cells"])}))


if __name__ == "__main__":
    build_notebook()
