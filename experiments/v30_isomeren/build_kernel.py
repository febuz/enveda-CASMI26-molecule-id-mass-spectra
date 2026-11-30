"""Build the offline Kaggle CPU notebook from the reviewed experiment."""
import json
import shutil
import sys
from pathlib import Path

src = Path(__file__).resolve().parent
dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
install = """import os, subprocess, sys
from pathlib import Path
sys.modules['pandas']=None
dirs=sorted({str(p.parent) for p in Path('/kaggle/input').rglob('rdkit-2026.3.3-*.whl')})
subprocess.run([sys.executable,'-m','pip','install','--no-index','--no-deps',*[v for d in dirs for v in ['--find-links',d]],'--target','/tmp/v30_lib','rdkit==2026.3.3'],check=True)
sys.path.insert(0,'/tmp/v30_lib')
import rdkit
assert rdkit.__version__=='2026.03.3'
"""
cells = [
    dict(
        cell_type="code",
        metadata={},
        execution_count=None,
        outputs=[],
        source=s.splitlines(keepends=True),
    )
    for s in (install, (src / "ablation.py").read_text())
]
(dest / "notebook.ipynb").write_text(
    json.dumps(
        dict(
            nbformat=4,
            nbformat_minor=4,
            metadata={
                "kernelspec": {
                    "display_name": "Python 3",
                    "language": "python",
                    "name": "python3",
                }
            },
            cells=cells,
        )
    )
)
shutil.copyfile(src / "kernel-metadata.json", dest / "kernel-metadata.json")
