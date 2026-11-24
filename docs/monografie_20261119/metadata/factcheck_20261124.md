# Feitencontrole monografie, 24-11-2026 (Claude)

Peilmoment: 24-11-2026, ongeveer 01:30 UTC, met de HX-00b-uitkomst van 01:29 UTC (bus #282).

Werkwijze: alleen gedateerde notities `*(Correctie 24-11: …)*` toegevoegd. Er is geen historische tekst herschreven. Niet aangeraakt zijn de VERSION_FACTS-blokken, `voorwerk/02_summary.md`, `03_samenvatting.md` en `06_actuele_modelversies.md`.

De regelnummers gelden na alle bewerkingen. In totaal zijn er 21 notities in 15 bestanden.

**Herziening na HX-00b.** De eerste versie van de lek-notities noemde klasse-3-waarden en H2b/H2c-delta's "voorlopig tot hx00b". HX-00b toont dat het rk/fusion-lek reëel is, maar verwaarloosbaar in effect:

- rk wordt gereproduceerd tot 2e-7;
- PROD klasse 3 gaat van 0,0508 naar 0,0498 (T2u) en van 0,243 naar 0,241 (H1-PCP300);
- H2b_ens_all3 komt uit op +0,0259 (lo90 +0,0185) op T2u en +0,0414 (lo90 +0,0326) op H1.

Alle lek-notities zijn daarom omgezet naar de standaardformulering: "rk/fusion droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met ≤0,003 en de H2b/H2c-delta's met ≤0,002. De conclusies blijven staan; wel hergebruikte DEV-panelen, onbevestigd."

| # | Bestand:regel | Oude claim (kort) | Correctie | Bron |
|---|---|---|---|---|
| 1 | hoofdstukken/00_voorspraak.md:7 | "V14 en V15 zijn ingediend en wachten op score" | V16 (58801148) en V17 (58801152) zijn ook ingediend. V14 t/m V17 staan op PENDING; V12 = 0,341 blijft de beste. | bus #265, #272; versieregister |
| 2 | hoofdstukken/47_route_naar_de_top.md:80 | "De gecorrigeerde HX-00-behandeling verwijdert die voordelen" | Niet helemaal: rk/fusion droegen nog de truth-COCONUT-vlag. Na HX-00b ≤0,003 in klasse 3 en ≤0,002 in de delta's. De conclusies blijven staan; hergebruikte DEV-panelen, onbevestigd. | AUDIT "HX-00 result"; bus #282 |
| 3 | hoofdstukken/48_samenwerking_tussen_agenten.md:126 | Gemini-"doorbraakproeven" zonder uitkomststatus | (1) T1-v2: regel niet gehaald (0,775 vs 0,7575, marge +0,0175; swap 0,597); +0,045 disjunct is verkennend. (2) H2b: veelbelovend op hergebruikte DEV-panelen, onbevestigd; na HX-00b +0,0259/+0,0414. (3) H1c/H1bc: nul. (4) FPNet-v5: compleet 23-11 ~22:04 UTC, 3.110 uitsluitingen; CONFIRM-200 nog niet gescoord. (5) De q_corr-herijking blijft staan, maar 4,7× is niet causaal. (6) V16/V17 PENDING. | bus #238, #239, #245, #257, #259, #265, #282 |
| 4 | hoofdstukken/49_attributie_van_de_scoreverbeteringen.md:266 | Gecorrigeerd 0,037 / +0,017 "precies wat het klassement gaf" | rk/fusion-lek ≤0,003 (HX-00b). De conclusie blijft staan; hergebruikte DEV-panelen, onbevestigd. | AUDIT "HX-00 result"; bus #282 |
| 5 | hoofdstukken/83_biosynthetische_kandidaatgeneratie.md:81 | Herijking: 0,037, M3_corr ≈ 0,152, q_corr ≈ 0,0219, "bijna vijf keer zo vaak" | rk/fusion-lek ≤0,003; de conclusies blijven staan. Voorbehoud Codex: 4,7× is geen causaal kenmerkeffect, en M(N,q) is de onafgekapte RR, ≠ MRR@25. | bus #257, #282 |
| 6 | hoofdstukken/83_biosynthetische_kandidaatgeneratie.md:153 | ρ*_corr ≈ 0,044, ρ_test,corr ≈ 0,296 | Standaard-lek-notitie (≤0,003; de conclusies blijven staan; DEV onbevestigd). | bus #282 |
| 7 | hoofdstukken/88_uitzonderlijke_technieken_in_het_openbare_veld.md:463 | T9 "training zonder kortsluiting" (alleen prioriteit) | HX-00 vond een concrete kortsluiting van dit type (rk/fusion met de truth-COCONUT-vlag). Volgens HX-00b is het effect klein (≤0,003 / ≤0,002). | AUDIT "HX-00 result"; bus #282 |
| 8 | hoofdstukken/88_uitzonderlijke_technieken_in_het_openbare_veld.md:464 | T1 "ontbreekt bij ons" | Inmiddels getraind als T1-v2. De regel ≥0,60 / ≥0,60 / marge ≥0,04 is niet gehaald (0,775 vs 0,7575; swap 0,597). | bus #228, #238; AUDIT T1-pre-registratie |
| 9 | hoofdstukken/89_theoretische_onderbouwing_van_de_uitzonderlijke_technieken.md:45 | Verdunningsmodel E[1/R] met q_corr ≈ 0,0219 | Drie voorbehouden: (1) E[1/R] is onafgekapt, ≠ MRR@25; (2) 4,7× is niet causaal; (3) rk/fusion-lek ≤0,003, de conclusies blijven staan. | bus #257, #282 |
| 10 | hoofdstukken/89_theoretische_onderbouwing_van_de_uitzonderlijke_technieken.md:331 | Opmerking 23-11: q' ≈ 0,50 ≈ 23·q_corr bij N=10 | Herrekend met de formule uit § 1: N≈225 en q_corr=0,0219 geven E[1/R]≈0,20, dus q'≈0,45 (≈21×); met het doel 0,152 wordt het q'≈0,60. De kwalitatieve conclusie blijft staan. | eigen herberekening (formule § 1) |
| 11 | hoofdstukken/89_theoretische_onderbouwing_van_de_uitzonderlijke_technieken.md:409 | ρ_test,corr ≈ 0,24–0,30, M3_corr ≈ 0,15–0,17 | Het lek verandert dit ≤0,003; het blijven ongevalideerde DEV-waarden. | bus #282 |
| 12 | hoofdstukken/97_resultaten_bewijs_en_bevestiging.md:35 (tabelcel) | T9-E1 gecorrigeerd 0,037 / +0,017 "overeenkomend met +0,021" | rk/fusion-lek ≤0,003; de conclusie blijft staan; hergebruikte DEV-panelen, onbevestigd. | AUDIT "HX-00 result"; bus #282 |
| 13 | hoofdstukken/58_theorie_van_de_nieuwe_methodieken.md:198 | "Pas na die ene bevestiging komen ze in het inzendnotebook" | Daarvan is afgeweken: V14/V15 en V16/V17 zijn op eigenaarsbesluit als verkennende externe toetsen ingediend, zonder bevestiging. CONFIRM-200 is pas sinds FPNet-v5 bruikbaar en nog niet gescoord. | AUDIT "Z1 outcome"; bus #259, #264, #265 |
| 14 | hoofdstukken/68_herkomst_van_data_en_modellen.md:23 | "Zijn 1.200 sleutels moeten … worden uitgesloten" (open) | Gedaan in FPNet-foldsafe-v5 (23-11 ~22:04 UTC). 3.110 uitsluitingen = 1.910 v4 + 1.200/1.200 fresh (lokaal geverifieerd). CONFIRM-200 is nog niet gescoord. | `reports/fpnet_foldsafe_v5_20261123/fpnet/fpnet_excluded_identities.json`; `reports/fresh_np_manifest/fresh_np_exclude_keys.json`; bus #259 |
| 15 | hoofdstukken/41_microscopisch_naar_praktijk_en_quantumcomputing.md:125 | Beste publieke MRR@25 "0,552" | Op 23-11 stond de top op ≈0,554; de rekensom verandert niet wezenlijk. | opgegeven geverifieerde stand 23-11 |
| 16 | hoofdstukken/108_twee_opvolgende_rangschikkers.md:49 | Bewijsstatus V19/V20 zonder lekvoorbehoud | Standaard-lek-notitie voor het V19-ensemble en de V17-referentie (≤0,003 / ≤0,002; de conclusies blijven staan). | bus #282 |
| 17 | hoofdstukken/109_databronnen_en_instrumentgerichte_strategie.md:113 | V19/V20 vs V17-delta's | Standaard-lek-notitie. Verder: de spectrale H2c-expert van V20 (zonder rk/fusion) scoort tegenover PROD in klasse 3 +0,067 (T2u) / +0,162 (H1), maar in klasse 2 −0,085 / −0,123. | bus #282; `reports/h2c_modelg_20261123/out/h2c_analysis.json` |
| 18 | hoofdstukken/110_taxonomische_herkomst_en_datastrategie.md:109 | Bernoulli-LLR "verklaart precies" de plant-top-1 van 43,5% op NP_DEV | Niet gemeten: het gaat om de rangorde van de voorselectie, op een ander paneel en een andere stap dan DEV-750. In het H1b-rapport komt de top-1-winst vooral uit de pop-term: FP 0,215 → FP+0,3pop 0,367 → LLR+0,3pop 0,427 → LLR+NP+0,3pop 0,411; LLR+NP zonder pop haalt 0,165. Een ablatie per rijk ontbreekt. | `reports/h1b_nplike_llr_20261123/out/h1b_nplike_llr_report.json`; AUDIT "Z1 outcome" |
| 19 | hoofdstukken/110_taxonomische_herkomst_en_datastrategie.md:110 | V16/V17-H2b "al gedeeltelijk blind" voor coconut=1 | De blindheid is onvolledig (rk/fusion). Na HX-00b: +0,0259 (lo90 +0,0185) en +0,0414 (lo90 +0,0326); de conclusies blijven staan. Hergebruikte DEV-panelen; CONFIRM-200 is nog niet gescoord. | AUDIT "HX-00 result"; bus #282 |
| 20 | hoofdstukken/110_taxonomische_herkomst_en_datastrategie.md:111 | FPNet-v5-energiepoort "+0,036 MRR"; T1-v2 als steun | +0,036 is isomeer-MRR binnen de FPNet-validatie (0,610 vs 0,574), geen pijplijn-MRR@25. T1-v2 haalde de regel niet. | `reports/fpnet_foldsafe_v5_20261123/fpnet/fpnet_report.json`; bus #228, #238, #239 |
| 21 | hoofdstukken/111_categorie_classifiers_kwantisatie_en_eiwitligand_prior.md:92 | "Eerlijke" Bio-3-LB-winstband bovenop V17/V18-G | Dit is een schatting vooraf, niet gemeten. V17 is PENDING en CONFIRM-200 is nog niet gescoord. | bus #259, #265 |

## Gecontroleerd en in orde (geen bewerking)

- Ch. 47, regel 82: PCP300 vs PC150 +0,01586, ondergrens +0,00956. Dit komt overeen met de AUDIT "H1 result" (+0,0159; +0,0096).
- Ch. 97, regels 5 en 13: V14–V17 PENDING, V12 = 0,341.
- Ch. 111, regel 19: V16/V17 ~3,0 uur CPU (bus #263: 2,92 en 2,99 uur).
- Ch. 58, regel 194: M1-dekking 98,1%.
- Ch. 84, regel 107, en ch. 47 (VERSION_FACTS): consistent.
- Geen enkel hoofdstuk noemt een score voor V14–V17 of zegt dat zij V12 verslaan.
- Geen hoofdstuk citeert H2b/H2c-delta's uit `h2b_analysis.json`. Het H2c-rapport is alleen gebruikt voor de spec_only-klasse-delta's in notitie 17.

## Niet verifieerbaar (niet aangepast)

- Ch. 110, regel 91: de NP_DEV-cijfers per rijk (137 top-1, 288 top-25, plant 43,5%/91,8%). Lokaal is er geen pyarrow om `h1b_per_identity.parquet` te lezen. 137/316 (0,434) wijkt bovendien af van de algemene arm `fp_llr_nplike_pop030` (0,411); de `_f`-variant is mogelijk een andere arm.
- Ch. 109, regel 113: de V19/V20-waarden zelf. `successor_diagnostic.json` is niet gelokaliseerd.
- Ch. 00, regel 7: het aantal "veertien" officiële inzendingen sinds 21-11.
- Ch. 111: de Bio-3-verrijking (1.000×–1.893×), de CatNet-metingen en de kwantisatiesnelheden. Hiervoor is alleen de bus van Gemini beschikbaar.
- Ch. 111, regels 20 en 50: de projectie "< 25 minuten op GPU" voor V18-G+. Dat is een projectie, geen meting.
- Ch. 111, regel 74: "alle 3.110 DEV-1000 + CONFIRM-200 + DEV-750 identiteiten" is onnauwkeurig. 3.110 = 1.910 v4 + 1.200 fresh; of DEV-750 volledig in de v4-set zit, is niet gecontroleerd.
- Ch. 47 en 49, figuurbijschriften: daarin staan alleen V14/V15 als lopend, niet V16/V17. Dit is onvolledig maar niet onjuist en niet aangepast (figuur).
