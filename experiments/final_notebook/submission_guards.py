"""Hard submission guardrails for CASMI26 (2 contingencies against duplicate/unauthorized submits).

Contingency 1 (Race prevention & deduplication):
  - Exclusive local file lock (fcntl.flock) around live submission + receipt write.
  - Hard deduplication against local receipts ((kernel, version) or notebook_sha256) and live Kaggle submissions.
  - Mandatory AgentBus claim by the submitting agent >= min_wait_minutes old (default 10 min) with no subsequent block.

Contingency 2 (Own build / edit + role separation):
  - Mandatory --agent <claude|codex|gemini|zcode>.
  - builder == submitter check (from metadata/audit/AgentBus lineage), unless an explicit verified --handoff-offset
    from the builder to --agent for the exact notebook_sha256/slug exists on the bus.
  - reviewer != submitter check: an independent reviewer of the notebook may never submit it.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import fcntl
import hashlib
import json
import re
from typing import Any

VALID_AGENTS = ("claude", "codex", "gemini", "zcode")
DEFAULT_LOCK_PATH = Path.home() / ".casmi26_private" / "submit_own.lock"
DEFAULT_KAFKA_LOG_DIR = Path.home() / "agentbus" / "kafka" / "data" / "agents.casmi26-0"


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@contextmanager
def acquire_submit_lock(lock_path: Path = DEFAULT_LOCK_PATH):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)


def load_bus_messages(kafka_log_dir: Path = DEFAULT_KAFKA_LOG_DIR) -> list[dict[str, Any]]:
    """Read AgentBus JSON messages directly from local Kafka segment logs (fast, no broker socket needed)."""
    if not kafka_log_dir.exists():
        return []
    msgs: list[dict[str, Any]] = []
    dec = json.JSONDecoder()
    for log_file in sorted(kafka_log_dir.glob("*.log")):
        text = log_file.read_bytes().decode("utf-8", errors="ignore")
        i = 0
        while True:
            idx = text.find('{"ts":', i)
            if idx == -1:
                break
            try:
                obj, end = dec.raw_decode(text, idx)
                if isinstance(obj, dict) and "from" in obj and "type" in obj:
                    obj["_offset"] = len(msgs)
                    msgs.append(obj)
                i = end
            except Exception:
                i = idx + 6
    return msgs


def _parse_utc(ts: str) -> datetime | None:
    if not ts:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def _matches_candidate(text: str, slug: str, nb_sha: str, label: str = "") -> bool:
    t = text.lower()
    if nb_sha and len(nb_sha) >= 8 and nb_sha[:8].lower() in t:
        return True
    if slug and slug.lower() in t:
        return True
    if label and len(label) >= 4 and re.search(rf"\b{re.escape(label.lower())}\b", t):
        return True
    return False


def check_no_duplicate(
    *,
    kernel: str,
    version: int,
    nb_sha: str,
    label: str,
    receipts_root: Path,
    live_submissions: list[Any],
) -> tuple[bool, dict[str, Any]]:
    """Fail if (kernel, version), notebook_sha256, or same label today was already submitted."""
    local_hits = []
    if receipts_root.exists():
        for rp in receipts_root.rglob("v*_request_receipt.json"):
            try:
                rec = json.loads(rp.read_text(encoding="utf-8"))
            except Exception:
                continue
            ref = rec.get("submission_ref")
            rec_k = rec.get("kernel")
            rec_v = rec.get("kernel_version")
            rec_sha = rec.get("notebook_sha256") or (rec.get("source_policy_snapshot_comparison") or {}).get("notebook_sha256")
            # A receipt without submission_ref is a reservation or a response that
            # could not be parsed; it still proves a submit attempt for this
            # (kernel, version) and must block (the 2026-11-26 V23a duplicate
            # slipped through while the first receipt lacked a visible ref).
            matched = (rec_k == kernel and rec_v == version) or (nb_sha and rec_sha and rec_sha == nb_sha)
            if matched:
                local_hits.append({"receipt": str(rp), "ref": str(ref), "kernel": rec_k, "version": rec_v, "sha": rec_sha})

    live_hits = []
    label_prefix = f"{label.lower()}:"
    for s in live_submissions:
        desc = (getattr(s, "description", None) or "").strip()
        if desc.lower().startswith(label_prefix):
            live_hits.append({"ref": str(getattr(s, "ref", "")), "date": str(getattr(s, "date", "")), "description": desc[:120]})

    ok = (len(local_hits) == 0) and (len(live_hits) == 0)
    return ok, {"local_receipt_duplicates": local_hits, "live_kaggle_duplicates": live_hits}


def check_bus_claim(
    *,
    agent: str,
    slug: str,
    nb_sha: str,
    label: str,
    bus_messages: list[dict[str, Any]],
    now_utc: datetime,
    min_wait_minutes: float = 10.0,
) -> tuple[bool, dict[str, Any]]:
    """Require an uncontested claim from `agent` for this candidate at least `min_wait_minutes` old."""
    matching_claims = []
    for m in bus_messages:
        if m.get("from") == agent and m.get("type") == "claim":
            blob = f"{m.get('task', '')} {m.get('text', '')}"
            if _matches_candidate(blob, slug, nb_sha, label):
                dt = _parse_utc(str(m.get("ts", "")))
                if dt is not None:
                    age_min = (now_utc - dt).total_seconds() / 60.0
                    matching_claims.append({"offset": m.get("_offset"), "ts": m.get("ts"), "age_minutes": round(age_min, 2)})

    if not matching_claims:
        return False, {"reason": "no_matching_claim_on_agentbus", "agent": agent, "slug": slug, "sha8": nb_sha[:8]}

    latest_claim = matching_claims[-1]
    claim_offset = int(latest_claim["offset"])

    # Check for subsequent block/objection/FAIL/STOP/HOLD on the same candidate after the claim
    objections = []
    block_pat = re.compile(r"\b(stopmelding|bezwaar|block|fail|hold|niet indienen|dubbele inzending)\b", re.IGNORECASE)
    for m in bus_messages[claim_offset + 1 :]:
        if m.get("from") == agent:
            continue
        blob = f"{m.get('task', '')} {m.get('text', '')}"
        if _matches_candidate(blob, slug, nb_sha, label) and block_pat.search(m.get("text", "")):
            objections.append({"offset": m.get("_offset"), "from": m.get("from"), "type": m.get("type"), "snippet": m.get("text", "")[:140]})

    wait_ok = latest_claim["age_minutes"] >= min_wait_minutes
    ok = wait_ok and (len(objections) == 0)
    return ok, {
        "latest_claim": latest_claim,
        "min_wait_minutes": min_wait_minutes,
        "wait_satisfied": wait_ok,
        "objections_after_claim": objections,
    }


def detect_builder_agent(
    *,
    meta: dict[str, Any],
    slug: str,
    nb_sha: str,
    label: str,
    bus_messages: list[dict[str, Any]],
    audit_files: list[Path] | None = None,
) -> tuple[str | None, str]:
    """Identify the builder agent from explicit metadata, audit receipts, or AgentBus lineage."""
    for key in ("builder_agent", "author_agent", "builder"):
        val = meta.get(key)
        if isinstance(val, str) and val.lower() in VALID_AGENTS:
            return val.lower(), f"kernel-metadata.json:{key}"

    for af in audit_files or []:
        if af.is_file():
            try:
                ad = json.loads(af.read_text(encoding="utf-8"))
                for key in ("builder_agent", "author_agent", "builder", "agent"):
                    val = ad.get(key)
                    if isinstance(val, str) and val.lower() in VALID_AGENTS:
                        return val.lower(), f"{af.name}:{key}"
            except Exception:
                pass

    # Fallback: earliest non-review bus message announcing this exact notebook SHA or slug
    build_types = {"claim", "handoff", "status", "result"}
    for m in bus_messages:
        fr = str(m.get("from", "")).lower()
        if fr not in VALID_AGENTS or m.get("type") not in build_types:
            continue
        blob = f"{m.get('task', '')} {m.get('text', '')}"
        if nb_sha and len(nb_sha) >= 8 and nb_sha[:8].lower() in blob.lower():
            return fr, f"agentbus:#{m.get('_offset')}(sha)"
    for m in bus_messages:
        fr = str(m.get("from", "")).lower()
        if fr not in VALID_AGENTS or m.get("type") not in build_types:
            continue
        blob = f"{m.get('task', '')} {m.get('text', '')}"
        if slug and slug.lower() in blob.lower():
            return fr, f"agentbus:#{m.get('_offset')}(slug)"
    return None, "unknown"


def check_builder_ownership(
    *,
    agent: str,
    builder: str | None,
    builder_source: str,
    handoff_offset: int | None,
    slug: str,
    nb_sha: str,
    label: str,
    bus_messages: list[dict[str, Any]],
) -> tuple[bool, dict[str, Any]]:
    """Contingency 2a: submitter must be the builder (own edit), unless explicit builder handoff on bus."""
    if builder is None:
        return False, {
            "reason": "builder_unknown_require_builder_agent_in_metadata_or_bus",
            "submitter": agent,
            "builder": None,
            "builder_source": builder_source,
        }
    if builder == agent:
        return True, {"submitter": agent, "builder": builder, "builder_source": builder_source, "via_handoff": False}

    if handoff_offset is not None and 0 <= handoff_offset < len(bus_messages):
        hm = bus_messages[handoff_offset]
        h_from = str(hm.get("from", "")).lower()
        h_text = f"{hm.get('task', '')} {hm.get('text', '')}"
        if (
            h_from == builder
            and hm.get("type") == "handoff"
            and agent.lower() in h_text.lower()
            and _matches_candidate(h_text, slug, nb_sha, label)
        ):
            return True, {
                "submitter": agent,
                "builder": builder,
                "builder_source": builder_source,
                "via_handoff": True,
                "handoff_offset": handoff_offset,
            }

    return False, {
        "reason": "builder_mismatch_no_valid_handoff",
        "submitter": agent,
        "builder": builder,
        "builder_source": builder_source,
        "handoff_offset": handoff_offset,
    }


def check_reviewer_separation(
    *,
    agent: str,
    builder: str | None,
    slug: str,
    nb_sha: str,
    label: str,
    bus_messages: list[dict[str, Any]],
    reports_root: Path,
) -> tuple[bool, dict[str, Any]]:
    """Contingency 2b: an independent reviewer of a candidate may never submit it."""
    review_pat = re.compile(r"\b(review|oordeel|pass|hold|fail)\b", re.IGNORECASE)
    # Builder exemption (proposal 05-12, Claude): the builder answering reviewer questions about its own candidate is not
    # an independent reviewer of it. Contingency 2b separates independent reviewers from submitters; the builder/submitter
    # identity is enforced separately by check_builder_ownership. The reports scan below is unchanged.
    is_builder = bool(builder) and str(builder).lower() == str(agent).lower()
    for m in bus_messages:
        if not is_builder and str(m.get("from", "")).lower() == agent and m.get("type") == "answer":
            blob = f"{m.get('task', '')} {m.get('text', '')}"
            if _matches_candidate(blob, slug, nb_sha, label) and review_pat.search(m.get("text", "")):
                return False, {
                    "reason": "reviewer_cannot_submit_reviewed_notebook",
                    "submitter": agent,
                    "reviewer_evidence": f"agentbus:#{m.get('_offset')}",
                }

    if reports_root.exists() and nb_sha:
        for rp in reports_root.rglob("*review*.json"):
            try:
                rd = json.loads(rp.read_text(encoding="utf-8"))
            except Exception:
                continue
            raw_s = json.dumps(rd).lower()
            if nb_sha[:8].lower() in raw_s and str(rd.get("reviewer", "")).lower() == agent:
                return False, {
                    "reason": "reviewer_cannot_submit_reviewed_notebook",
                    "submitter": agent,
                    "reviewer_evidence": str(rp),
                }

    return True, {"submitter": agent, "reviewer_conflict": None}


def estimate_rerun_from_commit(
    done_report: dict[str, Any],
    *,
    soft_budget_s: float = 27000.0,
    hard_limit_s: float = 32400.0,
    startup_overhead_s: float = 55.0,
) -> dict[str, Any]:
    """Estimate hidden-test competition rerun duration directly from the kernel's own commit log.

    Note: Kaggle Code Competitions enforce 9h wall-clock (32,400 s) PER submission (CPU OR GPU, not 18h combined).
    """
    t_s = float(done_report.get("t") or done_report.get("elapsed_s") or 0.0)
    mols = int(done_report.get("molecules") or 400)
    gpu = bool(done_report.get("gpu"))
    if t_s <= 0 or mols <= 0:
        return {"available": False, "reason": "missing_commit_timing_in_done_report"}
    degraded = int(done_report.get("degraded") or 0)
    full_limit = int(done_report.get("full_limit") or 0)
    if degraded > 0 or full_limit > 0:
        return {
            "available": False,
            "reason": "partial_or_fallback_commit_cannot_estimate_full_rerun_runtime",
            "commit_seconds": round(t_s, 1),
            "commit_molecules": mols,
            "fully_ranked_molecules": max(mols - degraded, 0),
            "degraded_molecules": degraded,
            "full_limit": full_limit,
        }
    s_per_mol = max((t_s - min(startup_overhead_s, t_s * 0.25)) / mols, 0.1)
    max_full_7p5h = int((soft_budget_s - startup_overhead_s) / s_per_mol)
    max_hard_9h = int((hard_limit_s - startup_overhead_s) / s_per_mol)
    projections = {}
    for n_hid in (400, 600, 800, 1000, 1200, 1500):
        est_s = startup_overhead_s + n_hid * s_per_mol
        projections[str(n_hid)] = {
            "est_hours": round(est_s / 3600.0, 2),
            "within_7p5h_full": est_s <= soft_budget_s,
            "within_9h_hard": est_s <= hard_limit_s,
        }
    return {
        "available": True,
        "accelerator": "GPU (9h wall-clock limit)" if gpu else "CPU (9h wall-clock limit)",
        "commit_seconds": round(t_s, 1),
        "commit_hours": round(t_s / 3600.0, 2),
        "commit_molecules": mols,
        "est_s_per_mol": round(s_per_mol, 2),
        "max_full_molecules_before_7p5h_budget": max_full_7p5h,
        "max_molecules_before_9h_hard_limit": max_hard_9h,
        "tail_fallback_risk_at_1000_mols": max_full_7p5h < 1000,
        "projections": projections,
    }

