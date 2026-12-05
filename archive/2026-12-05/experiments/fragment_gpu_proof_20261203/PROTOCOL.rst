Fragmentbewijs: Colab/Kaggle GPU-ontwikkelproef, 3 december 2026
=============================================================

Opdracht: toets nieuwe verbeteringen op Colab en Kaggle GPU voordat een
competitie-inzending wordt overwogen. Geen automatische officiële inzending.

Deze eerste proef operationaliseert nieuw onderscheidend isomeerbewijs:
heuristische massa's van fragmenten na een of twee bindingsbreuken en neutral
losses, inclusief beperkte waterstofonzekerheid. Geen dissociatiebarrières,
bewezen fragmentatieroutes, volledige atoommapping of de-novogeneratie.

Referentie en gegevens
---------------------

Bevroren V26e-top60-replay, 600 groepen/300 oorspronkelijke identiteiten.
Primaire rapportage: de 108 exact-key non-MSG-identiteiten, beide klassen;
afwezige waarheden blijven nul. Non-MSG is geen bewezen cataloguszwart cohort.
Train de nieuwe ranker op de overige folds van alle 300 identiteiten.
Alle spectra en beide klassen van een canonieke identiteit delen dezelfde fold.
Canonieke identiteit: stereo verwijderen voor tautomeercanonicalisatie,
RDKit 2026.03.3, InChIKey14. Geen scaffold-disjoint claim voor deze proef.

De bestaande bronscoremodellen hebben geen volledig gecontroleerde
trainingsprovenance. OOF geldt uitsluitend voor de nieuwe ranker; de volledige
pipeline is hiermee niet onafhankelijk bevestigd. BLIND, R3EVAL, CONFIRM-200
en de 300 nieuwe fase-3-bevestigingslabels worden niet geopend.

Query's: maximaal vier bestaande spectra per mid, oplopende bronrijvolgorde;
deze vaste aggregatie wordt in beide klassen gebruikt. De inputasset bevat geen
botsingsenergie, dus deze proef toetst geen energieafhankelijkheid. Alleen
[M+H]+ en [M-H]-; volledig onondersteunde/lege groepen behouden de basisvolgorde.
Geen ware structuur of formule als modelinvoer. Structuurlabels uitsluitend
voor folds, verliesfunctie en evaluatie. Kandidatenformules begrenzen alleen
welke bestaande posities mogen wisselen.

Vaste configuratie, geen zoektocht
---------------------------------

Bindingsinventaris: eerste maximaal 24 bindingen in bestaande RDKit-volgorde;
een en twee knippen; maximaal 256 gelijkmatig gespreide unieke massa's per
knipniveau. Massa's gebruiken de oorspronkelijke atoom-/H-inventaris; geen
claim van chemisch gevalideerde fragmentionen. H-verschuivingen -1/0/+1.
64 intensiefste gemeten productpieken; precursorvenster 1,5 Da uitgesloten.
Tolerantie max(0,003 Da, 20 ppm); matching float64, CUDA.

16 kenmerken: gemiddelde en maximum over ondersteunde spectra van acht
piek-/loss-/dekkingkenmerken. Per formulegroep standaardiseren zonder labels.
Ranker 16->16 tanh->1; basisoffsetcoefficient 1; residuele uitgang nul gestart;
Adam lr 0,003, 60 epochs, L2 0,01, vijf folds, seed 20261203. Iedere trainbare
querygroep krijgt gelijk totaal paarsgewijs gewicht. Geen hyperparameterkeuze,
geen selectie tussen epochs. Basis-, geleerde en geschudde arm. De geschudde
arm verwisselt gezamenlijke kenmerkvectoren binnen query/formule en krijgt
dezelfde trainingsconfiguratie en beginseed.

Primaire vergelijking: klasse3 non-MSG MRR@25 geleerd minus basis.
10.000 gepaarde canonieke-identiteitsbootstrapdraws, 95%-interval, conditioneel
op de uitgevoerde fits; geen volledige hertrainingsonzekerheid. Klasse2 apart.
Geen onbekende officiële klassegewichten invullen. Geen leaderboardvoorspelling.

Ontwikkelgate: klasse3-delta >= +0,010, 95%-ondergrens > 0, betere MRR dan de
geschudde arm, klasse2-95%-ondergrens >= -0,005. Ook bij slagen is een nieuwe
productiegetrouwe, ongeopende bevestiging verplicht. Dit is geen officiële GO.
Bij falen geen gewichten zoeken op deze uitslag en geen inzending.

Platformtoets en middelen
------------------------

Eerst functionele fixtures remote op Kaggle CPU. Colab T4 voert de nieuwe
GPU-kenmerkberekening en training uit, inclusief CPU/GPU-fixtures en echte
querymatchingpariteit (<1e-6 absolute afwijking). Kaggle GPU voert exact dezelfde
bron en inputs uit. Bind iedere uitslag aan bron-, invoer- en checkpoint-hashes;
vergelijk kenmerken, OOF-MRR, modeluitgangen en volgorde. Cross-platform
reproductie is geen onafhankelijke datasetbevestiging.

Plafond: een uur Colab T4 en een uur Kaggle GPU voor deze proef, inclusief
voorbereiding; geen andere jobs stoppen. Geen lokale modeltests of grote data.
Pandas wordt niet gebruikt. Alleen kleine rapporten komen terug naar de laptop.
Checkpoints en volledige OOF-tabellen blijven remote/private assets.

Afzonderlijke fase-3-status
--------------------------

Metadatafreeze develuse/casmi26-phase3-black-metadata-freeze/2 is COMPLETE;
de vier kleine rapporten zijn exact teruggelezen, hashes en 15 checks geslaagd.
500 DEV en 300 CONFIRM, gelijke strata; nul overlap met de opgegeven inventarissen.
Volledigheid van blootstellingsprovenance blijft een aparte open controle.
Oude modellen zijn niet toegestaan als bevestigende referentie. Voor fase-3-
training blijven het referentiehertrainingsplan, nieuwe modelconfiguratie,
volledige provenancecontrole en runtime-/foutbeleid G0a-voorwaarden.
Deze ontwikkelproef opent of versoepelt die fase-3-gate niet.
