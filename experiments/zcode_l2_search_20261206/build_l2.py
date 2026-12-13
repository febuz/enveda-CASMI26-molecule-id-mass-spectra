"""Assemble the L2 search-projection proof notebook (zcode, 06-12). Same sealed-source pattern; CPU only; no slots.

Inputs: kernel_sources casmi26-own-fp-prepare-20261204 (the prepared arrays). The UltraMS-Search checkpoint is fetched
in-kernel from HF (pinned repo, sha recorded). Usage: python build_l2.py | --run-local <prepared_root> <outdir>
"""
from pathlib import Path
import ast, hashlib, json, os, sys, uuid

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SLUG = 'casmi26-l2-search-proof'
SEALED = {'runtime_contract.py': 'own_engine2_recovery_20261205/runtime_contract.py',
          'recovered_prepare/common.py': 'own_engine2_recovery_20261205/recovered_prepare/common.py',
          'recovered_prepare/config.json': 'own_engine2_recovery_20261205/recovered_prepare/config.json',
          'recovered_prepare/prepare.py': 'own_engine2_recovery_20261205/recovered_prepare/prepare.py',
          'recovered_prepare/source_binding.json': 'own_engine2_recovery_20261205/recovered_prepare/source_binding.json',
          'engine2_mass.py': 'zcode_engine2_proof_20261205/engine2_mass.py',
          'ums_load_kaggle.py': 'zcode_l2_search_20261206/ums_load_kaggle.py',
          'l2_eval.py': 'zcode_l2_search_20261206/l2_eval.py'}
KERNEL_SOURCES = ['develuse/casmi26-own-fp-prepare-20261204']

SEALED_CELL = '''# Gezegelde bron: niet aanpassen. Elke sha256 wordt hier gecontroleerd; wijkt er één af, dan stopt dit notebook.
import sys, os, json, time, hashlib
from pathlib import Path
import numpy as np
FILES = %r
SRC = Path('/tmp/l2_source'); SRC.mkdir(exist_ok=True)
SOURCE_HASHES = {}
for name, (digest, text) in FILES.items():
    assert hashlib.sha256(text.encode()).hexdigest() == digest, 'gezegelde bron gewijzigd: ' + name
    path = SRC/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
    SOURCE_HASHES[name] = digest
sys.path.insert(0, str(SRC))
import subprocess
try:
    import polars
except ImportError:
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'polars==1.35.2'], check=True)
from runtime_contract import engine2_load_prepared, ROLE_NAMES
from recovered_prepare.common import ADDUCTS
import ums_load_kaggle as UK
import l2_eval as L2

def find_one(name, marker=None):
    hits = [p for p in INPUT.rglob(name) if marker is None or marker in str(p)]
    if len(hits) != 1:
        raise FileNotFoundError(f'verwacht precies een {name} onder {INPUT}, gevonden {len(hits)}')
    return hits[0]

def show(rows, title='', columns=None):
    rows = list(rows)
    if not rows:
        print(title or '', '(leeg)')
        return
    columns = columns or [k for k, v in rows[0].items() if not isinstance(v, (dict, list))]
    def cell(value):
        return '-' if value is None else (f'{value:.4f}' if isinstance(value, float) else str(value))
    table = [[cell(r.get(c)) for c in columns] for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in table)) for i, c in enumerate(columns)]
    if title:
        print('\\n' + title)
    print('  '.join(c.ljust(w) for c, w in zip(columns, widths)))
    for row in table:
        print('  '.join(v.ljust(w) for v, w in zip(row, widths)))

def rank_metrics(rank, n_cand, min_n=2):
    ok = np.isfinite(rank) & (n_cand >= min_n)
    if not ok.any():
        return {'n': 0}
    r = rank[ok]
    return {'n': int(ok.sum()), 'top1': round(float((r == 1).mean()), 4), 'mrr': round(float((1/r).mean()), 4),
            'recall5': round(float((r <= 5).mean()), 4), 'chance_top1': round(float((1/n_cand[ok]).mean()), 4)}

def bootstrap_delta(a, b, n_cand, iid, n_boot=2000, seed=20261205):
    ok = np.isfinite(a) & np.isfinite(b) & (n_cand >= 2)
    if not ok.any():
        return {'n': 0}
    delta = (a[ok] == 1).astype(np.float64) - (b[ok] == 1).astype(np.float64)
    identities, inverse = np.unique(np.asarray(iid)[ok], return_inverse=True)
    total = np.bincount(inverse, weights=delta); count = np.bincount(inverse)
    draws = np.random.default_rng(seed).integers(0, len(identities), (n_boot, len(identities)))
    samples = total[draws].sum(1) / count[draws].sum(1)
    return {'n': int(ok.sum()), 'identities': int(len(identities)), 'delta_top1': round(float(delta.mean()), 4),
            'lo90': round(float(np.quantile(samples, .05)), 4), 'hi90': round(float(np.quantile(samples, .95)), 4)}
INPUT = Path(os.environ.get('L2_INPUT', '/kaggle/input'))
OUTPUT = Path(os.environ.get('L2_OUTPUT', '/kaggle/working'))
print('Gezegelde bron:', len(FILES), 'bestanden, hashes kloppen; numpy', np.__version__)
'''

