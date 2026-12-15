# CASMI26: critical paper review

Twelve chapters | 10 December 2026, with the private readback of 15 December 2026 in 12.1b | Research target 0.80

The chapters connect measurement, candidate coverage and ranking to source code, the data model and evidence. The companion notebook works through 45 labelled DEV cases and reviews the draft code block by block.

# 1. Measurement problem and target identity

## 1.1 The inverse problem

A tandem mass spectrum incompletely observes ions that may arise from a molecule. A molecular graph describes atoms and bonds; a conformation adds spatial coordinates. Neither describes the entire experiment. Adduct, charge, protonation site, collision energy, instrument response and possible co-isolation affect the observation. Structure elucidation therefore requires hypotheses with uncertainty. Different structures may produce highly similar spectra within measurement resolution.

MassSpecGym distinguishes molecular retrieval, de novo generation and spectrum simulation. It is a benchmark and software framework, not a single ranking model. In our architecture, retrieval or M7 proposes candidates, additional models predict features or spectra, and the ranker orders candidates. These roles require separate evaluation [R1].

## 1.2 Two objectives and two identities

Claim C01. The recorded project contract uses RDKit 2026.03.3: remove stereochemistry, canonicalize the tautomer, then compare the first fourteen InChIKey characters. The official output contains at most 25 distinct metric keys per molecule. Contract implementation remains bound to the exact release; this paper does not replace a version-specific output audit.

The project also aims to reconstruct the correct full isomeric SMILES. Preserve the original source SMILES, canonical isomeric SMILES and a separate full-structure identity. Use the metric key for grouping, rather than replacing the original structure. Tautomers, protonation states and conformers receive distinct linked states. An unspecified stereocentre is different from an experimentally established configuration.

Claim C02. Preserving stereochemistry prevents information loss but does not establish stereochemical identifiability. Enantiomers are generally indistinguishable by ordinary achiral MS/MS. Diastereomers may differ, without guaranteeing that a given experiment is informative enough. When chiral evidence is unavailable, the output must retain that uncertainty. Report the stereo-insensitive competition metric separately from full-structure correctness [R5].

## 1.3 Operational classes

We use three research conditions. Condition 1 retains a reference spectrum of the true identity from an allowed different source. Condition 2 removes those spectra, while the true structure may remain in a frozen catalogue. Condition 3 additionally removes close reference analogues. Within the third condition, report separately whether the true structure exists in the catalogue at all.

Claim C03. These research conditions are not directly observed hidden competition labels. Zero popularity does not establish structural novelty. Neither does low library similarity. Source versions, exclusion rules, labelled identities and catalogue membership define the condition. A router may use only available measurement features and must retain a general route when uncertain.

## 1.4 Unit of analysis

A molecule may have several spectra. Scores may originate per spectrum, but final ranking and primary evaluation operate per molecule_id. Replicates provide information, not additional votes in the primary denominator. Report molecules, spectra and candidate pairs separately. This distinction also prevents confusing the size of M7 with the row count of a feature file.

## 1.5 From source structure to metric key

This excerpt reads a SMILES as a graph, removes stereo on that local graph, canonicalizes the tautomer, then derives InChIKey14. The source input and full structure remain upstream in `chemical_structure`. A competition rank based on a metric match therefore describes the grouped identity. The v1 definition and identity tests show where the distinction is introduced.

```python
  m=Chem.MolFromSmiles(s)
  if m is None:return None
  Chem.RemoveStereochemistry(m);m=TAUT.Canonicalize(m)
  k=Chem.MolToInchiKey(m)
  return (k[:14],Chem.MolToSmiles(m,isomericSmiles=False)) if k else None
```

