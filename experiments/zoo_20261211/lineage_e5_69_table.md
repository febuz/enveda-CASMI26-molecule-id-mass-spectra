| # | kolom | familie | pariteit training ↔ productie | lek via afleiding | herstel |
|---|---|---|---|---|---|
| 1 | `analog` | 4 bibliotheekquery | definitie verschilt (bibliotheekdeel voor analoge buren) | nee | open: meten op productiedump; keuze bij forum (Stage 5 met of zonder --library-cap voor de rerankroute) |
| 2 | `cut_applicable` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 3 | `cut_intensity_coverage` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 4 | `cut_log_hypotheses` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 5 | `cut_match_precision` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 6 | `cut_peak_coverage` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 7 | `cut_spectrum_count` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 8 | `cut_top10_coverage` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 9 | `dmargin` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 10 | `dmax` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 11 | `emargin` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 12 | `emax` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 13 | `fp_density` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 14 | `fp_mlp` | 6 FPNet | gewichten byte-gelijk (fpnet_tf/mlp), formule en spectrumweging gelijk; CSI-prior verschilt (steekproef tegen volledig) | nee | herbouw frame met prior over alle geschikte SMILES (actie H2) |
| 15 | `fp_mlp_gap` | 6 FPNet | gewichten byte-gelijk (fpnet_tf/mlp), formule en spectrumweging gelijk; CSI-prior verschilt (steekproef tegen volledig) | nee | herbouw frame met prior over alle geschikte SMILES (actie H2) |
| 16 | `hba` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 17 | `hbd` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 18 | `heavy` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 19 | `library` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 20 | `log_candidate_count` | 5 pool/engine | zelfde formule en vergelijkbare pool (harnas 1487 tegen productie 1500) | nee | geen |
| 21 | `logp` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 22 | `loss_intensity_coverage` | 2 fragmentcontract v1 | identiek: fragment_contract.py byte-gelijk (sha 407b9fa4) | nee | geen |
| 23 | `mass` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 24 | `mass_error_ppm` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 25 | `n_ehit05` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 26 | `n_hit05` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 27 | `n_hit07` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 28 | `rings` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 29 | `rk` | 5 pool/engine | engine byte-gelijk (sha e82e3775); trainingswaarde voor nieuwe waarheid is nagebootst | ja: label-afhankelijke correctie (coconut) | bronpariteit-AUC vóór verpakken (WS5-poort) |
| 30 | `rotatable` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 31 | `sp3` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 32 | `st_abs_ppm` | 7 relatief binnen view | gelijk (herbouw 0 afwijking) | nee | geen |
| 33 | `st_analog_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 34 | `st_analog_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 35 | `st_dmax_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 36 | `st_dmax_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 37 | `st_emax_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 38 | `st_emax_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 39 | `st_fp_mlp_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 40 | `st_fp_mlp_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 41 | `st_v2_int12w_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 42 | `st_v2_int12w_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 43 | `st_v2_loghyp_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 44 | `st_v2_loghyp_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 45 | `st_v2_precision_gap` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 46 | `st_v2_precision_z` | 7 relatief binnen view | formule gelijk (595/750 views tot 1,9e-6); populatie verschilt: kap 300 tegen 1500, en 155 views met T2-rijen-met-ouder | nee | herbouw frame op productiepool (actie H2); contract bouwt alleen ontbrekende kolommen na |
| 47 | `top1cnt` | 4 bibliotheekquery | code verschilt (diff 0,49 gelijk); direct/entropie in beide uit alle rijen; numeriek ongeverifieerd | nee | meten op een productiedump (verdeling tegen training); harnas-pariteit 30-11 was harnas-harnas |
| 48 | `tpsa` | 1 descriptor/massa | identiek: numeric_contract.py byte-gelijk (sha 48f93baf) | nee | geen; RDKit-versie harnas vastleggen (productie eist 2026.03.3) |
| 49 | `v2_int1` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 50 | `v2_int12w` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 51 | `v2_loghyp` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 52 | `v2_loss` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 53 | `v2_parsimony` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 54 | `v2_peak12w` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 55 | `v2_precision` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 56 | `v2_top10w` | 3 fragmentcontract v2 | identiek: fragment_contract_v2.py byte-gelijk (sha 67498446) | nee | geen |
| 57 | `_sP` | 8 basisrankers | artefacten gelijk (kernels laatst gedraaid 15-25 nov, kopie 28 nov); invoer erft verschillen van analog, fp_mlp en st_* | ja voor P/B/R4b: coconut als invoer, voor nieuwe waarheid op 0 gezet | herbouw H2; bronpariteit-AUC vóór verpakken |
| 58 | `_zP` | 8 basisrankers | formule gelijk (herbouw <= 1e-4); populatie verschilt | zie _s | herbouw H2 |
| 59 | `_sB` | 8 basisrankers | artefacten gelijk (kernels laatst gedraaid 15-25 nov, kopie 28 nov); invoer erft verschillen van analog, fp_mlp en st_* | ja voor P/B/R4b: coconut als invoer, voor nieuwe waarheid op 0 gezet | herbouw H2; bronpariteit-AUC vóór verpakken |
| 60 | `_zB` | 8 basisrankers | formule gelijk (herbouw <= 1e-4); populatie verschilt | zie _s | herbouw H2 |
| 61 | `_sS` | 8 basisrankers | artefacten gelijk (kernels laatst gedraaid 15-25 nov, kopie 28 nov); invoer erft verschillen van analog, fp_mlp en st_* | ja voor P/B/R4b: coconut als invoer, voor nieuwe waarheid op 0 gezet | herbouw H2; bronpariteit-AUC vóór verpakken |
| 62 | `_zS` | 8 basisrankers | formule gelijk (herbouw <= 1e-4); populatie verschilt | zie _s | herbouw H2 |
| 63 | `_sR4b` | 8 basisrankers | artefacten gelijk (kernels laatst gedraaid 15-25 nov, kopie 28 nov); invoer erft verschillen van analog, fp_mlp en st_* | ja voor P/B/R4b: coconut als invoer, voor nieuwe waarheid op 0 gezet | herbouw H2; bronpariteit-AUC vóór verpakken |
| 64 | `_zR4b` | 8 basisrankers | formule gelijk (herbouw <= 1e-4); populatie verschilt | zie _s | herbouw H2 |
| 65 | `_sR4s` | 8 basisrankers | artefacten gelijk (kernels laatst gedraaid 15-25 nov, kopie 28 nov); invoer erft verschillen van analog, fp_mlp en st_* | ja voor P/B/R4b: coconut als invoer, voor nieuwe waarheid op 0 gezet | herbouw H2; bronpariteit-AUC vóór verpakken |
| 66 | `_zR4s` | 8 basisrankers | formule gelijk (herbouw <= 1e-4); populatie verschilt | zie _s | herbouw H2 |
| 67 | `_e5` | 9 E5-combinatie | formule exact (0,0 in receipt en herbouw) | ja: draagt 0,15 x pop_e1 (pop_e1 zelf door de naamregex geweerd) | bronpariteit-AUC vóór verpakken; pop_e1 bij nieuwe waarheid is nagebootst |
| 68 | `baseline` | 9 E5-combinatie | gelijk (M1-term 2% van de rijen, -0,074 tot +0,210) | zie _e5 | geen |
| 69 | `prod` | 9 E5-combinatie | definitie verschilt (scheef) | nee | contract: prod := baseline bij inferentie (actie H1) |
