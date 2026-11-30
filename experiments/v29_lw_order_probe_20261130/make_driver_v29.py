#!/usr/bin/env python3
"""Derive the V29 driver from the exact driver embedded in V26e (Claude, 30-11; docs/V29_BESLISPROBE_ONTWERP_2026-11-30.md §9.2).

Single change: an "order transplant" from FPNet-LW v2 (--fpnet-order DIR).
- Wherever FPNet v7 scores a candidate list, the score vector s_v7 is replaced by
  T(s_v7, s_LW) = sort(s_v7)[rank(s_LW)], with s_LW = cos(p_LW_ens, candidate bits).
- Applied (1) in the X7 PubChem window before the H1 rule and (2) on the panel features fp_<family> for the families of
  probs[mid] (after the tf/mlp mix and the CSI blend), with the gaps recomputed.
- The per-query value multiset is unchanged, so the rankers see v7-distributed values. CSI log-odds stays on the v7
  probabilities.
- Flag off (no --fpnet-order) = identical to V26e.

Usage: python3 make_driver_v29.py <embedded_v26e_driver.py> <out.py>"""
import ast, hashlib, sys
src, dst = sys.argv[1], sys.argv[2]; s = open(src).read()
assert hashlib.sha256(s.encode()).hexdigest().startswith('a0436cf7'), 'embedded V26e driver changed'


def once(o, n, what):
    global s
    assert s.count(o) == 1, f'{what}: {s.count(o)}'; s = s.replace(o, n, 1)


FUN = '''

def order_transplant(s_ref, s_ord):
    """V29 (30-11): the values of s_ref (multiset unchanged) re-assigned in the order of s_ord: the k-th best by s_ord gets the
    k-th largest value of s_ref; ties in s_ord are broken by s_ref (descending)."""
    s_ref = np.asarray(s_ref); s_ord = np.asarray(s_ord, np.float64)
    if s_ref.shape != s_ord.shape or s_ref.size < 2:
        return s_ref
    o = np.lexsort((-s_ref.astype(np.float64), -s_ord)); out = np.empty_like(s_ref); out[o] = np.sort(s_ref)[::-1]
    return out


def main():'''
once('\n\ndef main():', FUN, 'insert order_transplant before main')
once("    ap.add_argument('--pubchem-k2', type=int, default=0)\n",
     "    ap.add_argument('--pubchem-k2', type=int, default=0)\n"
     "    ap.add_argument('--fpnet-order', type=Path, default=None, help='V29 (30-11): FPNet-LW dir; its cosine order is transplanted onto the v7 fp scores (X7 window + panel fp_*)')\n", 'args')
once("    probs = fp_probabilities([a.fpnet] + list(a.fpnet_extra or []), spectra_by_mol) if a.fpnet else {}\n",
     "    probs = fp_probabilities([a.fpnet] + list(a.fpnet_extra or []), spectra_by_mol) if a.fpnet else {}\n"
     "    probs_lw = {k_: v_['ens'] for k_, v_ in fp_probabilities([a.fpnet_order], spectra_by_mol).items() if 'ens' in v_} if a.fpnet_order is not None else {}   # V29\n"
     "    ORDSTAT = {'x7': 0, 'panel': 0, 'lw_molecules': len(probs_lw)}   # V29\n", 'probs_lw')
once("pr = next(iter(probs[mid].values())) if 'ens' not in probs[mid] else probs[mid]['ens']; psum = float(pr.sum())",
     "pr = next(iter(probs[mid].values())) if 'ens' not in probs[mid] else probs[mid]['ens']; psum = float(pr.sum()); plw = probs_lw.get(mid); nlw = float(np.linalg.norm(plw)) if plw is not None else 1.; slw = np.full(w.height if w.height <= 30000 else 30000, -1.)   # V29",
     'x7 init')
once("on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)",
     "on = list(PCGEN.GetFingerprint(mm).GetOnBits()); inter = float(pr[on].sum()); sc[i] = inter/(psum+len(on)-inter+1e-6)\n"
     "                            if plw is not None:   # V29: FPNet-LW cosine, the scoring LW was trained for\n"
     "                                slw[i] = float(plw[on].sum())/(nlw*np.sqrt(max(len(on), 1))+1e-9)",
     'x7 loop')
once("                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:",
     "                    if plw is not None and len(slw) == len(sc):   # V29: order transplant on the parsable window rows\n"
     "                        okr = np.ones(len(sc), bool); okr[unparsable] = False\n"
     "                        if okr.sum() > 1:\n"
     "                            sc[okr] = order_transplant(sc[okr], slw[okr]); ORDSTAT['x7'] += 1\n"
     "                    if a.pubchem_popw > 0 and a.pubchem_k2 > 0:", 'x7 transplant')
once("                        panel['fp_mlp'] = _s_mix; panel['fp_mlp_gap'] = _s_mix - _s_mix.max()\n",
     "                        panel['fp_mlp'] = _s_mix; panel['fp_mlp_gap'] = _s_mix - _s_mix.max()\n"
     "                    if mid in probs_lw and len(records) > 1:   # V29: order transplant on every FPNet panel feature\n"
     "                        _plw = probs_lw[mid]; _slw = (C@_plw)/(float(np.linalg.norm(_plw))*np.sqrt(np.maximum(C.sum(1), 1.))+1e-9)\n"
     "                        for _fam in list(probs[mid]):\n"
     "                            _k = 'fp_'+_fam\n"
     "                            if _k in panel:\n"
     "                                panel[_k] = order_transplant(np.asarray(panel[_k], np.float32), _slw).astype(np.float32); panel[_k+'_gap'] = panel[_k]-panel[_k].max()\n"
     "                        ORDSTAT['panel'] += 1\n", 'panel transplant')
once("'pandas_imported': 'pandas' in sys.modules}", "'order_transplant_v29': (ORDSTAT if a.fpnet_order is not None else None), 'pandas_imported': 'pandas' in sys.modules}", 'report')
ast.parse(s); open(dst, 'w').write(s); print('ok', hashlib.sha256(s.encode()).hexdigest()[:16], len(s))
