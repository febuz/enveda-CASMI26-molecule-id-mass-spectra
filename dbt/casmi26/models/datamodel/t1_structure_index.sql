-- T1 structure_index (DATAMODEL_V1 §3): identity, composition and provenance; fp/emb stay in the source (L4 sidecar).
select representation_key, metric_key, ik14_std, standard_smiles, formula, exact_mass, layer_mono_mass,
       cid, n_cids, pop, status, error, source_id, source_sha256, source_row_id, mass_band, model_sha256
from {{ source('structure_index', 'structure_index') }}
