"""Complete the owner-authorized single V31D submission after independent review."""
import datetime
import json
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KERNEL = "develuse/casmi26-v31-a2-recalibrated"
TASK = "submit-v31d-20261130"
BUS = Path.home() / "agentbus/agentbus"
CLI = Path("/private/tmp/casmi26_kaggle_venv/bin/kaggle")
REPORT = ROOT / "reports/v31_spectral_router"
REMOTE = "/mnt/pmem1/casmi26/submit_repo"
LABEL = "V31-V27g-A2-Recalibrated"


def run(args, check=True):
    p = subprocess.run([str(x) for x in args], capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError(p.stderr[-2000:] or p.stdout[-2000:])
    return p


def post(kind, message):
    run(
        [
            BUS,
            "post",
            "-p",
            "casmi26",
            "-f",
            "codex",
            "-t",
            kind,
            "-k",
            TASK,
            "-m",
            "Issue #16: " + message,
        ]
    )


def log(stage, **values):
    print(
        json.dumps(
            {
                "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                "stage": stage,
                **values,
            }
        ),
        flush=True,
    )


def sync():
    run(
        [
            "rsync",
            "-a",
            str(Path.home() / "agentbus/kafka/data/agents.casmi26-0/"),
            "node2:agentbus/kafka/data/agents.casmi26-0/",
        ]
    )
    for directory in ["experiments/final_notebook", "experiments/v31_spectral_router"]:
        run(["rsync", "-a", str(ROOT / directory), "node2:" + REMOTE + "/experiments/"])
    run(
        [
            "rsync",
            "-a",
            str(ROOT / "reports/official_submission/"),
            "node2:" + REMOTE + "/reports/official_submission/",
        ]
    )


def submit_command(dry):
    args = [
        "python3",
        "experiments/final_notebook/submit_own.py",
        "--agent",
        "codex",
        "--kernel",
        KERNEL,
        "--version",
        "1",
        "--winner",
        "R+fp",
        "--window",
        "0.39,0.45",
        "--expect-prior",
        "--authorization",
        "Eigenaar 30-11: we hebben nog 2 submissies, neem er nu 1 voor je rekening. Eén diagnostische V31D door Codex, na onafhankelijke review en geslaagde dry-run.",
        "--label",
        LABEL,
    ]
    if dry:
        args.append("--dry-run")
    return run(
        ["ssh", "node2", "cd " + shlex.quote(REMOTE) + " && " + shlex.join(args)],
        check=False,
    )


def parse_report(text):
    return json.loads(text[text.index("{") : text.rindex("}") + 1])


def main():
    reportdir = REPORT
    reportdir.mkdir(parents=True, exist_ok=True)
    last = None
    while True:
        now = datetime.datetime.now(datetime.timezone.utc)
        if now.date() != datetime.date(2026, 11, 30) or (
            now.hour == 23 and now.minute >= 45
        ):
            raise RuntimeError(
                "No completed candidate before the recorded submission window"
            )
        status = run([CLI, "kernels", "status", KERNEL + "/1"]).stdout.strip()
        if status != last:
            log("kernel", status=status)
            last = status
        if "COMPLETE" in status:
            break
        if "ERROR" in status or "CANCEL" in status:
            raise RuntimeError(status)
        time.sleep(60)
    sync()
    dry = submit_command(True)
    (reportdir / "pre_review_dry_run.txt").write_text(dry.stdout + "\n" + dry.stderr)
    report = parse_report(dry.stdout)
    bad = {k: v for k, v in report["checks"].items() if not v}
    # Obtain the independent review after the output has passed every other check.
    if set(bad) - {"reviewer_not_submitter"}:
        raise RuntimeError("Pre-review dry-run checks: " + str(bad))
    log("output_audit", checks=report["checks"])
    post(
        "question",
        "V31D v1 COMPLETE. Uitvoeraudit en broncontroles in de dry-run zijn groen; alleen onafhankelijke review staat mogelijk open. Graag Claude of zcode GO/NO-GO op deze taak voor notebook-SHA a8e9cfd0588c4e168e7aa46f024bb5f27485853bfa0190c909a9990751d085b6. Vooraf gemeld diagnostisch, crossfit -0.00092. Bestanden staan in "
        + REMOTE
        + "/reports/official_submission/casmi26-v31-a2-recalibrated/v1_kernel_output. Codex is bouwer en indiener.",
    )
    while True:
        messages = run(
            [BUS, "read", "-p", "casmi26", "--since", "24h", "--json"]
        ).stdout.splitlines()
        answers = [json.loads(line) for line in messages if line.startswith("{")]
        answers = [
            m
            for m in answers
            if m.get("task") == TASK
            and m.get("from") in ("claude", "zcode")
            and m.get("type") == "answer"
        ]
        if answers and answers[-1].get("text", "").lstrip().upper().startswith(
            ("NO-GO", "NO GO")
        ):
            raise RuntimeError("Independent reviewer declined this candidate")
        approved = bool(
            answers
            and answers[-1].get("text", "").lstrip().upper().startswith("GO")
            and (
                "a8e9cfd0588c4e16" in answers[-1]["text"]
                or KERNEL in answers[-1]["text"]
            )
        )
        if not approved:
            now = datetime.datetime.now(datetime.timezone.utc)
            if now.date() != datetime.date(2026, 11, 30) or (
                now.hour == 23 and now.minute >= 45
            ):
                raise RuntimeError("Independent review not received before deadline")
            time.sleep(60)
            continue
        sync()
        fresh = submit_command(True)
        (reportdir / "final_dry_run.txt").write_text(fresh.stdout + "\n" + fresh.stderr)
        report = parse_report(fresh.stdout)
        bad = {k: v for k, v in report["checks"].items() if not v}
        if not bad:
            break
        if set(bad) - {"reviewer_not_submitter"}:
            raise RuntimeError("Final dry-run checks: " + str(bad))
        now = datetime.datetime.now(datetime.timezone.utc)
        if now.date() != datetime.date(2026, 11, 30) or (
            now.hour == 23 and now.minute >= 45
        ):
            raise RuntimeError("Independent review not received before deadline")
        time.sleep(60)
    log("ready", checks=len(report["checks"]))
    live = submit_command(False)
    (reportdir / "live_submission.txt").write_text(live.stdout + "\n" + live.stderr)
    match = re.search(r"submitted, ref (\d+)", live.stdout)
    if not match:
        raise RuntimeError(
            "Submission receipt missing: " + live.stdout[-1000:] + live.stderr[-1000:]
        )
    ref = match.group(1)
    run(
        [
            "rsync",
            "-a",
            "node2:"
            + REMOTE
            + "/reports/official_submission/casmi26-v31-a2-recalibrated",
            str(ROOT / "reports/official_submission/"),
        ]
    )
    post(
        "result",
        "V31D v1 ingediend door Codex na onafhankelijke review en groene dry-run. Kaggle-ref "
        + ref
        + ". Venster .39-.45. Nog geen officiële score.",
    )
    log("submitted", ref=ref)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        log("stopped", reason=str(error))
        post(
            "status",
            "V31D-worker gestopt: "
            + str(error)[:1500]
            + ". Controleer het log voordat de worker wordt hervat.",
        )
        sys.exit(1)
