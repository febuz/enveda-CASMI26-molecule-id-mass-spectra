"""Summarize immutable receipts; do not convert numerical tests into accuracy claims."""
from pathlib import Path
import hashlib,json,subprocess,sys
BASE=Path(__file__).parent;ROOT=BASE.parents[1];sys.path.insert(0,str(ROOT))
from tracking import record

def read(path):return json.loads((ROOT/path).read_text())
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()

def main():
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    inventory=read('reports/progress_20261118/top3_inventory_v3/top3_inventory/inventory_report.json')
    contents=read('reports/research/top3_solutions_2023_2026/content_review_summary.json')
    storage=read('reports/progress_20261118/compression_v2/compression/compression_report.json')
    cpu=read('reports/progress_20261118/casmi26-top3-cpu-deployment-tests/deployment_efficiency/cpu_efficiency_report.json')
    gpu=read('reports/progress_20261118/casmi26-top3-t4-deployment-tests_v2/deployment_efficiency/gpu_efficiency_report.json')
    aug=read('reports/progress_20261118/augmentation_pilot_v1/augmentation_pilot/augmentation_pilot_report.json')
    common={'git_commit':commit,'local_tested':False,'kaggle_tested':True,'colab_tested':False,'official_submission_requested':False,'pandas_imported':False}
    for row in cpu['variants']:
        record({**common,'version':f"2026-11-18.top3.cpu.{row['layout']}.t{row['threads']}.b{row['batch']}",'status':'passed_exact_numerical_parity',
            'model':'Tanimoto deployment microbenchmark; not a newly trained model','kernel_version':1,
            'code_sha256':sha('experiments/top3_efficiency_20261118/cpu_batch_efficiency.py'),'kaggle_runtime_seconds':row['median_seconds'],
            'validation_protocol':cpu['scope'],'notes':'All24 variants have bit-identical scores and top25 ranks; no labels or accuracy metric.'})
    for row in gpu['variants']:
        record({**common,'version':f"2026-11-18.top3.t4.{row['precision']}.{row['ordering']}.b{row['batch']}",'status':'rejected_nonfinite' if row['status']=='failed_nonfinite' else row['status'],
            'model':'Pinned MIST deployment configuration; not a new fitted model','kernel_version':2,
            'code_sha256':sha('experiments/top3_efficiency_20261118/gpu_batch_efficiency.py'),'kaggle_runtime_seconds':row.get('median_seconds'),
            'validation_protocol':gpu['ranking_scope'],'notes':'FP16 nonfinite ranks are invalid, not zero accuracy. FP32 parity diagnostic, not identification accuracy.'})
    record({**common,'version':'2026-11-18.top3.t4.v1.failure','status':'remote_failed_missing_rdkit_before_model_execution','model':'Deployment test environment','kernel_version':1,
            'notes':'Pinned wheel mount was missing; exact failure retained. Corrected in v2; not counted as another technique.'})
    record({**common,'version':'2026-11-18.top3.storage.v1.failure','status':'remote_failed_missing_optional_catalogue','model':'Storage benchmark environment','kernel_version':1,
            'notes':'Optional canonical_candidates.parquet absent. v2 uses explicitly recorded raw training SMILES. No successful v1 measurement.'})
    record({**common,'version':'2026-11-18.top3.storage.v2','status':storage['status'],'model':'Seven codecs/layouts, real-structure numerical comparison','kernel_version':2,
            'code_sha256':sha('experiments/top3_efficiency_20261118/compression_probe.py'),'kaggle_runtime_seconds':storage['seconds'],
            'validation_protocol':storage['runtime_scope'],'notes':'32x fingerprint RAM reduction; packed CPU scoring slower; FP16 m/z rejected. Not an accuracy model.'})
    record({**common,'version':'2026-11-18.top3.inventory.v3','status':inventory['status'],'model':'Read-only official top3 source inventory','kernel_version':3,
            'kaggle_runtime_seconds':inventory['seconds'],'code_sha256':sha('experiments/top3_efficiency_20261118/metakaggle_inventory.py'),
            'notes':f"{inventory['competitions_with_verified_top3']} competitions;306 primary writeups and91 exact-version notebooks retrieved and keyword-scanned;10 manual active-code reviews. Private/unpublished sources not claimed reviewed."})
    record({**common,'version':'2026-11-18.augmentation.pilot.data','status':aug['status'],'model':'Split-controlled measured and noise-augmented data preparation','kernel_version':1,
            'kaggle_runtime_seconds':aug['seconds'],'code_sha256':sha('experiments/top3_efficiency_20261118/build_augmentation_pilot.py'),
            'notes':'512 training/128 development/128 new locked real identities;4096 training examples include noise variants;16 numeric SVGs. No new chemical identities or accuracy gain from this preparation.'})
    def c(layout,threads,batch):return next(r for r in cpu['variants'] if (r['layout'],r['threads'],r['batch'])==(layout,threads,batch))
    def g(order,batch):return next(r for r in gpu['variants'] if (r['precision'],r['ordering'],r['batch'])==('fp32',order,batch))
    fast=c('dense',2,4096);base=c('dense',1,8192);compact=c('packed_active',2,1024);gbase=g('original',32);gfast=g('original',64)
    summary={'cpu_timing_speedup_vs_explicit_single_thread_reference':base['median_seconds']/fast['median_seconds'],
        'cpu_compact_rss_mib':compact['peak_rss_mib'],'cpu_dense_reference_rss_mib':base['peak_rss_mib'],
        't4_warm_encoder_speedup_batch32_to64':gbase['median_seconds']/gfast['median_seconds'],
        't4_encoder_seconds_batch32':gbase['median_seconds'],'t4_encoder_seconds_batch64':gfast['median_seconds'],
        't4_top25_order_parity_molecules':gfast['top25_order_same'],'fp16_variants_rejected':sum(r['status']=='failed_nonfinite' for r in gpu['variants']),
        'storage_fingerprint_ram_factor':storage['ram_reduction_factor'],'full_competition_speedup_measured':False,'new_generalization_gain_demonstrated':False}
    (ROOT/'reports/progress_20261118/top3_efficiency_summary.json').write_text(json.dumps(summary,indent=2))
    lines=['Top3 solution review and measured efficiency,18 November2026','==========================================================','',
      'Coverage and source confidence','------------------------------',
      f"Official MetaKaggle streamed on Kaggle CPU: {inventory['competitions_in_window']} deadline-window rows,227 with a verified final flag,173 with retrievable private ranks1..3 (517 teams). Window:2023-11-18 <= metadata DeadlineDate <2026-11-18.",
      'All306 linked primary writeup bodies and all91 linked historical final-submission notebook versions were retrieved and searched. Ten relevant notebook implementations were manually inspected beyond keyword hits. Automated tags do not demonstrate that a component caused a win.',
      'This is all linked, retrievable material in this inventory, not a claim to read unavailable private source or every solution ever published.54 verified-flag competitions lack top3 rows; listed separately.740 other current notebooks by top3 authors are indexed but are not assumed final solutions.',
      'Metadata deadlines can move. Three submitted notebook versions predate the rolling window (Nicht-MNIST2019 and two CAFA5 versions from August2023); keep that caveat when interpreting counts. Exact historical version numbers come from Submissions -> KernelVersions, not latest notebook code.',
      'Provenance: reports/research/top3_solutions_2023_2026/*content_inventory.json and detailed_notebook_reviews.json. Full writeup prose and notebook outputs are not republished. No public notebook was executed locally.','',
      'Transferable active-code findings','---------------------------------']
    details=read('reports/research/top3_solutions_2023_2026/detailed_notebook_reviews.json')
    for d in details:lines.extend([f"* {d['competition_title']}, final rank{d['rank']}: {d['observed']} Transfer: {d['relevance']} Limit: {d['limits']} Source: {d['url']}",''])
    lines.extend(['Measured tests, separate from winning writeups','--------------------------------------------',
      '* Reused-development forum suite:947.15 ->56.86seconds (16.66x), with the same10624 rank lists/per-identity scores. Reuses an already audited baseline; not a full inference speedup.',
      '* Seven storage formats on8192 real structures: packed4096-bit fingerprints4MiB vs dense FP32 128MiB (32x). Scores and32 top25 lists identical. ZSTD723979bytes, NPZ559487bytes. Warm reads only; NPZ is compact but not mmap-friendly.',
      '* Packed CPU popcount scoring0.791s vs dense0.0805s in the original probe: compression alone can slow computation. Store compactly; unpack active batches for numerical kernels.',
      f"*24 CPU deployment variants,7 warmed repeats: explicit dense single-thread reference{base['median_seconds']:.5f}s vs two-thread4096-row batching{fast['median_seconds']:.5f}s ({summary['cpu_timing_speedup_vs_explicit_single_thread_reference']:.2f}x). All score bytes and top25 lists identical. Compact1024-row unpacking{compact['median_seconds']:.5f}s at{compact['peak_rss_mib']:.1f}MiB process RSS vs{base['peak_rss_mib']:.1f}MiB dense. These are compute microbenchmarks, not full prediction runs.",
      f"*16 pretrained-MIST T4 configurations: FP32 batch32{gbase['median_seconds']:.4f}s ->batch64{gfast['median_seconds']:.4f}s ({summary['t4_warm_encoder_speedup_batch32_to64']:.3f}x) on762 formula-feature rows from32 reused development identities.32/32 MIST-only top25 orders equal; maximum probability error{gfast['max_probability_error']:.2g}. Peak allocations{gbase['peak_gpu_allocated_bytes']/2**20:.1f} ->{gfast['peak_gpu_allocated_bytes']/2**20:.1f}MiB. Does not include candidate scoring, installation or cold start.",
      '* All8 FP16-autocast configurations produced nonfinite probabilities and are rejected. Their rank outputs are invalid. No FP16 speed claim is accepted. Peak masses must also remain accurate: FP16 exceeded the fragment tolerance for91.05% of15034 measured m/z values; FP32 exceeded it for0%.',
      '*40 deployment configurations are not40 independently trained models. Kaggle passes do not imply Colab passes. No production configuration was silently changed.','',
      'Implications for a nine-hour notebook','-----------------------------------',
      'Move stable structure normalization, exact Morgan bits, compatible model export and dependency wheels into versioned sidefiles. Include RDKit/feature/source hashes, bit order, shape, dtype and an input-generic cache-miss fallback. Never replace hidden-input inference with cached predictions for known IDs.',
      'Prefer compact ZSTD/Parquet transport and mmap-compatible arrays when repeated access justifies decompression. Keep masses in accurate units. Measure native operations, host-device transfer, compilation and model loading separately; a faster kernel can lose once startup and packing are included.',
      'Distillation and compatible-checkpoint averaging can reduce model count, but need an actual trained student and held-out MRR. Quantization, ONNX/TensorRT and confidence cascades remain separate research branches. TensorRT engines require matching GPU/CUDA/TensorRT/operator/shape contracts. L4 FP8 results are not T4 evidence.','',
      'Generalization result changes the model decision','-----------------------------------------------',
      'The new Synapse/MIST-feature ranker improved reused332 development MRR from0.28340 to0.38736 (+36.68%) and top1 from72 to101 identities. It then FAILED the frozen128-identity confirmation: legacy0.67817 vs selected0.33491, delta-0.34326 (95% identity bootstrap[-0.41327,-0.27208]). It was rejected; no new official submission was requested.',
      'The separate network reranker improved the same reused332 development MRR to0.29550 (+4.27%), with5 more top1 identities. That branch has no new independent confirmation yet. Do not present either development gain as a confirmed public/private leaderboard improvement.',
      'The previously locked128 confirmation identities have now been consumed once. They must not be reused as an untouched holdout after changing methods. The new augmentation pilot reserves a different128 real identities. Its foundation-model overlap remains unknown.',''])
    (ROOT/'docs/TOP3_SOLUTIONS_AND_EFFICIENCY_2026-11-18.rst').write_text('\n'.join(lines))
    noise_path=ROOT/'reports/progress_20261118/noise_training_v1/noise_transformer/noise_transformer_report.json'
    noise_text='The paired training experiment has been launched on T4; no completed result is recorded yet.'
    if noise_path.exists():
        n=json.loads(noise_path.read_text());noise_text=f"Completed 6 from-scratch transformer fits: real-only fingerprint RMSE {n['real_only_mean_rmse']:.6f}; real+noise {n['real_plus_noise_mean_rmse']:.6f}; paired delta {n['rmse_delta_augmented_minus_real']:.6f}, 95% identity CI {n['rmse_delta_identity_bootstrap_ci95']}. This is auxiliary fingerprint prediction on development spectra, not structure identification MRR. The new locked test was not opened. A spectrum-blind bit-frequency prior scores {n['class_prior_rmse']:.6f}, better than both trained arms: no useful predictive gain has been established and neither pilot model is promoted."
        for row in n['records']:record({**common,'version':f"2026-11-18.noise.transformer.{row['arm']}.seed{row['seed']}",'status':'auxiliary_development_pilot_only','model':'From-scratch two-layer numerical-spectrum transformer',
            'kernel_version':1,'kaggle_runtime_seconds':row['seconds'],'auxiliary_fingerprint_rmse':row['development_fingerprint_rmse'],'notes':'Equal256 optimizer updates,32 examples per batch; no CASMI MRR or locked-test evaluation.'})
    sim=['Simulated spectra and image sources,18 November2026','=================================================',
      '', 'Current evidence','----------------',
      'A2026 primary study reports gains from simulator-generated training spectra in its own protocol; this supports a controlled experiment, not a promised CASMI improvement: https://arxiv.org/abs/2610.37979 . An independent benchmark audit shows that a simulator can transmit test-identity leakage: https://arxiv.org/abs/2606.19624 .',
      'Split molecule identities/scaffolds before augmenting or simulating. Keep every energy/adduct/tautomer alias of a held-out structure out of project training and the reference library used for its evaluation. Generalization must be evaluated on real measured spectra, not a synthetic-only benchmark.','',
      'Prepared and tested here','------------------------',
      'Kaggle data preparation completed:512 train identities with4096 examples (512 measured +3584 controlled noise variants),128 real development identities and128 new locked real test identities. Exact metric-identity and Murcko scaffold-group overlap are zero.460 previously observed evaluation identities are excluded. Acyclic structures are confined to training; this is not a balanced structural-domain test or an MCES>=10 guarantee.',
      'Noise modes:2/5ppm jitter, lognormal intensity sigma0.1/0.2, removal of weakest10/25% peaks, and their combination. They retain the parent compound label but create zero new independent molecules and do not model collision fragmentation. Missing collision energies are not invented.',
      'Sixteen scientific SVG spectra were generated directly from training peak arrays, with measured/augmented labels. They are illustrations of the numeric training rows, not independent experimental evidence.',noise_text,
      'The pilot uses Polars/Arrow/native arrays and PyTorch, without pandas. Six paired runs use3 seeds, identical architecture, initialization/parent sampling and256 gradient updates. Auxiliary fingerprint RMSE/BCE can establish a representation effect; it cannot alone establish a CASMI MRR gain.','',
      'Actual fragmentation and manual images','--------------------------------------',
      'Next generator branch: existing host-approved GLACIER MSG. The staged checkpoint is not yet a forward-generation pass. Use the publisher MIST compatibility architecture and pinned ms-pred708148c2a8eb0c32120644436fefd2fe90cd2214 with strict loading. Its documented release uses H+/Na+, Orbitrap/QTOF, energy in eV. NCE percentages cannot be substituted as eV.',
      'FIORA is another useful open generator with MSnLib weights (source e19ef82c9a6cb9dbac92bce23e914008f1aeb44e). Its CLI/SimulationFramework use pandas; a native graph/Polars integration plus output parity is still needed. Source code review is not a functional test. See https://github.com/BAMeScience/fiora and https://doi.org/10.1038/s41467-025-57422-4 .',
      'Vendor manuals need specimen-level review. Thermo Orbitrap-Elite Fig3-3 is a calibration mixture, so it is excluded as single-compound MS2. The Fusion reserpine example includes MS3 and NCE percentages. The Agilent caffeine example includes some accurate labelled fragments, but full centroid intensities and data-reuse rights are not established. The source registry records these decisions.',
      'Raster geometry matters: a500Da axis rendered over1000pixels gives0.5Da/pixel and a half-pixel uncertainty0.25Da (833ppm at300Da). This illustrative bound can be avoided with exact printed peak labels or raw source tables. Do not infer unprinted accurate masses or intensities from a figure.',
      'An image generator cannot establish physically correct labelled MS/MS. Use a forward fragmentation simulator for numeric spectra, then render them with ordinary plotting code. Distinguish real, predicted and noise-augmented spectra throughout.',
      'Source registry: reports/research/top3_solutions_2023_2026/simulation_source_registry.json. All numeric pilot data and models remain on Kaggle; no datasets or checkpoints were restored to the laptop.','']
    (ROOT/'docs/SIMULATED_SPECTRA_2026-11-18.rst').write_text('\n'.join(sim))
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