[Metric source code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/campaign_20261117/numeric_contract.py#L17-L25) · [Structures and keys](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1149-L1282) · [Identity fixture and CI](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668) · [Notebook cases](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb)


# 2. Data model, provenance and knowledge sources

## 2.1 Contract versus completed migration

Claim C04. An Arrow or Polars schema does not establish migration of every producer. The earlier contract test validated a sample bundle; complete migration and joint production evidence remain separate tasks. Importing a ZeroPandas guard likewise does not establish that all dependencies work in a clean kernel. Distinguish design, source implementation, functional fixtures and actual activity in a complete run.

The physical model defines 64 tables with 524 Arrow columns. The primary key of `spectra_clean` is `(spectrum_id, preprocess_id)`. Each query has its own `query_id` and retains `competition_molecule_id`. The internal `molecule_id` describes a conservatively defined chemical entity. `chemical_structure` retains the full graph with source and isomeric SMILES, CXSMILES, stereo groups and charge. The metric field remains a separate derivation. The 15 checks in Kaggle CPU contract v2 cover the physical specification using fixtures. Both machines and all producers require their own migration evidence.

Physical packages M1, M2, M3 and M4 carry spectra, structures, fingerprints and taxonomy. M5 and M6 are UltraMS and DreaMS respectively. Their Parquet index maps `(spectrum_id, preprocess_id, model_id)` explicitly to `artifact_id` and `array_row_index` in NPY. The geometry support layer uses `conformer_registry` with references to coordinates. Draft notebooks use their own module names.

## 2.2 Evidence per file and prediction

Every consumed file needs its source URI, exact version, SHA256, byte size, acquisition time and transformation code. Models additionally require checkpoint, feature schema, preprocessing and training exclusions. Outputs record how many queries and structures each channel actually scored. A mounted directory or loaded checkpoint does not constitute an active model.

Claim C05. SAFE_COMPLIANT and RISK_ON_MAX are configuration labels. They do not establish permission, licensing or reproducibility. A forum reference to a dataset does not automatically cover every derived table or checkpoint. Preserve applicable source terms and the exact competition reference per artifact. This review did not reauthenticate all previously cited forum rulings; it therefore does not retain the blanket assertion that 100% of sources are permitted.

The earlier figures of 289,456 spectra and 138,299 identities likewise do not establish universal library coverage. This review lacks their bound source versions, deduplication rules and execution receipts. They remain historical source claims. New results must report unique identities under the same canonicalization and additional correct identities on a labelled panel.

## 2.3 Biological knowledge as an additional prior

GNPS can connect experimental spectra and structures. MetaCyc describes reactions and pathways; BRENDA enzyme relations; LOTUS biological occurrence; AlphaFold predicted protein structures. These relations have different evidence levels. A protein structure does not directly predict a small molecule's MS/MS spectrum or establish metabolite production. Without observed provenance, a candidate prior must not introduce an organism as an observed fact.

LightRAG can retrieve such relations with source references. It is not a new experimental measurement. Copies originating from the same publication do not count as independent confirmations. A missing knowledge file receives an availability status; a zero score must not imply biological refutation.

## 2.4 Schema, lineage and execution checks

The writer casts the Polars table to its required Arrow schema before writing Parquet. The schema follows the normative column order, data types, nullability rules and version hashes. The validator compares the files with their manifest, checks primary and foreign keys, and rejects training tables in inference mode. Its fixture deliberately changes the schema hash and file bytes. The private COCONUT pilot had a separate readback of 48 files. The contract, this bounded data output and full producer migration have separate evidence records.

```python
    arrow=frame.to_arrow().cast(expected)
    pq.write_table(arrow,path,compression='zstd',compression_level=3,row_group_size=65536,version='2.6')
```

[Normative schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/schema.json) · [Validator](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/validate.py#L22-L43) · [CPU contract evidence](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/138) · [Pilot readback evidence](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/reports/mass_factory_20261207/dataset_readback.json)


# 3. Architecture before the first selection

## 3.1 The decisive boundary

Claim C06. A downstream model cannot evaluate a structure that never reaches its input. This is a data-flow limitation, not an inherent limitation of subprocesses. A subprocess can read a correct shared table; in-process code can still bind it too late. In the inspected finalist builder, stage 5 calls casmi_final.main() before binding e5_dump.parquet to CTX. This order does not establish candidate construction before the first cutoff.

The intended design opens one candidate registry before catalogue selection starts. Library retrieval, analogue search, virtual transformations and M7 insert structures into it. Each relation preserves original SMILES, full-structure identity, metric group, source, possible parent and generation action. Computed features and a frozen selection policy follow. On labelled data, measure truth retention before and after each cutoff.

## 3.2 Required scorers and missing values

Claim C07. A required model must stop when weights, required features or requested predictions are unavailable. Score tables use molecule_id and structure_id; duplicate keys, unknown structures and unexplained missing rows are contract violations. Avoid glob-first file selection without version checking. A manifest records the bytes actually consumed, including large files. A list truncated to 500 filenames does not provide complete lineage.

An optional channel may be absent when the ranker was trained for that condition and receives an explicit availability mask. This differs from a measured zero score. Generic nan_to_num hides the distinction. The current allowance that zero-fills a small proportion of missing panel features therefore does not meet the intended mandatory contract.

The neighbour network must read the actual ms2_mzs and ms2_normalized_intensities columns. Empty defaults for unknown column names may silently disable a module. Remove self-edges between spectra of the same molecule and limit contributions from correlated neighbours. Label test-test propagation as transductive inference and check applicable competition conditions.

## 3.3 Two levels and correct export

Full structures remain separately scoreable within each metric group. Select a representative using available structural evidence and record unresolved stereochemistry. Then rank metric groups for at most 25 slots. A larger group does not automatically receive additional votes merely because it contains more stereoisomers.

Export follows the exact molecule_id order of sample_submission.csv. Multiple spectra for a molecule produce one row. Missing or extra IDs, invalid SMILES and duplicate metric keys are errors. Successful AST parsing establishes syntax only: the JSON tokens true and false are valid Python names but cause NameError when undefined. Therefore also execute the generated configuration in a clean Python process.

## 3.4 Join scores before ranking

The replay joins every score on `(_group, cand_key)` in the legacy panel. `validate="1:1"` catches duplicate candidate rows and the null check exposes a missing mandatory score. The v1 migration scores by candidate identity, aggregates acquisitions explicitly, and retains `structure_id` until the exact structure is chosen. The draft uses M9 top-100 construction before final ranking. The draft exporter sorts query IDs and chooses the first registered SMILES per metric key. Exact sample IDs, output order and the best supported full variant require a separate end-to-end check.

```python
    panel = panel.join(ranks, on=pair, how="left", validate="1:1")
    if panel["s_E1U"].null_count():
        raise ValueError("Stored meta-ranker does not cover the paired replay pool")
```

[Candidate construction and matrix](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2511) · [Query aggregation](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L183-L226) · [Paired replay code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/collect_cases.py#L140-L151) · [Draft export and evidence](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/pull/140) · [Export contract](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2698-L2733)


# 4. M7: constrained generation and domain reduction

## 4.1 Defining the domain

Claim C08. M7 searches a bounded set of molecular graphs, not arbitrary SMILES strings. Several strings can describe one structure. Declare elements, maximum atom counts, charges, radicals, allowed states and stereochemistry handling. Call this finite target set Ω0. Distinguish the subset actually explored: a time-limited generator need not enumerate all of Ω0.

The three routes are preservation of existing structures, library retrieval and generation of new structures. Preservation is a quality requirement across routes, not an independent retrieval result. M7 inserts valid new graphs with generator version, parent structure and derivation action. None of these fields establishes natural occurrence.

## 4.2 Seven frameworks without double counting

The discussed frameworks are chemistry, physical plausibility, quantum mechanics, electronic structure rules, stoichiometry, stability/energy and spectral consistency. They overlap: electronic rules partly belong to chemistry and quantum mechanics; stability concerns physics and quantum chemistry. Retain the seven reporting labels, but assign each concrete test one rule ID. Final rejection is the union of failed applicable hard rules.

Write Ωj = Ω(j-1) ∩ Cj and Nj = |Ωj|. Total reduction is 1 - Nfinal/N0; the absolute count is N0 - Nfinal. Intermediate survival fractions multiply exactly when measured conditionally on the previous stage. Multiplying separately measured marginal pass rates assumes independence and is unjustified here. A ratio with a zero denominator is undefined.

Claim C09. Distinguish PASS, FAIL, UNKNOWN and NOT_APPLICABLE. Only an applicable, justified hard FAIL removes a candidate. Missing isotope data, uncertain adducts, incomplete fragmentation and failed calculations must not automatically become FAIL. If N0 = P + U + F, with F uniquely rejected candidates and U unresolved candidates, current reduction is F/N0. Final rule decisions may produce a reduction between F/N0 and (F+U)/N0. This is a deterministic uncertainty range, not a statistical confidence interval.

## 4.3 Quantifying overlap

Consider 1,000 candidates: rule A rejects 160, B rejects 120, and 40 fail both. Their union rejects 240, or 24%; 760 remain. Applying A first attributes 160 and 80. Applying B first attributes 120 and 120. Total reduction is unchanged, but marginal attribution changes. With 60 unresolved candidates, possible reduction is 24% to 30%. These are illustrative counts, not CASMI measurements.

For symmetric attribution of the coverage function alone, each rejected candidate failing k distinct rules can contribute 1/k to each rule. This is the Shapley attribution for this particular union game when all rule outcomes are known. In the example, A receives 140 and B receives 100. This is not an estimate of MRR impact and does not justify a causal identification claim. UNKNOWN outcomes prevent a complete point attribution.

## 4.4 What historical counts do not establish

The draft reports 378,182 candidate-spectrum pairs and 188,932 surviving pairs: arithmetically a 50.042% reduction. This paper review did not reproduce the original row identities, rule masks, output hashes or truth retention. The counts therefore remain a reported experiment, not verified molecular-domain reduction. A dataframe labelled as a funnel also does not establish completed quantum-chemical validation.

Likewise, do not compare 2,764,724 expansion products with a non-identical CSI-prior population of 25,000. A library cap is selection, missing Atlas scores represent availability loss, and MassGuard rank demotion removes no structures. Every reduction claim specifies one starting domain, one counting unit and the same identity before and after. Also measure how many true structures each rule discards.

## 4.5 Quantum chemistry as tested support

Valence, atom counting and adduct mass balance are inexpensive initial tests. Conformer optimization and semi-empirical calculations follow on a shortlist. A bond dissociation energy is not an activation barrier; a ground-state energy is not a fragment intensity. Compare energies only within a consistent reaction, composition, charge, method and correction convention. SCF failure, missing parameters and uncertain transition states produce UNKNOWN.

Under applicable assumptions, RRKM describes rates dependent on internal energy and state density. The instrument's collision-energy setting is not each ion's exact internal energy. Protonation site, competing pathways, detection and timescale still matter. A simple xTB descriptor must therefore not impose a hard prohibition on a measured peak without a validated error model. Quantum features merit compute when they improve MRR on fixed candidates, including unseen scaffolds, relative to their cost.

Uncertainty in energy transfer and competing pathways also explicitly matters in experimental CID thermochemistry [R6].

## 4.6 The rule funnel in code

Each rule returns a status for each unique query-candidate pair. Only applicable hard failures enter a union within the framework. The code counts overlapping failures once, records unresolved cases separately and attributes a shared failure as 1/k. The test with 1,000 illustrative pairs checks 240 exclusions and 760 survivors in both rule orders. A CASMI reduction needs the source population, rules, set hashes and truth retention from execution on real data.

```python
    for r, h, st in zip(ids, hard, S):
        if not h: continue
        fail[M7_RULES[r]["framework"]] |= st == int(Status.HARD_FAIL); unk |= st == int(Status.UNKNOWN)
    out = funnel_from_fails(fail, unk); rev = funnel_from_fails(fail, unk, order=FRAMEWORKS[::-1])
    assert rev["N7"] == out["N7"], "the union cannot depend on order"
```

[Pinned M7 code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/a6dcd84ee8892ce5dcb661c0100d427cea1f8ae0/notebooks/unified_m1_m9/src/part3.py#L222-L247) · [Candidate set and generation relationship](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2448) · [Arithmetic fixture and CI](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)


# 5. Models, features and controlled self-improvement

## 5.1 Demonstrating active channels

Claim C10. Listing UltraMS, DreaMS, MIST, JESTR, ICEBERG and GLACIER does not establish a working ensemble. Each scorer must supply an exact checkpoint, preprocessing contract and score table on shared candidate identities. The earlier L2_tims report gives T = 0.850 and ALL = 0.767 in AgentBus 2072. Without matching dataset definitions, candidate universes and metrics, these figures are neither official MRR nor evidence that 0.80 is already close.

Historical panel reports mention 59 of 84 retained features, R3DEV 0.6608 and FRESHDEV 0.4578. R3DEV baselines differ between records: 0.4405 and 0.4419. Unrounded gains and significance therefore remain unconfirmed until paired query outcomes are available. A bootstrap proportion of positive differences equal to 1.0 is not automatically a frequentist p-value of 1.0. FRESHDEV repeatedly influencing model selection is development data, not untouched confirmation data.

## 5.2 Features that may add information

Spectral features include mass error, matched intensity, neutral-loss coverage and energy-dependent fragment consistency. Structural features include fingerprints and formula compatibility. Additional channels provide forward-spectrum scores, analogue support, instrument context and biological priors. Record source family and availability. Correlation between channels also reveals redundancy.

Construct targeted interactions: forward score times fingerprint agreement, adduct times neutral-loss support, model disagreement times library margin, and popularity times spectral support. Do not blindly add every product. Fit transformations on TRAIN and select families using grouped OOF. Higher peak-distribution moments may describe spread, skewness and kurtosis; normalization, m/z range and peak selection must be fixed. Measurement-protocol differences may otherwise dominate these moments rather than chemistry.

Use negative controls: shuffle spectra within a formula group, use priors alone, permute a channel within a query and remove an entire shared source family. If a biological or neural channel retains its gain without the correct spectrum, the gain may primarily reflect a prior or leakage. This differs from improved fragmentation recognition.

## 5.3 Self-improvement with a frozen decision boundary

The learning loop stores OOF predictions, mines hard negatives and classifies failures as generation, selection or ranking loss. Mine isomeric or isobaric negatives from the TRAIN pool. Do not use evaluation labels to retrospectively favour training negatives or generation grammars. Pseudolabels remain predictions with separate provenance and weights.

A confidence model uses OOF data to estimate correct top-1 probability under the specified candidate policy. Measure calibration and risk versus coverage by instrument and condition. A large margin is not a universal probability. Routing may resolve inexpensive high-confidence cases and reserve costly scorers for uncertain cases, but requires measured error costs, measured runtime savings and a general fallback route.

Every promotion requires the same frozen comparison: additional correct candidates, retained and lost correct first places, delta-MRR, interval and runtime. A model does not earn promotion because ten variants were tried and only the best DEV outcome was shown. Use a new independent confirmation set once, after freezing the selection procedure.

## 5.4 From model outputs to one E5 score

For every component, the E5 builder reads the fixed feature order, checks the available source and normalizes its scores within the candidate group. This excerpt combines group scores with a documentation prior. E0 then adds the historical M1 BIO signal. The replay uses E1U to obtain a new order on the same candidates. A group score is dimensionless and gains a probabilistic interpretation only after independent calibration. Compare an additional channel with a paired arm that drops it while retaining the same ranking method.

```python
        frame = frame.with_columns((sum(weights[k]*pl.col('_z'+k) for k in weights)+.15*pl.col('pop_e1')).alias('_e5'))
        frame = frame.with_columns(pl.Series('baseline', add_m1(frame, '_e5', km, .28)))
```

[E5 source code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/prepare_e5_full.py#L174-L191) · [Model and feature registries](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L519-L609) · [Prediction records](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2611-L2646) · [E1U audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/results/e_arms_report_E1U.json)


# 6. Error analysis and evidence strength

## 6.1 What the code supports

Claim C11. The ten earlier root-cause items are code observations and research hypotheses, not a causal decomposition of the leaderboard gap. The historical scorer contains an unscaled popularity term; truncating before additional scoring may discard candidates; early metric deduplication may discard full-structure variants; a BIO5 anchor based on its own leading candidates may reinforce errors. These are concrete mechanisms to test. Their joint existence does not establish how many official points each mechanism costs.

The finalist drafts reviewed on day one also showed startup, export and integration problems. The completed versions are documented in the final chapter. An improved CFG source representation addresses the JSON/Python confusion but requires a clean-process test. Late CTX binding does not fix the first cutoff. Existing score hooks do not establish full model inference. Tolerance for missing mandatory features remains inconsistent with the intended fail-fast contract. These are functional defects to fix before attributing performance, rather than questions for future model research.

## 6.2 Comparing public notebooks

The draft contains a table of ten public notebooks with reported scores around 0.465 to 0.531. This review did not completely reauthenticate their exact notebook versions, execution receipts and source files. The table is therefore not republished as a current leaderboard benchmark. Its ideas remain search directions: analogue retrieval, external spectra, adduct conditioning, virtual candidates, forward scoring and neural rank-1 replacement.

Gains of +0.004, +0.009 or +0.08 from different notebooks must not be added. Sources, query distributions, candidate pools and other changes differ. A notebook improving after several changes provides evidence for that complete version, not an isolated ablation. An unchanged score likewise does not establish that every change was useless: gains and losses can cancel.

## 6.3 Three error tables

The first table records, per labelled molecule, which source first inserts the true metric identity and at which selection stage it disappears. The second records ranks before and after each scorer family within the same candidate pool. The third records operational failures: unavailable assets, missing score coverage, invalid identity, timeout and fallback. Keep these failure types separate.

Compare Safe and Risk-On initially with identical ranker, weights, margins and tie-breaks. Change only the source set and measure differences in raw union, selected pool and official metric on the same labelled panel. Then vary ranking separately. This establishes whether a second finalist adds complementary candidates or merely different tuning.

An independent error analysis also reports negative outcomes. The historical MassGuard execution changed no visible top-25 lists; this does not establish a quality gain. Submission 59513718 subsequently returned public MRR@25 of 0.527, equal to TB-base at displayed precision. New finalists do not inherit the historical V39ac score.

## 6.4 Where does the correct candidate disappear?

The collector compares the stored upstream panel with the prepared pool. Its label is traced to the canonical structure of the mapped acquisitions. A reference missing from the first file marks an earlier pool boundary. A rank greater than 25 within the same pool marks ranking loss. In this example, 41 of the 45 references are already present in the first file and all 41 survive preparation. The first trace measures the boundary of what the old panel retained. Class 3 in this harness is a library and catalogue condition and can contain a recovered catalogue or expansion row.

```python
        recovered = [row for row in before if row["cand_key"] == truth]
        after = panel_groups.get(case["gid"], [])
        after_keys = {row["cand_key"] for row in after}
        if not after_keys <= before_keys or any(row["label"] != (row["cand_key"] == truth) for row in after):
            raise ValueError("A case does not reconcile to raw-panel membership and metric labels")
```

[Panel construction and source flags](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/archive/2026-12-05/experiments/audit_20261119/harness_t9.py#L323-L431) · [Labels and relationships](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L1069-L1114) · [Candidate provenance](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L148-L182) · [45 case records](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json)


# 7. Validation, finalists and compute infrastructure

## 7.1 Four evidence levels

Claim C12. Distinguish static source checks, functional execution, labelled quality evaluation and official competition score. AST PASS does not establish executability; a completed kernel does not establish good ranking; a DEV gain does not establish an official score. Each record binds notebook version, source hash, data hash, candidate policy, features and checkpoints to the appropriate evidence status.

Repeatedly used R3DEV and FRESHDEV panels support development when their use is documented. Do not call them untouched if they influenced model selection. Keep all spectra and canonical aliases of an identity in one split. Add scaffold and source holdouts for difficult conditions. Removing truth_* columns from inference assets is necessary but insufficient: derived features, checkpoints and generation libraries may already have seen the same truth.

## 7.2 Paired measurement

Report each query's reciprocal rank under baseline and new model, candidate recall before selection, after selection, at 60 and at 25, plus top-1. Compute intervals by resampling molecular identities or scaffold clusters. A pure ranking ablation uses identical candidates; a generation ablation reports the changed pool. This exposes the trade-off between greater recall and additional confusing negatives.

Report counts and unavailable labels by operational condition. Unknown private class weights must not receive invented point values. One public leaderboard total cannot identify these weights. Publish mixtures only as explicit sensitivity scenarios. Report full-structure recall alongside metric recall because their truth definitions differ.

## 7.3 Finalist status

Finalist-1-Safe-060 and Finalist-2-RiskOn-RC9-10 name execution profiles. The final chapter records the subsequent official scores. Their names and 24 cells do not establish a score above 0.60. Earlier printed short notebook hashes are not reused: rebuilding changes the relevant bytes. Final manifests must contain the full hashes actually submitted.

The earlier V39bc execution hit the CatBoost query limit: 1,136 candidates exceeded the limit of 1,023. A patched fallback or restart constitutes a new run and does not inherit successful execution. Historical progress tables marked RUNNING are therefore not retained as current results. Panel outcomes remain reported DEV measurements subject to chapter 5's limitations.

## 7.4 Hardware status is time-specific

AgentBus 2098 reported node2 recovery after a power cycle at 06:26 UTC on 8 December 2026, including a successful two-GPU smoke test; message 2100 describes resumed scheduling. This is a dated operational report, not our own model-quality measurement or a guarantee of later availability. Shared GPU scheduling remains with the existing queue owner.

The TPU pilot has source code and prepared data. Earlier synthetic optimizer steps establish compatibility, not training on the molecular dataset. Its training session disappeared and replacement allocations failed; this evidence state contains no trained own TPU checkpoint. A zero paid Colab-unit balance alone does not establish that every free accelerator is unavailable.

Record accelerator, actual backend, batch size, memory, runtime, checkpoint/resume and failure status. CPU formula enumeration and GPU neural inference are different tasks. xTB and CREST are not automatically GPU-accelerated. Useful additional information per compute second matters to ranking quality, rather than utilization alone.

PR 135 repaired the CAS9 CI and blocked historical E5 scores without parity evidence.

## 7.5 What a passing workflow establishes

The schema fixture first writes valid output, then deliberately changes the expected schema hash and file bytes. A stop confirms that the validation catches invalid input. The CAS9 workflow and E5 fixture separately test admission of legacy scores. The structure test checked 60 cells and compiled the 47 code cells. Only the documented fixtures execute parts of the path. Full-data spectral, hardware and ranking costs are recorded in separate runs.

```python
    try:schema_validate_bundle(root);checks['schema_hash_binding']=False
    except ValueError:checks['schema_hash_binding']=True
    emit(data)
    with (root/'data/spectra_clean/part-00000.parquet').open('ab') as handle:handle.write(b'corrupt')
    try:schema_validate_bundle(root);checks['file_hash_binding']=False
    except ValueError:checks['file_hash_binding']=True
```

[Schema fixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/verify_contract.py#L54-L75) · [Run evidence data model](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L716-L850) · [CAS9 main workflow](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48025603630) · [Draft fixture](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/actions/runs/48110993668)


# 8. Other benchmarks and limits of analogies

## 8.1 Where 95% recall has actually been reported

Claim C13. Other retrieval tasks demonstrably achieve high recall, but denominators and candidate limits determine its meaning. In table D.2, XTR's base model with token budget 1,000 reports Recall@100 of 96.4% on ArguAna and 99.1% on Quora. Its average across thirteen BEIR datasets is 67.1%. These are document retrieval results, not molecular recall or MRR@25. The transferable lesson is to train the initial retrieval step for relevant candidates [R2].

In table 6, DeepBlocker reports 97.1% blocking recall on structured Amazon-Google data with K = 50 and 68,200 candidate pairs. Union with the compared rule-based blocker reaches 98.8% with 77,700 pairs. This measures retention of true entity matches before matching, not final identification accuracy. The study demonstrates complementary routes and their costs; results on difficult textual data are substantially different [R3].

These examples support a testable CASMI strategy: train and evaluate candidate generation separately from ranking, add routes based on jointly missed truths, and measure how many extra candidates each gain costs. They do not establish that 95% recall is attainable for unknown molecules at the same pool size. ANN recall against exact embedding neighbours is likewise not recall against the true molecular identity.

## 8.2 Competitions as design lessons

OTTO uses weighted Recall@20 across different recommendation actions. Its task and weighting differ from one correct molecular identity scored by reciprocal rank. Candidate union followed by ranking is a useful architectural idea, but an OTTO score must not be numerically translated into CASMI performance. The official competition page is the primary task reference [R4]. This review makes no unchecked claim of 95% OTTO recall.

Every external comparison records task, dataset, split, relevant-answer count, candidate limit, metric, source and possible domain shift. An attractive percentage without those fields is not a valid comparison point. MassSpecGym remains the more relevant benchmark for chemical generalization, with separate retrieval, generation and simulation tasks [R1].

## 8.3 Imagination with a falsification test

Claim C14. The relation between a molecule and its spectrum is not an established AdS/CFT duality or diffeomorphism. The experiment loses information. A bidirectional model may learn consistency, but this does not establish exact invertibility. Bulk and boundary may at most serve as metaphors; they provide no evidence for a score ceiling of 0.80.

Instrument conditioning is concretely testable. Learn spectral differences across instruments and energies from shared reference compounds. Exclude all spectra of confirmation identities from calibration, then compare ranking with and without correction. A fixed +0.80 ppm mass drift or asymmetric window becomes empirical only after recording calibrants, residuals and uncertainty. Deconvolution must not fabricate missing information.

Equivariant 3D models, persistent-homology features and analysis-by-synthesis are research options. Each arm requires a simple baseline, fixed candidate budget and negative control. A generator may exploit errors in its forward model; agreement with that same simulator is therefore not independent confirmation of a novel structure. External spectra or other independent observations remain necessary.

## 8.4 The denominator behind benchmark recall

The historical scorer keeps the complete query universe with a left join. A view for which candidate retrieval yields no rows contributes zero to MRR and remains in the denominator. This is the general measurement principle that also matters when reading retrieval and blocking papers. Accordingly, Recall@100 in document retrieval uses a different population from CASMI Recall@25. Compare the query unit, candidate budget and relevance test before using a benchmark result as a reference.

```python
def summarize(views, cohort):
    u_ = uni.filter(pl.col('cohort') == cohort)
    out = {}
    for name, v in views.items():
        out[name] = u_.join(v.select('_group', 'rr', 'top1', 'top1_ok'), on='_group', how='left').with_columns(pl.col('rr').fill_null(0.0))
    return out
```

[Scorer denominator](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/joint_matrix_20261206/e1_r3.py#L92-L106) · [Query universe and results](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L2364-L2395) · [MassSpecGym benchmark tasks](https://arxiv.org/abs/2410.23326v3)

## 8.5 Primary references

R1. Bushuiev and colleagues, MassSpecGym, NeurIPS 2024: [Source](https://arxiv.org/abs/2410.23326)

R2. Lee and colleagues, Rethinking the Role of Token Retrieval in Multi-Vector Retrieval, NeurIPS 2023, tables D.1-D.2: [Source](https://proceedings.neurips.cc/paper_files/paper/2023/file/31d997278ee9069d6721bc194174bb4c-Paper-Conference.pdf)

R3. Thirumuruganathan and colleagues, Deep Learning for Blocking in Entity Matching: A Design Space Exploration, PVLDB 14(11), 2021, table 6: [Source](https://www.vldb.org/pvldb/vol14/p2459-thirumuruganathan.pdf)

R4. OTTO Recommender Systems, official competition: [Source](https://www.kaggle.com/competitions/otto-recommender-system)

These sources support their associated task and benchmark claims. They do not establish equivalent results for our finalists. Forum claims and unauthenticated version-specific outcomes have deliberately not become literature findings.

R5. Chiral mass spectrometry: An overview: [Source](https://www.sciencedirect.com/science/article/pii/S016599361930439X)

R6. Cationic Noncovalent Interactions: Energetics and Periodic Trends: [Source](https://doi.org/10.1021/acs.chemrev.5b00688)


# 9. A testable route to 0.80 MRR and 95% recall

## 9.1 A target, not a predicted limit

Claim C15. MRR@25 of 0.80 is an ambition. This review derives no theoretical ceiling and predicts no date for reaching it. The earlier historical score table contained versions without receipts rechecked per row and causally attributed jumps to modules. It is therefore not republished as a completely verified chronology. Historical records remain in their original files; a current score table requires each row to link to an exact notebook version, source hash and official score receipt.

The reported historical Track-A range around 0.383-0.385 motivates investigation; it is not a measurement of the new architecture. The final chapter records the verified submission snapshot for the project account. The question is which measurable failures between generation and final ranking must disappear to make 0.80 possible.

## 9.2 Exact decomposition

Consider one labelled panel of n molecules with one correct metric identity per molecule. Let Rpool be the fraction whose identity occurs in the working pool of K candidates, with K at least 25. Let S25 be the fraction of these reached identities retained in the final top 25. Let C25 be mean reciprocal rank among top-25 hits alone. Exactly:

MRR25 = Rpool × S25 × C25 = R25 × C25.

This decomposition uses the same queries and assumes no independence. With zero hits, C25 is undefined and reported as null, while MRR is zero. An oracle placing every reached truth at rank 1 scores at most Rpool. Queries whose truth never enters the pool contribute zero regardless of ranker quality.

Claim C16. With R25 = 0.95 and desired MRR25 = 0.80, C25 must equal 0.80/0.95 = 0.842105. This is not top-1 accuracy: it averages 1/r among hits. High recall alone is insufficient because most reached truths must rank very highly.

Let T1 denote top-1 across all queries. Other top-25 hits contribute at most 1/2 each. Thus MRR25 is at most (R25 + T1)/2. These targets require T1 at least 2×0.80 - 0.95 = 0.65. Since every other hit contributes at least 1/25, the same exact R25 and MRR also imply T1 at most (25×0.80 - 0.95)/24 = 0.79375. These are necessary algebraic bounds, not predictions of our models.

## 9.3 Where 95% occurs matters

95% recall in the raw union differs from 95% in the final top 25. For illustration only, suppose union recall is 0.95, selection to 60 retains 98% of those truths, and selection to 25 retains 99% of the remainder. Then R25 = 0.95×0.98×0.99 = 0.92169. Reaching 0.80 MRR requires conditional reciprocal rank approximately 0.867971 and top-1 at least 0.67831.

Conversely, if Rpool is only 0.75, even a perfect ranker cannot reach 0.80. Measurement therefore precedes additional complexity: determine truth coverage in the unrestricted source union, budgeted pool, top 60 and top 25. Recall without its pool boundary is insufficient for allocating resources.

## 9.4 Building a recall budget

For every route, preserve the set of recovered labelled truths. Route B's additional value over A is the fraction recovered by B but not A, rather than B's standalone recall. Ten correlated encoders do not provide ten independent chances. Measure jointly missed identities and group routes by training family, catalogue provenance and generation principle.

A scenario illustrates costs. An extra source uniquely inserting the correct identity for 4% of all queries can add at most 0.04 MRR if every new hit receives rank 1 and no existing rank worsens. In practice, new hits often rank lower and may displace other candidates. Greater raw recall can therefore coexist with lower MRR.

For structures absent from catalogues, M7 must generate genuinely new full graphs. New SMILES spellings or additional stereo assignments within the same metric group do not increase official candidate recall. Measure new metric truths, full-structure truths and generated duplicates separately. Preserve exploration for families poorly served by popularity priors, without calling a popularity quota guaranteed class-3 coverage.

## 9.5 Reducing ranking loss

With a fixed pool, train an OOF meta-ranker on actually available library, fingerprint, forward, analogue and instrument channels. Rare correct candidates must be able to win through spectrum-dependent evidence. Train on difficult same-formula negatives and analogues that confuse forward models. Check whether source popularity masks the explanation for improvement.

A subsequent arm combines multiple energies and adducts. Gains must be measured on the same molecules with one primary evaluation row and must remain robust to missing measurement views. A view available only in training must not become an implicit requirement. Calibrate instrument and mass-error features on TRAIN standards, not hidden identities.

A confidence router may reserve expensive forward or 3D calculations for queries with both high uncertainty and expected decision value. Compare routing with full execution under the same fixed time budget. Premature cheap exit may protect an incorrect library lock. Report selective top-1 errors, fallback frequency, saved runtime and effects on all remaining queries.

## 9.6 What evidence does 95% require?

Claim C17. Observed recall of 380 out of 400 is 95%, but does not establish population recall of at least 95%. A two-sided 95% Wilson interval has a lower bound around 92.4% under independent Bernoulli assumptions. Related molecules and shared scaffolds may further reduce effective information. Use prespecified panels, counts and cluster intervals rather than selecting favourable subpanels afterwards.

To claim at least 95%, the appropriate lower confidence bound must exceed the target under a defensible sampling model. The unlabelled visible example test cannot supply that evidence. Training overlap or a repeatedly consulted DEV set also undermines nominal interval interpretation. Report null with a reason when truth is unavailable.

A class average can hide deficits. Consider a purely hypothetical mixture with proportions 0.30, 0.40 and 0.30 and class MRR values 0.99, 0.80 and 0.40. The total is 0.737. Holding the first two fixed, the third must reach 0.61 to obtain 0.80. These proportions do not estimate the private test. The example only shows how a difficult subgroup can determine the aggregate target.

## 9.7 Implementation and stopping criteria

First repair execution contracts: clean configuration, one export row per molecule and mandatory model coverage. Then measure candidate construction before the first cutoff while preserving original full structures. Next compare source routes using the same ranker. Only then optimize ranking, confidence routing and selected quantum features. Every step receives a frozen baseline and measured time budget.

Stop scaling a generation arm when it adds no correct metric identities under the agreed budget. Stop a ranking arm when its paired interval and losses of existing correct top-1 predictions do not support practical benefit. Stop a quantum arm when it improves only descriptor RMSE without downstream gain. Stop a source arm when extra rows mostly provide duplicates or correlated votes.

The decision report therefore always includes raw-union recall, selection retention, top-60 recall, top-25 recall, top-1, C25, MRR25, full-structure quality and costs. Every value specifies cohort, date, source hash and evidence status. This makes 0.80 concrete: make more correct structures reachable, preserve their evidence and rank them highly early enough. Feasibility remains an experimental question.

## 9.8 Paired results and RMSE

We read 15 distinct clean R3DEV views per class from a declared panel of 750 views. Hash-based selection precedes ranking. This excerpt shows how R25 and MRR are computed across queries. A missing candidate contributes zero RR in the notebook. For RMSE, average the squared absolute mass error of rank 1 across views with a valid value, then take the square root. Each case shows the rank, reciprocal contribution, mass error and squared contribution side by side.

```python
def rr_at_25(rank):
    return 1.0 / rank if rank is not None and 1 <= rank <= 25 else 0.0

def rmse(errors):
    values = [value for value in errors if value is not None]
    return sqrt(mean(value ** 2 for value in values)) if values else None
```

[Runnable notebook with all cases](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb) · [Lineage and 45 case records](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/case_evidence.json) · [Metric fields and scope](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L806-L850)

| Class | In pool | Mass MRR | Mass RMSE | E0 MRR | E0 RMSE | E1U MRR | E1U RMSE |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 13/15 | 0.0044 | 0.653 | 0.5957 | 1.400 | 0.5779 | 4.494 |
| 2 | 14/15 | 0.0000 | 0.725 | 0.6911 | 1.918 | 0.6284 | 2.280 |
| 3 | 14/15 | 0.0039 | 0.866 | 0.2318 | 3.595 | 0.4400 | 3.595 |

MRR means MRR@25. RMSE columns are in ppm. Sorting by mass wins on its own residual and puts few correct identities high in the list. E1U moves class 3 references up more often in this small selection and loses to E0 in classes 1 and 2. The 45 cases deliberately form a class-balanced illustration. The conclusion concerns a paired replay of these views with fixed candidates.


# 10. timsTOF measurement errors and precision

## 10.1 What information the export carries

Claim C18. The inspected CASMI export provides precursor m/z, adduct, polarity, instrument type, fragment m/z, normalized intensities, base peak intensity and the energy list with original energy fields. The training file additionally provides structure, source and reported precursor mass error. The example test file provides molecule and spectrum IDs. Direct MS1 isotope envelopes, retention time, 1/K0, CCS, isolation window, acquisition time and profile peak width are absent from the checked schemas. The timsTOF instrument label provides context for each spectrum.

TIMS separates ions in a gas flow using an electric field. In the described PASEF architecture, ions can accumulate in parallel and then be selected for fragmentation in different mobility windows. The quadrupole isolates precursors and the TOF measures mass per charge. The PASEF study motivates recording energy lists and mobility as measurement context. Establishing the acquisition mode of a CASMI row requires a source record. [R7]

If mobility measurements become available, retain 1/K0, calibrants, drift gas, adduct and charge state. CCS depends on that ion state and the measurement protocol. Compare an observed value with calibrated uncertainty, potentially against a predicted CCS distribution. This can add information for some structural isomers. For queries without a mobility measurement the channel remains unavailable. [R8]

## 10.2 Linking measurement errors to causes

Claim C19. Precursor mass bias is systematic deviation from a reference. Precision describes the dispersion of repeated measurements under specified conditions. Mass resolution requires a peak width or demonstrated separation of nearby ions. Rounded, normalized peak lists support assessment of field quality, residuals and agreement. Raw measurement precision and actual resolution require additional information. [R9]

A ppm scale error grows in absolute mass as m/z increases. A constant Da error has a larger ppm effect at low m/z. Adduct swaps, isotopologue selection and multiple charge states require separate ion hypotheses. Co-isolation can introduce a second series of fragments. Detection thresholds, centroiding, peak selection and base peak normalization affect the stored peak list. For each mechanism, specify which observation could establish it.

A second coherent series of intense fragments can indicate co-isolation. A planned test compares unexplained intensity across energy-matched views of the same molecule and uses simulated mixtures of two labelled reference spectra as a positive control. Raw MS1, retention or mobility information can strengthen the distinction. An inadequate fragmentation model can also produce this pattern. Preserve an uncertainty feature. [R10]

The energy list forms part of the observation. A spectrum combining several settings retains the original list, range, number of energies and an availability indicator. Average energy is a summary feature. Reconstruction at each energy requires separately stored spectra. For instrument transfer, first compare matching structures, adducts and overlapping energies. This reduces confounding from chemical source differences.

## 10.3 Deriving and evaluating mass residuals

Compute monoisotopic mass M for a labelled neutral reference structure. Under an explicitly specified adduct hypothesis, the ion value is x = (n × M + Δion)/|z|. The ion term accounts for electrons once. A cluster has n greater than one. The signed residual is e = 10^6 × (observed m/z − x)/x in ppm. Preserve the difference in mDa as well to distinguish scale from offset.

The pinned Enveda-180 calibration source motivates a hypothesis about a positive sodium formate reference. One electron mass is approximately 0.54858 mDa. For singly charged ions this corresponds to 2.19 ppm at m/z 250 and 0.73 ppm at m/z 750. A constant +0.80 ppm has a different mass dependence. The processing version, anchors and residuals determine whether an offset applies to a source file. [R11] [R12]

For fitting, take the median residual per identity within an adduct. Compare a constant in ppm, a constant in mDa and their robust combination. Keep heavier detection tails visible in the report. State m/z bands, polarity and adduct. When run and time data are available, estimate precision from repeated standards and test drift by holding out complete runs or batches. A constant source correction has no time component.

For two independent technical measurements with equal error variance, Var(x₁ − x₂) = 2σ². Divide the standard deviation of the differences by √2 to estimate σ. For robust central dispersion, one can explore the same calculation with 1.4826 × MAD. Shared calibration error largely cancels in the difference. Compare absolute residuals against a standard as well. If covariance is unknown, report dispersion of the differences without converting it to σ.

For TOF, a simple local calibration is x = a(t − t₀)². At fixed a and t₀, first-order propagation is σx/x ≈ 2σt/(t − t₀). This model requires flight-time or profile data and separate uncertainty for calibration parameters. Resolving power R = x/Δx uses a stated peak width convention, for example FWHM. Spacing between neighbouring exported centroids cannot substitute for that width.

## 10.4 Audit of the labelled training source

Claim C20. The audit measures already processed Enveda-180 training records. It uses only explicitly labelled timsTOF rows and separates canonical identities for fitting and diagnosis. Both parts check source hash, recorded exclusions, adduct and reference neutrality. Natural-product examples and competition test data are outside the calculation. The prespecified comparison fixes half-width at 3.8 ppm to measure centring under an equal window. The node2 audit processed 32,582 rows for 6,000 raw keys. The fit contained 4,156 canonical identities. The diagnostic part contained 1,844 disjoint identities and 10,066 rows. The median in the table is the uncorrected signed residual. The remaining columns show the fraction of spectrum rows in the same mass window.

| Adduct | Rows | Median ppm | Zero | +0.80 ppm | Electron | Fit mDa + ppm |
| --- | --- | --- | --- | --- | --- | --- |
| [M+H]+ | 6,134 | 2.27 | 97.44% | 99.82% | 99.93% | 99.92% |
| [M-H]- | 1,932 | 0.77 | 99.90% | 99.90% | 99.90% | 99.90% |
| [M+Na]+ | 136 | 0.78 | 92.65% | 96.32% | 93.38% | 95.59% |
| [2M+Na]+ | 1,864 | 0.70 | 96.24% | 96.14% | 96.14% | 96.35% |

For [M+H]+, +0.80 ppm improves coverage by 2.46 percentage points with equal weight per identity. The paired 95% bootstrap interval is 1.75 to 3.19 percentage points. For [2M+Na]+, coverage decreases slightly and the interval includes zero. Electron and fitted models are alternatives with separate outcomes. Absolute error was within 20 ppm for all 10,066 rows before correction. Therefore this narrow-window test demonstrates no coverage gain for a wider 30 ppm window on this panel.

The median absolute difference between the recomputed and supplied precursor residual is 1.58 ppm. Models using the training column should establish its definition, sign and reference mass. The diagnostic rows describe one already processed provider export. Most protonated rows lie between m/z 200 and 400. The differences motivate testing by adduct and source, with additional verification at higher masses and on other chemistry.

## 10.5 Turning peak agreement into features

Claim C21. Use one-to-one peak matching. For each candidate, compute explained intensity, supported fragment count, robust residual dispersion and neutral-loss agreement. A shared additive error may cancel in precursor minus fragment when charge and error term agree. That difference therefore needs its own error model. Avoid estimating a shift from the same random fragment matches that subsequently support a candidate.

For the diagnosis, select one pair of distinct exports per identity with the same full source structure, adduct and recorded energy list. Match at most 20 intense peaks per spectrum within max(0.002 Da, 20 ppm). A fixed 0.05 Da shift serves as a comparison control. The strict selection yielded 11 identities with eligible pairs. Matching gave 154 matches, compared with 1 after the shift. Median absolute matched deviation was 2.29 ppm and its 95th percentile was 13.95 ppm. Match tolerance and peak picking bound that distribution. Instrument precision requires separately identified replicates.

Among diagnostic rows, 2,829 had at least one peak above precursor plus 2 Da. In 2,632 rows the energy list contained multiple values. These are triage signals. For elevated peaks, check precursor and adduct semantics, co-isolation and export processing. Preserve original peaks alongside quality masks so any removal rule can be evaluated for truth retention.

Candidate features include original m/z, residual under the reported ion form, residual under prespecified limited alternative ion forms, an uncertainty indicator, number of usable views and dispersion between compatible views. When information is poor, a broader bounded candidate route remains available. A signed residual can improve a soft prior. Evaluation on identical candidates measures whether it adds ranking information beyond library and fragmentation scores.

## 10.6 Testing identification and transfer

Claim C22. Reaching 95% recall requires a frozen labelled timsTOF panel that measures both mass eligibility and actual candidate coverage. First compare existing mass selection with the single measurement correction at the same candidate budget. Count recovered and lost truths before the cutoff. Then evaluate fragmentation and quality modelling with identical candidates. Report top-60, top-25, top-1, MRR and runtime cost by adduct and energy stratum.

The older R3 set had no explicitly labelled timsTOF queries in the checked manifest version. The separate manifest of 156 timsTOF identities could establish instrument provenance. Model validation also requires exclusion from all applicable checkpoints. This audit tests a measurement model on one training source. An independent source or batch test is needed before calibrating the setting for competition data.

TIMS-Bench describes ReFRAME, NIST and plant spike-in studies, including source processing, tolerance comparisons and mobility data. It offers an experimental design for studying lost peaks, co-isolation and calibration with raw or enriched measurement fields. Such laboratory tests ask a different question from structure retrieval in CASMI. Assess data provenance and possible identity overlap in advance. [R13]

## 10.7 Mass residual from a recorded acquisition

The code combines the neutral monoisotopic mass with the adduct contribution, corrects for electrons and divides by absolute charge. Its signed residual is compared against a fixed broad or narrow tolerance. The case collector recalculates 105 precursor residuals against the labelled theoretical ion mass. The worked examples summarize those residuals by query as RMSE. Instrument precision requires replicates under recorded conditions and a model for shared calibration error. Section 10.4 uses its own timsTOF population and coverage experiment.

```python
        theory = (multiplier * rdMolDescriptors.CalcExactMolWt(mol) + delta - charge * ELECTRON) / abs(charge)
        if math.isfinite(theory) and theory > 0:
            errors.append(1e6 * (measured / theory - 1))
```

[Adduct and spectrum schema](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/37d7dc3d8edb55ce71f793e14b61cd3b1d54da8a/experiments/data_model_v1_20261207/PHYSICAL_TABLES.rst#L931-L1068) · [Exact timsTOF audit](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/audit.py#L217-L231) · [timsTOF measurements](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/f32ced29906513d554cc509be0b3c1d1dbc2d7cc/experiments/timstof_metrology_20261208/metrology_result.json) · [Case residuals in the notebook](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/docs/paper_review_20261208/CASMI26_code_review.ipynb)

## 10.8 References

R7. Meier and colleagues, Online Parallel Accumulation–Serial Fragmentation with a Novel Trapped Ion Mobility Mass Spectrometer. [Source](https://pmc.ncbi.nlm.nih.gov/articles/PMC6283298/)

R8. Gabelica and colleagues, Recommendations for reporting ion mobility mass spectrometry measurements. [Source](https://doi.org/10.1002/mas.21585)

R9. JCGM, International Vocabulary of Metrology, terms 2.13–2.15 and 2.20–2.21. [Source](https://jcgm.bipm.org/vim/en/)

R10. Pang and colleagues, MetaboAnalystR 4.0, processing chimeric spectra. [Source](https://www.nature.com/articles/s41467-024-48009-6)

R11. Enveda-180, calibration source at commit 2fb7a301470d3ead68769e07bdf736749f67182f. [Source](https://raw.githubusercontent.com/enveda/enveda-180/2fb7a301470d3ead68769e07bdf736749f67182f/data_processing/ms_prepper/calibration.py)

R12. NIST, CODATA 2022, electron mass in atomic mass units. [Source](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf)

R13. Rajkumar and colleagues, TIMS-Bench, data release v1.0.0. [Source](https://zenodo.org/records/20816379)


# 11. Case analyses and the Antigravity improvement points

## 11.1 Purpose and measurement status

On 8 December, cases from the R3DEV review set were worked through step by step, as a check on the ranking and as a source of improvement points. In human-review notebooks, Antigravity proposed twenty improvement points, starting from C1-04 and four other detail cases: C1-03, C2-02, C3-06 and C3-12. Codex produced rank diagnoses of those four cases and of 30 additional cases, split by taxonomic category. This chapter records which of these points are measured, which are diagnosis only and which are still design. The reference rank is an evaluation field: the position of the labelled metric identity after a given stage, recorded per case, pool version, stage, model SHA, identity policy and run. The label is never an input to a ranking decision. A rank above 25 is kept, but counts as RR25 = 0.

Claim C23. Of the twenty Antigravity points, on 8 December only the library margin against T2 and expansion candidates (point 5) has been measured as a rank gain. The frozen C104 rank swap, trained on R3TRAIN, raises MRR@25 on the 750 R3DEV views from 0.5068 to 0.5283 and top-1 from 0.4067 to 0.44. These are 25 new correct leaders without a loss; the paired 95% interval of the difference runs from 0.0126 to 0.0321. Point 14 and the spec weighting N1 were tested under preregistration and are not recommended. The other points are design, diagnosis or infrastructure without a measured rank gain.

## 11.2 Five cases step by step

The five-case PDF follows C1-04, C1-10, C1-01, C2-08 and C3-04 from training spectrum to SMILES. For each case it describes the measurement context, the neutral mass and the search window, the candidate route and the sources, the E5 decomposition, the BIO replay to E0, the C104 swap and the features per stage. Every calculation cell checks itself against the stored scores; the BIO replay reproduces the stored E0 exactly in all five cases. Codex later extended the PDF with the Antigravity status and the mass diagnostic from 11.6.

| Case | Cause | Consequence |
| --- | --- | --- |
| C1-04 (class 1, E0 rank 2) | the generated isomer k500 (expansion and T2, no library match) ranks above the truth k350, the only direct match (dmax 0.557); both have formula C52H80O24 and therefore the same ppm error | C104 swap: rank 1 |
| C1-10 (class 1, E0 rank 1) | direct library match (dmax 0.997) | stays at rank 1 |
| C1-01 (class 1, not in the pool) | three of the four acquisitions have a nominal QQ precursor; the median mass deviates by −220.397 ppm | mass diagnostic −0.101 ppm; rank not remeasured |
| C2-08 (class 2, E0 rank 2) | four of the five rankers choose the truth; pop_e1 (9.00 against 13.85) gives the isomer the lead | damping not recommended (11.5) |
| C3-04 (class 3, E0 rank 7) | TG positional isomers with equal spectral evidence; the COCONUT flag of the class-3 truth is set to 0 by design | spec weighting not recommended (11.5) |

Two details recur in the points below. In C1-04 the entropy feature emax is 0, because entropy is computed only for the 32 best library rows per acquisition (ENT_ROWS = 32). The channel itself works: C1-10 reaches emax 1.0. In C3-04 both DAG ions for an sn-2 intensity rule are present, with a ratio of 2.3 on the orbitrap and 1.1 on the ion trap. That rule has not been built.

## 11.3 Additional cases from Codex and Antigravity

Codex produced rank diagnoses of the four other cases from the Antigravity proposal. The ranks for mass, E5, E0 and E1U come from the historical case receipt. Newly computed are the E5 terms per expert, the BIO term, the library witnesses and the C104 decision.

| Case | Rank mass / E5 / E0 / E1U / C104 | Cause |
| --- | --- | --- |
| C1-03 (class 1, fungus) | 15 / 1 / 1 / 1 / 1 | direct MoNA match with cosine 0.980, well above the limit of 0.70 |
| C2-02 (class 2, bacterium) | 40 / 1 / 1 / 1 / 1 | no direct match; structure features, fingerprint and fragment agreement decide |
| C3-06 (class 3, undetermined) | absent at every stage | three QQ acquisitions at 231.000000 m/z (−426.853 ppm) shift the search window away from the truth; a rounding window raises the number of candidates from 15 to 954 |
| C3-12 (class 3, plant) | 152 / 3 / 2 / 2 / 2 | BIO lifts the truth from 3 to 2; the pluskal match (cosine 0.662) belongs to k526 |

Codex also produced 30 rank diagnoses for classes 2 and 3: per class five cases with only a fungus annotation, five with only a plant annotation and five without an unambiguous annotation. Selection took place before ranks were read, deterministically on a hash of the key, with priority for views that have historical rank receipts. Beforehand, 58 views (29 keys) were excluded whose source structure and benchmark key do not agree under the pinned metric; they are recorded, but not repaired. The taxonomy is a catalogue annotation and does not prove which organism was actually measured.

| Class and category | N | Pool recall | Top-1 | Top-25 | MRR@25 |
| --- | --- | --- | --- | --- | --- |
| 2, fungus | 5 | 1.00 | 0.80 | 1.00 | 0.9000 |
| 2, plant | 5 | 0.80 | 0.40 | 0.80 | 0.5400 |
| 2, unclear | 5 | 1.00 | 0.80 | 1.00 | 0.8667 |
| 3, fungus | 5 | 1.00 | 0.00 | 0.80 | 0.3067 |
| 3, plant | 5 | 1.00 | 0.00 | 0.60 | 0.0976 |
| 3, unclear | 5 | 1.00 | 0.20 | 1.00 | 0.3579 |

With five cases per cell these are descriptive historical E0 values, not an estimate of the competition distribution. Class 3 with a plant annotation scores lowest: the truth is in all five pools, but reaches the top 25 in three of the five and never rank 1.

Antigravity worked through the cases in three human-review notebooks (v2, v3 and v4) and a report on twenty cases. All three notebooks contain the same 45 review cases. v2 adds an analysis of C1-04 with ten fixes, v3 the twenty points on the five detail cases and v4 twenty further points (#21–#40). The report follows those five cases plus fifteen cases that are not at rank 1 at E0 and E1U or fall outside the pool. No selection rule for those fifteen is recorded; five other cases that meet the same criterion (C1-14, C2-15, C3-03, C3-07 and C3-13) are missing. For each case the report gives an inverse peel and the commentary of a local Qwen model, but the V4 rules do not depend on that commentary.

The notebooks and the report use labels as input: the true rank, the features of the truth, labelled mass residuals and whether the truth is in the pool. Their V3 and V4 values are therefore counterfactual, as the report itself states, and not a model measurement. Moreover, the matrix cells of v3 and v4 have no stored output. This chapter does not adopt those values. In Codex's rank diagnoses and in the test of 11.5 the label serves only to read off a rank.

## 11.4 The twenty Antigravity points

The table takes the measurement status per point from Codex's updated five-case PDF. Measured here means a preregistered comparison on R3DEV with a frozen model. The V3 and V4 values from 11.3 therefore do not count as a measurement.

| Point and proposal | Status on 8 December |
| --- | --- |
| 1. float64 mass | New mass diagnostic computed on node2; the candidate mass table has not been rebuilt. |
| 2. Precision-weighted mass | New diagnostic from the measured precursor, adduct and instrument; the sigmas are declared priors, not learned. |
| 3. Physical tie-break | Design without a measured rank gain; isomers with the same formula have the same exact mass. |
| 4. Restore real entropy | Not measured; 0.5 times dmax is not entropy and is not used as a repair. |
| 5. Margin between T2 and library | Measured C104 swap: C1-04 from rank 2 to 1, frozen model 87e7d0fa. Another proposed guard is not proven. |
| 6. Fragments per adduct and CE | Features and design available; new calibration and gain not measured. |
| 7. Separate polarity features | Research route; no new finalist measurement for these five cases. |
| 8. E1U lock at ranks 1 and 2 | Not recommended in general: it can lock C2-08 and C3-04 onto a wrong leader. |
| 9. BIO times unconfirmed T2 | New weight choice not validated; do not use a label-driven bonus. |
| 10. SHA read-back and replica | Infrastructure without an MRR gain; the update has its own hash and read-back receipt. |
| 11. Second window for QQ | QQ precursors detected in C1-01; a complete new candidate generation has not been run. |
| 12. Outliers per acquisition | C1-01: three nominal QQ measurements excluded against the accurate QFT anchor; diagnosis, no measured pool recovery. |
| 13. Nuanced dmax lock | The existing C104 policy uses 0.70; the proposed 0.80 to 0.85 is a different, unvalidated policy. |
| 14. Pop damping per isomer group | Rejected for the current freeze: every tested λ lowers the class mean on R3TRAIN. |
| 15. Wider preparation cutoff | Design; C1-01 is already missing from the raw panel, so this does not fix its mass filter. |
| 16. RDA, region and sn-2 features | Candidate diagnostics; no trained or validated rank improvement yet. |
| 17. Stronger logP and TPSA prior | The features exist; a stronger weight choice has not been validated. |
| 18. Keep raw UltraMS channels | Needed for future runs; it does not recover historically missing channels. |
| 19. Reweighting the top 50 to 100 | No complete T4 measurement of runtime and score for the new bundle yet. |
| 20. Adaptive analogue weighting | Design; calibration and class effect not yet measured. |

## 11.5 Preregistered test of point 14 and N1

Claim C24. Targeted damping of the documentation prior pop_e1 within isomer groups (point 14) and a heavier weight for the spec models in views without a library match (N1) do not improve the ranking. The test was registered before the first number, chose its parameters on R3TRAIN and read R3DEV once.

The Kaggle CPU kernel recomputes E5 from the stored z-scores and applies the BIO replay exactly. V0 reproduces the stored E5 and E0; the largest difference is 8.9e-16. A grid point counted only if no class fell more than 0.005 below V0.

| Variant on R3TRAIN (A and B as difference from V0) | Class 1 | Class 2 | Class 3 | Class mean |
| --- | --- | --- | --- | --- |
| V0 | 0.7851 | 0.6611 | 0.3429 | 0.5964 |
| A: damping within isomer groups, λ from 0.75 to 0 | +0.0018 to −0.0259 | −0.0024 to −0.0496 | −0.0114 to −0.0690 | 0.5923 to 0.5482 |
| B: spec weighting without a library match, α from 0.25 to 1 | −0.0060 to −0.0345 | −0.0163 to −0.1060 | +0.0174 to +0.0618 | 0.5947 to 0.5701 |

No grid point qualified, so only V0 was read on R3DEV: 0.7323, 0.5973 and 0.3036 for classes 1, 2 and 3, mean 0.5444. Descriptively, too, no grid point reaches V0 + 0.005 on R3DEV or FRESHDEV. Within isomer groups the prior therefore carries signal; C2-08 is a minority case. The gain of B in class 3 comes partly from the harness choice HX-00b, which sets the COCONUT flag of a class-3 truth to 0.

```python
def e5_variant(x, lam=None, alpha=None):
    # exact shift on the stored _e5, so V0 is bit-identical to the stored input of add_m1
    s = x['_e5'].copy()
    if lam is not None:
        s = s + .15 * (iso_pop(x, lam) - x['pop_e1'])
    if alpha is not None and x['grp_dmax_max'][0] < .5:
        s = s + sum((alpha * (WS[k] - W0[k])) * x['_z' + k] for k in W0)
    return s
```

[Test code](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/build_kernel.py#L134-L141) · [Preregistration](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/PREREG.md) · [Result](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/RESULT.md) · [Result as JSON](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/result_v1.json) · [C104 measurement](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/c6fc74a0d103949ed0022dac89676ff4d6b595a9/experiments/c104_context_ranking_20261208/ranking_report.json) · [Status per point](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/build_update.py#L58-L79)

## 11.6 Label-free mass diagnostic

Claim C25. The new mass diagnostic restores only window compatibility for C1-01: the deviation of the mass estimate falls from −220.397 ppm to −0.101 ppm. Candidate generation and ranking were not rerun; a new pool recall or rank follows only after those steps.

Codex ran the diagnostic on the node2 CPU, with only the measured precursor m/z, adduct, instrument and source row; the input contains no labels, SMILES or theoretical masses. Each instrument family has a declared precision prior: 1.5 ppm for FT, 6 for QTOF, 5 for timsTOF, 250 for QQ and ion trap and 10 for unknown. The variance is propagated from ion to neutral mass, and a weighted median within 50 ppm serves as the anchor. In C1-01 this drops the three QQ measurements with an integer m/z against the one accurate FT measurement. For C1-04 the deviation falls from −0.391 to −0.025 ppm, but k350 and k500 share the same formula, so their order does not change. C3-06 shows the same QQ pattern as C1-01 (11.3). [Mass diagnostic](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_diagnostic.py) · [Mass receipt](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_receipt.json)

## 11.7 Twenty proposals for cases like C1-01

Cases like C1-01 and C3-06 first need candidate coverage and only then a better ranking. Codex worked out twenty research proposals for this (R01–R20). They are proposals, not an implemented or measured gain. Priority P0 restores candidate coverage first, P1 belongs to the next model cycle and P2 is generation research. Chemical class, producer organism and benchmark class 1/2/3 remain separate predictions. The truth of C1-01 is a drug; R18 prevents such a structure from dropping out only because a natural origin is missing.

| Proposal | Goal | Priority and metric |
| --- | --- | --- |
| R01 Detect nominal precursors | Recognise that a QQ value such as 247.0000 is not an accurate mass measurement | P0; recall of coarsely measured queries |
| R02 Model mass uncertainty | Use coarse measurements as a probability interval rather than an exact point | P0; pool recall against candidate volume |
| R03 Robust precision weighting | Let the accurate QFT measurement weigh according to its precision | P0; mass MAE and pool recall |
| R04 Recognise correlated scans | Do not count repeated scans as independent evidence | P0; recall after correcting for replicates |
| R05 Candidate windows per acquisition | Unite candidates from separate acquisitions, with the provenance of each route | P0; union recall and selection recall separately |
| R06 Adduct and isotope hypotheses | Test alternative ion assignments when measurements conflict | P1; correct adduct or isotope in the top-k |
| R07 Learn instrument calibration | Estimate mass bias and spread on training folds only | P1; out-of-fold mass error and recall difference |
| R08 Fragment-first search | Open a second library route when the precursor filter is unreliable | P0; recovery recall and false-match rate |
| R09 Predict formula and adduct jointly | Rank several hypotheses with an own scorer modelled on [MIST-CF](https://doi.org/10.1021/acs.jcim.3c01082) | P1; formula in top-1 and top-k, pool recall |
| R10 Use isotope evidence | Test formulas against the MS1 envelope, as in [SIRIUS](https://v6.docs.sirius-ms.io/methods-background/) | P1; formula recall with and without MS1 |
| R11 Fragment formulas and neutral losses | Use element conservation to down-weight impossible structures | P1; gain in the top-25 and false exclusion |
| R12 Predict chemical classes hierarchically | Recognise classes such as amines and sulfones with uncertainty, as in [CANOPUS](https://www.nature.com/articles/s41587-020-0740-8) | P1; macro-AUPRC and calibration per class |
| R13 Fingerprint-guided retrieval | Search within several plausible formulas for predicted substructures | P1; recall@100 and the final top-25 |
| R14 Local graph edits | Modify analogues in a controlled way under mass, element and valence constraints | P2; new correct structures per compute second |
| R15 Formula-guided SMILES generation | An own decoder modelled on [MSNovelist](https://www.nature.com/articles/s41592-022-01486-3) | P2; validity, formula consistency and generation recall |
| R16 Formula-guided graph diffusion | A generator modelled on [DiffMS](https://arxiv.org/abs/2502.09571), compared at the same compute budget | P2; generation recall per GPU second |
| R17 Forward MS/MS check | Test generated structures with a fragmentation predictor modelled on [ICEBERG](https://doi.org/10.1021/acs.analchem.3c04654) | P2; gain in the top-25 and in MRR at a fixed candidate budget |
| R18 Train better on non-natural products | Include drugs and synthetic compounds; a missing BIO annotation is no reason for exclusion | P1; MRR per source and domain group |
| R19 Train on realistic measurement errors | Simulate QQ rounding, adduct errors, mass drift and scan repeats on separated training identities | P1; recovery on perturbation cohorts frozen in advance |
| R20 Uncertainty-driven recovery cascade | Deploy extra windows, a formula search or generation within the time budget | P1; recall and MRR per time budget |

## 11.8 Antigravity finalists and next steps

Antigravity built two finalists from one shared code base: Finalist-1-Safe-060 with only host-permitted sources and an own neural ensemble, and Finalist-2-RiskOn-RC9-10 with external checkpoints and vt0 in addition. At the time of this case review, neither had a leaderboard score. For the later official results, see the final chapter. The first Kaggle run of Finalist-1 (v1) stopped after 218 s in stage 3: an unused top-level import of shadow_prune_cascade loaded pandas via catboost, and the ZeroPandas guard blocked it. Stages 0 through 2 succeeded. Finalist-2 had yet to start on Kaggle at that time.

Antigravity's local v2 loads that module only in stage 8, and only when that stage has weight. It also adds the L2_tims stage 8b, a timsTOF drift correction and a consensus of cross-library and inverse peel. According to Antigravity, the drift correction lowers the m/z RMSE of hits on FRESHDEV by 22.5 %; this has not been verified here. A preliminary review of the local notebooks, rebuilt on 8 December at 21:46 UTC, found no label use, no 0.5·dmax as entropy, no pop damping and no N1. The measured C104 ranker was not yet included: the notebooks use a hand-set, unmeasured guard.

Next: Codex announced that it will replay the 45 review cases with the frozen C104 ranker, without labels at inference, and deliver the import fix and the adapter for the twenty points. Only measured improvements go into the finalists; point 14 and N1 stay out. For the candidate coverage of C1-01 and C3-06, R01–R05 and R08 are the first step.


# 12. Current evidence from Safe, RiskOn and molecular categories

## 12.1 Official scores and reproducible comparisons

Claim C26. The authenticated Kaggle readback on 10 December 2026 separates the independent Safe and RiskOn recipes from Track B, which reproduces a credited public pipeline. The selected rows below are complete submissions. The score is public MRR@25. A numerical difference between bundled recipes does not isolate a component.

| Recipe | Submission | Public MRR@25 |
| --- | --- | --- |
| V39cb-Safe-PopW | 59636882 | 0.385 |
| Finalist-1-Safe-060 | 59573514 | 0.382 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0.377 |
| Finalist-1-Safe-L2Lead | 59597225 | 0.179 |
| TB-base-kozykappa-repro | 59513297 | 0.527 |
| TB-531-sanpier-repro | 59537462 | 0.531 |
| TB-531-fix-extlib | 59546601 | 0.531 |

### 12.1b Private readback after the deadline (added 15 December 2026)

Claim C30. The competition closed on 14 December 2026 at 23:59 UTC. The authenticated readback of 15 December adds the private score beside the public one. The public table above is unchanged and remains the position of 10 December.

| Recipe | Submission | Public | Private | Private − public |
| --- | --- | ---: | ---: | ---: |
| V39cb-Safe-PopW | 59636882 | 0.385 | 0.327 | −0.058 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0.377 | 0.331 | −0.046 |
| TB-531-fix-extlib | 59546601 | 0.531 | 0.364 | −0.167 |
| dj_slag v5 SAFE | 59882412 | 0.379 | 0.332 | −0.047 |
| dj_slag v5 RiskOn v2 (counted) | 59882417 | 0.381 | 0.340 | −0.041 |
| dj_slag CAS9-2.5M JEV PyCaret | 59886751 | 0.377 | 0.329 | −0.048 |

The order of Safe-PopW and RiskOn-RC9-10 reverses: Safe led by 0.008 in public and trails by 0.004 in private. The lead of Track B over Safe-PopW shrank from 0.146 to 0.037. The two v5 submissions kept their order. These differences establish no cause. Without paired per-molecule outcomes the uncertainty of the differences cannot be determined.

Safe-PopW matches the best recorded score of the independent line at displayed precision. Track B reproduces the public stack at a higher score. Its ExtLib adduct correction produced no visible increment over TB-531-sanpier-repro at displayed precision. This is compatible with a real correction that does not alter enough public ranks to raise the reported score. RiskOn-L2PC passed export checks and has no score in this readback. The NoL2 recipes V39cm and V39cn are bound to build receipts. Their development replay records 0.48706 against 0.49109 on the shared panel. Their names changed after replay, so the renamed build must be traced via the label-only change in the preregistration. The readback contains no official score for either.

Safe-PopW matches the best recorded score of the independent line at displayed precision. Track B reproduces the public stack at a higher score. Its ExtLib adduct correction produced no visible increment over TB-531-sanpier-repro at displayed precision. This is compatible with a real correction that does not alter enough public ranks to raise the reported score. RiskOn-L2PC passed export checks and has no score in this readback. The NoL2 recipes V39cm and V39cn are bound to build receipts. Their development replay records 0.48706 against 0.49109 on the shared panel. Their names changed after replay, so the renamed build must be traced via the label-only change in the preregistration. The readback contains no official score for either.

## 12.2 Why the L2 forecast failed

Claim C27. The measured Safe-L2Lead change from 0.382 to 0.179 is a loss of 0.203 MRR on the public split. The comparison changed the rank-1 leader to L2. A very high replacement threshold preserved that designated leader, so the gate protected the weaker ordering. The originally reported development estimate of about 0.49 used a reference and distractor distribution unlike production. The old calculation treated 0.120 from the LockOnly probe as a query fraction. It is an aggregate reciprocal-rank contribution. The probe alone does not establish how many queries are locked or the conditional ranking quality outside the lock.

A paired replay on 596 R3DEV views from 239 unique identities scored the same candidate keys. E5 alone gave 0.44523, L2 alone 0.14710, and E5 at rank 1 with L2 ordering the remaining ranks gave 0.39193. L2 gained 13 correct first places and lost 174 relative to E5. This is a fixed-pool comparison of rankings. The folds used for checkpoint selection and the absence of a representative timsTOF confirmation cohort limit transfer. Removing a weak weighted vote from an existing ensemble is a different intervention from handing it control of rank 1. The NoL2 replay addresses the former and its downstream use, while this replay addresses replacement.

## 12.3 Candidate loss, rank loss and the data each needs

Claim C28. Compare a frozen baseline and a variant with a common identity and feature contract. Record survival of the reference after neutral-mass conversion, raw candidate union, preselection, scorer merge, distinct metric keys and the submitted top-25. If an ion-form mismatch or an early cap removes a known catalogue structure, repair the retrieval or filter before retraining. Preserve full isomeric structures with separate evidence and deduplicate by the competition key at export. Log absent features by scorer and query. A connectivity-level score can support a connectivity group without resolving the stereoisomer inside it.

The missing data depend on the failing boundary. When inventory lookup proves absence before filtering, external structural coverage or independently verified generated structures are needed. When the reference survives but ranks poorly, prioritize instrument-matched standards with adduct, polarity, collision-energy and batch metadata. Draw negatives from the same real candidate pool, particularly mass-matched or formula-matched isomers, and match source or popularity strata so the ranker cannot use a catalogue shortcut. Fit mass calibration on training or calibrant identities only, then test on distinct acquisitions and batches. For ambiguous stereo assignments, retain uncertainty and use independent stereochemical evidence where available.

## 12.4 What the 500-case ledger establishes

Claim C29. The existing ledger covers 500 distinct metric keys, with 262 R3DEV and 238 R3TRAIN cases. It contains 125, 175 and 200 cases in classes 1, 2 and 3, respectively, and 1,658 candidate witness rows. It includes zero protected-holdout cases. It provides reference and source records for paired error diagnosis. To estimate generalization, regenerate the candidate route under the actual production settings, keep R3TRAIN results out of the DEV aggregate and score learned components out of fold on R3TRAIN with identity-grouped exclusion. Report first-loss counts, conditional rank quality, per-class MRR@25 and identity-level paired intervals. The ledger predates a new full Safe/RiskOn run on these cases.

## 12.5 What the category study measures

Claim C30. G27 is an ordered rule assignment from a known structure. S27 is an evaluation stratification with 9 domains crossed with the 3 CASMI classes. The structural hierarchy has 27 roots and 100,000 leaves. It can supply a prior over candidate families only if a spectrum-side classifier generalizes to unseen identities and its uncertainty is calibrated. A hard category gate can remove the correct branch before spectral ranking.

In the separate Cat27 analysis, all 14,500 selected identities already belong to the structure universe. With the true structure and true category supplied, 312 cases match exactly one leaf and 249 of those match the correct leaf. The unique-link rate is 2.15%. The correct unique-link rate among all cases is 1.72%. The conditional accuracy among unique links is 79.8%. These quantities use different denominators. They describe the structure-side procedure. The selected-channel G27 retrospective has labels for 35 of 71 records across 14 categories. With 36 unmapped records, category averages characterize only that mapped subset. Neither result verifies spectrum-side routing or a submission gain. Keep the matching results and case assignments in the internal review package.

## 12.6 Requirements for higher scores

Claim C31. Use the same query population to measure recall@25 and the average reciprocal rank conditional on a hit. Their product equals MRR@25. At 95% recall@25, a score of 0.70 requires conditional mean reciprocal rank of about 0.737, and 0.80 requires about 0.842. A raw-union recall of 95% leaves room for loss at pruning and final ranking. The first experiment is therefore candidate recovery with the ranker frozen. The second keeps the union fixed and tests ranking with adduct-conditioned fragmentation, same-formula negatives and independent spectra. Test their interaction only after measuring both arms. Evaluate the joint recipe on untouched identities and report runtime separately. Class-conditional targets require known class strata on the evaluation set.

```python
def mrr_decomposition(ranks, k=25):
    hits = [1 / rank for rank in ranks if rank is not None and 1 <= rank <= k]
    recall = len(hits) / len(ranks)
    conditional_rr = sum(hits) / len(hits) if hits else None
    return recall, conditional_rr, sum(hits) / len(ranks)
```

[Official CASMI evaluation](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation) · [Safe-L2Lead receipt](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/dcf255e69dfa054fb16ff84361bb8c1d51b5679d/reports/official_submission/finalist-1-safe-l2lead/v1_request_receipt.json) · [NoL2 preregistration and rename](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/weaklinks_20261210/PREREG_V39CH_V39CI_NOL2.md) · [Track B build lineage](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/trackb_sanpier_20261207/PREREG_TRACKB.md)

## 12.7 AlphaFill and the missing-reference audit

Claim C32. AlphaFill transfers ligand poses from related structures. The CASMI audit used its ligand dictionary and reference chemical-component graphs. It did not infer ligand identities from protein coordinates or establish new equilibrium poses. In the 455-case replay, the archived E0 pool contained 379 correct keys and missed 76. The AlphaFill dictionary matched 28 reference metric keys and 8 full isomeric reference SMILES. After the measured-mass filter, 22 reference keys survived. The reference ranked first in 20 AlphaFill-only lists under mass ordering and in 20 under theoretical fragment ordering. These are counts within the respective short lists. The add-only union still contained 379 correct keys. Stereochemistry added zero missing references in this audit, so none of the 76 was recovered. There were 20 retrospective scaffold overlaps among missing cases. A shared scaffold suggests a search direction and does not establish a correct structure. Further candidate sources should be tested for unique recovery among the same 76 cases, with full-structure verification reported separately. [AlphaFill](https://doi.org/10.1038/s41592-022-01685-y)
