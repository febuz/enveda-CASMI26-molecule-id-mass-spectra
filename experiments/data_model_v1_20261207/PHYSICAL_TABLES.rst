CASMI Data Model v1.0: physical tables
=====================================

Generated from build_spec.py; schema.json is the machine-readable contract.

String IDs use domain-separated SHA-256. Timestamp = timestamp[us, UTC].
All listed columns are in exact file order; ! required, ? nullable.

Default format: Parquet 2.6, ZSTD level 3, 65,536-row groups.

NPY embeddings and coordinates always have an explicit Parquet row map.

structure_tautomer
------------------

Domain: chemistry; PK: tautomer_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - tautomer_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - parent_structure_id
     - string
     - False
   * - tautomer_policy_id
     - string
     - False
   * - transform_rule_ids
     - list<string>
     - False
   * - evidence_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (parent_structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_protomer
------------------

Domain: chemistry; PK: protomer_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - protomer_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - parent_structure_id
     - string
     - False
   * - protonation_atom_indices
     - list<uint32>
     - False
   * - delta_protons
     - int16
     - False
   * - formal_charge
     - int16
     - False
   * - solution_ph
     - float32
     - True
   * - method_id
     - string
     - False
   * - evidence_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (parent_structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_isotope
-----------------

Domain: chemistry; PK: isotopologue_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - isotopologue_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - parent_structure_id
     - string
     - False
   * - labelled_atom_indices
     - list<uint32>
     - False
   * - mass_numbers
     - list<uint16>
     - False
   * - abundance
     - float64
     - True
   * - evidence_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (parent_structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

candidate_hypotheses
--------------------

Domain: ranking; PK: candidate_id, hypothesis_id, generation_route; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - candidate_id
     - string
     - False
   * - hypothesis_id
     - string
     - False
   * - generation_route
     - string
     - False
   * - evidence_id
     - string
     - True
   * - lineage_id
     - string
     - False

FK: (candidate_id) -> candidate_generation (candidate_id).

FK: (hypothesis_id) -> adduct_hypotheses (hypothesis_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

query_candidate_scores
----------------------

Domain: models; PK: query_id, structure_id, model_id, aggregation_policy_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - query_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - model_id
     - string
     - False
   * - aggregation_policy_id
     - string
     - False
   * - contributing_candidate_ids
     - list<string>
     - False
   * - score
     - float32
     - True
   * - score_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (query_id) -> query_registry (query_id).

FK: (structure_id) -> chemical_structure (structure_id).

FK: (model_id) -> model_registry (model_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

artifact_locations
------------------

Domain: control; PK: artifact_id, uri; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - artifact_id
     - string
     - False
   * - uri
     - string
     - False
   * - verified_utc
     - timestamp
     - True
   * - location_status
     - string
     - False

FK: (artifact_id) -> artifacts (artifact_id).

release_artifacts
-----------------

Domain: control; PK: release_id, relative_path; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - release_id
     - string
     - False
   * - relative_path
     - string
     - False
   * - artifact_id
     - string
     - False
   * - table_name
     - string
     - True

FK: (release_id) -> dataset_releases (release_id).

FK: (artifact_id) -> artifacts (artifact_id).

lineage_outputs
---------------

Domain: control; PK: lineage_id, artifact_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - lineage_id
     - string
     - False
   * - artifact_id
     - string
     - False
   * - output_role
     - string
     - False

FK: (lineage_id) -> lineage_runs (lineage_id).

FK: (artifact_id) -> artifacts (artifact_id).

source_registry
---------------

Domain: control; PK: source_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - source_id
     - string
     - False
   * - uri
     - string
     - False
   * - revision
     - string
     - False
   * - licence
     - string
     - False
   * - policy_status
     - string
     - False
   * - policy_evidence_uri
     - string
     - True
   * - declared_training_exposure
     - string
     - True

policy_status values: excluded_by_documented_lineage, host_permitted_nist_trained_predictions, owner_exception_unstated_training_set, owner_exception_sanpier, unreviewed, prohibited.

source_records
--------------

Domain: control; PK: source_record_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - source_record_id
     - string
     - False
   * - source_id
     - string
     - False
   * - source_artifact_id
     - string
     - False
   * - source_row_ordinal
     - uint64
     - True
   * - upstream_record_id
     - string
     - True
   * - record_sha256
     - string
     - False
   * - record_kind
     - string
     - False

FK: (source_id) -> source_registry (source_id).

FK: (source_artifact_id) -> artifacts (artifact_id).

dataset_releases
----------------

Domain: control; PK: release_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - release_id
     - string
     - False
   * - dataset_slug
     - string
     - False
   * - dataset_version
     - uint32
     - False
   * - schema_version
     - string
     - False
   * - manifest_sha256
     - string
     - False
   * - created_utc
     - timestamp
     - False
   * - visibility
     - string
     - False

visibility values: private, public.

artifacts
---------

Domain: control; PK: artifact_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - artifact_id
     - string
     - False
   * - release_id
     - string
     - True
   * - uri
     - string
     - False
   * - sha256
     - string
     - False
   * - bytes
     - uint64
     - False
   * - format
     - string
     - False
   * - row_count
     - uint64
     - True
   * - producing_run_id
     - string
     - True

FK: (release_id) -> dataset_releases (release_id).

FK: (producing_run_id) -> lineage_runs (lineage_id).

lineage_runs
------------

Domain: control; PK: lineage_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - lineage_id
     - string
     - False
   * - code_commit
     - string
     - False
   * - code_sha256
     - string
     - False
   * - config_sha256
     - string
     - False
   * - environment_sha256
     - string
     - False
   * - machine_id
     - string
     - False
   * - started_utc
     - timestamp
     - False
   * - completed_utc
     - timestamp
     - True
   * - status
     - string
     - False

status values: planned, running, complete, failed, cancelled.

lineage_inputs
--------------

Domain: control; PK: lineage_id, artifact_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - lineage_id
     - string
     - False
   * - artifact_id
     - string
     - False
   * - role
     - string
     - False

FK: (lineage_id) -> lineage_runs (lineage_id).

FK: (artifact_id) -> artifacts (artifact_id).

feature_definitions
-------------------

Domain: control; PK: feature_definition_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - feature_definition_id
     - string
     - False
   * - name
     - string
     - False
   * - version
     - string
     - False
   * - input_scope
     - string
     - False
   * - config_json
     - string
     - False
   * - dimension
     - uint32
     - False
   * - code_sha256
     - string
     - False
   * - fit_split_id
     - string
     - True

model_registry
--------------

Domain: models; PK: model_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - model_id
     - string
     - False
   * - family
     - string
     - False
   * - revision
     - string
     - False
   * - weights_artifact_id
     - string
     - False
   * - config_artifact_id
     - string
     - False
   * - feature_definition_id
     - string
     - False
   * - output_dimension
     - uint32
     - False
   * - training_split_id
     - string
     - True
   * - training_exposure
     - string
     - False
   * - precision
     - string
     - False
   * - source_id
     - string
     - False

precision values: fp32, fp16, bf16, tf32, int8, mixed.

FK: (weights_artifact_id) -> artifacts (artifact_id).

FK: (config_artifact_id) -> artifacts (artifact_id).

FK: (feature_definition_id) -> feature_definitions (feature_definition_id).

FK: (source_id) -> source_registry (source_id).

split_membership
----------------

Domain: training; PK: split_id, alias_group_id; access: training_only.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - split_id
     - string
     - False
   * - alias_group_id
     - string
     - False
   * - role
     - string
     - False
   * - fold_id
     - int16
     - True
   * - grouping_policy_id
     - string
     - False
   * - lineage_id
     - string
     - False

role values: train, dev, confirm, holdout, execution_only_test, hidden_test.

FK: (lineage_id) -> lineage_runs (lineage_id).

identity_aliases
----------------

Domain: training; PK: alias_group_id, structure_id, grouping_policy_id; access: training_only.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - alias_group_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - grouping_policy_id
     - string
     - False
   * - metric_key
     - string
     - True
   * - evidence_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

exposure_edges
--------------

Domain: control; PK: exposure_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - exposure_id
     - string
     - False
   * - model_id
     - string
     - False
   * - source_record_id
     - string
     - True
   * - alias_group_id
     - string
     - True
   * - exposure_kind
     - string
     - False
   * - evidence_id
     - string
     - False

FK: (model_id) -> model_registry (model_id).

FK: (source_record_id) -> source_records (source_record_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

evidence_assertions
-------------------

Domain: control; PK: evidence_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - evidence_id
     - string
     - False
   * - subject_id
     - string
     - False
   * - predicate
     - string
     - False
   * - object_id
     - string
     - True
   * - assertion_text
     - string
     - False
   * - evidence_level
     - string
     - False
   * - source_artifact_id
     - string
     - False
   * - source_locator
     - string
     - False
   * - reviewer
     - string
     - True
   * - observed_utc
     - timestamp
     - False
   * - supersedes_evidence_id
     - string
     - True

evidence_level values: hypothesis, agent_reported, source_record, contract_validated, measured_dev, measured_holdout, official_result, verified_reference, contradicted, superseded.

FK: (source_artifact_id) -> artifacts (artifact_id).

FK: (supersedes_evidence_id) -> evidence_assertions (evidence_id).

experiment_runs
---------------

Domain: control; PK: experiment_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - experiment_id
     - string
     - False
   * - prereg_artifact_id
     - string
     - False
   * - lineage_id
     - string
     - False
   * - candidate_set_id
     - string
     - True
   * - split_id
     - string
     - False
   * - baseline_experiment_id
     - string
     - True
   * - status
     - string
     - False

FK: (prereg_artifact_id) -> artifacts (artifact_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

FK: (baseline_experiment_id) -> experiment_runs (experiment_id).

experiment_metrics
------------------

Domain: control; PK: experiment_id, metric_name, stratum; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - experiment_id
     - string
     - False
   * - metric_name
     - string
     - False
   * - stratum
     - string
     - False
   * - value
     - float64
     - True
   * - ci_low
     - float64
     - True
   * - ci_high
     - float64
     - True
   * - n_queries
     - uint32
     - False
   * - evidence_artifact_id
     - string
     - False
   * - metric_scope
     - string
     - False

metric_scope values: contract, dev, holdout, public_lb, private_lb, runtime, coverage.

FK: (experiment_id) -> experiment_runs (experiment_id).

FK: (evidence_artifact_id) -> artifacts (artifact_id).

agent_events
------------

Domain: control; PK: event_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - event_id
     - string
     - False
   * - bus_topic
     - string
     - False
   * - bus_offset
     - int64
     - False
   * - agent
     - string
     - False
   * - event_type
     - string
     - False
   * - task_id
     - string
     - False
   * - issue_id
     - uint32
     - True
   * - event_utc
     - timestamp
     - False
   * - payload_sha256
     - string
     - False
   * - evidence_id
     - string
     - True

FK: (evidence_id) -> evidence_assertions (evidence_id).

query_registry
--------------

Domain: M1; PK: query_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - query_id
     - string
     - False
   * - source_artifact_id
     - string
     - False
   * - competition_molecule_id
     - string
     - False
   * - partition
     - string
     - False
   * - query_group_policy_id
     - string
     - False
   * - lineage_id
     - string
     - False

partition values: train, execution_only_test, hidden_test.

FK: (source_artifact_id) -> artifacts (artifact_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

spectra_clean
-------------

Domain: M1; PK: spectrum_id, preprocess_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - query_id
     - string
     - False
   * - source_record_id
     - string
     - False
   * - precursor_mz
     - float64
     - False
   * - ion_charge
     - int16
     - True
   * - polarity
     - string
     - False
   * - adduct_raw
     - string
     - True
   * - collision_energy_raw
     - string
     - True
   * - collision_energy_values
     - list<float64>
     - True
   * - collision_energy_unit
     - string
     - False
   * - instrument_raw
     - string
     - True
   * - instrument_family
     - string
     - True
   * - mzs
     - list<float64>
     - False
   * - intensities
     - list<float32>
     - False
   * - retention_time_seconds
     - float64
     - True
   * - peak_count
     - uint32
     - False
   * - quality_status
     - string
     - False
   * - lineage_id
     - string
     - False

polarity values: positive, negative, unknown.

collision_energy_unit values: eV, NCE, percent, stepped_eV, unknown.

quality_status values: ok, empty, invalid, out_of_domain.

FK: (query_id) -> query_registry (query_id).

FK: (source_record_id) -> source_records (source_record_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

adduct_hypotheses
-----------------

Domain: M1; PK: hypothesis_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - hypothesis_id
     - string
     - False
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - adduct
     - string
     - False
   * - charge
     - int16
     - False
   * - multiplicity
     - uint8
     - False
   * - delta_mass_da
     - float64
     - False
   * - neutral_mass_da
     - float64
     - False
   * - ppm_tolerance
     - float64
     - False
   * - formula_hypothesis
     - string
     - True
   * - hypothesis_origin
     - string
     - False
   * - evidence_id
     - string
     - True
   * - lineage_id
     - string
     - False

FK: (spectrum_id, preprocess_id) -> spectra_clean (spectrum_id, preprocess_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

query_labels
------------

Domain: training; PK: query_id, label_policy_id; access: training_only.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - query_id
     - string
     - False
   * - label_policy_id
     - string
     - False
   * - truth_structure_id
     - string
     - True
   * - truth_metric_key
     - string
     - True
   * - alias_group_id
     - string
     - False
   * - label_level
     - string
     - False
   * - evidence_id
     - string
     - False
   * - lineage_id
     - string
     - False

label_level values: connectivity, full_structure_verified, partial, unknown.

FK: (query_id) -> query_registry (query_id).

FK: (truth_structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

molecule_registry
-----------------

Domain: M2; PK: molecule_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - molecule_id
     - string
     - False
   * - entity_resolution_policy_id
     - string
     - False
   * - preferred_name
     - string
     - True
   * - biological_entity_evidence_id
     - string
     - True
   * - identity_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (biological_entity_evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

chemical_structure
------------------

Domain: M2; PK: structure_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - molecule_id
     - string
     - True
   * - source_smiles
     - string
     - False
   * - isomeric_smiles
     - string
     - False
   * - cxsmiles
     - string
     - True
   * - enhanced_stereo_json
     - string
     - False
   * - full_inchikey
     - string
     - True
   * - inchi
     - string
     - True
   * - formula
     - string
     - False
   * - exact_mass_da
     - float64
     - False
   * - formal_charge
     - int16
     - False
   * - component_count
     - uint16
     - False
   * - atom_count
     - uint32
     - False
   * - atom_order_sha256
     - string
     - False
   * - isotope_atom_count
     - uint16
     - False
   * - stereo_status
     - string
     - False
   * - structure_policy_id
     - string
     - False
   * - metric_key
     - string
     - True
   * - metric_policy_id
     - string
     - True
   * - lineage_id
     - string
     - False

stereo_status values: complete, partial, unspecified, relative_only, not_applicable, unknown.

FK: (molecule_id) -> molecule_registry (molecule_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_connectivity
----------------------

Domain: M2; PK: connectivity_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - connectivity_id
     - string
     - False
   * - stereo_free_smiles
     - string
     - False
   * - connectivity_policy_id
     - string
     - False
   * - formula
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_connectivity_map
--------------------------

Domain: M2; PK: structure_id, connectivity_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - connectivity_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (connectivity_id) -> structure_connectivity (connectivity_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

source_structure_map
--------------------

Domain: M2; PK: source_record_id, structure_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - source_record_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - source_atom_to_canonical
     - list<uint32>
     - True
   * - mapping_policy_id
     - string
     - False
   * - evidence_level
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (source_record_id) -> source_records (source_record_id).

FK: (structure_id) -> chemical_structure (structure_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_relations
-------------------

Domain: chemistry; PK: relation_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - relation_id
     - string
     - False
   * - structure_id_a
     - string
     - False
   * - structure_id_b
     - string
     - False
   * - relation_type
     - string
     - False
   * - same_formula
     - bool
     - False
   * - same_graph_state
     - bool
     - True
   * - same_stereo
     - bool
     - True
   * - evidence_id
     - string
     - False
   * - lineage_id
     - string
     - False

relation_type values: constitutional, skeletal, positional, functional, ring_chain, tautomer, enantiomer, diastereomer, epimer, anomer, ez, atropisomer, protomer, isotopologue.

FK: (structure_id_a) -> chemical_structure (structure_id).

FK: (structure_id_b) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

isomer_groups
-------------

Domain: chemistry; PK: isomer_group_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - isomer_group_id
     - string
     - False
   * - group_type
     - string
     - False
   * - group_definition
     - string
     - False
   * - policy_id
     - string
     - False
   * - lineage_id
     - string
     - False

group_type values: formula, connectivity, tautomer_family, stereo_family, scaffold.

FK: (lineage_id) -> lineage_runs (lineage_id).

isomer_group_members
--------------------

Domain: chemistry; PK: isomer_group_id, structure_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - isomer_group_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (isomer_group_id) -> isomer_groups (isomer_group_id).

FK: (structure_id) -> chemical_structure (structure_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_atoms
---------------

Domain: chemistry; PK: structure_id, atom_index; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - atom_index
     - uint32
     - False
   * - atomic_number
     - uint8
     - False
   * - isotope_mass_number
     - uint16
     - False
   * - formal_charge
     - int16
     - False
   * - aromatic
     - bool
     - False
   * - explicit_hydrogens
     - uint8
     - False
   * - chiral_tag
     - string
     - False
   * - cip_label
     - string
     - True
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_bonds
---------------

Domain: chemistry; PK: structure_id, bond_index; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - bond_index
     - uint32
     - False
   * - begin_atom_index
     - uint32
     - False
   * - end_atom_index
     - uint32
     - False
   * - bond_type
     - string
     - False
   * - aromatic
     - bool
     - False
   * - stereo_tag
     - string
     - False
   * - stereo_atom_indices
     - list<uint32>
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (structure_id, begin_atom_index) -> structure_atoms (structure_id, atom_index).

FK: (structure_id, end_atom_index) -> structure_atoms (structure_id, atom_index).

FK: (lineage_id) -> lineage_runs (lineage_id).

structure_rings
---------------

Domain: chemistry; PK: structure_id, ring_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - ring_id
     - uint32
     - False
   * - atom_indices
     - list<uint32>
     - False
   * - aromatic
     - bool
     - False
   * - ring_system_id
     - uint32
     - False
   * - ring_policy_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

stereo_annotations
------------------

Domain: chemistry; PK: stereo_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - stereo_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - stereo_kind
     - string
     - False
   * - atom_index
     - uint32
     - True
   * - bond_index
     - uint32
     - True
   * - configuration
     - string
     - True
   * - assignment_status
     - string
     - False
   * - stereo_group_id
     - string
     - True
   * - evidence_id
     - string
     - True
   * - lineage_id
     - string
     - False

assignment_status values: assigned, relative, unspecified, unknown, inconsistent.

FK: (structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

stereo_groups
-------------

Domain: chemistry; PK: stereo_group_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - stereo_group_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - group_type
     - string
     - False
   * - atom_indices
     - list<uint32>
     - False
   * - source_group_id
     - string
     - True
   * - lineage_id
     - string
     - False

group_type values: absolute, and, or.

FK: (structure_id) -> chemical_structure (structure_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

chemical_scaffold
-----------------

Domain: chemistry; PK: scaffold_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - scaffold_id
     - string
     - False
   * - scaffold_smiles
     - string
     - True
   * - scaffold_policy_id
     - string
     - False
   * - scaffold_status
     - string
     - False
   * - lineage_id
     - string
     - False

scaffold_status values: defined, acyclic, failed.

FK: (lineage_id) -> lineage_runs (lineage_id).

scaffold_matches
----------------

Domain: chemistry; PK: structure_id, scaffold_id, match_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - scaffold_id
     - string
     - False
   * - match_id
     - string
     - False
   * - atom_indices
     - list<uint32>
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (scaffold_id) -> chemical_scaffold (scaffold_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

substructure_registry
---------------------

Domain: chemistry; PK: substructure_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - substructure_id
     - string
     - False
   * - name
     - string
     - False
   * - smarts
     - string
     - False
   * - substructure_kind
     - string
     - False
   * - source_id
     - string
     - False
   * - matching_policy_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (source_id) -> source_registry (source_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

substructure_matches
--------------------

Domain: chemistry; PK: match_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - match_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - substructure_id
     - string
     - False
   * - atom_indices
     - list<uint32>
     - False
   * - bond_indices
     - list<uint32>
     - False
   * - attachment_atom_indices
     - list<uint32>
     - False
   * - stereo_match_required
     - bool
     - False
   * - confidence
     - float32
     - True
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (substructure_id) -> substructure_registry (substructure_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

conformer_registry
------------------

Domain: chemistry; PK: conformer_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - conformer_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - coordinates_artifact_id
     - string
     - False
   * - array_row_offset
     - uint64
     - False
   * - atom_count
     - uint32
     - False
   * - atom_order_sha256
     - string
     - False
   * - method_id
     - string
     - False
   * - random_seed
     - uint64
     - False
   * - total_energy
     - float64
     - True
   * - relative_energy
     - float64
     - True
   * - energy_unit
     - string
     - True
   * - charge
     - int16
     - False
   * - multiplicity
     - uint16
     - False
   * - energy_comparison_group_id
     - string
     - True
   * - stereo_preserved
     - bool
     - False
   * - optimization_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (coordinates_artifact_id) -> artifacts (artifact_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

fragment_registry
-----------------

Domain: chemistry; PK: fragment_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - fragment_id
     - string
     - False
   * - fragment_smiles
     - string
     - True
   * - formula
     - string
     - False
   * - ion_charge
     - int16
     - False
   * - exact_mz
     - float64
     - False
   * - isotope_spec
     - string
     - True
   * - identity_kind
     - string
     - False
   * - lineage_id
     - string
     - False

identity_kind values: formula_only, specified_graph.

FK: (lineage_id) -> lineage_runs (lineage_id).

fragment_structure_map
----------------------

Domain: chemistry; PK: fragment_map_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - fragment_map_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - fragment_id
     - string
     - False
   * - parent_atom_indices
     - list<uint32>
     - True
   * - broken_bond_indices
     - list<uint32>
     - True
   * - hydrogen_transfer
     - int16
     - True
   * - method_id
     - string
     - False
   * - evidence_id
     - string
     - True
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (fragment_id) -> fragment_registry (fragment_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

peak_fragment_matches
---------------------

Domain: chemistry; PK: peak_match_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - peak_match_id
     - string
     - False
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - peak_index
     - uint32
     - False
   * - fragment_map_id
     - string
     - False
   * - mass_error_ppm
     - float64
     - False
   * - assignment_weight
     - float32
     - True
   * - evidence_level
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (spectrum_id, preprocess_id) -> spectra_clean (spectrum_id, preprocess_id).

FK: (fragment_map_id) -> fragment_structure_map (fragment_map_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

neutral_loss_matches
--------------------

Domain: chemistry; PK: loss_match_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - loss_match_id
     - string
     - False
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - parent_peak_index
     - uint32
     - True
   * - child_peak_index
     - uint32
     - False
   * - loss_formula
     - string
     - True
   * - loss_mass_da
     - float64
     - False
   * - method_id
     - string
     - False
   * - evidence_level
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (spectrum_id, preprocess_id) -> spectra_clean (spectrum_id, preprocess_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

bond_features
-------------

Domain: chemistry; PK: structure_id, bond_index, feature_definition_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - bond_index
     - uint32
     - False
   * - feature_definition_id
     - string
     - False
   * - cleavage_score
     - float32
     - True
   * - bond_energy
     - float64
     - True
   * - energy_unit
     - string
     - True
   * - ion_charge
     - int16
     - True
   * - method_id
     - string
     - False
   * - feature_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id, bond_index) -> structure_bonds (structure_id, bond_index).

FK: (feature_definition_id) -> feature_definitions (feature_definition_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

fingerprints_sparse
-------------------

Domain: M3; PK: structure_id, feature_definition_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - feature_definition_id
     - string
     - False
   * - packed_bits
     - binary
     - False
   * - bit_count
     - uint32
     - False
   * - on_bit_count
     - uint32
     - False
   * - feature_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (feature_definition_id) -> feature_definitions (feature_definition_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

descriptor_vectors
------------------

Domain: M3; PK: structure_id, feature_definition_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - structure_id
     - string
     - False
   * - feature_definition_id
     - string
     - False
   * - values
     - list<float32>
     - False
   * - missing_mask
     - binary
     - False
   * - feature_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (feature_definition_id) -> feature_definitions (feature_definition_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

taxonomy_registry
-----------------

Domain: M4; PK: taxonomy_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - taxonomy_id
     - string
     - False
   * - namespace
     - string
     - False
   * - external_id
     - string
     - False
   * - name
     - string
     - False
   * - rank
     - string
     - False
   * - parent_taxonomy_id
     - string
     - True
   * - source_id
     - string
     - False

FK: (parent_taxonomy_id) -> taxonomy_registry (taxonomy_id).

FK: (source_id) -> source_registry (source_id).

taxonomy_features
-----------------

Domain: M4; PK: annotation_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - annotation_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - taxonomy_id
     - string
     - False
   * - annotation_type
     - string
     - False
   * - evidence_id
     - string
     - False
   * - source_record_id
     - string
     - False
   * - feature_definition_id
     - string
     - False
   * - annotation_weight
     - float32
     - True
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (taxonomy_id) -> taxonomy_registry (taxonomy_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (source_record_id) -> source_records (source_record_id).

FK: (feature_definition_id) -> feature_definitions (feature_definition_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

ultrams_embeddings
------------------

Domain: M5; PK: spectrum_id, preprocess_id, model_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - model_id
     - string
     - False
   * - array_artifact_id
     - string
     - True
   * - array_row_index
     - uint64
     - True
   * - embedding_dimension
     - uint32
     - False
   * - vector_dtype
     - string
     - False
   * - normalization
     - string
     - False
   * - embedding_status
     - string
     - False
   * - failure_reason
     - string
     - True
   * - lineage_id
     - string
     - False

vector_dtype values: float16_le, float32_le.

normalization values: l2, none.

embedding_status values: ok, missing, failed, out_of_domain.

FK: (spectrum_id, preprocess_id) -> spectra_clean (spectrum_id, preprocess_id).

FK: (model_id) -> model_registry (model_id).

FK: (array_artifact_id) -> artifacts (artifact_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

dreamms_embeddings
------------------

Domain: M6; PK: spectrum_id, preprocess_id, model_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - model_id
     - string
     - False
   * - array_artifact_id
     - string
     - True
   * - array_row_index
     - uint64
     - True
   * - embedding_dimension
     - uint32
     - False
   * - vector_dtype
     - string
     - False
   * - normalization
     - string
     - False
   * - embedding_status
     - string
     - False
   * - failure_reason
     - string
     - True
   * - lineage_id
     - string
     - False

vector_dtype values: float16_le, float32_le.

normalization values: l2, none.

embedding_status values: ok, missing, failed, out_of_domain.

FK: (spectrum_id, preprocess_id) -> spectra_clean (spectrum_id, preprocess_id).

FK: (model_id) -> model_registry (model_id).

FK: (array_artifact_id) -> artifacts (artifact_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

candidate_sets
--------------

Domain: ranking; PK: candidate_set_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - candidate_set_id
     - string
     - False
   * - generation_config_sha256
     - string
     - False
   * - source_release_ids
     - list<string>
     - False
   * - query_universe_sha256
     - string
     - False
   * - protocol_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (lineage_id) -> lineage_runs (lineage_id).

candidate_generation
--------------------

Domain: ranking; PK: candidate_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - candidate_id
     - string
     - False
   * - candidate_set_id
     - string
     - False
   * - spectrum_id
     - string
     - False
   * - preprocess_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - hypothesis_id
     - string
     - False
   * - generation_route
     - string
     - False
   * - proposal_evidence_id
     - string
     - True
   * - lineage_id
     - string
     - False

generation_route values: verified_library_reference, library_proposal, formula_catalogue, analogue_graph_edit, fragment_graph_construction.

FK: (candidate_set_id) -> candidate_sets (candidate_set_id).

FK: (spectrum_id, preprocess_id) -> spectra_clean (spectrum_id, preprocess_id).

FK: (structure_id) -> chemical_structure (structure_id).

FK: (hypothesis_id) -> adduct_hypotheses (hypothesis_id).

FK: (proposal_evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

candidate_matrix
----------------

Domain: ranking; PK: candidate_id, feature_recipe_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - candidate_id
     - string
     - False
   * - feature_recipe_id
     - string
     - False
   * - mass_error_ppm
     - float64
     - False
   * - formula_agreement
     - bool
     - True
   * - fp_similarity
     - float32
     - True
   * - chiral_fp_similarity
     - float32
     - True
   * - ultrams_similarity
     - float32
     - True
   * - dreamms_similarity
     - float32
     - True
   * - fragment_coverage
     - float32
     - True
   * - neutral_loss_score
     - float32
     - True
   * - taxonomy_prior
     - float32
     - True
   * - relative_energy
     - float64
     - True
   * - features
     - list<float32>
     - False
   * - missing_mask
     - binary
     - False
   * - lineage_id
     - string
     - False

FK: (candidate_id) -> candidate_generation (candidate_id).

FK: (feature_recipe_id) -> feature_definitions (feature_definition_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

ranking_labels
--------------

Domain: training; PK: candidate_id, label_policy_id; access: training_only.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - candidate_id
     - string
     - False
   * - label_policy_id
     - string
     - False
   * - relevance
     - int8
     - True
   * - connectivity_match
     - bool
     - True
   * - full_structure_match
     - bool
     - True
   * - evidence_id
     - string
     - False
   * - split_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (candidate_id) -> candidate_generation (candidate_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

forward_predictions
-------------------

Domain: models; PK: prediction_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - prediction_id
     - string
     - False
   * - structure_id
     - string
     - False
   * - model_id
     - string
     - False
   * - adduct
     - string
     - False
   * - ion_charge
     - int16
     - False
   * - collision_energy
     - float64
     - False
   * - collision_energy_unit
     - string
     - False
   * - instrument_assumption
     - string
     - False
   * - mzs
     - list<float64>
     - False
   * - intensities
     - list<float32>
     - False
   * - prediction_status
     - string
     - False
   * - failure_reason
     - string
     - True
   * - lineage_id
     - string
     - False

FK: (structure_id) -> chemical_structure (structure_id).

FK: (model_id) -> model_registry (model_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

ranking_predictions
-------------------

Domain: models; PK: scoring_run_id, candidate_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - scoring_run_id
     - string
     - False
   * - candidate_id
     - string
     - False
   * - model_id
     - string
     - False
   * - score
     - float32
     - True
   * - prediction_status
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (candidate_id) -> candidate_generation (candidate_id).

FK: (model_id) -> model_registry (model_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

identification_assertions
-------------------------

Domain: models; PK: identification_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - identification_id
     - string
     - False
   * - query_id
     - string
     - False
   * - structure_id
     - string
     - True
   * - identification_level
     - string
     - False
   * - route_class
     - int8
     - False
   * - evidence_id
     - string
     - False
   * - calibrated_probability
     - float32
     - True
   * - ambiguity_structure_ids
     - list<string>
     - False
   * - lineage_id
     - string
     - False

identification_level values: unassigned, class, partial, connectivity, full_structure_verified.

route_class values: 1, 2, 3.

FK: (query_id) -> query_registry (query_id).

FK: (structure_id) -> chemical_structure (structure_id).

FK: (evidence_id) -> evidence_assertions (evidence_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

submission_rows
---------------

Domain: release; PK: submission_id, query_id; access: feature_or_control.

.. list-table::
   :header-rows: 1

   * - Column
     - Arrow type
     - Nullable
   * - submission_id
     - string
     - False
   * - query_id
     - string
     - False
   * - competition_molecule_id
     - string
     - False
   * - ranked_structure_ids
     - list<string>
     - False
   * - ranked_metric_keys
     - list<string>
     - False
   * - ranked_smiles
     - list<string>
     - False
   * - csv_artifact_id
     - string
     - False
   * - audit_artifact_id
     - string
     - False
   * - lineage_id
     - string
     - False

FK: (query_id) -> query_registry (query_id).

FK: (csv_artifact_id) -> artifacts (artifact_id).

FK: (audit_artifact_id) -> artifacts (artifact_id).

FK: (lineage_id) -> lineage_runs (lineage_id).

