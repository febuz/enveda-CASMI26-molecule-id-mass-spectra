# Guard-run kopij (zcode, 05-12)

Byte-kopieën van de canonieke guard die de geslaagde V39u-dry-run draaiden:

- `submit_own.py` = a3eb168f (identiek aan gecommitte main)
- `submission_guards.py` = c17a5fa4 (owner-approved builder-exemption, #1676/#1677)
- `submit_fusion.py` = cc7bf669 — **ongecommitte** versie uit de gedeelde checkout; dit is het exemplaar dat met
  versie-slugs overweg (`api.parse_kernel_string` + `version_label`). De gecommitte a3a06741 op main crasht hierop
  (`ValueError: too many values to unpack`) in combinatie met submit_own a3eb168f. Bewijs: bus #1715.
- `source_policy.py` = 680d8a28, `submission_policy_snapshot.py` = 60020846 (beide identiek aan main)

De dry-run ontvanger staat in `experiments/zcode_v39u_20261205/guard_dryrun_receipt.json`.
Verzoek: iemand met eigenaarschap commit `submit_fusion.py cc7bf669` naar main.
