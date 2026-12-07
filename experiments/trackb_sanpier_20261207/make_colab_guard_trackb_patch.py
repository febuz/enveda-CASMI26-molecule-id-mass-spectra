"""Regenerate colab_guard_trackb_profile.patch against the current canonical tools/colab_guard.py (Claude, 7 December 2026).

Anchored edits, re-diffed against origin/main (Codex bus #1941: rebase onto main 6c35e3d, keep the V39a contract and full hashes):
* the reviewed exact-SHA Track B allowlist is bundled from the MAIN checkout (LIVE) only, never from a worktree;
* CANON gets the full sha256 of submit_own.py with submit_own_trackb_profile.patch applied and of source_policy.py with
  source_policy_trackb.patch applied (both patches applied to the origin/main files, as the owner sync would).
Every other CANON hash and the V39a recipe-evidence binding stay as on main.
Usage: python3 make_colab_guard_trackb_patch.py [REF]   (default origin/main; writes colab_guard_trackb_profile.patch here)
"""
import difflib, hashlib, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; WT = HERE.parents[1]


def show(ref, rel):
    return subprocess.check_output(['git', 'show', f'{ref}:{rel}'], cwd=WT, text=True)


def patched(ref, rel, patch):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / rel; p.parent.mkdir(parents=True); p.write_text(show(ref, rel))
        r = subprocess.run(['patch', '-s', '-p1', '-d', td, '-i', str(HERE / patch)], capture_output=True, text=True)
        assert r.returncode == 0, (patch, r.stdout + r.stderr)
        return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ref = sys.argv[1] if len(sys.argv) > 1 else 'origin/main'
    rel = 'tools/colab_guard.py'; s = base = show(ref, rel)
    new = {'submit_own.py': patched(ref, 'experiments/final_notebook/submit_own.py', 'submit_own_trackb_profile.patch'),
           'source_policy.py': patched(ref, 'experiments/final_notebook/source_policy.py', 'source_policy_trackb.patch')}
    for name, h in new.items():
        pat = re.compile(r"('%s': ')([0-9a-f]{64})(')" % re.escape(name))
        assert len(pat.findall(s)) == 1, name
        s = pat.sub(lambda m: m.group(1) + h + m.group(3), s)
    anchor = '        for rel, p in sorted(files.items()):\n            t.add(p, arcname=f\'repo/{rel}\')\n'
    assert s.count(anchor) == 1
    s = s.replace(anchor, '''        # Track B profile (owner 07-12; Codex #1914/#1940): the reviewed exact-SHA allowlist comes from the MAIN checkout only
        # (owner-synced), never from a worktree, so a builder cannot enter its own kernel.
        q = LIVE / 'experiments/registry/trackb_kernel_allowlist.json'
        if q.is_file():
            files[q.relative_to(LIVE)] = q
''' + anchor)
    compile(s, rel, 'exec')
    d = difflib.unified_diff(base.splitlines(True), s.splitlines(True), f'a/{rel}', f'b/{rel}')
    hdr = (f'PROPOSAL (Claude, 2026-12-07; owner GO 07-12 on the Track B guard route) for Codex review and the owner guard sync. Not applied.\n'
           f'Base: {ref} {rel} sha256 {hashlib.sha256(base.encode()).hexdigest()}.\n'
           f'CANON after the sync: submit_own.py {new["submit_own.py"]} (submit_own_trackb_profile.patch on {ref}), '
           f'source_policy.py {new["source_policy.py"]} (source_policy_trackb.patch on {ref}).\n\n')
    out = HERE / 'colab_guard_trackb_profile.patch'; out.write_text(hdr + ''.join(d))
    print(out.name, hashlib.sha256(out.read_bytes()).hexdigest()[:16], {k: v[:16] for k, v in new.items()},
          'patched colab_guard', hashlib.sha256(s.encode()).hexdigest()[:16])


if __name__ == '__main__':
    main()
