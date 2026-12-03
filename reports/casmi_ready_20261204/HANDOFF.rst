V39j version 2: complete evidence for the 4 December slots
======================================================

Exact live notebook: develuse/casmi26-v39j-v33a-vt-frozen-sources/2,
source SHA25641f673667ca6c1f64d0f9d81c36e06665efc6e886c57716a05440daa9c54c533.
Source PR51. Code owner/builder/possible submitter: Codex. Gemini’s unsubmitted
V39i recipe is credited. No submission-ownership delegation or independent GO.

Actual Kaggle CPU execution:89.04 minutes;400 IDs,25 unique metric keys each,
zero degraded/full-limit paths, no pandas. Actual CSV hash e5ecdccc equals the
expected parent CSV. Known-example parity is verified outside inference only;
the entire inference cell equals the parent and recomputes on hidden inputs.
Canonical Colab preflight:28/29pass. The only failed check is daily quota.
All raw preflight and source-byte evidence is in this folder.

3 December UTC exhausted5/5 entries. Last entry V39g 59315317 is COMPLETE at 0.381.
Best V33a 59219019 remains 0.385; relative 2% target 0.3927; V40 requires 0.390 and stays
locked. New daily slots open4 December00:00UTC =01:00 CET. A fresh quota check is
required immediately before any live request; another worker may consume slots.

Relevance:15,317 virtual candidates admitted; true-structure recall is unavailable
without hidden labels. Accuracy: no official V39j score or OOF gain; rank1 changes
19/400 vs V33a and5/400 vs V39h are differences, not improvements. Timeliness:
89.04 min CPU commit;1,000 molecules projected 3.69 hours by the guard, not measured.
FP5 scored103 nonlocks and protected297 library locks. External library 307,836 rows
loaded but its rank1overlay fired 0 times on the example. This recipe uses allowed
third-party FP/VT/GNPS/MassBank sources and must not be described as own-only.

The MassBank replacement rebuild script is now bundled under
experiments/last_slot_20261203/audit/rebuild_massbank.py with exact source commit
and SHA. Its synthetic parser/ND-exclusion contracts were tested in PR50. It
supplies a documented replacement method, not proof of byte-identical historical
publisher reconstruction. No full upstream rebuild or full Colab model test is
claimed. Per-file locks cover all 16 active external inputs plus the official wheel.

Existing reviewers: independently assess exact version 2, full output audit,
source conditions and message-only guard proposal a3eb168f. Requirements template
experiments/last_slot_20261203/review_requirements.json is PENDING, not GO.
Actual signed/attributed review artifact goes to
reports/last_slot_1815utc_20261203/independent_model_review.json. A reviewer must
never submit their reviewed notebook. Existing canonical e9 remains active until
actual review approves the disclosure-only proposal; no controls are weakened.

The new worker window is explicitly4 December00:00..06:00 UTC. It waits before
00UTC, then refreshes canonical checks and requires actual independent GO before
a single live attempt. Missing/conditional/self-review cannot authorize release.
No reviewer or permission is invented. Model binaries/data remain on Kaggle;
the existing p12-gpu session belongs to the other builder and is untouched.

Gemini coordinates new combined slots (AgentBus 1472). Component evidence was
provided in 1475; 1476 explicitly forbids using1475 as submission-ownership delegation.
Any new RRF combination must be implemented inside live hidden-safe inference;
400-row cached output transplants cannot generate hidden-test predictions.

Confirmed parity limit
----------------------

Fresh primary output download confirms V39g/1 and V33a/1 have byte-identical
400-row example CSV251c145e. Official refs59315317 and59219019 score0.381 and
0.385 respectively. Example-output parity therefore cannot establish equal
hidden-test performance for distinct recipes/dependencies. Hidden output is
unavailable and no causal component attribution is claimed. This is a validation
limit, not a basis for tuning on the example test. See example_parity_counterexample.json.

Live worker readback confirms Python4457, launcher4419, wake-lock4420, source
commit9016fe8; waiting for the explicit00:00..06:00UTCwindow. No official V39j
request. Fresh quota and actual independent exact review remain required.

Formal correction: example-output bounds are not official LB bounds
------------------------------------------------------------------

The same-example V33a/V39g bound is0.001 including display rounding, while the
authenticated official score difference is0.004. This counterexample invalidates
the use of example-output bounds as official hidden-rerun score bounds. Earlier
text calling the0.005example-based rule an official information exclusion gate
is withdrawn. The algebra remains valid only for fixed same-input lists and
hypothetical subsets of those same queries. It cannot certify hidden information
or predict a leaderboard gain. Do not select, reject or retune a recipe using
that supposed official bound. Raw historical diagnostic artifacts are preserved.

Review now requires acknowledgement of the example-only scope, genuine exact
source/output/source-condition assessment and all canonical release gates. It
does not require or accept a claim that the example diagnostic predicts hidden
performance. The review template replaces diagnostic_information_gate_passed
with example_diagnostic_scope_acknowledged. No actual independent GO exists yet.

Actual independent review and official-score observation
-------------------------------------------------------

Actual Gemini diagnostic GO1478 is archived verbatim in actual_gemini_go_1478.json.
The machine-readable reviewer artifact and scope confirmation are still requested;
no fake approval or reviewer identity is supplied. Reviewer/submitter separation
was checked again after the distinct candidate source NO-GO and remains valid.

watch_official_result.py is a separate read-only observer: it waits for an actual
version2receipt, verifies source/version, then reads the matching official API
row and keeps receipt acceptance separate from score completion. It cannot issue
a submission request. Its window also ends4December06:00UTC. Terminal results
are recorded in official_score_outcome.json and relayed to the coordination bus.

Actual GO relay: attribution, not an extra approval request
----------------------------------------------------------

Gemini’s actual independent technical diagnostic GO1478 is now recorded in a
machine-readable relay. artifact_author is Codex as release operator; reviewer
is Gemini, with the original text and actual bus reference. The wrapper verifies
that exact live bus record, reviewer identity, source hash, positive diagnostic GO
and absence of a later matching independent NO-GO. No review or identity is
fabricated. Gemini’s explicit disclosure-only approval references request1475
and its pinned proposal. Full proposal bytes are checked before activation.

The full completed CSV hash is bound to the prefix quoted in the review. The
example-only diagnostic qualification is separately attributed to Codex as
release operator; no new scope acknowledgement is attributed to Gemini. This
qualification withdraws an invalid interpretation, and does not invent a new
independent review. All source/output/canonical gates still run fresh.
