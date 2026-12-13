# CASMI26 paper review in Dutch, English and Cantonese

This is a critical revision of the original nine-chapter draft in Gemini's
`paper_v2_20261208` directory. It preserves that uncommitted source manuscript;
no other agent's files are adopted into a commit. It is not a claim that the
entire older monograph has been translated or reviewed.

The paired tenth chapter adds the timsTOF metrology review and a train-export
audit. Its aggregate evidence and reproducible protocol are in
`experiments/timstof_metrology_20261208/`. The paired eleventh chapter
records the case analyses of 8 December: which of Antigravity's twenty
points are measured, the extra case diagnoses of Codex and Antigravity, the
preregistered test of point 14 and N1 and the label-free mass diagnostic.

A Cantonese edition (`yue/`, `output/pdf/CASMI26_review_YUE.pdf`) is translated
from the English chapters. `build_review_yue.py` first checks every chapter
against its English source with `check_yue.py` (sections, claims, the
identical code excerpt, links, numeric parity, references and table shapes)
and checks glyph coverage; `YUE_GLOSSARY.md` holds the translation brief.

All twelve chapters include a worked code excerpt with links to the physical
v1 tables, pinned source and available evidence. The single companion
[review notebook](CASMI26_code_review.ipynb) includes the executed outputs.
It explains all 60 cells in the pinned draft and works through 15 existing
R3DEV examples per class. It uses the same prepared candidates for each of
the four rankings and reports top-k recall, MRR@25 and mass-residual RMSE.

The [Alexander review on node2](ALEXANDER_REVIEW_20261208.md) verifies
the four absent metric identities and the paired E0/E1U rank changes
against the same case evidence. It links the review receipts and the
resulting held-out test design.

## Internal revision of 10 December 2026

Chapter 12 incorporates the authenticated account submission snapshot, the paired
L2 diagnosis, the 500-case ledger, Cat27, and the AlphaFill retrieval audit. The
chapter records which claims come from official submissions, fixed-pool replays,
retrospective oracle analyses and proposals. The data sources and hashes for the
new aggregate claims are in [the evidence snapshot](evidence_snapshot_20261210.json).
Historical experiment statuses in chapters 6, 7, 9 and 11 are dated or linked to
the updated results. The chapter 9 score targets retain their original scope.

The full review has the same twelve chapters and thirty-two numbered claims in
Dutch, English, and written Cantonese. This is the trilingual review, distinct
from the much longer Dutch monograph. The latter has updated summary and score
front matter. The Cat27 case evidence remains internal under the source terms.

## Human review on Colab and Kaggle

Open the private notebook with the corresponding account, run the cells,
and select a class, rubric and case. The same 45 R3DEV examples are available
on both platforms. Each class has 15 cases under each of five rubrics. Enter
an alias and a verdict, then export at the end of the session. The CSV keeps
the latest verdict per reviewer, case and rubric. The JSON keeps the full
review history and the evidence hash. [Colab notebook](https://colab.research.google.com/drive/1auMa9bxJ3_LmfA0cznrBnh_-_PW286Zw) · [Kaggle notebook](https://www.kaggle.com/code/develuse/casmi26-menselijke-review-45-casussen)

Kaggle attaches the private review dataset. Colab can run directly with the
embedded evidence. To use the Drive archive, mount Drive before running the
source cell or set `CASMI_REVIEW_BUNDLE` to the archive path. The source cell
checks the content hash of each of the five files. Each review section links
to the pinned evidence and its regeneration instructions. [Drive archive](https://drive.google.com/file/d/10IejaYkKAD5WqsmLSdlfKs0uY0Hz2yf5/view) · [Kaggle dataset](https://www.kaggle.com/datasets/develuse/casmi26-review-bronnen) · [Regeneration notebook](CASMI26_review_hergeneratie.ipynb)

The recorded execution checks cover source hashes, case counts, outbound
HTTPS and the review input and export workflow. The cases retain their
original development replay scores. [Platform receipts](human_review_platforms_20261208.json)

Review scope and original chapter hashes are in `review_coverage.json`.
Counting uses whitespace-separated Dutch source words reviewed once, including
the explicitly listed background chapters. English words and rewrites are
not counted a second time toward the 8,000-word reporting milestone.

## Chapter review decisions

| Chapter | Material correction | Paired claims |
| --- | --- | --- |
| 1 | Separate metric and full structure, define operational exposure conditions, retain stereo uncertainty | C01-C03 |
| 2 | Distinguish schema from migration and source profiles from asset evidence | C04-C05 |
| 3 | Candidate insertion before cutoff, strict model coverage, keyed joins, exact molecule export | C06-C07 |
| 4 | Bounded graph domain, conditional intersections, UNKNOWN, overlap accounting, qualified quantum features | C08-C09 |
| 5 | Active model evidence, interactions, higher moments and OOF learning loop | C10 |
| 6 | Code mechanisms versus causation; controlled source/ranking comparisons | C11 |
| 7 | Development versus confirmation, dated hardware reports, TPU status | C12 |
| 8 | Primary high-recall examples with exact tasks; remove claims of holographic invertibility | C13-C14 |
| 9 | Derive requirements for 0.80; distinguish union and top-25 recall; stopping criteria | C15-C17 |
| 10 | Measure adduct-specific residuals and matched-fragment agreement, with scope limits on analytical precision | C18-C22 |
| 11 | Case analyses: measured C104 swap versus unmeasured or oracle-based points, preregistered test of point 14 and N1, label-free mass diagnostic, R01-R20 proposals | C23-C25 |
| 12 | Official scores by recipe, paired L2, evidence ledger, Cat27 denominators, AlphaFill recovery | C26-C32 |

Historical score tables and third-party notebook gains remain in the original
draft rather than being repeated as reverified measurements. Missing receipts
are explicitly unresolved, not silently converted into negative results.

## Rebuild and validation

Run `python build_case_notebook.py --execute` with nbformat, nbclient and a
Python 3 kernel to rebuild the notebook from `case_evidence.json`. Its
arithmetic reruns on the embedded evidence. The receipt is bound to the
original panel shards, stored scores, acquisition map and exact training
snapshot. `collect_cases.py --help` lists the source paths needed to
reproduce the extraction on node2 with Polars and the pinned RDKit. The
collector has no training step and exports only anonymous case evidence.

Run `python build_review.py` with ReportLab and pypdf to rebuild the combined
Markdown and two PDFs under `output/pdf`. The builder compares section and
claim IDs, numeric values, source links and code excerpts in both languages.
It verifies both empirical tables against their receipts, checks the 45
executed case outputs, and checks PDF link annotations. The content and page
layout reviews are recorded separately in `validation.json`.

The third checkpoint covers 25,048 cumulative Dutch source words. The next
review milestone is 32,000 cumulative Dutch source words.

## Illustrated editions

`python add_illustrations.py --out <directory>` appends two figure pages to each
verified PDF. The source chapters, link annotations and page order are preserved.
The four figures trace the candidate pipeline, compare E5 and L2 on the same
R3DEV pool, show the denominators of the Cat27 structure-side counts, and compare
AlphaFill candidate coverage on the same cases. Figure values come from the
frozen evidence snapshot. The build records source and output hashes for each
edition. The new pages were rendered and inspected in all three languages.

## Remaining work outside this document revision

The finalist preselection fixes require implementation and remote functional
proof. The claimed M7 reduction needs exact input/output identities, rule masks
and truth retention. Current leaderboard values and historical score receipts
must be refreshed before a fully authenticated chronology can be restored.
The broader historical monograph remains outside this completed review scope.
