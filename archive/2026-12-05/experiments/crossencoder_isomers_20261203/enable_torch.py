"""Remote-only: expose an explicit torch dependency allowlist to isolated venv."""
import argparse
from pathlib import Path
import site
import subprocess

parser=argparse.ArgumentParser(); parser.add_argument('--env',default='/content/xce/env')
args=parser.parse_args(); env=Path(args.env)
dest=Path(subprocess.check_output([str(env/'bin/python'),'-c','import site; print(site.getsitepackages()[0])'],text=True).strip())
names=['torch','torchgen','functorch','triton','nvidia','cuda','typing_extensions','filelock',
       'sympy','networkx','jinja2','markupsafe','mpmath','fsspec','optree','typing_inspection',
       'packaging','setuptools','_distutils_hack']
for source in map(Path,site.getsitepackages()):
    for name in names:
        for pattern in (name,name+'.py',name+'-*.dist-info',name.replace('_','-')+'-*.dist-info'):
            for entry in source.glob(pattern):
                target=dest/entry.name
                if not target.exists(): target.symlink_to(entry,target_is_directory=entry.is_dir())
subprocess.run([str(env/'bin/python'),'-c',
    'import importlib.util; assert importlib.util.find_spec("pandas") is None; import torch; print(torch.__version__,torch.cuda.is_available())'],check=True)
