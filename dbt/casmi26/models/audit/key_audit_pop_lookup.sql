-- D1-type key audit: Safe v3 looks POP up by own_pool_popularity.inchikey14 (casmi_final l.111) for candidates keyed by
-- cand_key (metric key). Coverage of the Safe v3 visible-test candidates under each key level of the popularity table.
with c as (select distinct cand_key from {{ source('safe_v3_output', 'e5_dump') }}),
     p as (select * from {{ source('own_pubchem', 'own_pool_popularity') }})
select count(*) as candidate_keys,
       count(*) filter (where cand_key in (select inchikey14 from p)) as hit_inchikey14,
       count(*) filter (where cand_key in (select metric_key from p)) as hit_metric_key,
       count(*) filter (where cand_key in (select std_ik14 from p)) as hit_std_ik14,
       count(*) filter (where cand_key in (select metric_key from p) and cand_key not in (select inchikey14 from p)) as metric_only_missed_by_safe
from c
