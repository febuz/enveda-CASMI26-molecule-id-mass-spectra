"""Generate the single physical CASMI v1 schema and its readable specification.

! = required, ? = nullable; list element values are non-null by contract.
Only specification generation runs locally; validate actual data remotely.
"""
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).parent
# name: (domain, primary key, exact ordered columns, foreign keys)
TABLES={
 'structure_tautomer':('chemistry','tautomer_id','tautomer_id:string! structure_id:string! parent_structure_id:string! tautomer_policy_id:string! transform_rule_ids:list<string>! evidence_id:string! lineage_id:string!','structure_id>chemical_structure.structure_id;parent_structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'structure_protomer':('chemistry','protomer_id','protomer_id:string! structure_id:string! parent_structure_id:string! protonation_atom_indices:list<uint32>! delta_protons:int16! formal_charge:int16! solution_ph:float32? method_id:string! evidence_id:string! lineage_id:string!','structure_id>chemical_structure.structure_id;parent_structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'structure_isotope':('chemistry','isotopologue_id','isotopologue_id:string! structure_id:string! parent_structure_id:string! labelled_atom_indices:list<uint32>! mass_numbers:list<uint16>! abundance:float64? evidence_id:string! lineage_id:string!','structure_id>chemical_structure.structure_id;parent_structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'candidate_hypotheses':('ranking','candidate_id,hypothesis_id,generation_route','candidate_id:string! hypothesis_id:string! generation_route:string! evidence_id:string? lineage_id:string!','candidate_id>candidate_generation.candidate_id;hypothesis_id>adduct_hypotheses.hypothesis_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'query_candidate_scores':('models','query_id,structure_id,model_id,aggregation_policy_id','query_id:string! structure_id:string! model_id:string! aggregation_policy_id:string! contributing_candidate_ids:list<string>! score:float32? score_status:string! lineage_id:string!','query_id>query_registry.query_id;structure_id>chemical_structure.structure_id;model_id>model_registry.model_id;lineage_id>lineage_runs.lineage_id'),
 'artifact_locations':('control','artifact_id,uri','artifact_id:string! uri:string! verified_utc:timestamp? location_status:string!','artifact_id>artifacts.artifact_id'),
 'release_artifacts':('control','release_id,relative_path','release_id:string! relative_path:string! artifact_id:string! table_name:string?','release_id>dataset_releases.release_id;artifact_id>artifacts.artifact_id'),
 'lineage_outputs':('control','lineage_id,artifact_id','lineage_id:string! artifact_id:string! output_role:string!','lineage_id>lineage_runs.lineage_id;artifact_id>artifacts.artifact_id'),
 'source_registry':('control','source_id','source_id:string! uri:string! revision:string! licence:string! policy_status:string! policy_evidence_uri:string? declared_training_exposure:string?',''),
 'source_records':('control','source_record_id','source_record_id:string! source_id:string! source_artifact_id:string! source_row_ordinal:uint64? upstream_record_id:string? record_sha256:string! record_kind:string!','source_id>source_registry.source_id;source_artifact_id>artifacts.artifact_id'),
 'dataset_releases':('control','release_id','release_id:string! dataset_slug:string! dataset_version:uint32! schema_version:string! manifest_sha256:string! created_utc:timestamp! visibility:string!',''),
 'artifacts':('control','artifact_id','artifact_id:string! release_id:string? uri:string! sha256:string! bytes:uint64! format:string! row_count:uint64? producing_run_id:string?','release_id>dataset_releases.release_id;producing_run_id>lineage_runs.lineage_id'),
 'lineage_runs':('control','lineage_id','lineage_id:string! code_commit:string! code_sha256:string! config_sha256:string! environment_sha256:string! machine_id:string! started_utc:timestamp! completed_utc:timestamp? status:string!',''),
 'lineage_inputs':('control','lineage_id,artifact_id','lineage_id:string! artifact_id:string! role:string!','lineage_id>lineage_runs.lineage_id;artifact_id>artifacts.artifact_id'),
 'feature_definitions':('control','feature_definition_id','feature_definition_id:string! name:string! version:string! input_scope:string! config_json:string! dimension:uint32! code_sha256:string! fit_split_id:string?',''),
 'model_registry':('models','model_id','model_id:string! family:string! revision:string! weights_artifact_id:string! config_artifact_id:string! feature_definition_id:string! output_dimension:uint32! training_split_id:string? training_exposure:string! precision:string! source_id:string!','weights_artifact_id>artifacts.artifact_id;config_artifact_id>artifacts.artifact_id;feature_definition_id>feature_definitions.feature_definition_id;source_id>source_registry.source_id'),
 'split_membership':('training','split_id,alias_group_id','split_id:string! alias_group_id:string! role:string! fold_id:int16? grouping_policy_id:string! lineage_id:string!','lineage_id>lineage_runs.lineage_id'),
 'identity_aliases':('training','alias_group_id,structure_id,grouping_policy_id','alias_group_id:string! structure_id:string! grouping_policy_id:string! metric_key:string? evidence_id:string! lineage_id:string!','structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'exposure_edges':('control','exposure_id','exposure_id:string! model_id:string! source_record_id:string? alias_group_id:string? exposure_kind:string! evidence_id:string!','model_id>model_registry.model_id;source_record_id>source_records.source_record_id;evidence_id>evidence_assertions.evidence_id'),
 'evidence_assertions':('control','evidence_id','evidence_id:string! subject_id:string! predicate:string! object_id:string? assertion_text:string! evidence_level:string! source_artifact_id:string! source_locator:string! reviewer:string? observed_utc:timestamp! supersedes_evidence_id:string?','source_artifact_id>artifacts.artifact_id;supersedes_evidence_id>evidence_assertions.evidence_id'),
 'experiment_runs':('control','experiment_id','experiment_id:string! prereg_artifact_id:string! lineage_id:string! candidate_set_id:string? split_id:string! baseline_experiment_id:string? status:string!','prereg_artifact_id>artifacts.artifact_id;lineage_id>lineage_runs.lineage_id;baseline_experiment_id>experiment_runs.experiment_id'),
 'experiment_metrics':('control','experiment_id,metric_name,stratum','experiment_id:string! metric_name:string! stratum:string! value:float64? ci_low:float64? ci_high:float64? n_queries:uint32! evidence_artifact_id:string! metric_scope:string!','experiment_id>experiment_runs.experiment_id;evidence_artifact_id>artifacts.artifact_id'),
 'agent_events':('control','event_id','event_id:string! bus_topic:string! bus_offset:int64! agent:string! event_type:string! task_id:string! issue_id:uint32? event_utc:timestamp! payload_sha256:string! evidence_id:string?','evidence_id>evidence_assertions.evidence_id'),
 'query_registry':('M1','query_id','query_id:string! source_artifact_id:string! competition_molecule_id:string! partition:string! query_group_policy_id:string! lineage_id:string!','source_artifact_id>artifacts.artifact_id;lineage_id>lineage_runs.lineage_id'),
 'spectra_clean':('M1','spectrum_id,preprocess_id','spectrum_id:string! preprocess_id:string! query_id:string! source_record_id:string! precursor_mz:float64! ion_charge:int16? polarity:string! adduct_raw:string? collision_energy_raw:string? collision_energy_values:list<float64>? collision_energy_unit:string! instrument_raw:string? instrument_family:string? mzs:list<float64>! intensities:list<float32>! retention_time_seconds:float64? peak_count:uint32! quality_status:string! lineage_id:string!','query_id>query_registry.query_id;source_record_id>source_records.source_record_id;lineage_id>lineage_runs.lineage_id'),
 'adduct_hypotheses':('M1','hypothesis_id','hypothesis_id:string! spectrum_id:string! preprocess_id:string! adduct:string! charge:int16! multiplicity:uint8! delta_mass_da:float64! neutral_mass_da:float64! ppm_tolerance:float64! formula_hypothesis:string? hypothesis_origin:string! evidence_id:string? lineage_id:string!','spectrum_id,preprocess_id>spectra_clean.spectrum_id,preprocess_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'query_labels':('training','query_id,label_policy_id','query_id:string! label_policy_id:string! truth_structure_id:string? truth_metric_key:string? alias_group_id:string! label_level:string! evidence_id:string! lineage_id:string!','query_id>query_registry.query_id;truth_structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'molecule_registry':('M2','molecule_id','molecule_id:string! entity_resolution_policy_id:string! preferred_name:string? biological_entity_evidence_id:string? identity_status:string! lineage_id:string!','biological_entity_evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'chemical_structure':('M2','structure_id','structure_id:string! molecule_id:string? source_smiles:string! isomeric_smiles:string! cxsmiles:string? enhanced_stereo_json:string! full_inchikey:string? inchi:string? formula:string! exact_mass_da:float64! formal_charge:int16! component_count:uint16! atom_count:uint32! atom_order_sha256:string! isotope_atom_count:uint16! stereo_status:string! structure_policy_id:string! metric_key:string? metric_policy_id:string? lineage_id:string!','molecule_id>molecule_registry.molecule_id;lineage_id>lineage_runs.lineage_id'),
 'structure_connectivity':('M2','connectivity_id','connectivity_id:string! stereo_free_smiles:string! connectivity_policy_id:string! formula:string! lineage_id:string!','lineage_id>lineage_runs.lineage_id'),
 'structure_connectivity_map':('M2','structure_id,connectivity_id','structure_id:string! connectivity_id:string! lineage_id:string!','structure_id>chemical_structure.structure_id;connectivity_id>structure_connectivity.connectivity_id;lineage_id>lineage_runs.lineage_id'),
 'source_structure_map':('M2','source_record_id,structure_id','source_record_id:string! structure_id:string! source_atom_to_canonical:list<uint32>? mapping_policy_id:string! evidence_level:string! lineage_id:string!','source_record_id>source_records.source_record_id;structure_id>chemical_structure.structure_id;lineage_id>lineage_runs.lineage_id'),
 'structure_relations':('chemistry','relation_id','relation_id:string! structure_id_a:string! structure_id_b:string! relation_type:string! same_formula:bool! same_graph_state:bool? same_stereo:bool? evidence_id:string! lineage_id:string!','structure_id_a>chemical_structure.structure_id;structure_id_b>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'isomer_groups':('chemistry','isomer_group_id','isomer_group_id:string! group_type:string! group_definition:string! policy_id:string! lineage_id:string!','lineage_id>lineage_runs.lineage_id'),
 'isomer_group_members':('chemistry','isomer_group_id,structure_id','isomer_group_id:string! structure_id:string! lineage_id:string!','isomer_group_id>isomer_groups.isomer_group_id;structure_id>chemical_structure.structure_id;lineage_id>lineage_runs.lineage_id'),
 'structure_atoms':('chemistry','structure_id,atom_index','structure_id:string! atom_index:uint32! atomic_number:uint8! isotope_mass_number:uint16! formal_charge:int16! aromatic:bool! explicit_hydrogens:uint8! chiral_tag:string! cip_label:string? lineage_id:string!','structure_id>chemical_structure.structure_id;lineage_id>lineage_runs.lineage_id'),
 'structure_bonds':('chemistry','structure_id,bond_index','structure_id:string! bond_index:uint32! begin_atom_index:uint32! end_atom_index:uint32! bond_type:string! aromatic:bool! stereo_tag:string! stereo_atom_indices:list<uint32>! lineage_id:string!','structure_id>chemical_structure.structure_id;structure_id,begin_atom_index>structure_atoms.structure_id,atom_index;structure_id,end_atom_index>structure_atoms.structure_id,atom_index;lineage_id>lineage_runs.lineage_id'),
 'structure_rings':('chemistry','structure_id,ring_id','structure_id:string! ring_id:uint32! atom_indices:list<uint32>! aromatic:bool! ring_system_id:uint32! ring_policy_id:string! lineage_id:string!','structure_id>chemical_structure.structure_id;lineage_id>lineage_runs.lineage_id'),
 'stereo_annotations':('chemistry','stereo_id','stereo_id:string! structure_id:string! stereo_kind:string! atom_index:uint32? bond_index:uint32? configuration:string? assignment_status:string! stereo_group_id:string? evidence_id:string? lineage_id:string!','structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'stereo_groups':('chemistry','stereo_group_id','stereo_group_id:string! structure_id:string! group_type:string! atom_indices:list<uint32>! source_group_id:string? lineage_id:string!','structure_id>chemical_structure.structure_id;lineage_id>lineage_runs.lineage_id'),
 'chemical_scaffold':('chemistry','scaffold_id','scaffold_id:string! scaffold_smiles:string? scaffold_policy_id:string! scaffold_status:string! lineage_id:string!','lineage_id>lineage_runs.lineage_id'),
 'scaffold_matches':('chemistry','structure_id,scaffold_id,match_id','structure_id:string! scaffold_id:string! match_id:string! atom_indices:list<uint32>! lineage_id:string!','structure_id>chemical_structure.structure_id;scaffold_id>chemical_scaffold.scaffold_id;lineage_id>lineage_runs.lineage_id'),
 'substructure_registry':('chemistry','substructure_id','substructure_id:string! name:string! smarts:string! substructure_kind:string! source_id:string! matching_policy_id:string! lineage_id:string!','source_id>source_registry.source_id;lineage_id>lineage_runs.lineage_id'),
 'substructure_matches':('chemistry','match_id','match_id:string! structure_id:string! substructure_id:string! atom_indices:list<uint32>! bond_indices:list<uint32>! attachment_atom_indices:list<uint32>! stereo_match_required:bool! confidence:float32? lineage_id:string!','structure_id>chemical_structure.structure_id;substructure_id>substructure_registry.substructure_id;lineage_id>lineage_runs.lineage_id'),
 'conformer_registry':('chemistry','conformer_id','conformer_id:string! structure_id:string! coordinates_artifact_id:string! array_row_offset:uint64! atom_count:uint32! atom_order_sha256:string! method_id:string! random_seed:uint64! total_energy:float64? relative_energy:float64? energy_unit:string? charge:int16! multiplicity:uint16! energy_comparison_group_id:string? stereo_preserved:bool! optimization_status:string! lineage_id:string!','structure_id>chemical_structure.structure_id;coordinates_artifact_id>artifacts.artifact_id;lineage_id>lineage_runs.lineage_id'),
 'fragment_registry':('chemistry','fragment_id','fragment_id:string! fragment_smiles:string? formula:string! ion_charge:int16! exact_mz:float64! isotope_spec:string? identity_kind:string! lineage_id:string!','lineage_id>lineage_runs.lineage_id'),
 'fragment_structure_map':('chemistry','fragment_map_id','fragment_map_id:string! structure_id:string! fragment_id:string! parent_atom_indices:list<uint32>? broken_bond_indices:list<uint32>? hydrogen_transfer:int16? method_id:string! evidence_id:string? lineage_id:string!','structure_id>chemical_structure.structure_id;fragment_id>fragment_registry.fragment_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'peak_fragment_matches':('chemistry','peak_match_id','peak_match_id:string! spectrum_id:string! preprocess_id:string! peak_index:uint32! fragment_map_id:string! mass_error_ppm:float64! assignment_weight:float32? evidence_level:string! lineage_id:string!','spectrum_id,preprocess_id>spectra_clean.spectrum_id,preprocess_id;fragment_map_id>fragment_structure_map.fragment_map_id;lineage_id>lineage_runs.lineage_id'),
 'neutral_loss_matches':('chemistry','loss_match_id','loss_match_id:string! spectrum_id:string! preprocess_id:string! parent_peak_index:uint32? child_peak_index:uint32! loss_formula:string? loss_mass_da:float64! method_id:string! evidence_level:string! lineage_id:string!','spectrum_id,preprocess_id>spectra_clean.spectrum_id,preprocess_id;lineage_id>lineage_runs.lineage_id'),
 'bond_features':('chemistry','structure_id,bond_index,feature_definition_id','structure_id:string! bond_index:uint32! feature_definition_id:string! cleavage_score:float32? bond_energy:float64? energy_unit:string? ion_charge:int16? method_id:string! feature_status:string! lineage_id:string!','structure_id,bond_index>structure_bonds.structure_id,bond_index;feature_definition_id>feature_definitions.feature_definition_id;lineage_id>lineage_runs.lineage_id'),
 'fingerprints_sparse':('M3','structure_id,feature_definition_id','structure_id:string! feature_definition_id:string! packed_bits:binary! bit_count:uint32! on_bit_count:uint32! feature_status:string! lineage_id:string!','structure_id>chemical_structure.structure_id;feature_definition_id>feature_definitions.feature_definition_id;lineage_id>lineage_runs.lineage_id'),
 'descriptor_vectors':('M3','structure_id,feature_definition_id','structure_id:string! feature_definition_id:string! values:list<float32>! missing_mask:binary! feature_status:string! lineage_id:string!','structure_id>chemical_structure.structure_id;feature_definition_id>feature_definitions.feature_definition_id;lineage_id>lineage_runs.lineage_id'),
 'taxonomy_registry':('M4','taxonomy_id','taxonomy_id:string! namespace:string! external_id:string! name:string! rank:string! parent_taxonomy_id:string? source_id:string!','parent_taxonomy_id>taxonomy_registry.taxonomy_id;source_id>source_registry.source_id'),
 'taxonomy_features':('M4','annotation_id','annotation_id:string! structure_id:string! taxonomy_id:string! annotation_type:string! evidence_id:string! source_record_id:string! feature_definition_id:string! annotation_weight:float32? lineage_id:string!','structure_id>chemical_structure.structure_id;taxonomy_id>taxonomy_registry.taxonomy_id;evidence_id>evidence_assertions.evidence_id;source_record_id>source_records.source_record_id;feature_definition_id>feature_definitions.feature_definition_id;lineage_id>lineage_runs.lineage_id'),
 'ultrams_embeddings':('M5','spectrum_id,preprocess_id,model_id','spectrum_id:string! preprocess_id:string! model_id:string! array_artifact_id:string? array_row_index:uint64? embedding_dimension:uint32! vector_dtype:string! normalization:string! embedding_status:string! failure_reason:string? lineage_id:string!','spectrum_id,preprocess_id>spectra_clean.spectrum_id,preprocess_id;model_id>model_registry.model_id;array_artifact_id>artifacts.artifact_id;lineage_id>lineage_runs.lineage_id'),
 'dreamms_embeddings':('M6','spectrum_id,preprocess_id,model_id','spectrum_id:string! preprocess_id:string! model_id:string! array_artifact_id:string? array_row_index:uint64? embedding_dimension:uint32! vector_dtype:string! normalization:string! embedding_status:string! failure_reason:string? lineage_id:string!','spectrum_id,preprocess_id>spectra_clean.spectrum_id,preprocess_id;model_id>model_registry.model_id;array_artifact_id>artifacts.artifact_id;lineage_id>lineage_runs.lineage_id'),
 'candidate_sets':('ranking','candidate_set_id','candidate_set_id:string! generation_config_sha256:string! source_release_ids:list<string>! query_universe_sha256:string! protocol_id:string! lineage_id:string!','lineage_id>lineage_runs.lineage_id'),
 'candidate_generation':('ranking','candidate_id','candidate_id:string! candidate_set_id:string! spectrum_id:string! preprocess_id:string! structure_id:string! hypothesis_id:string! generation_route:string! proposal_evidence_id:string? lineage_id:string!','candidate_set_id>candidate_sets.candidate_set_id;spectrum_id,preprocess_id>spectra_clean.spectrum_id,preprocess_id;structure_id>chemical_structure.structure_id;hypothesis_id>adduct_hypotheses.hypothesis_id;proposal_evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'candidate_matrix':('ranking','candidate_id,feature_recipe_id','candidate_id:string! feature_recipe_id:string! mass_error_ppm:float64! formula_agreement:bool? fp_similarity:float32? chiral_fp_similarity:float32? ultrams_similarity:float32? dreamms_similarity:float32? fragment_coverage:float32? neutral_loss_score:float32? taxonomy_prior:float32? relative_energy:float64? features:list<float32>! missing_mask:binary! lineage_id:string!','candidate_id>candidate_generation.candidate_id;feature_recipe_id>feature_definitions.feature_definition_id;lineage_id>lineage_runs.lineage_id'),
 'ranking_labels':('training','candidate_id,label_policy_id','candidate_id:string! label_policy_id:string! relevance:int8? connectivity_match:bool? full_structure_match:bool? evidence_id:string! split_id:string! lineage_id:string!','candidate_id>candidate_generation.candidate_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'forward_predictions':('models','prediction_id','prediction_id:string! structure_id:string! model_id:string! adduct:string! ion_charge:int16! collision_energy:float64! collision_energy_unit:string! instrument_assumption:string! mzs:list<float64>! intensities:list<float32>! prediction_status:string! failure_reason:string? lineage_id:string!','structure_id>chemical_structure.structure_id;model_id>model_registry.model_id;lineage_id>lineage_runs.lineage_id'),
 'ranking_predictions':('models','scoring_run_id,candidate_id','scoring_run_id:string! candidate_id:string! model_id:string! score:float32? prediction_status:string! lineage_id:string!','candidate_id>candidate_generation.candidate_id;model_id>model_registry.model_id;lineage_id>lineage_runs.lineage_id'),
 'identification_assertions':('models','identification_id','identification_id:string! query_id:string! structure_id:string? identification_level:string! route_class:int8! evidence_id:string! calibrated_probability:float32? ambiguity_structure_ids:list<string>! lineage_id:string!','query_id>query_registry.query_id;structure_id>chemical_structure.structure_id;evidence_id>evidence_assertions.evidence_id;lineage_id>lineage_runs.lineage_id'),
 'submission_rows':('release','submission_id,query_id','submission_id:string! query_id:string! competition_molecule_id:string! ranked_structure_ids:list<string>! ranked_metric_keys:list<string>! ranked_smiles:list<string>! csv_artifact_id:string! audit_artifact_id:string! lineage_id:string!','query_id>query_registry.query_id;csv_artifact_id>artifacts.artifact_id;audit_artifact_id>artifacts.artifact_id;lineage_id>lineage_runs.lineage_id'),
}
spec={'schema_version':'1.0.0','status':'physical_contract; producers migrated and validated separately',
      'chemical_toolkit':'RDKit 2026.03.3','id_format':'lowercase SHA-256 hex of domain-separated canonical JSON; never unbound row order',
      'parquet':{'compression':'zstd','compression_level':3,'row_group_size':65536,'version':'2.6'},
      'array_format':{'format':'NPY','dtype':'little-endian float16 or float32, explicitly bound in manifest','join':'artifact_id + row_index; never implicit row alignment'},
      'packages':{'M1':'spectra_clean','M2':'molecule_registry','M3':'fingerprints_sparse','M4':'taxonomy_features','M5':'ultrams_embeddings','M6':'dreamms_embeddings'},'tables':{}}
spec['id_rules']={
 'encoding':'UTF-8 canonical JSON [namespace,payload], sort_keys=true, ensure_ascii=false, separators comma/colon, allow_nan=false; SHA-256 lowercase hex',
 'artifact_id':'SHA-256 of exact file bytes; locations/releases/runs are separate many-to-many relations',
 'query_id':'H(query/v1,[source file SHA-256,raw competition molecule_id]); never an identity key',
 'spectrum_id':'H(spectrum/v1,[source file SHA-256,raw acquisition record ID or immutable row ordinal])',
 'structure_id':'H(structure/v1,[structure policy ID,canonical isomeric SMILES,canonical enhanced-stereo group JSON]); preserve isotope/charge/tautomer graph state',
 'molecule_id':'Curated entity ID only when evidenced; conservative unresolved entity H(entity/v1,structure_id), not an automatic IK14 family',
 'connectivity_id':'H(connectivity/v1,[policy ID,canonical stereo-free graph SMILES]); retain charge/isotopes/bond orders, no tautomer collapse',
 'source_record_id':'H(source-record/v1,[source revision ID,source artifact SHA,upstream ID or row ordinal,raw record SHA])',
 'candidate_id':'H(candidate/v1,[candidate_set_id,spectrum_id,preprocess_id,structure_id]); adduct/routes live in candidate_hypotheses',
 'model_id':'H(model/v1,[weights SHA,configuration SHA,feature definition ID,source revision])',
 'lineage_id':'H(lineage/v1,[run configuration SHA,code SHA,environment SHA,machine ID,start UTC]); different executions have different lineage',
 'policy_ids':'Hash exact algorithm/rule/config bytes and tool versions; friendly names never stand in for version-bound identities'}
spec['embedding_profiles']={
 'M5_current':{'family':'UltraMS-Unsupervised','dimension':1024,'source_revision':'ecf8d5280f63cf068f8bd938761ab45d860b4e99','weights_sha256':'33fee6cde5e9847b011cb0ff1ca7c3c621db95990c0b2730597f6f434e795d36','existing_layout':'row-aligned fp16 NPY + OK mask; explicit source-file row-map migration required'},
 'M6_current':{'family':'DreaMS','dimension':1024,'source_revision':'c81a62766b10dd1d39fcda3edec5ef88623e5f6b','weights_sha256':'df69866990b194b27d5497e440f87f6ceca568ee512e7c22cb1f278721376f0c','domain':'current adapter: [M+H]+ and 0 < precursor m/z <= 1000','existing_layout':'ED/OKD/DONED row-aligned shards; invalid zeros are masked, not valid features'},
 'migration_rule':'Each model/precision/preprocessing profile has a distinct ID. New M5/M6 models must declare their own dimension; never inherit a previous checkpoint result.'}
spec['chemical_invariants']=[
 'Original SMILES is immutable; isomeric SMILES alone does not encode every enhanced/relative stereo group. Preserve CXSMILES and explicit stereo-group mapping.',
 'Atom/bond/ring/substructure/fragment/conformer indices refer to the canonical graph atom order identified by atom_order_sha256, never implicit source order.',
 'Tautomers, protomers and isotopologues have explicit graph-state records; conformers share a graph state and reference separate coordinates.',
 'Isotopologues are not ordinary constitutional isomers. Solution protomers and mass-spectral adduct hypotheses are different entities.',
 'Scaffold/substructure policies are versioned; NP chemical classes are multilabel. Missing annotations are unknown, not negative.',
 'No all-pairs isomer expansion. Use formula/stereo/tautomer/scaffold groups and materialize only evidenced or evaluated hard-negative relations.',
 'Compare energies only within matched composition, charge, multiplicity, method and condition groups; geometry minimization is not a stability certificate.',
 'Achiral MS/MS alone does not establish absolute enantiomer identity; preserve ambiguity and require orthogonal evidence for full_structure_verified.',
 'Official metric uses stereo removal on a copy, canonical tautomer then IK14 under RDKit 2026.03.3. Never overwrite source graph or deduplicate by metric before final output.',
 'Class-1 verified reference identity requires source-linked evidence; mass/formula agreement or a near-match is a proposal, not proof.'
]
for name,(domain,pk,cols,fks) in TABLES.items():
    columns=[]
    for token in cols.split():
        column,typ=token.split(':',1);assert typ[-1] in '!?'
        columns.append({'name':column,'type':typ[:-1],'nullable':typ[-1]=='?'})
    foreign=[]
    for fk in filter(None,fks.split(';')):
        left,right=fk.split('>');target,fields=right.split('.',1)
        foreign.append({'columns':left.split(','),'table':target,'target_columns':fields.split(',')})
    spec['tables'][name]={'domain':domain,'format':'parquet','path':f'data/{name}/part-*.parquet',
                          'primary_key':pk.split(','),'columns':columns,'foreign_keys':foreign,
                          'access':'training_only' if domain=='training' else 'feature_or_control'}
ENUMS={
 'query_registry.partition':['train','execution_only_test','hidden_test'],
 'spectra_clean.polarity':['positive','negative','unknown'],
 'spectra_clean.collision_energy_unit':['eV','NCE','percent','stepped_eV','unknown'],
 'spectra_clean.quality_status':['ok','empty','invalid','out_of_domain'],
 'chemical_structure.stereo_status':['complete','partial','unspecified','relative_only','not_applicable','unknown'],
 'structure_relations.relation_type':['constitutional','skeletal','positional','functional','ring_chain','tautomer','enantiomer','diastereomer','epimer','anomer','ez','atropisomer','protomer','isotopologue'],
 'isomer_groups.group_type':['formula','connectivity','tautomer_family','stereo_family','scaffold'],
 'stereo_annotations.assignment_status':['assigned','relative','unspecified','unknown','inconsistent'],
 'stereo_groups.group_type':['absolute','and','or'],
 'chemical_scaffold.scaffold_status':['defined','acyclic','failed'],
 'fragment_registry.identity_kind':['formula_only','specified_graph'],
 'split_membership.role':['train','dev','confirm','holdout','execution_only_test','hidden_test'],
 'query_labels.label_level':['connectivity','full_structure_verified','partial','unknown'],
 'identification_assertions.identification_level':['unassigned','class','partial','connectivity','full_structure_verified'],
 'identification_assertions.route_class':[1,2,3],
 'candidate_generation.generation_route':['verified_library_reference','library_proposal','formula_catalogue','analogue_graph_edit','fragment_graph_construction'],
 'evidence_assertions.evidence_level':['hypothesis','agent_reported','source_record','contract_validated','measured_dev','measured_holdout','official_result','verified_reference','contradicted','superseded'],
 'lineage_runs.status':['planned','running','complete','failed','cancelled'],
 'source_registry.policy_status':['excluded_by_documented_lineage','host_permitted_nist_trained_predictions','owner_exception_unstated_training_set','owner_exception_sanpier','unreviewed','prohibited'],
 'model_registry.precision':['fp32','fp16','bf16','tf32','int8','mixed'],
 'experiment_metrics.metric_scope':['contract','dev','holdout','public_lb','private_lb','runtime','coverage'],
 'dataset_releases.visibility':['private','public'],
}
for tab in ('ultrams_embeddings','dreamms_embeddings'):
    ENUMS[tab+'.embedding_status']=['ok','missing','failed','out_of_domain']
    ENUMS[tab+'.vector_dtype']=['float16_le','float32_le']
    ENUMS[tab+'.normalization']=['l2','none']
for address,values in ENUMS.items():
    table,column=address.split('.',1)
    next(c for c in spec['tables'][table]['columns'] if c['name']==column)['enum']=values
for name,table in spec['tables'].items():
    for fk in table['foreign_keys']:
        assert fk['table'] in spec['tables'],(name,fk)
        assert len(fk['columns'])==len(fk['target_columns'])
        assert set(fk['columns']) <= {c['name'] for c in table['columns']}
        assert set(fk['target_columns']) <= {c['name'] for c in spec['tables'][fk['table']]['columns']}
    table['schema_sha256']=hashlib.sha256(json.dumps(table,sort_keys=True,separators=(',',':')).encode()).hexdigest()
HERE.mkdir(exist_ok=True)
(HERE/'schema.json').write_text(json.dumps(spec,indent=2)+'\n')
lines=['CASMI Data Model v1.0: physical tables','=====================================','',
       'Generated from build_spec.py; schema.json is the machine-readable contract.','',
       'String IDs use domain-separated SHA-256. Timestamp = timestamp[us, UTC].',
       'All listed columns are in exact file order; ! required, ? nullable.','',
       'Default format: Parquet 2.6, ZSTD level 3, 65,536-row groups.','',
       'NPY embeddings and coordinates always have an explicit Parquet row map.','']
for name,table in spec['tables'].items():
    lines += [name,'-'*len(name),'',f"Domain: {table['domain']}; PK: {', '.join(table['primary_key'])}; access: {table['access']}.",'',
              '.. list-table::','   :header-rows: 1','','   * - Column','     - Arrow type','     - Nullable']
    for c in table['columns']:lines += ['   * - '+c['name'],'     - '+c['type'],'     - '+str(c['nullable'])]
    lines += ['']
    for c in table['columns']:
        if 'enum' in c:lines += [c['name']+' values: '+', '.join(map(str,c['enum']))+'.','']
    for fk in table['foreign_keys']:lines += [f"FK: ({', '.join(fk['columns'])}) -> {fk['table']} ({', '.join(fk['target_columns'])}).",'']
(HERE/'PHYSICAL_TABLES.rst').write_text('\n'.join(lines)+'\n')
print(json.dumps({'tables':len(spec['tables']),'columns':sum(len(t['columns']) for t in spec['tables'].values()),
                  'schema_sha256':hashlib.sha256((HERE/'schema.json').read_bytes()).hexdigest()}))
