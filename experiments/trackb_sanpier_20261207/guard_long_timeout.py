"""Transport-only wrapper (Claude 07-12, used for the TB-base v2 dry-run 22:19 UTC and live run 22:39 UTC; bus #2036, AUDIT 07-12).
Runs the canonical tools/colab_guard.py UNCHANGED (asserted to be the main copy, sha256 0d7ce961...), with only the Colab client's
quiet timeout raised from 900 s to 2700 s. Reason: the guard's full kernel-output download for a Track B kernel takes ~19 min, so the
client gave up at 900 s while the VM continued. Bundle, guard modules, checks and arguments are unchanged.
Usage (from the Claude worktree root): python3 experiments/trackb_sanpier_20261207/guard_long_timeout.py -- <submit_own.py args>"""
import hashlib, sys
from pathlib import Path
P = Path(__file__).resolve().parents[2] / 'tools' / 'colab_guard.py'
assert hashlib.sha256(P.read_bytes()).hexdigest().startswith('0d7ce96171ab261f'), 'colab_guard.py is not the canonical main copy'
sys.path.insert(0, str(P.parent))
import colab_guard as cg   # noqa: E402
_orig = cg.colab


def colab(*args, timeout=900):
    args = list(args)
    if args[:1] == ['exec'] and '--timeout' in args:
        i = args.index('--timeout'); args[i + 1] = str(max(int(args[i + 1]), 2700))
    return _orig(*args, timeout=max(timeout, 3600))


cg.colab = colab
rest = sys.argv[1:]; rest = rest[1:] if rest[:1] == ['--'] else rest
sys.exit(cg.run(rest))
