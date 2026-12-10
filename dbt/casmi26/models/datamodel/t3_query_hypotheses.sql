-- T3 query_hypotheses (DATAMODEL_V1 §3, L0): one mass window per (query, adduct, precursor). Unknown adduct = error, never a ±proton fallback.
select sha256(h.query_id || '|' || h.adduct || '|' || cast(h.precursor_mz as varchar)) as hypothesis_id,
       h.query_id, h.split, h.adduct, a.charge, h.precursor_mz,
       h.precursor_mz * abs(a.charge) - a.delta_da as neutral_mass,
       10.0 as ppm_tol, a.adduct is null as adduct_unknown
from (select distinct query_id, split, adduct, precursor_mz from {{ ref('t2_spectra') }}) h
left join {{ ref('adducts') }} a on a.adduct = h.adduct
