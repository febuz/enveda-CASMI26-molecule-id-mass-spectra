-- T2 spectra (DATAMODEL_V1 §3): query side. Test: spectrum_id; train has none -> sha256 of (precursor_mz, adduct, m/z, intensities).
with tr as (
  select sha256(cast(precursor_mz as varchar) || '|' || coalesce(adduct, '') || '|' || cast(ms2_mzs as varchar) || '|' || cast(ms2_normalized_intensities as varchar)) as spectrum_row_id,
         'train:' || inchikey14 as query_id, 'train' as split, adduct, ionization_mode, instrument_type, precursor_mz,
         list_avg(collision_energy_ev) as collision_energy, ms2_mzs as mzs, ms2_normalized_intensities as intensities, inchikey14 as identity_ik14_std
  from {{ source('competition', 'train') }}
), te as (
  select spectrum_id as spectrum_row_id, molecule_id as query_id, 'test_runtime_fixture' as split, adduct, ionization_mode, instrument_type, precursor_mz,
         list_avg(collision_energy_ev) as collision_energy, ms2_mzs as mzs, ms2_normalized_intensities as intensities, null as identity_ik14_std
  from {{ source('competition', 'test') }}
)
select * from tr union all select * from te
