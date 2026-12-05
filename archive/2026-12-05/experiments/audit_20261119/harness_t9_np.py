"""Runner for T9 phase 2: NP protocol groups (harness_v4.build_groups_np) through harness_t9 (expansion + novel condition)."""
import sys
import harness_t9 as H
from harness_v4 import build_groups_np

if __name__ == '__main__':
    H.PROTOCOL = build_groups_np
    sys.exit(H.main())
