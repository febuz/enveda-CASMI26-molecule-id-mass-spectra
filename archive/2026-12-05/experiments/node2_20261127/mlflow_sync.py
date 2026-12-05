"""Sync CASMI26 results into the node2 MLflow server (http://127.0.0.1:5026) (Claude, 28-11; owner asked about MLflow).
Idempotent: each run has a tag run_key; an existing run with the same key is deleted and logged again from the source files.
Experiments:
  casmi26-fingerprint-models: V6/v7/v8/DreaMS-B/S8B (bit RMSE, isomer MRR@25, curves per epoch);
  casmi26-freshdev-pipeline: FRESHDEV E5 screens (dLB, lo90 per arm);
  casmi26-candidate-space: L350/Q350;
  casmi26-leaderboard: official submissions (public score + pre-registered window from the receipts);
  casmi26-research-only: b1x (external public sets; separate until the owner's decision).
Training scripts are left untouched (no pandas in ML code). This sync runs separately. Usage: python3 mlflow_sync.py"""
from __future__ import annotations
import glob, json, os
from pathlib import Path
import mlflow
from mlflow.tracking import MlflowClient
mlflow.set_tracking_uri('http://127.0.0.1:5026'); C = MlflowClient()
H = Path('/home/knight2/casmi26'); P = Path('/mnt/pmem0/casmi26')


def exp(name):
    e = C.get_experiment_by_name(name); return e.experiment_id if e else C.create_experiment(name)


def upsert(e, key, name, params=None, metrics=None, curves=None, tags=None, artifacts=()):
    eid = exp(e)
    for r in C.search_runs([eid], filter_string=f"tags.run_key = '{key}'"):
        C.delete_run(r.info.run_id)
    run = C.create_run(eid, run_name=name, tags={'run_key': key, **(tags or {})}); rid = run.info.run_id
    for k, v in (params or {}).items():
        C.log_param(rid, k, str(v)[:500])
    for k, v in (metrics or {}).items():
        if v is not None:
            C.log_metric(rid, k, float(v))
    for k, pts in (curves or {}).items():
        for step, v in pts:
            if v is not None:
                C.log_metric(rid, k, float(v), step=int(step))
    for a in artifacts:
        if Path(a).exists():
            C.log_artifact(rid, str(a))
    C.set_terminated(rid); return rid


def J(p):
    p = Path(p); return json.loads(p.read_text()) if p.exists() else None


def L(p):
    p = Path(p); return [json.loads(x) for x in p.read_text().splitlines() if x.strip().startswith('{')] if p.exists() else []


