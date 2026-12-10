-- T4 query_candidates for Safe v3 on the visible test (DATAMODEL_V1 §3): one row per candidate isomer, channels as flags.
select molecule_id as query_id, ci, cand_key as metric_key, cand_smiles, output_smiles as export_smiles, mass, mass_error_ppm,
       expansion, coalesce(coconut, 0) > 0 as ch_coconut, coalesce(library, 0) > 0 as ch_library, analog, dmax, emax, fp_mlp, pop_e1,
       _e5 as s_e5, baseline as s_baseline, prod as s_prod
from {{ source('safe_v3_output', 'e5_dump') }}
