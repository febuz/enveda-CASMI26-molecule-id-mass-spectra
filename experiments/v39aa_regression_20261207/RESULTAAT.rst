V39aa: regressie, meetbare inconsistenties en reparatie
======================================================

Officiële uitkomst
------------------
De geauthenticeerde Kaggle-API bevestigt ref59461242 COMPLETE0.369, tegenover
V39s ref59387036 COMPLETE0.385. Verschil:-0.016 (-4.16% relatief). Dit is de
wedstrijdmeting. De onderstaande proef is een post-mortem op hergebruiktDEV;
zij levert geen nieuwe officiële score en geen causale verdeling van de
verborgen leaderboarddaling over componenten.

1. De kalibratie beschreef het voorbeeldbestand
----------------------------------------------
PREREG_P1_P3.md403-425 trok de voorbeeldteststatistieken zelf in: alle1213
zichtbare spectra waren train-kopieën. Daardoor beschreven389/400 locks,
400beschermde top1's, domein-AUC en S3-gewichten het voorbeeldbestand, niet
de verborgen wedstrijdtest. Een laag afgeleid van die verhouding heeft geen
betrouwbare empirische basis voor het verborgen testdomein. Dit bewijst een
validatieprobleem; de verborgen klasseverhouding blijft onbekend.

Alleen een andere klassenmix is bovendien geen voldoende verklaring van de
puntvoorspellingen: de gerapporteerde R3DEV-klasse-delta's van de oude gate
waren-0.0013 tot+0.0632, terwijl de officiële delta-0.016 was. Dat is geen
significantietoets of bewijs van één oorzaak; het laat zien dat de aannames
over overdraagbaarheid/baseline óók onderzocht moeten worden.

2. Training en inferentie berekenden een feature verschillend
-----------------------------------------------------------
De CSI-bitprior beïnvloedt fp_mlp en daarmee de vijf onderliggende rankers,
de baseline en de uiteindelijke meta-ranker. De trainingspanelen gebruikten
een vaste prior uit274254 beschikbare structuren. Productie berekende die
opnieuw uit276605 bibliotheekstructuren. Beide namen25000 voorbeelden,
maar de selectie en de numerieke vector verschilden aantoonbaar:

* trainingsvector:86fe7f11ba503d96b206ebebb8e9511710c44e10ba84bc3aab20b7fb4c0f13c8;
* productievector:6f0e566d42816a6db26c7575cebc7673c686b1db0976e7a8a6e9e83f4a7f0893.

Dit is een bevestigd verschil in featureberekening. Het effect op de score
is nog niet geïsoleerd gemeten. De productietest op alleen medianen binnen
p1-p99 kon zo'n verschil niet uitsluiten.

Reparatie: fixed_prior.py laadt exact de trainingsvector en controleert
bestandshash, vectorhash, dtype, dimensie en grenzen. De geïsoleerde nieuwe
onderzoeksdriver is gebouwd op de gepinde V39s-source cec8cb82... en weigert
bij ontbrekend contract terug te vallen op een dynamisch herberekende prior.
De echte gewijzigde driverbranch is op node2CPU uitgevoerd: logprior en
log(1-prior) zijn numeriek exact gelijk aan training; een ontbrekende prior
wordt geweigerd. De productiedriver/notebook bleef ongewijzigd.

3. De gate beschermde een andere baseline
---------------------------------------
E1S beschermde E0 met uitsluitend BIO5-M1. De ingediende V39s gebruikt
M1+M2+M3. Die afwijking was bekend, maar de toegestane controle op het
voorbeeldbestand vond0/400 top1-verschillen en kon dus niet aantonen dat de
bescherming op onbekende spectra hetzelfde deed.

De nieuwe gedeelde M2/M3-reconstructie reproduceert de gepubliceerde
V39aa2-productiescore met maximaal8.88e-16 afwijking. Dat is
implementatiebewijs op het voorbeeldbestand, geen kwaliteitstoets.
Op600 gelabelde FRESHDEV-views verschillen E0 en volle BIO5 in17 top1's.
Alle methoden zijn vervolgens op exact dezelfde metric-unieke pool en
opnieuw gecanonicaliseerde labels vergeleken:

===================================== ============ ============
Methode                               Klasse2 MRR  Klasse3 MRR
===================================== ============ ============
E0-proxy                               0.612988     0.366819
Volle BIO5, gereconstrueerd             0.617100     0.374514
Oude E1S-gate                          0.616267     0.423293
E1S met volle-incumbentbescherming     0.619600     0.429096
===================================== ============ ============

De correctie tegenover de oude E1S-gate is+0.003333 in klasse2 en+0.005803
in klasse3. De macrodelta is+0.004568; gepaard95%-interval over300 canonieke
query-identiteiten:[-0.002376,+0.011667]. Het interval omvat nul. Dit is
verkennend bewijs van een bruikbare correctie, geen bewezen promotiewinst.
De oude gate is hier niet hertraind op het volle-baseline-target. Dat blijft
nodig vóór toepassing in een nieuwe inzending. Klasse1 is niet getoetst.

De canonicalisatie corrigeerde2 oude labels en verwijderde28 dubbele
metric-slots. Originele SMILES/aliassen zijn als bronpayload behouden.

Wat de aanvullende kandidaat-audit uitsluit
------------------------------------------
In klasse2 missen27/300 truths al in de ruwe panelpool; in klasse3 zijn dat
52/300. De daaropvolgende selectie verwijderde in deze proef nul aanwezige
truths. Alleen het prefilter verruimen lost deze ontbrekende moleculen dus
niet op. De ontbrekende truths vragen kandidaatgeneratie/de-novo-onderzoek;
ze kunnen niet door een betere eindrangschikker worden teruggehaald.
Dit is een panelbevinding, geen gemeten verborgen-testrecall.

Wat nu technisch anders is
--------------------------
* Eén herbruikbare volle-baselinecorrectie en een orderfunctie die de echte
  incumbent beschermt; payload blijft via rij-indices behouden.
* Een vaste, gehashte trainingsprior voor inferentie; geen stille herberekening.
* assert_feature_parity vergelijkt iedere relevante numerieke waarde per
  query/kandidaat, inclusief ontbrekende waarden en paar-dekking. Een verwisseling
  die de mediaan gelijk houdt wordt nu wel geweigerd.
* Acht remote CPU-baseline/pariteitscontroles, prior-loadercontrole en de
  echte gewijzigde driverbranch zijn PASS. Geen nieuwe GPU-run of submissie.

De volledige upstream driver-panelpariteit blijft onbewezen. Bestaande
pariteitstests herhaalden grotendeels dezelfde gereconstrueerde panelen.
De volgende modeltraining mag daarom niet opnieuw alleen een overtuigende
proxywinst als productieverbetering behandelen. Eerst identieke featurecode,
bron-/priorbinding, canonieke TRAIN/OOF-splits en een gelabelde replay van de
volledige productieketen; daarna nieuwe gate/meta-ranker en onafhankelijke
beoordeling. V39s blijft de officiële referentie.

Reproduceerbaarheid
-------------------
Code en kleine reports staan naast dit document. Grote arrays, per-view
Parquet en gegenereerde driver blijven op node2 onder
codex_v39ad_context_20261207/v39aa_regression. diagnose.py/output/report.json
bevat de bronhashes,327.0s CPU-runtime en expliciete beperkingen. De gepaarde
correctieanalyse staat in paired_repair_report.json. De aanvullende
kandidaataudit staat in candidate_loss_report.json. Geen pandas en geen GPU.
