"""Frozen spectrum-row join. Keep acquisition context separate from chemical labels."""
import json
import os
from pathlib import Path
import polars as pl
from retention import digest, write_sidecar

LABEL_COLUMNS=('normalized_smiles','inchikey','inchikey14','molecular_formula')
ACQUISITION_COLUMNS=('adduct','adduct_orig','collision_energy_ev','collision_energy_orig',
                     'collision_energy_orig_units','instrument_type','ionization_mode',
                     'ingest_lib','precursor_mz','precursor_error_ppm','base_peak_intensity',
                     'num_peaks','ms2_mzs','ms2_normalized_intensities')


def write_query_context(train, groups, output, train_sha256):
    if not groups or any(not rows for rows in groups.values()):
        raise ValueError('Nonempty frozen spectrum rows required for every query')
    output=Path(output)
    mapping=pl.DataFrame([(mid,int(row)) for mid,rows in sorted(groups.items()) for row in rows],
                         schema=['mid','spectrum_row_id'],orient='row')
    if mapping.unique().height!=mapping.height:
        raise ValueError('Duplicate frozen query/spectrum row mapping')
    ids=sorted(set(mapping['spectrum_row_id'].to_list()))
    schema=pl.scan_parquet(train).collect_schema()
    columns=[name for name in ACQUISITION_COLUMNS+LABEL_COLUMNS if name in schema]
    selected=(pl.scan_parquet(train).with_row_index('spectrum_row_id')
              .with_columns(pl.col('spectrum_row_id').cast(pl.Int64))
              .filter(pl.col('spectrum_row_id').is_in(ids)).select('spectrum_row_id',*columns).collect())
    if set(selected['spectrum_row_id'].to_list())!=set(ids):
        raise ValueError('Frozen spectrum IDs missing from source; never repair by label lookup')
    joined=mapping.join(selected,on='spectrum_row_id',how='left',validate='m:1',maintain_order='left')
    # These are labels/annotations, never spectrum-derived model features.
    label_columns=[name for name in LABEL_COLUMNS if name in joined.columns]
    labels=joined.select('mid','spectrum_row_id',*label_columns)
    labels_path=output.with_suffix('.labels.parquet')
    labels_tmp=labels_path.with_name(labels_path.name+'.tmp')
    labels_path.parent.mkdir(parents=True,exist_ok=True)
    labels.write_parquet(labels_tmp);os.replace(labels_tmp,labels_path)
    context=joined.drop(label_columns)
    sources=[{'source_path':str(train),'source_sha256':train_sha256,'role':'frozen spectrum rows'}]
    report=write_sidecar(context,output,sources)
    report.update(role='query_acquisition_context',labels_path=labels_path.name,
                  labels_sha256=digest(labels_path),label_columns=label_columns,
                  unique_spectra=len(ids),frozen_query_ids=len(groups),
                  label_stereo_token_rows=labels['normalized_smiles'].str.contains(r'[@/\\]').fill_null(False).sum() if 'normalized_smiles' in labels.columns else None,
                  acquisition_columns=[name for name in ACQUISITION_COLUMNS if name in context.columns],
                  source_row_alignment='exact frozen integer row IDs; m:1 join; no label-based lookup')
    output.with_suffix('.manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report
