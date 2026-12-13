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
