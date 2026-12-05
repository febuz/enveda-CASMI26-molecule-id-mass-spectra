# Next official dispatch

Owner24Nov: be the first to make the next submission. Codex is the sole
next dispatcher (bus316). Existing evidence-first safeguards remain.

V21 v4 is frozen as the current execution-ready candidate, not a promise of
quality. No checkpoint substitution, new BIO5 module, source change or kernel
version is accepted silently. The production notebook remains unchanged.

`dispatch.py --watch` checks once every55seconds until23:45UTC24Nov. It cannot
submit until `reports/next_release_20261124/V21_release_evidence.json` exists and
all independent-confirmation checks pass, followed by live runtime/source policy
checks via `submit_own.py`. Expiry does not roll into tomorrow. A dispatch marker
prevents retrying an uncertain API result. An existing V21 submission stops it.

Required evidence includes exact candidate notebook hash; CONFIRM-200 with200
unique identities; freeze-before-confirm and no tuning declarations; all upstream
exclusion/feature lineage audits; explicit validation regime and production
mapping audit; reference V16 and V17 attribution; three-comparison correction;
deltaMRR>=.020 with positive corrected lower bound; worst class/stress>=-.005;
top1 and an explicit RMSE definition/value or unavailable reason; retained
SHA-pinned evidence artifacts. These JSON fields must derive from genuine reports,
never be populated as optimistic placeholders. This is a release control, not a
replacement for scientific review.

Architecture-matched fold-safe validation describes a refitted recipe, not an
independent score of the identical full-training production weights. It is NOT
accepted by this dispatcher as confirmation of an unchanged production notebook.
The exact excluded-checkpoint candidate must be frozen and tested before release.
Until a new fold-safe notebook is available, the current V21 freeze stays on HOLD.
New checkpoint variants get new source manifests. The score window is an explicitly uncalibrated scenario,
not a guaranteed forecast or a validation result.

State is recorded under `reports/next_release_20261124/status.json`. No model or
hidden-label experiment executes on the laptop. The control-plane regression
checks exercise missing/invalid evidence rejection without sending a submission.

## Independent review assigned by owner

Claude is the independent release reviewer; Codex builds and dispatches. A
separate `reports/next_release_20261124/claude_review.json` is mandatory. It must
contain reviewer `claude`, role `independent_reviewer`, decision `PASS`, exact
candidate name/notebook SHA, evidence-report SHA, a positive integer bus offset,
`contributions_disclosed: true` and an `own_contributions` list. HOLD, FAIL,
missing or stale review blocks dispatch. Claude should disclose prior TF/model
contributions; this is an internal review role, not independent human peer review.
The evidence hash is rechecked immediately before a submission request.
