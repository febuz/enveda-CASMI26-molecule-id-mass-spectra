"""Run the CANONICAL submission guard on a Colab CPU VM while node2 is off (Claude 03-12; owner decision 03-12: "Guard naar Colab-VM").

The reviewed canonical guard and helper are integrated in Git. The complete MODULES set, including the V39a recipe guard, is read from the
main checkout, hash-checked, and run on the VM with the current release inputs:
  ROOT/experiments/**/{kernel-metadata.json, build_manifest.json, source_registry.json, notebook.ipynb}   (builder + frozen registry)
  ROOT/reports/official_submission/**/*.json and ROOT/reports/**/*review*.json                           (dedup + reviewer separation)
  ~/agentbus/kafka/data/agents.casmi26-0/*.log                                                             (claims, objections)
  Kaggle token (owner exception for the Colab VM; uploaded 0600, never printed), RDKit 2026.03.3.
Bus logs and receipts are re-uploaded on every run, so the claim age and dedup see the current state.

Usage:
  python tools/colab_guard.py up                                  # create the VM session and install the pinned tools
  python tools/colab_guard.py run -- <submit_own.py args>         # e.g. -- --agent claude --kernel develuse/x --version 1 ... --dry-run
  python tools/colab_guard.py down                                # stop the VM session
"""
from __future__ import annotations
import hashlib, io, json, os, subprocess, sys, tarfile, tempfile, time
from pathlib import Path

LIVE = Path.home() / 'Kaggle/CASMI/CASMI2026'                 # main checkout: canonical guard files, gemini/Codex build dirs, receipts
WT = Path(__file__).resolve().parents[1]                   # this worktree: Claude's build dirs and receipts
BUS = Path.home() / 'agentbus/kafka/data/agents.casmi26-0'
TOKEN = Path.home() / '.kaggle/access_token'
MODULES = ['submit_own.py', 'submission_guards.py', 'submit_fusion.py', 'source_policy.py', 'submission_policy_snapshot.py', 'v39a_recipe_guard.py']
CANON = {'submit_own.py': '05007226297b23d748e263b70a26257d3fe26e241496530059a0dc81995fe536', 'submission_guards.py': 'c17a5fa495ba18092b3d3f6ed0645dbb79b200824e004e39660719b320c27d4e', 'submit_fusion.py': '95390c102c0b7d863783e7ba8132c22f9adbb84068ef7c99e644589629a79770', 'source_policy.py': '434ec6f91b7ae2affea208eea2c8d832a2ec038b9d5568d31f82ae2307de7066', 'submission_policy_snapshot.py': '60020846cdfbbb9184f1758443362d24750b5fe4c99ff8b0e660db51e3b3da81', 'v39a_recipe_guard.py': '97e158caa332cce332709679ce5242fb99267968c688423dc49ef957d197e4ec'}
BUILD_FILES = {'kernel-metadata.json', 'build_manifest.json', 'source_registry.json', 'notebook.ipynb'}
SESSION = os.environ.get('COLAB_GUARD_SESSION', 'casmi26-guard')
COLAB = [str(Path.home() / '.local/bin/colab'), '--auth=oauth2']
VM_ROOT = '/content/guard_repo'
RECEIPT_HOME = LIVE / 'reports/official_submission'   # where downloaded receipts land (same place node2's rsync put them)