CELLS = [
    ('markdown', '# L2 bewijs: rangschikt de UltraMS-Search projectie het juiste molecuul binnen zelfde-massa-pools beter dan cosine?\n\n'
                 '**De vraag.** De 512-d UltraAtlas zoekprojectie (spectrum-tot-spectrum cosine) als analoogkanaal, gemeten tegen onze productie-similarity (binned cosine) en de modified cosine van het analoogkanaal, op dezelfde dev-groepen als het engine-2-bewijs.\n\n'
                 '**Wat het niet doet.** Geen sloten, geen holdout, geen training, geen inzending. Vooraf vastgelegd in `PREREGISTRATION_L2.md`.\n\n'
                 '**Kader.** L2 van de kanalen-audit: het search-checkpoint is door niemand eerder gemeten (E1U is bewust search-vrij). Het checkpoint komt rechtstreeks van HuggingFace op de gepinde revisie; de sha256 wordt gemeten en gerapporteerd.'),
    ('code', "import os\nSEED = 20261205\nMASS_PPM = 10.0\nMASS_MIN_DA = 0.003\nMAX_GROUPS = 3000\nBOOT = 2000\nprint('Instellingen:', SEED, MASS_PPM, MASS_MIN_DA, MAX_GROUPS, BOOT)"),
    ('markdown', '## 0. Bevroren bron\n\nGroepdefinities, piekcontract en massa komen uit de gezegelde cel hieronder (contract van Codex, massa van productie, groepen/metrics uit het engine-2-bewijs, de HF-loader). **Niet aanpassen.**'),
    ('code', None),   # sealed cell
    ('markdown', '## Rekenfuncties (mag je lezen en wijzigen)\n\n`ums_load_kaggle.py`: pinned HF-fetch + sha-meting + fp32-CPU-load. `l2_eval.py`: search-embedding, binned cosine, modified cosine, groepen.'),
    ('code', "import time\nSTART = time.monotonic()\nreceipt_path = find_one('preparation_receipt.json', 'prepare')\ndata = engine2_load_prepared(receipt_path.parent, verify=True)\nreceipt = data['receipt']\nprint('Voorbereide data:', receipt_path.parent, '| identiteiten:', f\"{receipt['identities']:,}\", '| bruikbaar:', f\"{receipt['usable_spectra']:,}\")"),
    ('code', "groups = L2.build_groups(data)\nSELECTED = L2.select_groups(groups, 'dev', MAX_GROUPS, SEED)\nprint(f\"dev-groepen: {int((groups['role'] == 2).sum())} totaal, {len(SELECTED)} meedoend\")"),
    ('code', "mz_arr = data['mz']; it_arr = data['intensity']; prec = data['meta']['precursor']\nmasses = np.asarray(data['masses'], np.float64); order_m = np.argsort(masses, kind='stable'); sorted_mass = masses[order_m]\nfirst_view = {}\nfor r in np.flatnonzero(data['meta']['valid'].astype(bool)):\n    iid = int(data['meta']['iid'][r])\n    if iid not in first_view:\n        first_view[iid] = int(r)\nSELECTED = SELECTED[np.isfinite(groups['mass'][SELECTED])]\nqueries, query_rows, cands_per = [], [], []\nfor g in SELECTED:\n    q = groups['mass'][g]; tol = max(MASS_MIN_DA, MASS_PPM*1e-6*abs(q))\n    cands = order_m[np.searchsorted(sorted_mass, q-tol, 'left'):np.searchsorted(sorted_mass, q+tol, 'right')]\n    cands = np.asarray([int(c) for c in cands if int(c) in first_view])   # identities without usable spectra cannot be spectrally scored\n    cands_per.append(cands)\n    qrow = int(groups['rows'][g][0]); query_rows.append(qrow)\n    queries.append((np.asarray(mz_arr[qrow]), np.asarray(it_arr[qrow]), float(prec[qrow])))\nall_cand_rows = sorted({first_view[int(c)] for cands in cands_per for c in cands if int(c) in first_view})\nrow_of = {r: j for j, r in enumerate(all_cand_rows)}\nprint(f'queries: {len(queries)} | unieke kandidaatspectra: {len(all_cand_rows)}')"),
    ('code', "model, SEARCH_SHA = UK.load('cpu')\nprint('search-checkpoint sha256:', SEARCH_SHA)\nE_q, ok_q = L2.embed_search(model, queries)\nE_c, ok_c = L2.embed_search(model, [(np.asarray(mz_arr[r]), np.asarray(it_arr[r]), float(prec[r])) for r in all_cand_rows])\nprint('embeddings:', E_q.shape, E_c.shape, '| geweigerd:', int((~ok_q).sum()), '+', int((~ok_c).sum()))"),
    ('code', "import numpy as np\nS = np.full((len(SELECTED), len(all_cand_rows)), -1.0); C = np.full_like(S, -1.0); M = np.full_like(S, -1.0)\nfrom l2_eval import binned_cosine, modified_cosine\nfor gi, g in enumerate(SELECTED):\n    qrow = query_rows[gi]\n    for j, c in enumerate(cands_per[gi]):\n        crow = first_view[int(c)]\n        jcol = row_of[crow]\n        S[gi, jcol] = float(E_q[gi] @ E_c[jcol] / (np.linalg.norm(E_q[gi]) * np.linalg.norm(E_c[jcol]) or 1.0)) if np.isfinite(E_q[gi]).all() and np.isfinite(E_c[jcol]).all() else -1.0\n        C[gi, jcol] = binned_cosine(np.asarray(mz_arr[qrow]), np.asarray(it_arr[qrow]), np.asarray(mz_arr[crow]), np.asarray(it_arr[crow]))\n        M[gi, jcol] = modified_cosine(np.asarray(mz_arr[qrow]), np.asarray(it_arr[qrow]), float(prec[qrow]), np.asarray(mz_arr[crow]), np.asarray(it_arr[crow]), float(prec[crow]))\nprint('scorematrices klaar:', S.shape, '| zoekparen met eindige embedding:', int((S > -1).sum()))"),
    ('code', "def ranks_of(matrix):\n    r = np.full(len(SELECTED), np.nan)\n    for gi, g in enumerate(SELECTED):\n        cands = cands_per[gi]\n        t = int(np.flatnonzero(cands == groups['iid'][g])[0]) if np.any(cands == groups['iid'][g]) else -1\n        if t < 0:\n            continue\n        pool = np.asarray([matrix[gi, row_of[first_view[int(c)]]] for c in cands])\n        r[gi] = 1 + int((pool > pool[t]).sum()) + int(((pool == pool[t]) & (cands < cands[t])).sum())\n    return r\nRANKS = {name: ranks_of(M) for name, M in (('SEARCH', S), ('COSINE', C), ('MCOS', M))}\nmass_order = np.argsort(groups['mass'][SELECTED], kind='stable')\nfor name, M in (('SEARCH', S), ('COSINE', C)):\n    sh = np.empty_like(M); sh[mass_order] = M[np.roll(mass_order, 1)]\n    RANKS[name + '_shuffle'] = ranks_of(sh)\ncnt = []\nfor g in SELECTED:\n    q = groups['mass'][g]; tol = max(MASS_MIN_DA, MASS_PPM*1e-6*abs(q))\n    cnt.append(len(order_m[np.searchsorted(sorted_mass, q-tol, 'left'):np.searchsorted(sorted_mass, q+tol, 'right')]))\nn_cand = np.asarray(cnt)\nshow([{'arm': name, **rank_metrics(RANKS[name], n_cand, 2)} for name in RANKS], title='Top-1 binnen zelfde-massa-pools (>=2 kandidaten)')"),
    ('code', "iid = groups['iid'][SELECTED]\nGATE = {'SEARCH vs COSINE': bootstrap_delta(RANKS['SEARCH'], RANKS['COSINE'], n_cand, iid, BOOT, SEED),\n        'SEARCH vs MCOS': bootstrap_delta(RANKS['SEARCH'], RANKS['MCOS'], n_cand, iid, BOOT, SEED),\n        'SEARCH vs SEARCH_shuffle': bootstrap_delta(RANKS['SEARCH'], RANKS['SEARCH_shuffle'], n_cand, iid, BOOT, SEED)}\nGATE['informatief'] = GATE['SEARCH vs COSINE']['lo90'] > 0\nfor k, v in GATE.items():\n    if isinstance(v, dict):\n        print(f\"{k}: {v['delta_top1']:+.4f} [{v['lo90']:+.4f}, {v['hi90']:+.4f}]\")\nprint('SEARCH-informatief:', GATE['informatief'])"),
    ('code', "import polars as pl\nOUTPUT.mkdir(parents=True, exist_ok=True)\nframe = pl.DataFrame({'group': SELECTED, 'iid': groups['iid'][SELECTED], 'n_cand': n_cand,\n                      **{f'rank_{name}': RANKS[name] for name in RANKS}})\nframe.write_parquet(OUTPUT/'per_query.parquet')\nsummary = {'builder': 'zcode', 'design': 'PREREGISTRATION_L2.md', 'config': {'seed': SEED, 'mass_ppm': MASS_PPM, 'max_groups': MAX_GROUPS, 'boot': BOOT},\n           'source_hashes': SOURCE_HASHES, 'search_ckpt_sha256': SEARCH_SHA,\n           'gate': GATE, 'ranks': {name: rank_metrics(RANKS[name], n_cand, 2) for name in RANKS},\n           'groups_selected': int(len(SELECTED)),\n           'holdout_evaluated': False, 'model_selection': False, 'official_submission': False,\n           'pandas_imported': 'pandas' in sys.modules, 'seconds': round(time.monotonic()-START, 1)}\n(OUTPUT/'l2_search_summary.json').write_text(json.dumps(summary, indent=1, default=float))\nprint('Klaar in', summary['seconds'], 's ->', OUTPUT/'l2_search_summary.json')"),
]


