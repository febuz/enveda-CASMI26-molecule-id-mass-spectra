"""Read the official CASMI26 daily submission limit and write a shared UTC ledger.

Read-only with respect to Kaggle: this command never submits a notebook.  All
submission owners must recheck the live limit immediately before their own
prevalidated, provenance-cleared submission.  The ledger is operational
coordination, not a score or approval record.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
COMP = "enveda-CASMI26-molecule-id-mass-spectra"
OUT = ROOT / "reports" / "official_submission" / "daily_slots"


def kaggle(*args: str) -> str:
    result = subprocess.run(
        [sys.executable, "-m", "kaggle", *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def snapshot() -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    limits = kaggle("competitions", "submission-limits", "-c", COMP)
    fields = {}
    for label, key in (("Submissions today", "used_today"),
                       ("Lifetime submissions", "lifetime"),
                       ("Remaining today", "remaining_today")):
        match = re.search(rf"^{re.escape(label)}:\s*(\d+)\s*$", limits, re.M)
        if match is None:
            raise ValueError(f"Kaggle quota response lacks {label!r}")
        fields[key] = int(match.group(1))
    raw = json.loads(kaggle("competitions", "submissions", "-c", COMP,
                            "--format", "json", "--page-size", "100"))
    if isinstance(raw, dict):
        raw = raw.get("submissions", [])
    today = []
    for row in raw:
        stamp = row.get("date")
        if not stamp:
            continue
        submitted = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if submitted.tzinfo is None:
            submitted = submitted.replace(tzinfo=dt.timezone.utc)
        if submitted.astimezone(dt.timezone.utc).date() == now.date():
            today.append({
                "ref": row.get("ref"),
                "submitted_utc": submitted.astimezone(dt.timezone.utc).isoformat(),
                "description": row.get("description"),
                "status": row.get("status"),
                "public_score": row.get("publicScore"),
                "error_description": row.get("errorDescription"),
            })
    if len(today) != fields["used_today"]:
        raise RuntimeError("Quota count and submission-list count disagree; do not rely on this snapshot")
    return {
        "captured_utc": now.isoformat(),
        "utc_day": now.date().isoformat(),
        "competition": COMP,
        "source": "Kaggle CLI submission-limits and submissions API",
        **fields,
        "submissions_today": today,
        "rule": "Recheck live quota and candidate gates immediately before each submission.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Write dated and latest JSON ledgers")
    args = parser.parse_args()
    record = snapshot()
    if args.write:
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{record['utc_day']}.json").write_text(json.dumps(record, indent=2))
        (OUT / "latest.json").write_text(json.dumps(record, indent=2))
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
