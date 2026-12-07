Paper close-out — 6 December 2026, 20:01 UTC (#19)
==================================================

This is a dated evidence readback, not a new numbered monograph edition.
It preserves the last complete v74 manuscript and does not incorporate
unreviewed M4 claims into its body.

## Verified findings available for the paper

The node2 CPU report ``reports/metacyc_global_support_20261206/RESULTAAT.md``
records 9,005 metric identities and 126,256 identity–pathway relations over
five existing grouped folds. Thirty-nine held-out relations have no
training-only support. The reported held-out-share means (0.2101–0.2578)
include each entire held-out fold; they are not per-query leakage estimates,
CASMI accuracy, or MRR. The report SHA256 is
``bcde1728d97d1e979c332f0acc3137d08d1e5a4493fbafba68bdc1605bab047`` and the
local controller receipt confirms the remote hash match. Runtime was 0.341 s
on node2; this reused research data, not an independent confirmation. No
Kaggle or Colab validation, model fit, or score change was measured.

The separate static source audit records pathway vectors formed from sums of
annotated compound features before the authors' compound–pathway row split.
The read code split labels with ``StratifiedShuffleSplit``; this differs from
the CASMI question of generalizing to held-out metric identities. It does not
invalidate the authors' original task or reproduce their reported MCC. The
paper must retain full source identity and metric InChIKey14 as separate
fields, keep all canonical aliases together in any CASMI fold, and construct
pathway representations only from training identities.

Rights for distributing MetaCyc-derived competition assets remain unresolved.
The item-level CC BY 4.0 label does not settle underlying database terms.
Research-only files remain off Kaggle and out of Git. AlphaFold folds are
protein evidence: they do not directly identify small molecules or constitute
measured MS/MS. Any protein-to-compound or pathway bridge needs explicit typed
joins, fold exclusions, and negative controls.

BIO5 historical evidence remains qualified. V33a combines M1/M2/M3 and has
the verified public score 0.385; the older V22 comparison produced
byte-identical M1-only and BIO5 outputs with 376/400 library-only fallbacks,
so it was not a decisive biological ablation. M2/M3 therefore remain
hypotheses with the present evidence, not separately attributed score gains.

## Competition state boundary

The last authenticated Kaggle readback available locally was captured
2026-12-06 16:36 UTC: four of five daily submissions used; V39x ref 59418480
COMPLETE at 0.385, V39y ref 59419486 COMPLETE at 0.381, V39z ref 59423157
COMPLETE at 0.383, and V39v ref 59445648 PENDING. No Codex-owned daily receipt
was present. This is not a live 20:01 API refresh. AgentBus later reports
V39aa v2 still being prepared at 19:29 UTC under Claude's builder claim; its
eventual submission and score are not verified here. Do not treat its status
as a Codex submission or attribute any result before receipt verification.

The best locally verified public score remains 0.385. The separate relative
2% target is 0.3927. No score improvement is established by the M4 diagnostic.

## Publication and review

The M4 report and research note were already published in draft PR #103 at
head ``1b62969afce4daa1aa3f9ab403b6964471c3a262``. The independent scientific
and paper reviews requested on AgentBus 1817 and 1819 remain pending in the
latest available readback. The GitHub connector returned 404 for the private
PR comment lookup, so this close-out does not claim a current GitHub review
state. The latest complete DOCX/PDF pair verified in the shared monograph
directory was v74. A v75 DOCX exists on the PR #103 branch, but no matching
PDF or visual validation was present in this readback; it is not treated as a
complete edition. No new numbered DOCX/PDF is warranted before that review
and the latest complete manuscript/source state are reconciled.

Exact next action: obtain independent review of the M4 report and chapter
source; refresh Kaggle receipts and the live daily quota before any release;
then incorporate only reviewed findings into a successor to the latest
complete manuscript. Keep V39aa ownership with its builder.