def sealed_files():
    files = {}
    for name, relative in SEALED.items():
        text = (ROOT/'experiments'/relative).read_text()
        digest = hashlib.sha256(text.encode()).hexdigest()
        files[name] = (digest, text)
    return files


def cells():
    files = sealed_files()
    for kind, text in CELLS:
        if kind == 'code' and text is None:
            yield ('code', SEALED_CELL % files)
        else:
            yield (kind, text)


def notebook():
    body = []
    for kind, text in cells():
        if kind == 'code':
            ast.parse(text)
        cell = {'cell_type': kind, 'id': str(uuid.uuid5(uuid.NAMESPACE_URL, SLUG+str(len(body))))[:8],
                'metadata': {}, 'source': text.splitlines(True)}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        body.append(cell)
    return {'cells': body, 'metadata': {'kernelspec': {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'},
            'language_info': {'name': 'python'}}, 'nbformat': 4, 'nbformat_minor': 5}


def build():
    out = HERE/'kaggle'/SLUG; out.mkdir(parents=True, exist_ok=True)
    nb = notebook()
    (out/'notebook.ipynb').write_text(json.dumps(nb, indent=1))
    title_slug = 'casmi26-l2-search-proof-20261206'
    meta = {'id': 'develuse/'+title_slug, 'title': 'CASMI26 L2 Search Proof 20261206', 'code_file': 'notebook.ipynb', 'language': 'python',
            'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': False, 'enable_internet': True,
            'dataset_sources': [], 'kernel_sources': KERNEL_SOURCES, 'competition_sources': []}
    (out/'kernel-metadata.json').write_text(json.dumps(meta, indent=2))
    manifest = {'builder': 'zcode', 'purpose': 'read-only L2 search-projection panel proof (PREREGISTRATION_L2.md)',
                'notebook_sha256': hashlib.sha256((out/'notebook.ipynb').read_bytes()).hexdigest(),
                'sealed_sources': {name: d for name, (d, _) in sealed_files().items()},
                'inputs': {'kernel_sources': KERNEL_SOURCES},
                'gpu': False, 'training': False, 'holdout_evaluated': False, 'official_submission': False}
    (out/'build_manifest.json').write_text(json.dumps(manifest, indent=2))
    print(json.dumps({k: manifest[k] for k in ('notebook_sha256',)} | {'cells': len(nb['cells']), 'folder': str(out)}))


def run_local(root, output):
    import shutil, tempfile
    root, output = Path(root).resolve(), Path(output).resolve(); output.mkdir(parents=True, exist_ok=True)
    fake = Path(tempfile.mkdtemp(prefix='l2_fake_input_'))/'input'
    shutil.copytree(root, fake/'prepare'/'own_inputs')
    os.environ['L2_INPUT'] = str(fake); os.environ['L2_OUTPUT'] = str(output)
    namespace = {'__name__': '__notebook__'}
    for kind, text in cells():
        if kind == 'code':
            exec(compile(text, '<cell>', 'exec'), namespace)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--run-local':
        run_local(sys.argv[2], sys.argv[3])
    else:
        build()
