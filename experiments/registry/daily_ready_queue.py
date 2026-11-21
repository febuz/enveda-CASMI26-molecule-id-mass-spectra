"""Submit only prevalidated, own-asset CASMI26 kernels from a local ready queue.

This is the unattended daily controller.  A candidate must be explicitly put
in ``ready_queue.json`` after preregistration and a Kaggle commit run.  The
underlying ``submit_own.py`` independently checks the commit log, ownership,
output count and the live daily limit.  Empty queue means quota is measured
and recorded but no low-quality filler submission is made.
"""

from __future__ import annotations

import datetime as dt
import fcntl
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from .daily_submission_slots import ROOT, snapshot


QUEUE = Path(__file__).with_name("ready_queue.json")
LOCK = Path(__file__).with_name(".daily_ready_queue.lock")
DEADLINE = dt.datetime(2026, 12, 14, 23, 59, tzinfo=dt.timezone.utc)


def main() -> None:
    now = dt.datetime.now(dt.timezone.utc)
    if now > DEADLINE:
        print(json.dumps({"status": "closed", "utc": now.isoformat()}))
        return
    with LOCK.open("a+") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        queue = json.loads(QUEUE.read_text())
        if not isinstance(queue, list):
            raise TypeError("ready_queue.json must contain a list")
        before = snapshot()
        changed = False
        events = []
        for item in queue:
            if item.get("state") != "ready" or before["remaining_today"] <= 0:
                continue
            slug = item["kernel"].split("/")[-1]
            if not item["kernel"].startswith("develuse/"):
                raise ValueError("Only own Kaggle kernels may be queued")
            prereg = ROOT / item["preregistration"]
            if not prereg.is_file():
                raise FileNotFoundError(prereg)
            nb = ROOT / "experiments" / "final_notebook" / "kaggle" / slug / "notebook.ipynb"
            if hashlib.sha256(nb.read_bytes()).hexdigest() != item["notebook_sha256"]:
                raise ValueError(f"Notebook source changed since {slug} was queued")
            if any(str(row.get("description", "")).startswith(item["label"] + ":")
                   for row in before["submissions_today"]):
                item["state"] = "already_submitted_today"
                changed = True
                continue
            command = [sys.executable, str(ROOT / "experiments" / "final_notebook" / "submit_own.py"),
                       "--kernel", item["kernel"], "--version", str(item["version"]),
                       "--winner", item["winner"], "--window", item["window"],
                       "--authorization", item["authorization"], "--label", item["label"]]
            check = subprocess.run([*command, "--dry-run"], cwd=ROOT, capture_output=True, text=True)
            if check.returncode:
                events.append({"label": item["label"], "result": "gate_failed", "detail": check.stderr[-600:]})
                continue
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
            if result.returncode:
                events.append({"label": item["label"], "result": "submit_failed", "detail": result.stderr[-600:]})
                continue
            item["state"] = "submitted"
            item["submitted_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
            item["submit_stdout_tail"] = result.stdout[-600:]
            changed = True
            events.append({"label": item["label"], "result": "submitted"})
            before = snapshot()
        if changed:
            QUEUE.write_text(json.dumps(queue, indent=2))
        latest = snapshot()
        out = ROOT / "reports" / "official_submission" / "daily_slots"
        out.mkdir(parents=True, exist_ok=True)
        (out / f"{latest['utc_day']}.json").write_text(json.dumps(latest, indent=2))
        (out / "latest.json").write_text(json.dumps(latest, indent=2))
        print(json.dumps({"utc": now.isoformat(), "before": before["used_today"],
                          "remaining": latest["remaining_today"], "events": events}, indent=2))


if __name__ == "__main__":
    main()
