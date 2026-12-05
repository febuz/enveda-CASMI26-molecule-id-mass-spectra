V6: eigen robuustheidsvariant voor een officiele CASMI26-inzending
=================================================================

Vastgelegd op 21 november 2026 voor de eerste V6-leaderboardscore.

Vraag en keuze
--------------

V6 combineert de eigen, op wedstrijddata getrainde R+fp-rangschikker met de
eigen V4-bibliotheekpoort op een directe spectraalmatch van minstens 0,7.
De technische realisatie gebruikt ``final_score('R+fp+V4', ...)`` uit
``experiments/final_notebook/casmi_final.py`` en wijzigt geen modelgewichten.
De score is de reciprocal rank fusion van de R+fp-schatting, gevolgd door de
vooraf gedefinieerde V4-poort. Er is geen PubChem-documentatieprior, extern
checkpoint of notebook van een andere deelnemer aangekoppeld.

Vooraf bekende ontwikkelresultaten
----------------------------------

Op het NP DEV-panel in de op 21 november bevroren v4-analyse is de ``c3=0``
MRR-proxy 0,27137 schoon en 0,25973 verstoord. Ter vergelijking: de zuivere
R+fp-schatting is 0,27183 schoon en 0,24591 verstoord; V4 is 0,25061 en
0,24314. De klasse-3-nulaanname is een pessimistische proxy, geen officiële
score of natuurwetenschappelijke bovengrens. Het v4-HOLDOUT bevestigde
R+fp als hoofdmethode, maar de exacte V6-combinatie is daar niet afzonderlijk
als officiële inzending beoordeeld. De verwachte publieke score ligt
vooraf breed tussen 0,25 en 0,32. Dit is geen medaillevoorspelling.

Uitvoer- en herkomstpoort
------------------------

Kernel ``develuse/casmi26-v6-own-robust-rfp`` is privé, zonder internet en
met alleen eigen ``develuse/*``-assets plus de competitie-input. De notebook
blokkeert een toegevoegde externe prior of vreemde bron. De Kaggle-commitrun
moet succesvol eindigen, ``submission.csv`` met unieke ``molecule_id`` en
geldige SMILES opleveren, en een ``submission_audit.json`` met 400 zichtbare
moleculen, ``status=passed`` en ``winner=R+fp+V4`` produceren. Daarna mag
precies één officieel V6-slot worden gebruikt. Het officiële cijfer wordt
alleen uit de Kaggle Submissions API overgenomen.

De bijbehorende notebook wordt door
``experiments/audit_20261119/make_v6_robust_job.py`` gegenereerd. De eerste
bronhash van ``notebook.ipynb`` is
``a4e24805ba2268dedfa0e682050351a6753dec738ff3737201da5bfec3561cd7``.

Interpretatie van de uitkomst
-----------------------------

Bij een hogere publieke MRR dan V5b (0,284) is dat een enkel leaderboard-
signaal. De score is geen onafhankelijke validatie en kan nog door testmix en
private-scoreverschuiving veranderen. RMSE is een hulpmaat voor het
vingerafdrukmodel; de wedstrijd rangschikt uitsluitend op MRR@25. De
robustheidsclaim steunt vooralsnog op het bevroren ontwikkelpaneel.
