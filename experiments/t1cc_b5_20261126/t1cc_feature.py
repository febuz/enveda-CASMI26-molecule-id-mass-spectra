"""T1-cc production feature for the final driver (Claude, 26-11; chapter 115 § 6.3). Used only when --t1-dir is given; otherwise never imported.

For one test molecule: the top-K candidates by the label-free FPNet ensemble score get S_cc from both T1-v3 fold models,
S_cc(c) = mean_q S(c, q) - mean_{r in R(c)} S(c, r), q over the molecule's positive-mode [M+H]+ spectra, R(c) = up to POOL positive-mode
[M+H]+ train spectra (one per identity, ordered by sha256(ik14 + 'cc' + row)) with c's molecular formula, identity != c. The final score
becomes score + w * z(S_cc) over the scored candidates (z within the molecule); candidates without S_cc are unchanged.
Same definitions as t1cc_score.py (the evaluation), apart from the query identity, which is unknown at test time.
"""
from __future__ import annotations
import hashlib
import numpy as np
import polars as pl
import torch
from rdkit import Chem, RDLogger
from rdkit.Chem.rdMolDescriptors import CalcMolFormula
from t1_fragments import channels
from t1v3_model import T1B, compact, match_peaks, collate, inst_token, ce_token

RDLogger.DisableLog('rdApp.*'); MH = '[M+H]+'


class T1CC:
    def __init__(self, t1_dir, train, k=50, pool=4, w=0.1, batch=96, device='cpu'):
        self.k, self.pool, self.w, self.batch, self.dev = k, pool, w, batch, device
        self.models = []
        for kk in (0, 1):
            m = T1B().to(device); m.load_state_dict(torch.load(t1_dir/f't1v3_fold{kk}.pt', map_location=device, weights_only=True)); self.models.append(m.eval())
        sch = pl.read_parquet_schema(train)
        cols = [c for c in ('inchikey14', 'molecular_formula', 'adduct', 'ionization_mode', 'instrument_type', 'collision_energy_ev', 'ms2_mzs',
                            'ms2_normalized_intensities', 'precursor_mz') if c in sch]
        t = (pl.scan_parquet(train).with_row_index('rid').select(['rid'] + cols)
             .filter((pl.col('adduct') == MH) & (pl.col('ionization_mode').cast(pl.String).str.to_lowercase() == 'positive')).collect())
        t = t.with_columns(pl.struct(['inchikey14', 'rid']).map_elements(lambda s: hashlib.sha256(f"{s['inchikey14']}cc{s['rid']}".encode()).hexdigest(),
                                                                         return_dtype=pl.String).alias('_h'))
        t = t.sort('_h').group_by('inchikey14', maintain_order=True).head(1)
        self.by_form = {}
        for r in t.iter_rows(named=True):
            self.by_form.setdefault(r['molecular_formula'], []).append(r)
        self.rec, self.form = {}, {}
        self.stats = {'molecules': 0, 'scored_candidates': 0, 'with_cc': 0}

    def _prep(self, s):
        if s not in self.rec:
            try:
                c = channels(s); self.rec[s] = compact(c) if c is not None else None
            except Exception:
                self.rec[s] = None
            m = Chem.MolFromSmiles(s or '')
            if m is not None:
                Chem.RemoveStereochemistry(m)
            self.form[s] = CalcMolFormula(m) if m is not None else None
        return self.rec[s]

    def _score(self, items):
        out = []
        with torch.no_grad():
            for i in range(0, len(items), self.batch):
                b = collate(items[i:i+self.batch], self.dev)
                out.extend(np.mean([m.score_batch(b).cpu().numpy() for m in self.models], axis=0).tolist())
        return out

    def adjust(self, score, records, spectra, fp):
        score = np.asarray(score, np.float64).copy(); self.stats['molecules'] += 1
        qs = [s for s in spectra if s.get('adduct') == MH and str(s.get('ionization_mode', '')).lower() == 'positive']
        if not qs or fp is None:
            return score
        top = np.argsort(-np.asarray(fp, np.float64), kind='stable')[:self.k]
        items, owner = [], []
        for j in top:
            smi = records[int(j)].get('smiles'); rec = self._prep(smi)
            if rec is None:
                continue
            ck = (records[int(j)].get('key') or '')[:14]
            pool = [x for x in self.by_form.get(self.form.get(smi), []) if x['inchikey14'] != ck][:self.pool]
            if len(pool) < 2:
                continue
            for kind, rows in (('q', qs), ('p', pool)):
                for r in rows:
                    pk = match_peaks(rec, r['ms2_mzs'], r['ms2_normalized_intensities'], float(r['precursor_mz']))
                    if pk is not None:
                        items.append((rec, np.asarray([inst_token(r.get('instrument_type')), ce_token(r.get('collision_energy_ev'))]), pk)); owner.append((int(j), kind))
        if not items:
            return score
        vals = self._score(items); acc = {}
        for (j, kind), v in zip(owner, vals):
            acc.setdefault((j, kind), []).append(v)
        cc = {j: np.mean(acc[(j, 'q')]) - np.mean(acc[(j, 'p')]) for j in {j for j, _ in owner} if (j, 'q') in acc and len(acc.get((j, 'p'), [])) >= 2}
        self.stats['scored_candidates'] += len({j for j, _ in owner}); self.stats['with_cc'] += len(cc)
        if len(cc) < 2:
            return score
        js = np.asarray(list(cc)); v = np.asarray([cc[j] for j in js]); zz = (v - v.mean())/(v.std() + 1e-9)
        score[js] += self.w*zz
        return score
