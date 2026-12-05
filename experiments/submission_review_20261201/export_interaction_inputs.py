"""Node2 extraction of existing fixed-panel evidence; no model evaluation."""
import hashlib
import json
import shutil
from pathlib import Path

base=Path('/mnt/pmem1/casmi26/runs/ideas')
destination=Path('/mnt/pmem1/casmi26/review_bio_ice_interaction_20261201')
destination.mkdir(exist_ok=True)
expected={'v35_base.parquet':'fee11bf77d0d49057bf9df1f252faae8687884220c179061f052d131361e9fba',
          'scores_ice.jsonl':'21dc8591618a2a364b58452324ec833756a1212dcfbdda5dea8141a2e4721da9',
          'scores_gl.jsonl':'8503a311459e00e8476a0b5e922ce1b68baef0b124304601b245e110bdbc31c7',
          'm2_enzyme_orthology.parquet':'a898a78c2e61c46c175ae6914d9251a10a76bb7ff6466b94d90a880f40509e9c',
          'm3_molecule_alphafold.parquet':'76b8e63266525f6ab2cd75b508d400cbd38a0e9f1d4c4ee1c73e99576e62cb01'}
manifest={'issue':15,'purpose':'fixed-top60 biological/generative interaction proxy; no tuning','files':{}}
for name,digest in expected.items():
    source=base/('v33/m234' if name.startswith(('m2_','m3_')) else 'v35')/name
    assert hashlib.file_digest(source.open('rb'),'sha256').hexdigest()==digest,name
    shutil.copyfile(source,destination/name)
    manifest['files'][name]={'sha256':digest,'bytes':source.stat().st_size}
(destination/'interaction_manifest.json').write_text(json.dumps(manifest,indent=2))
(destination/'dataset-metadata.json').write_text(json.dumps({
    'id':'develuse/casmi26-bio-ice-interaction-inputs-20261201',
    'title':'CASMI26 private biology ICE inputs 20261201','licenses':[{'name':'other'}]},indent=2))
print(json.dumps(manifest,indent=2))
