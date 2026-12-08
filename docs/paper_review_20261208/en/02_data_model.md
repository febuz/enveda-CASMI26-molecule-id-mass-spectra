# 2. Data model, provenance and knowledge sources

## 2.1 Contract versus completed migration

Claim C04. An Arrow or Polars schema does not establish migration of every producer. The earlier contract test validated a sample bundle; complete migration and joint production evidence remain separate tasks. Importing a ZeroPandas guard likewise does not establish that all dependencies work in a clean kernel. Distinguish design, source implementation, functional fixtures and actual activity in a complete run.

The intended model separates spectrum_id, molecule_id, structure_id and metric_key. A spectrum has a measurement record; a molecule may have several measurements; a full structure belongs to a metric group. Candidate relations use molecule_id and structure_id. Source relations may preserve several sources per structure. Identity, measurement and provenance consequently remain independently auditable.

Existing physical M1-M6 packages must not silently be renamed after conceptual research layers. The physical data model separates spectra, structure registry, fingerprints, taxonomy and model representations. The conceptual M6 layer for 3D and thermodynamics does not establish that a physical package with the same name already contains quantum-chemical data.

## 2.2 Evidence per file and prediction

Every consumed file needs its source URI, exact version, SHA256, byte size, acquisition time and transformation code. Models additionally require checkpoint, feature schema, preprocessing and training exclusions. Outputs record how many queries and structures each channel actually scored. A mounted directory or loaded checkpoint does not constitute an active model.

Claim C05. SAFE_COMPLIANT and RISK_ON_MAX are configuration labels. They do not establish permission, licensing or reproducibility. A forum reference to a dataset does not automatically cover every derived table or checkpoint. Preserve applicable source terms and the exact competition reference per artifact. This review did not reauthenticate all previously cited forum rulings; it therefore does not retain the blanket assertion that 100% of sources are permitted.

The earlier figures of 289,456 spectra and 138,299 identities likewise do not establish universal library coverage. This review lacks their bound source versions, deduplication rules and execution receipts. They remain historical source claims. New results must report unique identities under the same canonicalization and additional correct identities on a labelled panel.

## 2.3 Biological knowledge as an additional prior

GNPS can connect experimental spectra and structures. MetaCyc describes reactions and pathways; BRENDA enzyme relations; LOTUS biological occurrence; AlphaFold predicted protein structures. These relations have different evidence levels. A protein structure does not directly predict a small molecule's MS/MS spectrum or establish metabolite production. Without observed provenance, a candidate prior must not introduce an organism as an observed fact.

LightRAG can retrieve such relations with source references. It is not a new experimental measurement. Copies originating from the same publication do not count as independent confirmations. A missing knowledge file receives an availability status; a zero score must not imply biological refutation.
