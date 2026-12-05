"""Build a documentation-only index from verified Drive notebook records."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'reports/campaign_20261116/account_notebooks_drive.json'
SCOPES = {
    '01': 'CUDA-rekenen en werkelijke hardware',
    '02': 'RDKit-identiteit, tautomeren en adducten (CPU)',
    '03': 'Polars/Arrow/Parquet-contract (CPU)',
    '04': 'Spectrale matching en invarianten (CPU)',
    '05': 'DreaMS CPU/GPU; MIST/GLACIER nog niet uitgevoerd',
    '06': 'Eigen transformer: numeriek, padding en gradient op GPU',
    '07': 'SynapseML: Spark/Arrow, fit en native export (CPU)',
    '08': 'H2O/Sparkling Water: AutoML en MOJO (CPU)',
    '09': 'GFN2-xTB: kleine moleculen en invarianten (CPU)',
    '10': 'Ensemble, MRR en rangschikkingsinvarianten op GPU',
}


def main():
    manifest = json.loads(MANIFEST.read_text())
    rows = manifest['notebooks']
    assert len(rows) == 10
    assert all(r['sha256_readback_verified'] for r in rows)
    table = '\n'.join(
        f"| {r['module']} | {r['account']} | [{r['title'].replace('_', ' ')}]({r['verified_url']}) | {SCOPES[r['module']]} |"
        for r in rows
    )
    source = f'''<div style="background:#173248;color:white;padding:28px;border-radius:16px"><small>CASMI26 · EDWIN HAUWERT</small><h1>Modulaire tests · notebookindex</h1><p>Tien afzonderlijke notebooks, acht toegewezen Gmail-accounts</p></div>

De bronbestanden zijn op Drive teruggelezen en met SHA-256 gecontroleerd.
De huidige Drive-koppeling is **develusey@gmail.com**. Modules **04, 09 en 10**
zijn aan dat account toegewezen. De twee werkadressen zijn vervangen volgens
Edwins keuze; hun toegangsbeleid wordt niet aangepast.

## Open de toegewezen module

| Nr. | Account | Notebook | Testscope |
| --- | --- | --- | --- |
{table}

## Uitvoeren en resultaat bewaren

1. Open het notebook onder het toegewezen account en kies een **T4 GPU**.
2. Doorloop de Google OAuth-toestemming in de eerste cel. De geverifieerde
   API-identiteit bewijst geen eigenaarschap of beschikbaarheid van runtimequota.
3. Kies **Run all**. Iedere worker schrijft een klein JSON-testbewijs en een log.
4. Bewaar de aangeboden receipts-zip. Lees fouten en niet-uitgevoerde onderdelen;
   een geslaagde contracttest is geen identificatiescore of modelverbetering.

**Colab-uitvoering: nog niet uitgevoerd door deze automatisering.** Er wordt
geen account automatisch aangemeld en geen gratisquota gebundeld. Gebruik de
normale toegestane capaciteit van een interactief gekozen runtime.

Alle notebooks vragen een T4-runtime. RDKit, Spark/LightGBM, H2O en xTB in deze
tests gebruiken daarbij de host-CPU; dat wordt in het meetbewijs vermeld. De
CUDA- en transformercontroles verrichten daadwerkelijk GPU-rekenwerk. Deze
versie bevat geen TPU-implementatie.

## Gedeeld werknotebook en broncode

[GPU/transformer-validatie](https://colab.research.google.com/drive/1qFsXLuBTQLX-5QSw6rxYFniqJbrZwfC3)
bevat de geïntegreerde meetketen en de vaste Kaggle-checkpointcontrole.
[Private GitHub-repository](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra)
bevat alle generators, workers, versiehistorie en meetbewijzen; repositorytoegang
staat los van Drive-toegang. Datasets en modelgewichten blijven op de provider.

De officiële competitiemaat is **MRR@25**. Synthetische fixtures en numerieke
invarianten leveren geen chemische nauwkeurigheid of onderbouwde medaillekans.
'''
    notebook = {
        'nbformat': 4, 'nbformat_minor': 5,
        'metadata': {'colab': {'name': 'CASMI26_00_Index_en_testmatrix.ipynb', 'provenance': []},
                     'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}},
        'cells': [{'cell_type': 'markdown', 'id': hashlib.sha256(source.encode()).hexdigest()[:12],
                   'metadata': {}, 'source': source.splitlines(True)}],
    }
    target = ROOT / 'notebooks/account_modules/CASMI26_00_Index_en_testmatrix.ipynb'
    target.write_text(json.dumps(notebook, indent=1))
    print(json.dumps({'path': str(target), 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
