"""Audit of the public 0.511 stack (Claude, 28-11; owner chose "eerst auditen"). Read-only: nothing is submitted or reused.
Target: alexchilton/casmi26-0-511-what-moved-the-board-77-arms (byte-identical copy of junlaii/casmi26-v35-kmax1) as pulled by
lb_research.py, plus every dataset it mounts. Checks:
  1. inputs: dataset sources -> owner, licence, size, files, description keywords (NIST, MoNA, HMDB, NC, scoring/contamination);
  2. embedded code: decode every base64 payload in the notebook (frozen pipeline, modules), list payloads with SHA-256,
     scan all code for network use, writes outside /kaggle/working, reads of hidden-label-like files, NIST handling;
  3. model weights lineage: ICEBERG/GLACIER/FPNet/scorer datasets and what their descriptions say they were trained on.
Outputs: /mnt/pmem1/casmi26/research_lb/audit/{inputs.json, payloads.json, code_flags.json, report.md}"""
from __future__ import annotations
import base64, binascii, glob, hashlib, json, re, sys, time
from pathlib import Path
R = Path('/mnt/pmem1/casmi26/research_lb'); K = R/'kernels/alexchilton__casmi26-0-511-what-moved-the-board-77-arms'; O = R/'audit'; O.mkdir(exist_ok=True)
FLAGS = {
    'network': r'\b(requests\.|urllib\.request|urlopen|http\.client|socket\.|wget |curl |pip install(?! .*whl)|hf_hub_download|kaggle\.api|KaggleApi)',
    'write_outside_working': r'open\(\s*[\'"]/(?!kaggle/working|tmp)[^\'"]+[\'"]\s*,\s*[\'"][wa]',
    'hidden_label_like': r'solution\.csv|answer|ground.?truth|labels?_hidden|test_labels|private_?lb|leak',
    'nist': r'\bnist\d*\b', 'mona': r'\bmona\b', 'hmdb': r'\bhmdb\b', 'enveda_180': r'enveda.?180', 'np_examples': r'np.?examples',
    'test_parquet_label_cols': r'test\.parquet.{0,200}(inchikey|smiles)',
}


def decode_payloads(text):
    out = []
    for m in re.finditer(r"([A-Z0-9_]*B64[A-Z0-9_]*)\s*=\s*(?:\(\s*)?['\"]([A-Za-z0-9+/=\s'\"]{400,})", text):
        raw = re.sub(r"[\s'\"]", '', m.group(2))
        try:
            b = base64.b64decode(raw + '=' * (-len(raw) % 4), validate=False)
        except (binascii.Error, ValueError):
            continue
        out.append((m.group(1), b))
    for m in re.finditer(r"['\"]([A-Za-z0-9+/]{2000,}={0,2})['\"]", text):
        try:
            out.append(('anon_b64', base64.b64decode(m.group(1))))
        except (binascii.Error, ValueError):
            pass
    return out


def main():
    nb = next(K.glob('*.ipynb')); md = json.loads((K/'kernel-metadata.json').read_text())
    cells = json.loads(nb.read_text())['cells']; code = '\n'.join(''.join(c['source']) for c in cells if c['cell_type'] == 'code')
    # 1. inputs
    from kaggle.api.kaggle_api_extended import KaggleApi
    api = KaggleApi(); api.authenticate(); inputs = []
    for ref in md.get('dataset_sources', []):
        owner, slug = ref.split('/', 1); row = {'ref': ref}
        try:
            ds = api.dataset_list(user=owner, search=slug) or []
            d = next((x for x in ds if str(x.ref) == ref), None)
            if d is not None:
                row.update({'licence': str(getattr(d, 'license_name', '')), 'bytes': int(getattr(d, 'total_bytes', 0) or 0),
                            'updated': str(getattr(d, 'last_updated', ''))[:10], 'title': str(getattr(d, 'title', ''))})
            meta_dir = O/'dsmeta'/ref.replace('/', '__'); meta_dir.mkdir(parents=True, exist_ok=True)
            api.dataset_metadata(ref, path=str(meta_dir)); mj = json.loads(next(meta_dir.glob('*.json')).read_text())
            desc = (mj.get('description') or '') + ' ' + (mj.get('subtitle') or '')
            row['licences_meta'] = [l.get('name') for l in mj.get('licenses', [])]
            row['desc_flags'] = sorted({k for k, rx in {'nist': r'\bnist', 'mona': r'\bmona\b', 'hmdb': r'\bhmdb', 'massspecgym': r'massspecgym',
                                                        'nc': r'non.?commercial|by-nc', 'scoring': r'scoring key|contamination|leak|hidden|private'}.items() if re.search(rx, desc, re.I)})
            row['desc_head'] = desc[:400]
        except Exception as e:
            row['error'] = str(e)[:200]
        inputs.append(row); time.sleep(2.0)
    (O/'inputs.json').write_text(json.dumps(inputs, indent=1))
    # 2. embedded payloads + code scan (notebook code plus decoded payloads)
    payloads = []; texts = {'notebook_code': code}
    for name, b in decode_payloads(code):
        h = hashlib.sha256(b).hexdigest(); kind = 'zip' if b[:2] == b'PK' else 'gzip' if b[:2] == b'\x1f\x8b' else 'text' if b[:200].isascii() else 'binary'
        payloads.append({'name': name, 'bytes': len(b), 'sha256': h, 'kind': kind})
        if kind == 'text':
            t = b.decode('utf-8', 'ignore')
            if t.lstrip().startswith('{') and '"cells"' in t[:2000]:
                try:
                    t = '\n'.join(''.join(c['source']) for c in json.loads(t)['cells'] if c['cell_type'] == 'code')
                except Exception:
                    pass
            texts[f'{name}:{h[:12]}'] = t
    (O/'payloads.json').write_text(json.dumps(payloads, indent=1))
    flags = {}
    for src, t in texts.items():
        for k, rx in FLAGS.items():
            hits = [t[max(0, m.start()-90):m.end()+110].replace('\n', ' | ') for m in re.finditer(rx, t, re.I)]
            if hits:
                flags.setdefault(k, []).append({'source': src, 'n': len(hits), 'examples': hits[:3]})
    (O/'code_flags.json').write_text(json.dumps(flags, indent=1))
    lines = ['# Audit public 0.511 stack (read-only)', '', f'Notebook: {nb.name}; code chars {len(code):,}; payloads decoded: {len(payloads)}', '', '## Inputs', '']
    for r in inputs:
        lines.append(f"- `{r['ref']}`: {r.get('licence', '?')} | {r.get('bytes', 0)/1e9:.2f} GB | flags {r.get('desc_flags', [])} | {r.get('error', '')}")
    lines += ['', '## Code flags (counts per source)', '']
    for k, v in flags.items():
        lines.append(f"- **{k}**: " + '; '.join(f"{x['source'][:40]}={x['n']}" for x in v))
    (O/'report.md').write_text('\n'.join(lines)); print('\n'.join(lines))


if __name__ == '__main__':
    main()