def main():
    v76 = J(H/'runs/fpnet_v7_vs_v6/out/fpnet_v7_vs_v6_verdict.json'); v87 = J(H/'runs/fpnet_v8_vs_v7/out/fpnet_v8_vs_v7_verdict.json')
    t7 = J(H/'runs/fpnet_v7/out/fpnet_v7_verdict.json'); t8 = J(H/'runs/fpnet_v8/out/fpnet_v8_verdict.json')
    if v76:
        a = v76['arm_summary']
        upsert('casmi26-fingerprint-models', 'fp-v6', 'V6 (FPNet high-res)', {'recipe': 'TF fmax5.3 6L + MLP 3x3072'},
               {'bit_rmse': a['V6REAL_only']['bit_rmse'], 'isomer_mrr25': a['V6REAL_only']['isomer_mrr25'], 'isomer_top1': a['V6REAL_only']['isomer_top1']},
               tags={'status': 'production in V25c/V26a', 'cohort': 'fpval K<=3 (selection overlap)'})
        c = v76['paired_comparisons']['PRIMARY_V7_only_vs_V6REAL_only']
        upsert('casmi26-fingerprint-models', 'fp-v7', 'v7 (TF 12 epochs, node2 A5000)', {'epochs_tf': 12, 'trainer': 'gemini', 'gate': 'v7-V6 lo90>0 (AUDIT 21:55Z)'},
               {'bit_rmse': a['V7_only']['bit_rmse'], 'isomer_mrr25': a['V7_only']['isomer_mrr25'], 'delta_mrr25_vs_v6': c['delta_mrr25'], 'lo90_vs_v6': c['lo90'], 'delta_bit_rmse_vs_v6': c['delta_bit_rmse'],
                'freshdev_dlb_v25c': 0.003653, 'freshdev_dlb_s1d': 0.006499, 'freshdev_lo90_s1d': 0.001296},
               curves={'val_mrr25': [(h['ep'], h.get('val_mrr25')) for h in (t7 or {}).get('train_history', {}).get('tf', [])]},
               tags={'status': 'gate passed; in V26c/V26e', 'expected': 'lo90>0', 'realised': 'delta +0.0227 lo90 +0.0190'})
    if v87:
        a = v87['arm_summary']; c = v87['paired_comparisons']['PRIMARY_V7_only_vs_V6REAL_only']
        upsert('casmi26-fingerprint-models', 'fp-v8', 'v8 (TF 24 epochs)', {'epochs_tf': 24},
               {'bit_rmse': a['V7_only']['bit_rmse'], 'isomer_mrr25': a['V7_only']['isomer_mrr25'], 'delta_mrr25_vs_v7': c['delta_mrr25'], 'lo90_vs_v7': c['lo90'],
                'freshdev_dlb_s2a1_vs_v7': -0.001314, 'freshdev_dlb_s1d_vs_v7': -0.007315},
               curves={'val_mrr25': [(h['ep'], h.get('val_mrr25')) for h in (t8 or {}).get('train_history', {}).get('tf', [])]},
               tags={'status': 'rejected: overfit to selection cohort (FRESHDEV negative)', 'expected': 'FRESHDEV >= +0.003', 'realised': '-0.0013 / -0.0073'})
    for tag, root, exp_name in (('b1', P/'runs/dreams_b/b1', 'casmi26-fingerprint-models'), ('b1x', P/'research_ext/runs/b1x', 'casmi26-research-only')):
        lg = L(root/'train.log')
        if not lg:
            continue
        ep = [x for x in lg if x.get('stage') == 'epoch']; st = [x for x in lg if x.get('stage') == 'step']; vd = J(root/'verdict.json'); cl = J(root/'clean_blind_gate/verdict.json')
        m = {'best_dev_mrr25': max((x['dev_mrr25'] for x in ep), default=None)}
        if vd:
            g = vd['gate']['all']; m.update({'blind_db_mrr25': g['mrr25']['DB'], 'blind_v7_mrr25': g['mrr25']['V7'], 'blind_delta_db_v7': g['DB_minus_V7']['delta'], 'blind_lo90_db_v7': g['DB_minus_V7']['lo90'],
                                            'blind_delta_ens_v7': g['ENS_minus_V7']['delta'], 'blind_lo90_ens_v7': g['ENS_minus_V7']['lo90']})
        upsert(exp_name, f'dreams-b-{tag}', f'DreaMS-B {tag}', {'n_frozen': 4, 'layers': 7, 'bs': '544,480' if tag == 'b1' else '512', 'floor': 0.001, 'research_only': tag == 'b1x'}, m,
               curves={'dev_mrr25': [(x['ep'], x['dev_mrr25']) for x in ep], 'train_loss_epoch': [(x['ep'], x['loss']) for x in ep], 'train_loss': [(x['step'], x['loss']) for x in st], 'sps_rank0': [(x['step'], x.get('sps_rank0')) for x in st]},
               tags={'status': ('done' if vd else 'running'), 'expected': 'DB-v7 >= +0.01, lo90>0 (clean blind subset)', 'research_only': str(tag == 'b1x')},
               artifacts=[p for p in (root/'verdict.json', root/'clean_blind_gate/verdict.json') if p.exists()])
    lg = L(P/'runs/llm8b/s8b_v1/train.log')
    if lg:
        st = [x for x in lg if x.get('stage') == 'step']; vd = J(P/'runs/llm8b/s8b_v1/verdict.json')
        upsert('casmi26-fingerprint-models', 's8b-v1', 'S8B Qwen3-8B LoRA (spectrum->SMILES)', {'base': 'Qwen/Qwen3-8B-Base (Apache-2.0)', 'lora_r': 32},
               {k.replace('@', '_at_'): vd.get(k) for k in ('hit@1', 'hit@5', 'hit@25', 'valid_mean', 'mass_ok_mean', 'best_tanimoto_median')} if vd else {},   # '@' is not allowed in MLflow metric names
               curves={'train_loss': [(x['step'], x['loss']) for x in st], 'tok_per_s': [(x['step'], x['tok_per_s']) for x in st]},
               tags={'status': ('done: gate not met (NO-GO)' if vd and not vd.get('gate_hit25_ge_0.03') else 'done' if vd else 'running'), 'expected': 'hit@25 >= 0.03'})
    for f in glob.glob(str(P/'runs/*/out/s1_verdict.json'))+glob.glob(str(H/'runs/*/out/s1_verdict.json')):
        v = J(f); key = 'freshdev-'+Path(f).parts[-3]; m = {}
        for arm, r in v.get('vs_E5_M1_BASE', {}).items():
            m[f'{arm}.dLB'] = r['d_lb']; m[f'{arm}.lo90'] = r['lo90']
        for k in ('V7_PRIMARY_V25c_v7_vs_V25c_V6', 'V7_SECONDARY_S1d_v7_vs_S1d_V6'):
            if k in v:
                m[f'{k}.dLB'] = v[k]['d_lb']; m[f'{k}.lo90'] = v[k]['lo90']
        upsert('casmi26-freshdev-pipeline', key, Path(f).parts[-3], {'source': f}, m, artifacts=[f])
    l3 = J(P/'runs/L350/L350_report.json'); q3 = J(P/'runs/L350/Q350_report.json')
    if l3:
        upsert('casmi26-candidate-space', 'l350', 'L350 (361.5M candidates)', {'transforms': 43, 'steps': 2, 'parents': l3['parents_unique_canon']},
               {'regen_step1': l3['regeneration_rate_step1'], 'regen_2steps': l3['regeneration_rate_2_steps'], 'total_candidates': l3['total_candidates'], 'window_total_median': l3['per_10ppm_window_at_truth_mass']['total']['median']},
               tags={'expected': '+0.05 regen per step, median window <= 25k', 'status': 'rule met for step 2'})
    if q3:
        m = {'recall1000_E': q3['recall_E']['1000']}
        for f_, a in q3['arms'].items():
            m[f'{f_}.recall1000'] = a['recall']['1000']; m[f'{f_}.d_recall1000'] = a['recall_vs_E']['1000']['delta']
        m.update({f'bytes.{k}': v for k, v in q3['compression_bytes_per_candidate_zstd'].items() if isinstance(v, (int, float))}); m.update({f'ms.{k}': v for k, v in q3['score_ms_per_window_4threads'].items()})
        upsert('casmi26-candidate-space', 'q350', 'Q350 quantisation/compression', {'queries': q3['queries']}, m, tags={'decision': 'S (lossless sparse 4096)'})
    l3f = J(P/'runs/L350F/L350_report.json'); pf = J(P/'runs/L350F/prefilter/report.json'); se = J(P/'runs/L350F/prefilter/source_effect.json')
    if l3f and pf:
        m = {'regen_step1': l3f['regeneration_rate_step1'], 'regen_2steps': l3f['regeneration_rate_2_steps'], 'truth_present': pf['truth_present_in_layer'],
             'truth_present_generated_only': pf['truth_present_generated'], **{f'recall{k}': v for k, v in pf['recall'].items()}}
        if se:
            m.update({k: se[k] for k in ('prefilter_mrr25_full', 'prefilter_mrr25_pubchem_only_lower_bound', 'delta_generated_rows', 'mrr_upper_bound_from_generated_only_truths', 'generated_share_top25')})
        upsert('casmi26-candidate-space', 'l350f-prefilter', 'L350-F prefilter (FRESHDEV + NP-DEV held out)', {'queries': pf['queries'], 'layer_rows': pf['layer_rows']}, m,
               tags={'expected': 'L350 adds LB +0.008..0.018', 'realised': 'generated rows lower prefilter MRR@25 by >=0.052; estimate withdrawn (~0)'},
               artifacts=[P/'runs/L350F/prefilter/report.json', P/'runs/L350F/prefilter/source_effect.json'])
    try:
        os.environ.setdefault('KAGGLE_API_TOKEN', (Path.home()/'.kaggle/access_token').read_text().strip())
        from kaggle.api.kaggle_api_extended import KaggleApi
        k = KaggleApi(); k.authenticate(); subs = k.competition_submissions('enveda-CASMI26-molecule-id-mass-spectra')
        win = {}
        for rc in glob.glob(str(P/'submit_repo/reports/official_submission/*/v*_request_receipt.json')):
            r = J(rc)
            if r and r.get('label'):
                win[r['label']] = r.get('predicted_public_lb_window') or r.get('window')
        for s in subs:
            lab = (s.description or '').split(':')[0]; w = win.get(lab)
            upsert('casmi26-leaderboard', f'lb-{s.ref}', lab[:120], {'ref': s.ref, 'date': str(s.date)[:16], 'window': w},
                   {'public_score': float(s.public_score) if s.public_score not in (None, '') else None, 'window_lo': w[0] if w else None, 'window_hi': w[1] if w else None},
                   tags={'status': str(s.status).split('.')[-1]})
    except Exception as e:
        print('leaderboard sync skipped:', str(e)[:200])
    print('synced')


if __name__ == '__main__':
    main()
