Doel 0,485 binnen 48 uur: gemeten vertrekpunt en vervolg
=====================================================

Stand 6 december 2026, 00:12 UTC. Issue 78.

De geauthenticeerde Kaggle-API bevestigt V39s op 0,385, ref 59387036.
V39u kwam uit op 0,378 en V39w op 0,346. V39t, ref 59412908,
is PENDING en telt niet als gemeten verbetering. V39y is RUNNING;
de onafhankelijke bronreview is begonnen, de uitvoerreview nog niet.
De opdracht is 0,485 uiterlijk 8 december rond 00:01 UTC: +0,100
absoluut, circa 25,97 procent relatief. Dit is geen gegarandeerde uitkomst.

Een reeds gestart CAS9-100M-model gebruikt beide node2-GPUs via DDP.
De log meldt 2.419.359 fold-safe spectra en 272.700 identiteiten.
Dit is een trainingsstart, geen gevalideerd checkpoint of rankerwinst.
Een bestaande afzonderlijke eigen-FPNet-campagne draait op Kaggle.
Geen dubbele replay of extra GPU-job is gestart voor deze diagnose.

Foutenbudget: uitgevoerd, geen nieuw model
----------------------------------------

loss_budget.py uit commit cf853ea draaide werkelijk op node2 CPU met
maximaal vier Polars-threads. Broncode- en databestandhashes staan in
loss_budget_report.json. De gerapporteerde rekentijd is 0,466 seconde,
exclusief SSH, checkout en transfers. Geen pandas, geen fitting, geen
geopende holdout en geen veranderde kandidaten.

Het bestaande gereconstrueerde E5 R3DEV-panel omvat 750 querygroepen,
300 identiteiten en 596.240 kandidaatregels. Identiteiten komen in
meerdere klassen voor; de klassenoemers mogen daarom niet als afzonderlijke
identiteiten worden opgeteld. Alle oorspronkelijke querygroepen zijn via
het universebestand meegenomen, ook als zij leeg zouden zijn geweest.

======================  =======  =======  =======  =======
Maat                    Totaal   Klasse1  Klasse2  Klasse3
======================  =======  =======  =======  =======
Queries                 750      150      300      300
Geselecteerde recall    0,8800   0,8667   0,9300   0,8367
Gereconstrueerde MRR25  0,5068   0,7323   0,5973   0,3035
Waarheid ontbreekt      90       20       21       49
Waarheid onder rang25   73       1        19       53
======================  =======  =======  =======  =======

Deze klassennamen zijn de panelstrata, geen lipide-, suiker- of
organismeklassen. Het panel is hergebruikt DEV en niet productie-V39s.
Er is geen officiële score uit dit panel afgeleid. Onbekende upstream
blootstelling en ontbrekende productiepariteit blijven beperkingen.

De geselecteerde-poolrecall is 0,8800. Het beschrijvende verlies is dus
0,1200 door afwezigheid en 0,3732 door rangschikking. Zelfs bij volledige
bescherming van iedere bestaande eerste kandidaat is de label-oracle
MRR maximaal 0,6433: +0,1365 op dit panel. Een oracle kent de waarheid;
dit getal is geen realiseerbare voorspeller of bewijs voor +0,100 op Kaggle.

Een belangrijke negatieve bevinding: een sterke bibliotheekscore alleen
is geen voldoende reden voor een definitief antwoord. Bij de vooraf
gekozen dmax >= 0,70 waren 4 van 86 locks in klasse1 onjuist en alle
21 respectievelijk 33 in klasse2 en klasse3 onjuist. Bescherming van een
bestaande rang1 om regressies te begrenzen is iets anders dan certificeren
dat dit molecuul juist is. De eerdere M8-audit accepteerde 0 van 506
gevallen; GPU-besparing door gecertificeerde CPU-exit is dus niet bewezen.

Werkvolgorde tot de deadline
---------------------------

* Eerst de dagelijkse release: V39y door de bestaande bouwer laten
  afronden, exacte bevroren bron en uitvoer beoordelen, provenancefout
  in het overgenomen runmanifest expliciet oplossen, canonical guard
  en onafhankelijke GO, daarna officiële receipt en score apart vastleggen.
  Geen byte-identieke V39v als opvulling en geen overname van de submitrol.
* Binnen de eerste zes uur: productiegetrouwe querypools en broncontracten
  vastleggen. Kandidaten die niet aanwezig zijn vragen generatie/retrieval;
  aanwezige lage kandidaten vragen rangschikking. Beschermde kop en
  herordening van de staart blijven afzonderlijke experimenten.
* Binnen 24 uur: lopende CAS9-training op loss, throughput, checkpoint-
  integriteit en onafhankelijke validatie controleren. Daarna pas een
  volledige, eigen modelversie testen; geen elk-epoch GPU-replays.
  FraGNNet blijft in voorbereiding zolang CAS9 beide GPUs nodig heeft.
* Binnen 36 uur: één vooraf geselecteerde combinatie bevestigen op een
  onaangeroerd, identiteit- en aliasgescheiden cohort. Querybrede
  score-normalisatie, interacties en hogere momenten zijn kandidaten
  voor features, geen vooraf bewezen scorewinst. Geen nieuwe drempels
  kiezen op de bevestigingsset of op de wedstrijdtest.
* Voor het einde van 48 uur: alleen een complete, beoordeelde versie
  indienen, met exacte bronhash, invoerlineage, klassenevidence en
  officiële teruglezing. Is 0,485 niet gehaald, rapporteer de echte score
  en negatieve resultaten; hernoem proxies niet tot wedstrijdverbetering.

De oorspronkelijke V39s-inzending blijft beschikbaar als referentie.
Een nieuwe major blijft geblokkeerd totdat de huidige familie officieel
COMPLETE minstens 0,390 haalt. Het ambitieuze doel verandert die regel niet.

Teruggevonden eerdere features en beslislaag
------------------------------------------

De M7-proef van 1 december genereerde al momenten tot orde zes en
hogere interacties. Zij draaide op Colab L4, maar alle drie armen waren
negatief op het hergebruikte DEV-panel: -0,0064 voor lineaire kanalen,
-0,0132 voor hogere interacties en -0,0098 voor spectrale conditionering.
Daarom wordt die proef niet als nieuwe winst gepresenteerd of herhaald.
Bron: archive/2026-12-05/reports/moments_interactions_20261201/RESULTAAT.md.
Een volgende featureproef moet aantoonbaar een andere hypothese toetsen,
zoals kandidaatgebonden fragmentfouten op productiegetrouwe querypools.
