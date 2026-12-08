# CASMI26 paper review: paired Dutch and English edition

This is a critical revision of the original nine-chapter draft in Gemini's
`paper_v2_20261208` directory. It preserves that uncommitted source manuscript;
no other agent's files are adopted into a commit. It is not a claim that the
entire older monograph has been translated or reviewed.

The paired tenth chapter adds the timsTOF metrology review and a train-export
audit. Its aggregate evidence and reproducible protocol are in
`experiments/timstof_metrology_20261208/`.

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

Historical score tables and third-party notebook gains remain in the original
draft rather than being repeated as reverified measurements. Missing receipts
are explicitly unresolved, not silently converted into negative results.

## Rebuild and validation

Run `python build_review.py` with ReportLab and pypdf installed. This writes
paired combined Markdown, PDFs under `output/pdf`, and a validation report.
Checks include matching chapter numbers, section structure, claim IDs, numeric
tokens after decimal normalization, reference IDs, and the roadmap arithmetic.
These are consistency checks, not automatic proof of translation correctness.
Both authored language versions also received a content comparison.

PDF visual inspection is recorded separately after rendering every page. The
build itself does not claim that visual inspection or model evaluation passed.

The second checkpoint covers 16,802 cumulative Dutch source words. The next
review milestone is 24,000 cumulative Dutch source words.

## Remaining work outside this document revision

The finalist preselection fixes require implementation and remote functional
proof. The claimed M7 reduction needs exact input/output identities, rule masks
and truth retention. Current leaderboard values and historical score receipts
must be refreshed before a fully authenticated chronology can be restored.
The broader historical monograph remains outside this completed review scope.
