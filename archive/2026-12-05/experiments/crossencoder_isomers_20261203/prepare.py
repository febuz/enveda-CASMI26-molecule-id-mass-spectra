"""Remote development-data builder. Fresh DEV/CONFIRM labels are never read."""
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import time
import numpy as np
import polars as pl
import rdkit
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from features import xce_graph,xce_identity,xce_peak_record


def xce_prepare_data():
    start=time.monotonic(); root=Path('/content/xce/inputs'); out=Path('/content/xce/prepared')
    out.mkdir(exist_ok=True)
    assert rdkit.__version__=='2026.03.3'
    assert __import__('importlib.util').util.find_spec('pandas') is None
    config=json.loads(Path(__file__).with_name('config.json').read_text())
    hashes=json.loads((root/'input_hashes.json').read_text())
    base=pl.read_parquet(root/'casmi26-v35-replay-review-20261201/v35_base.parquet').sort('gid','rank')
    lookup=json.loads((root/'casmi26-v30-isomer-panels/groups.json').read_text())
    source=root/'train/train.parquet'
    schema=pl.read_parquet_schema(source)
    cols=['source_row','inchikey14','normalized_smiles','adduct','precursor_mz','instrument_type',
          'ms2_mzs','ms2_normalized_intensities']
    if 'collision_energy_ev' in schema: cols.append('collision_energy_ev')
    mids=sorted({g.split('|')[0] for g in base['gid']})
    rids=sorted({int(r) for m in mids for r in sorted(lookup[m])[:4]})
    # Predicate before collect: context rows and other evaluation labels stay unread.
    eval_rows=(pl.scan_parquet(source).with_row_index('source_row')
               .filter(pl.col('source_row').is_in(rids)).select(cols).collect())
    eval_by_row={int(r['source_row']):r for r in eval_rows.iter_rows(named=True)}
    heldout={xce_identity(r['normalized_smiles']) for r in eval_by_row.values()}
    assert len(heldout)==300
    allowed=pl.read_parquet(root/'freeze/allowed_training_rows.parquet')
    structures=pl.read_parquet(root/'freeze/allowed_structure_pretraining.parquet')
    structures=structures.filter(pl.col('supported') & ~pl.col('metric_key').is_in(sorted(heldout)))
    smi_of=dict(structures.select('metric_key','canonical_smiles').iter_rows())
    form_of=dict(structures.select('metric_key','formula').iter_rows())
    allowed=allowed.filter(pl.col('metric_key').is_in(list(smi_of)))
    # Only small metadata are collected before positive query selection.
    meta=(pl.scan_parquet(source).with_row_index('source_row')
          .select('source_row','adduct',pl.col('ms2_mzs').list.len().alias('peaks'))
          .join(allowed.lazy(),on='source_row',how='inner')
          .filter(pl.col('adduct').is_in(['[M+H]+','[M-H]-']) & (pl.col('peaks')>0))
          .collect().sort('source_row'))
    positive_rows=defaultdict(list); adduct_of={}
    for row,key,adduct in meta.select('source_row','metric_key','adduct').iter_rows():
        adduct_of.setdefault(key,adduct)
        if adduct==adduct_of[key] and len(positive_rows[key])<3: positive_rows[key].append(int(row))
    by_formula=defaultdict(list)
    for key in positive_rows: by_formula[(form_of[key],adduct_of[key])].append(key)
    h=lambda s:hashlib.sha256((str(s)+'xce20261203').encode()).hexdigest()
    selected=[]
    for formula in sorted(by_formula,key=h):
        keys=sorted(by_formula[formula],key=h)
        if len(keys)<2: continue
        count=min(8,len(keys),config['training_identities']-len(selected))
        if count<2: continue
        selected.extend(keys[:count])
        if len(selected)==config['training_identities']: break
    assert len(selected)==config['training_identities'],len(selected)
    train_rids=sorted({r for key in selected for r in positive_rows[key]})
    train_rows=(pl.scan_parquet(source).with_row_index('source_row')
                .filter(pl.col('source_row').is_in(train_rids)).select(cols).collect())
    row_by_id={**eval_by_row,**{int(r['source_row']):r for r in train_rows.iter_rows(named=True)}}
    spectrum_rows=sorted(row_by_id); spec_index={r:i for i,r in enumerate(spectrum_rows)}
    peaks=[]; metadata=[]; supported=[]
    for rid in spectrum_rows:
        p,m,s=xce_peak_record(row_by_id[rid]); peaks.append(p); metadata.append(m); supported.append(s)
    all_formula=defaultdict(list)
    for key in smi_of: all_formula[form_of[key]].append(key)
    generators=rdFingerprintGenerator.GetMorganGenerator(radius=2,fpSize=1024,includeChirality=False)
    @lru_cache(maxsize=50000)
    def fingerprint(key):
        return generators.GetFingerprint(Chem.MolFromSmiles(smi_of[key]))
    graph_data=[]; graph_smiles={}; graph_keys=[]; graph_index={}
    def add_graph(smiles):
        if smiles in graph_smiles: return graph_smiles[smiles]
        value=xce_graph(smiles)
        if value is None: graph_smiles[smiles]=-1; return -1
        key=value[3]
        if key in graph_index: index=graph_index[key]
        else:
            index=len(graph_data); graph_index[key]=index; graph_data.append(value[:3]); graph_keys.append(key)
        graph_smiles[smiles]=index
        return index
    examples=[]; train_roles=set(); donor_of={}
    selected_by_formula=defaultdict(list)
    for key in selected: selected_by_formula[(form_of[key],adduct_of[key])].append(key)
    for keys in selected_by_formula.values():
        for i,key in enumerate(keys): donor_of[key]=keys[(i+1)%len(keys)]
    for number,key in enumerate(selected):
        candidates=sorted(all_formula[form_of[key]],key=h)[:config['negative_pool_cap']]
        candidates=[k for k in candidates if k!=key]
        scores=DataStructs.BulkTanimotoSimilarity(fingerprint(key),[fingerprint(k) for k in candidates])
        negatives=[k for _,k in sorted(zip(scores,candidates),key=lambda p:(-p[0],h(p[1])))[:config['negatives']]]
        assert negatives and not (set(negatives)|{key}) & heldout
        target=add_graph(smi_of[key]); neg_indices=[add_graph(smi_of[k]) for k in negatives]
        assert target>=0 and all(i>=0 for i in neg_indices)
        train_roles.update([key,*negatives])
        examples.append({'key':key,'target':target,'negatives':neg_indices,
                         'spectra':[spec_index[r] for r in positive_rows[key]],
                         'shuffled_spectra':[spec_index[r] for r in positive_rows[donor_of[key]]]})
        if number%500==0: print(json.dumps({'stage':'training_graphs','identities':number}),flush=True)
    groups=[]
    for number,((gid,),frame) in enumerate(base.partition_by('gid',as_dict=True,maintain_order=True).items()):
        rows=frame.to_dicts(); mid=gid.split('|')[0]
        qr=sorted(lookup[mid])[:1 if rows[0]['cls']=='class2' else 4]
        query_spectra=[spec_index[int(r)] for r in qr]
        assert {row_by_id[int(r)]['inchikey14'] for r in qr}=={rows[0]['key']}
        for r in rows: r['graph']=add_graph(r['smiles'])
        canonical={xce_identity(row_by_id[int(r)]['normalized_smiles']) for r in qr}; assert len(canonical)==1
        groups.append({'gid':gid,'key':rows[0]['key'],'canonical':next(iter(canonical)),
                       'cls':rows[0]['cls'],'truth_in_msg':rows[0]['truth_in_msg'],
                       'spectra':query_spectra,'rows':rows})
        if number%100==0: print(json.dumps({'stage':'evaluation_graphs','groups':number}),flush=True)
    assert not train_roles & heldout and train_roles<=set(smi_of)
    assert not set(train_rids)&set(rids)
    arrays={'atoms':np.stack([v[0] for v in graph_data]),'distance':np.stack([v[1] for v in graph_data]),
            'bonds':np.stack([v[2] for v in graph_data]),'peaks':np.stack(peaks),
            'metadata':np.stack(metadata),'supported':np.asarray(supported,bool)}
    np.savez_compressed(out/'arrays.npz',**arrays)
    (out/'training_examples.json').write_text(json.dumps(examples))
    (out/'eval_groups.json').write_text(json.dumps(groups))
    # Private-only role manifest permits later independent exclusion verification.
    (out/'training_role_keys.json').write_text(json.dumps(sorted(train_roles)))
    (out/'holdout_canonical_keys.json').write_text(json.dumps(sorted(heldout)))
    audit={'status':'development_training_exclusions_verified','input_sha256':hashes,
           'training_identities':len(examples),'training_role_identities':len(train_roles),
           'evaluation_identities':len(heldout),'evaluation_groups':len(groups),
           'train_evaluation_identity_overlap':0,'train_evaluation_row_overlap':0,
           'all_positive_negative_roles_in_frozen_allowed_corpus':True,
           'fresh_phase3_labels_loaded':False,'external_weights_used':False,
           'confirmation_quality_evaluated':False,'full_phase3_G0a_cleared':False,
           'scope':'independent training for new models; reused DEV quality screen, not fresh confirmation',
           'graphs':len(graph_data),'spectra':len(spectrum_rows),'elapsed_s':time.monotonic()-start,
           'files_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()}}
    (out/'preparation_audit.json').write_text(json.dumps(audit,indent=2))
    print(json.dumps(audit),flush=True)


if __name__=='__main__': xce_prepare_data()
