"""Build Finalist-2-RiskOn-L2PC (Claude, 09-12-2026; owner: take over the RiskOn >0.50 work from Codex).

RiskOn-RC9-10 v1 (sha 81655c48, LB 0.377) equals Safe v3 except cells 0, 1 (CFG), 3 (OWN_ONLY) and 20 (markdown).
So RiskOn-L2PC = the Safe-L2PC notebook (Safe v3 + mass anchor 4cffcdac + L2 leader + L2_tims PubChem prefilter)
with those four RiskOn cells, then: candidate label, and rank1_swap_margin_gate 999 (the L2-leader rule of L2Lead).
RiskOn CFG brings pubchem_k2 600 (L2 picks 600 window rows), forward_topk 150, vt0_max_inserts 25 and tail diversity.
No c104 stage (keeps Codex's class-3 top-1 loss out). Same inputs as L2PC (no third-party dataset mounted).
Usage: python3 build_riskon_l2pc.py --l2pc L2PC.ipynb --riskon RISKON_V1.ipynb --outdir DIR
"""
import argparse, hashlib, json
from pathlib import Path

LABEL, SLUG = 'Finalist-2-RiskOn-L2PC', 'finalist-2-riskon-l2pc'
RISKON_SHA = '81655c4883ef5df3cc4959adab5149d9f1bd79fc954ecf28b20a33721baf98a4'


def text(c):
    return ''.join(c['source']) if isinstance(c['source'], list) else c['source']


def once(s, old, new, what):
    if s.count(old) != 1:
        raise SystemExit(f'{what}: anchor found {s.count(old)} times')
    return s.replace(old, new)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--l2pc', type=Path, required=True); ap.add_argument('--riskon', type=Path, required=True)
    ap.add_argument('--outdir', type=Path, required=True); a = ap.parse_args()
    rraw = a.riskon.read_bytes(); assert hashlib.sha256(rraw).hexdigest() == RISKON_SHA, 'RiskOn v1 base sha mismatch'
    lraw = a.l2pc.read_bytes(); nb = json.loads(lraw); R = json.loads(rraw)['cells']; C = nb['cells']
    assert len(C) == len(R) == 26
    for i in (0, 1, 3, 20):
        C[i]['source'] = text(R[i]).splitlines(keepends=True)
    s1 = once(text(C[1]), "CFG = {'candidate': 'Finalist-2-RiskOn-RC9-10',", f"CFG = {{'candidate': '{LABEL}',", 'label')
    s1 = once(s1, " 'rank1_swap_margin_gate': 1.25,", " 'rank1_swap_margin_gate': 999.0,", 'gate')
    C[1]['source'] = s1.splitlines(keepends=True)
    C[0]['source'] = (text(C[0]).rstrip('\n') + f'\n\n**{LABEL}** = RiskOn-RC9-10 settings on Safe-L2PC: mass anchor, L2_tims leader '
                      '(gate 999), L2_tims PubChem prefilter with K2 600 (Claude, 09-12-2026).\n').splitlines(keepends=True)
    assert "leader_col=\"ev_dual_neural\"" in text(C[25]) and '--pubchem-l2-bundle' in text(C[11]) and '--instrument-mass-anchor' in text(C[11])
    a.outdir.mkdir(parents=True, exist_ok=True); body = json.dumps(nb, indent=1, ensure_ascii=False) + '\n'
    (a.outdir/f'{SLUG}.ipynb').write_text(body, encoding='utf-8')
    md = json.loads((a.l2pc.parent/'kernel-metadata.json').read_text()); md.update(id=f'develuse/{SLUG}', title=LABEL, code_file=f'{SLUG}.ipynb')
    (a.outdir/'kernel-metadata.json').write_text(json.dumps(md, indent=2) + '\n')
    man = dict(builder='claude', candidate=LABEL, kernel=f'develuse/{SLUG}', notebook_sha256=hashlib.sha256(body.encode()).hexdigest(),
               policy_profile='RISK_ON_MAX', enable_gpu=True,
               derived_from=dict(l2pc_notebook_sha256=hashlib.sha256(lraw).hexdigest(), riskon_v1_sha256=RISKON_SHA),
               changes=['cells 0/1/3/20 from RiskOn-RC9-10 v1 (CFG K2 600, forward_topk 150, vt0 25, tail diversity, OWN_ONLY False)',
                        'rank1_swap_margin_gate 999 (L2 leader as L2Lead)', 'everything else = Finalist-1-Safe-L2PC'],
               new_inputs=[], third_party_datasets=[], prereg='experiments/cap0385_l2pc_20261209/PREREG_L2PC.md (RiskOn amendment)')
    (a.outdir/'build_manifest.json').write_text(json.dumps(man, indent=1) + '\n'); print(json.dumps(man, indent=1))


if __name__ == '__main__':
    main()
