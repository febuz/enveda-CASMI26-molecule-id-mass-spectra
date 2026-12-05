"""One hundred explicit hypotheses; a small preregistered first batch, not 100 holdout searches."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2]
GROUPS=[('Candidate coverage',[
 'Add openly licensed MassBank structures via precursor-mass windows',
 'Add approved GNPS library structures with record-level provenance',
 'Retrieve PubChem candidates only within measured neutral-mass uncertainty',
 'Enumerate several plausible formulae without using the true formula',
 'Expand missing natural-product families from permitted COCONUT releases',
 'Preserve charged and neutral representations until metric deduplication',
 'Handle multicharged and multimer adduct masses explicitly',
 'Join spectra across adducts only when the input molecule grouping permits it',
 'Measure candidate recall and dilution as catalogue size increases',
 'Use an open-set abstention flag when no candidate fits precursor chemistry']),
 ('Spectrum preprocessing',[
 'Compare square-root, logarithmic and learned intensity transforms',
 'Use ppm-aware matching instead of one absolute fragment-bin width',
 'Keep separate fragment and neutral-loss channels',
 'Merge duplicate m/z peaks with intensity conservation',
 'Retain low-abundance diagnostic peaks with a bounded token budget',
 'Remove precursor/isotope peaks using charge-aware tolerances',
 'Apply relative rather than fixed absolute intensity cutoffs',
 'Normalize collision-energy units and retain unknown-unit flags',
 'Estimate and correct small calibration offsets from confident peak matches',
 'Preserve negative-ion spectra through a separate supported preprocessing path']),
 ('Evidence features',[
 'Count matched fragments at several ppm tolerances',
 'Weight matched peaks by their information content in training spectra',
 'Score explained intensity separately from explained peak count',
 'Match several diagnostic neutral-loss families',
 'Check candidate subformula feasibility for observed fragments',
 'Add precursor mass defect and fragment mass-defect patterns',
 'Aggregate evidence across recorded collision energies',
 'Represent unmatched high-intensity peaks as contradictory evidence',
 'Use candidate-specific nitrogen and halogen chemistry constraints',
 'Measure agreement between instrument-specific spectral neighbours']),
 ('Transformers and pretrained models',[
 'Use the approved frozen DreaMS spectrum transformer as an embedding channel',
 'Train a small fingerprint head on frozen DreaMS embeddings',
 'Build a permutation-invariant raw-peak transformer with padding masks',
 'Combine frozen DreaMS with a small trainable peak-transformer residual',
 'Predict molecular fingerprints using a preregistered identity-disjoint split',
 'Distil a larger spectrum encoder into a smaller offline model',
 'Use approved MIST fingerprint likelihoods as an independent channel',
 'Forward-score candidates with an approved GLACIER checkpoint',
 'Test a permitted generative transformer only on out-of-catalogue cases',
 'Use collision-energy and ion-mode embeddings with unknown-value masks']),
 ('Ranking and training',[
 'Use stronger regularization for the low-identity-count ranker',
 'Train ranking losses at molecule level rather than unweighted pairs',
 'Sample hard negatives from the same formula or mass window',
 'Reweight training molecules so candidate-rich groups do not dominate',
 'Compare listwise and pairwise loss on grouped development folds',
 'Calibrate selection on the actual MRR@25 objective',
 'Use feature ablation to remove unstable proxy features',
 'Learn missing-value behaviour instead of silently filling every absence with zero',
 'Check source-balanced weights to reduce library-source shortcuts',
 'Enforce the same feature generation and dtypes at training and inference']),
 ('Ensembles',[
 'Fuse genuinely different spectral, fingerprint and forward-model channels',
 'Select fusion weights on grouped OOF only',
 'Compare rank fusion with calibrated score fusion',
 'Use shrinkage toward the existing model when OOF support is weak',
 'Route by ion mode with adequate identity support per branch',
 'Route by spectrum quality using a soft gate',
 'Use a fixed sticky Markov model only for real ordered collision-energy series',
 'Use uncertainty-weighted mixtures with development-only calibration',
 'Measure error correlation before adding another model',
 'Compare leave-one-model-out ensembles before increasing complexity']),
 ('Quantum chemistry and chemistry physics',[
 'Calculate GFN2-xTB partial charges for plausible fragmentation centres',
 'Use Wiberg bond orders as candidate bond-cleavage descriptors',
 'Compare protonation-site microstates rather than one neutral geometry',
 'Evaluate deprotonation sites for negative-ion spectra',
 'Use conformer ensembles and record descriptor variation',
 'Estimate ionization and electron-affinity descriptors with method-specific validation',
 'Use approximate bond-energy features only after ion-state checks',
 'Precompute quantum descriptors outside the nine-hour inference budget',
 'Test QM9 transfer only within its element and molecule-size domain',
 'Audit EI-simulator versus ESI-CID mismatch before using simulated spectra']),
 ('Robustness and statistical validation',[
 'Verify fragment-order invariance of every encoder',
 'Verify zero-padding and duplicate-padding invariance',
 'Stress measured m/z with preregistered ppm perturbations',
 'Stress intensities with fixed lognormal noise levels',
 'Drop weak peaks at fixed severities and compare paired degradation',
 'Report performance by ion mode, mass and spectrum richness',
 'Block validation by chemical identity and structural scaffold',
 'Use repeated nested grouped CV for hyperparameter selection',
 'Keep a fresh confirmation set sealed until the shortlist is frozen',
 'Use paired identity bootstrap intervals and account for multiple comparisons']),
 ('Data integrity and calibration',[
 'Deduplicate final predictions using the pinned official metric identity',
 'Retain original output SMILES while separating feature representations',
 'Check tautomer and stereoisomer aliases across all data splits',
 'Reject inconsistent precursor, formula, charge and structure records',
 'Audit per-record source licences and model-training-data permissions',
 'Keep sample accession and structure metadata out of query features',
 'Calibrate top1 correctness on OOF predictions rather than pair probabilities',
 'Report Brier, log loss and reliability bins alongside AUC',
 'Test missing and malformed adduct handling without silent feature loss',
 'Track reused-benchmark exposure and the full experiment count']),
 ('Efficient and reproducible inference',[
 'Use Polars and Arrow streaming rather than pandas materialization',
 'Partition feature data by molecule and bounded Parquet row groups',
 'Benchmark GPU batch sizes with numerical parity gates',
 'Use mixed precision only after measured ranking parity',
 'Cache structure fingerprints by metric key and source hash',
 'Precompute heavy model embeddings on the provider',
 'Export rankers and MOJOs and verify original-score parity',
 'Release isolated worker processes and verify memory high-water marks',
 'Use a fixed runtime budget and a validated graceful fallback',
 'Package offline assets with hashes and separate training from fast inference'])]

def main():
    rows=[]
    for category,titles in GROUPS:
        for title in titles:
            n=len(rows)+1
            rows.append({'id':f'H{n:03d}','category':category,'proposal':title,
              'status':'proposed_not_proven','primary_metric':'MRR@25 and top1; operational checks use stated acceptance criteria',
              'evidence_rule':'Frozen grouped development selection; paired accuracy and stress comparisons; no leaderboard-based selection',
              'priority':'first_batch' if n in [1,31,32,33,34,61,62,71,72,73,74,75,79,80,91,93,97] else 'backlog',
              'no_claim':'A proposal is not evidence of a score improvement.'})
    assert len(rows)==100
    plan={'version':'campaign_20261116_v1','seed':20261116,'hypotheses':rows,
      'validation':{'exploration':'Training identities and grouped development OOF only',
        'diagnostic':'The 120-identity catalogue audit and 332-identity external panel have already been observed; never use them for weight selection.',
        'confirmation':'New deterministic identity groups, canonical aliases excluded, not opened until the neural shortlist is frozen.',
        'pretrained_exposure':'Identity exclusion from our fitting does not prove absence from a pretrained model corpus.',
        'test_labels':'Never use hidden competition answers or public leaderboard score to select a model.',
        'claim_gate':'Paired identity-bootstrap improvement must exclude zero; report absolute and relative changes, top1/topk, candidate recall and subgroup uncertainty.',
        'robustness_gate':'Report baseline and candidate degradation at the same fixed stress severities. Metamorphic checks are numeric correctness tests, not extra independent accuracy samples.',
        'multiple_testing':'100 ideas are a backlog, not 100 trials against one holdout. Freeze a small shortlist; a reused confirmation set becomes diagnostic after exposure.'},
      'first_jobs':['DreaMS GPU device/parity check','Quantum descriptor feasibility/invariance/cost','Public-library retrieval and spectrum stress study','Small transformer with frozen-DreaMS and raw-peak ablations'],
      'policy':{'run_on':'Kaggle background, as explicitly requested','pandas':False,'local_model_tests':False,'auto_submit':False,'auto_promote':False}}
    target=ROOT/'experiments/campaign_20261116/campaign_plan.json';target.write_text(json.dumps(plan,indent=2))
    lines=['100 improvement hypotheses and anti-overfitting protocol','=======================================================','',
      'These are hypotheses, not measured gains. The first batch is deliberately small.',
      'All scores must name the cohort, catalogue coverage, split, exposure and uncertainty.','',
      'Accuracy and robustness','-----------------------','',
      'Selection uses identity-grouped development OOF. Already observed audits are diagnostic.',
      'A new confirmation split stays sealed until the shortlist is frozen. Perturbed spectra',
      'are paired stress cases, not independent extra molecules. Record MRR@25, top-k, recall,',
      'paired bootstrap intervals, subgroup support, calibration and resource limits.','']
    for category,titles in GROUPS:
        lines.extend([category,'-'*len(category),''])
        for row in rows:
            if row['category']==category:lines.append(f"* {row['id']}: {row['proposal']}.")
        lines.append('')
    (ROOT/'docs/IMPROVEMENT_100_NO_OVERFIT_2026-11-16.rst').write_text('\n'.join(lines))
    print('100 hypotheses and frozen validation protocol written.')
if __name__=='__main__':main()
