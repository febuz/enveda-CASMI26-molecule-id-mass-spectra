V39aa: validatie-overdracht en een gecontroleerde reparatie
==========================================================

Onderzoeksnotitie07-12-2026; post-mortem, geen verse bevestigingsset.
Bronnen: experiments/v39aa_regression_20261207/official_result.json,
diagnosis_report.json, prior_contract_report.json, paired_repair_report.json
en candidate_loss_report.json. De bronnen bevatten methode, hashes en status.
Dit addendum wijzigt geen historische uitkomsten en is nog niet verwerkt in
een nieuw gerenderde DOCX/PDF.

Nederlandse tekst
-----------------
De officiële V39aa-score is0.369 (ref59461242), tegenover0.385 voor V39s
(ref59387036). Een goede technische uitvoering en positieve validatiewinst
hebben de overdracht naar de verborgen test hier niet gegarandeerd. De
zichtbare voorbeeldtest bestond uit trainingskopieën. Daaruit afgeleide
lockpercentages en S3-gewichten beschrijven de verborgen test dus niet.

Twee concrete consistentieproblemen zijn vastgesteld. De CSI-bitprior uit
de trainingspanelen verschilt numeriek van de opnieuw berekende productieprior.
Daarnaast beschermde de gate een M1-only baseline, terwijl de ingediende
V39s-basis ook M2 en M3 gebruikt. De gereconstrueerde volledige BIO5-formule
komt tot8.88e-16 overeen met de productie-dump; in de gelabelde panelen
verschilt de beschermde top1 bij17 van600 views. Dit is bewijs van het
baselineverschil, geen causale verklaring van de volledige leaderboarddaling.

Een vooraf afgebakende correctie van de beschermde incumbent levert op de
hergebruikte300 FRESHDEV-identiteiten macro-MRR-delta+0.004568, met een
gepaard95%-interval[-0.002376,+0.011667]. Het interval omvat nul. De oude gate
is hierbij niet hertraind, klasse1 ontbreekt en volledige productie-panelpariteit
is nog onbewezen. Deze uitkomst rechtvaardigt geen promotie of nieuwe scoreclaim.

De aanvullende kandidaataudit vindt27 ontbrekende truths in klasse2 en52 in
klasse3, alle al afwezig in de ruwe panelpool. De latere selectie verwijdert
geen aanwezige truths. Rangschikking en kandidaatdekking moeten daarom apart
worden gemeten. De codecorrecties binden de inferentieprior aan training,
beschermen de bedoelde baseline en vergelijken features per query/kandidaat.
Voor een nieuwe versie zijn volledige gelabelde productiereplay, nieuwe
canonieke TRAIN/OOF-kalibratie en onafhankelijke beoordeling nog nodig.

English text
------------
The official V39aa score is0.369 (submission59461242), compared with0.385
for V39s (59387036). Technical completion and positive validation effects
did not establish transfer to the hidden evaluation set. The visible example
test consisted of training copies; its lock rates and S3 calibration cannot
characterize the hidden test distribution.

Two concrete consistency defects were verified. The training-panel CSI bitprior
differs numerically from the recomputed production prior. The gate also
protected an M1-only baseline rather than the full M1+M2+M3 incumbent.
Reconstruction matches the production BIO5 score within8.88e-16, while the
protected top candidate differs in17 of600 labelled panel views. These facts
do not allocate the hidden leaderboard loss causally between components.

The delimited incumbent correction yields macro-MRR delta+0.004568 on
300 reused FRESHDEV identities, with paired95% interval[-0.002376,+0.011667].
The interval includes zero. The gate was not retrained on the corrected target,
class1 was not evaluated and full upstream production-panel parity remains
unproven. No promotion or official improvement follows from this result.

The candidate audit finds27 missing truths in class2 and52 in class3, already
absent from the raw panel pool; subsequent selection removes none of the
present truths. Coverage and ranking must therefore be reported separately.
The implemented repairs pin the inference prior to training, preserve the
intended incumbent and compare features per query/candidate. A labelled full
production replay, canonical TRAIN/OOF calibration and independent review
remain required before a new release.
