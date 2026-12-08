"""Safe E5 regeneration entry point (#134, reviewed by Codex).

Historical preparation manifest 7940003d describes an older sidecar-admitting
recipe. New runs delegate to the canonical quarantined implementation, which
nulls unverified CAS9 scores and rejects unsafe cached parts/ranker schemas.
This deliberately does not promise byte-identical historical dataset rebuilds.
"""
from pathlib import Path
import runpy

CANONICAL = Path(__file__).resolve().parents[2] / "joint_matrix_20261206" / "prepare_e5_full.py"
if __name__ == "__main__":
    runpy.run_path(str(CANONICAL), run_name="__main__")
else:
    globals().update({name: value for name, value in runpy.run_path(str(CANONICAL)).items()
                      if not name.startswith("__")})