def sh256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def colab(*args, timeout=900):
    r = subprocess.run(COLAB + list(args), capture_output=True, text=True, timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def vm_exec(code: str, timeout_quiet=600, timeout=3600):
    with tempfile.NamedTemporaryFile('w', suffix='.py', delete=False) as f:
        f.write(code); p = f.name
    try:
        return colab('exec', '-s', SESSION, '-f', p, '--timeout', str(timeout_quiet), timeout=timeout)
    finally:
        os.unlink(p)


def check_canonical():
    fn = LIVE / 'experiments/final_notebook'
    for name, pre in CANON.items():
        h = sh256(fn / name)
        if h != pre:
            sys.exit(f'refusing: {name} sha256 {h[:12]} is not the canonical {pre} (HIGH17: never run a different guard)')
    return {n: sh256(fn / n) for n in MODULES}


def bundle() -> bytes:
    mods = check_canonical()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as t:
        for n in MODULES:
            t.add(LIVE / 'experiments/final_notebook' / n, arcname=f'repo/experiments/final_notebook/{n}')
        files = {}
        for base in (LIVE, WT):                            # union of both checkouts; the newer copy wins on a conflict
            for p in (base / 'experiments').rglob('*'):
                if p.is_file() and p.name in BUILD_FILES and 'final_notebook' not in p.parts:
                    rel = p.relative_to(base)
                    if rel not in files or p.stat().st_mtime > files[rel].stat().st_mtime:
                        files[rel] = p
            for p in (base / 'reports').rglob('*.json'):
                rel = p.relative_to(base)
                if ('official_submission' in rel.parts or 'review' in p.name) and (rel not in files or p.stat().st_mtime > files[rel].stat().st_mtime):
                    files[rel] = p
        for base in (LIVE, WT):   # the reviewed third-party allowlist read by the allowlist guard (owner 03-12); the newer copy wins
            q = base / 'experiments/registry/third_party_allowlist.json'
            rel = q.relative_to(base)
            if q.is_file() and (rel not in files or q.stat().st_mtime > files[rel].stat().st_mtime):
                files[rel] = q
        # Bind V39a evidence to the chosen build directory; never mix a
        # contract with independently newer files from a different checkout.
        for rel, manifest in list(files.items()):
            if manifest.name != 'build_manifest.json':
                continue
            data = json.loads(manifest.read_text())
            if 'feature_recipe_contract' not in data:
                continue
            folder = manifest.parent.resolve()
            def include(descriptor):
                path = (folder / descriptor['path']).resolve()
                if not path.is_relative_to(folder):
                    raise ValueError('recipe evidence escapes candidate directory')
                if sh256(path) != descriptor['sha256']:
                    raise ValueError('recipe evidence hash mismatch: ' + path.name)
                target = rel.parent / path.relative_to(folder)
                files[target] = path
                return json.loads(path.read_text())
            contract = include(data['feature_recipe_contract'])
            for name in BUILD_FILES:
                path = folder / name
                if path.is_file():
                    files[rel.parent / name] = path
            metadata = json.loads((folder / 'kernel-metadata.json').read_text())
            code = (folder / metadata['code_file']).resolve()
            if not code.is_relative_to(folder) or sh256(code) != data.get('notebook_sha256'):
                raise ValueError('candidate code differs from frozen build')
            files[rel.parent / code.relative_to(folder)] = code
            for key in ('feature_parity', 'decision_evidence', 'parent_stage_evidence'):
                if key in contract:
                    include(contract[key])
        # Track B profile (owner 07-12; Codex #1914/#1940): the reviewed exact-SHA allowlist comes from the MAIN checkout only
        # (owner-synced), never from a worktree, so a builder cannot enter its own kernel.
        q = LIVE / 'experiments/registry/trackb_kernel_allowlist.json'
        if q.is_file():
            files[q.relative_to(LIVE)] = q
        for rel, p in sorted(files.items()):
            t.add(p, arcname=f'repo/{rel}')
        for p in sorted(BUS.glob('*.log')):
            t.add(p, arcname=f'bus/{p.name}')
        meta = json.dumps({'modules_sha256': mods, 'n_files': len(files), 'bus_logs': [p.name for p in BUS.glob('*.log')],
                           'built_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}, indent=1).encode()
        ti = tarfile.TarInfo('repo/GUARD_BUNDLE.json'); ti.size = len(meta); t.addfile(ti, io.BytesIO(meta))
    return buf.getvalue()


def up():
    rc, out = colab('new', '-s', SESSION, timeout=900)
    print(out[-400:]); assert rc == 0, 'no Colab VM'
    rc, out = colab('upload', '-s', SESSION, str(TOKEN), '/content/kaggle_access_token', timeout=300); assert rc == 0, out[-300:]
    rc, out = vm_exec(r'''
import os, subprocess, sys
os.makedirs('/root/.kaggle', exist_ok=True); os.replace('/content/kaggle_access_token', '/root/.kaggle/access_token'); os.chmod('/root/.kaggle/access_token', 0o600)
r = subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'rdkit==2026.3.3', 'kaggle==2.2.5', 'polars', 'pyarrow'], capture_output=True, text=True)
print('pip rc', r.returncode, r.stderr[-400:])
import importlib; import rdkit; print('rdkit', rdkit.__version__)
import kaggle; print('kaggle', getattr(kaggle, '__version__', '?'))
''', timeout_quiet=900)
    print(out[-800:])


def run(args):
    data = bundle(); local = Path(tempfile.mkdtemp()) / 'guard_bundle.tgz'; local.write_bytes(data)
    print(json.dumps({'bundle_bytes': len(data), 'bundle_sha256': hashlib.sha256(data).hexdigest()[:16]}))
    rc, out = colab('upload', '-s', SESSION, str(local), '/content/guard_bundle.tgz', timeout=600); assert rc == 0, out[-300:]
    argv = json.dumps(args)
    rc, out = vm_exec(f'''
import os, subprocess, sys, tarfile, shutil, json, hashlib
shutil.rmtree('/content/guard_repo', ignore_errors=True); shutil.rmtree('/content/guard_x', ignore_errors=True)
with tarfile.open('/content/guard_bundle.tgz') as t: t.extractall('/content/guard_x', filter='data')
shutil.move('/content/guard_x/repo', '{VM_ROOT}')
bus = '/root/agentbus/kafka/data/agents.casmi26-0'; shutil.rmtree(bus, ignore_errors=True); os.makedirs(bus)
for f in os.listdir('/content/guard_x/bus'): shutil.copy('/content/guard_x/bus/' + f, bus)
for n, pre in {json.dumps(CANON)}.items():
    h = hashlib.sha256(open('{VM_ROOT}/experiments/final_notebook/' + n, 'rb').read()).hexdigest(); assert h.startswith(pre), (n, h)
env = dict(os.environ); env['KAGGLE_API_TOKEN'] = open('/root/.kaggle/access_token').read().strip()
r = subprocess.run([sys.executable, 'experiments/final_notebook/submit_own.py'] + {argv}, cwd='{VM_ROOT}', env=env, capture_output=True, text=True)
o = r.stdout
try:
    j = json.loads(o[o.find('{{'):o.rfind('}}') + 1]); c = j.get('checks', {{}})
    print('CHECKS', len(c), 'FAILED', json.dumps({{k: v for k, v in c.items() if not v}}))
    print('DETAILS', json.dumps({{k: j.get('contingency_details', {{}}).get(k) for k in ('duplicate', 'builder', 'reviewer', 'bus_claim')}})[:1500])
except Exception as e:
    print('no json', e)
print(o[-1200:]); print(r.stderr[-2000:]); print('GUARD_RC', r.returncode)
''', timeout_quiet=900)
    print(out)
    kernel = args[args.index('--kernel') + 1] if '--kernel' in args else None
    if kernel and '--dry-run' not in args:
        slug = kernel.split('/')[-1]
        rc2, out2 = vm_exec(f"import tarfile; t=tarfile.open('/content/receipt.tgz','w:gz'); t.add('{VM_ROOT}/reports/official_submission/{slug}', arcname='{slug}'); t.close(); print('ok')")
        dest = Path(tempfile.mkdtemp()) / 'receipt.tgz'
        rc3, out3 = colab('download', '-s', SESSION, '/content/receipt.tgz', str(dest), timeout=300)
        if dest.exists():
            with tarfile.open(dest) as t:
                t.extractall(RECEIPT_HOME, filter='data')
            print('receipt synced to', RECEIPT_HOME / slug)
        else:
            print('receipt download failed:', out3[-300:])
    return 0 if 'GUARD_RC 0' in out else 1


def down():
    rc, out = colab('stop', '-s', SESSION, timeout=300)
    print(out[-300:])


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'up':
        up()
    elif cmd == 'run':
        rest = sys.argv[2:]; rest = rest[1:] if rest[:1] == ['--'] else rest
        sys.exit(run(rest))
    elif cmd == 'down':
        down()
    elif cmd == 'bundle':
        d = bundle(); print(len(d), hashlib.sha256(d).hexdigest()[:16])
    else:
        sys.exit(__doc__)
