"""Create a bounded, pandas-free CPU environment using existing read-only dependencies.

No network installs. Run with the existing provider environment's Python.
No .pth files or global site directories are added to the isolated interpreter.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import venv

ap=argparse.ArgumentParser();ap.add_argument('--env',type=Path,required=True);ap.add_argument('--wheel-root',type=Path,required=True);a=ap.parse_args()
assert str(a.env).startswith('/media/') and str(a.wheel_root).startswith('/media/')
if not a.env.exists():venv.EnvBuilder(with_pip=False,system_site_packages=False).create(a.env)
site=next(a.env.glob('lib/python*/site-packages'));roots=set();linked=[]
modules=['numpy','torch','torchgen','functorch','transformers','huggingface_hub','safetensors','tokenizers','packaging','requests',
         'tqdm','filelock','typing_extensions','fsspec','sympy','networkx','regex','yaml','jinja2',
         'markupsafe','mpmath','charset_normalizer','idna','certifi','urllib3']
for name in modules+['nvidia']:
    spec=importlib.util.find_spec(name)
    if spec is None:
        if name=='nvidia':continue
        raise RuntimeError('Existing dependency missing: '+name)
    source=Path(next(iter(spec.submodule_search_locations))) if spec.submodule_search_locations else Path(spec.origin)
    roots.add(source.parent);target=site/(name if spec.submodule_search_locations else source.name)
    if target.exists():assert target.resolve()==source.resolve()
    else:target.symlink_to(source,target_is_directory=source.is_dir())
    linked.append(name)
for root in roots:
    for source in root.glob('*.dist-info'):
        if 'pandas' in source.name.lower():continue
        target=site/source.name
        if not target.exists():target.symlink_to(source,target_is_directory=True)
for source in [a.wheel_root/'ultrams',next(a.wheel_root.glob('ultrams-*.dist-info'))]:
    target=site/source.name
    if target.exists():assert target.resolve()==source.resolve()
    else:target.symlink_to(source,target_is_directory=True)
report={'system_site_packages':False,'pandas_linked':False,'pth_files_linked':False,'modules':linked,
        'provider_source':str(a.wheel_root),'network_install':False}
(a.env/'bridge_environment.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
