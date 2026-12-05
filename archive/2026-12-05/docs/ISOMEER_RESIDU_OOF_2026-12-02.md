# Residuele isomeerrangschikker: uitgevoerde proef


## Uitgevoerde isomeerproef: residuele OOF-rangschikker, 2 december

De vervolgproef is vóór uitvoering bevroren in commit 2ca69fd, bronhash
6c9c5ab9ba3cca3e250ff9b9b6e8de0b71d3f3ceb4b2415168fd0e6dc1b0fe3f.
Kaggle CPU `develuse/casmi26-isomer-residual-oof-20261202/1` is COMPLETE;
de broncel is na afloop exact teruggelezen. Dit is nieuw uitgevoerde modeltraining
en evaluatie op hergebruikte DEV, geen nieuwe onafhankelijke bevestiging.

De rangschikker leert twee residuele gewichten voor ICEBERG- en GLACIER-cosines.
De basiscoëfficiënt blijft één. Alle scores worden binnen de formulegroep met
de sample-standaardafwijking genormaliseerd; alleen structuren met dezelfde
formule kunnen plaatsen wisselen. De convex paarsgewijze logistieke verliesfunctie
heeft vast L2=0,1. Elke trainbare querygroep krijgt gelijk gewicht. Vijf folds
houden dezelfde identiteit en beide klassen samen. Elke voorspelling komt van
een model dat deze identiteit niet in de rankertraining heeft gezien. Er is
geen gewichtsrooster, hyperparameterzoektocht of selectie uit meerdere fits.

De proef omvat alle 108 exact-key non-MSG-identiteiten, 216 klassegroepen.
Waarheid die ontbreekt uit de pool blijft als nul meetellen. Non-MSG is geen
bewezen cataloguszwart cohort. Uitsluiting van canonieke aliases en onafhankelijkheid
van alle bronscoremodellen zijn niet aangetoond; OOF geldt hier voor de nieuwe
rangschikker en niet automatisch voor het gehele systeem. Klasse1 en de echte
V33a-kandidaatroute zijn niet getest.

| Arm | Klasse2 MRR@25 | Klasse3 MRR@25 |
|---|---:|---:|
| Bevroren basis | 0.503516 | 0.231510 |
| Vaste ICE 0,5 | 0.527893 | 0.234482 |
| Vaste ICE+GL elk 0,5 | 0.504107 | 0.239011 |
| Geleerd residu, OOF | 0.502975 | 0.227114 |
| Geleerd residu, geschudde signalen | 0.511993 | 0.230945 |

De vooraf gekozen primaire klasse3-delta van geleerd residu versus basis is
**−0,004397**, descriptief CI90 **[−0,013633; +0,000777]**. Klasse2 verschuift
met **−0,000541**, CI90 **[−0,010287; +0,009205]**. In klasse3 verbeteren twee
querygroepen en verslechteren er drie; één bestaande top1 gaat verloren en er
komt geen nieuwe top1 bij. Ook het contrast met de geschudde controle levert
geen overtuigend positief spectraal effect op. De interne W_COMP-verandering
is −0,002526 en W_C2 −0,001177. Dit zijn onvolledige klassegewichten, geen
geobserveerde officiële scoreveranderingen.

De tien optimalisaties convergeren met gradientnorm onder 1e-6. Beide vaste
forwardarmen reproduceren hun eerdere klasse-delta's binnen 1e-12; de basisscores
zijn gelijk aan de vorige diagnose. Alle 216 kandidaatsets en formuleposities
blijven behouden. De workerduur is 2,39 seconden, exclusief Kaggle-opstart en
gegevensmontage; er is geen nieuwe forwardinferentie gedraaid. De 10.000
bootstrapdraws trekken identiteiten met beide klassen samen, conditioneel op
de bestaande OOF-fits. Zij omvatten geen volledige hertrainingsonzekerheid of
correctie voor de secundaire contrasten.

**Besluit: deze vaste residuele variant niet promoveren.** De primaire richting
wordt niet gehaald. Geen nieuwe gewichten zoeken op deze uitslag, geen opening
van CONFIRM-200 en geen competitie-inzending. De grote oracle-ruimte bewijst
niet dat twee bestaande cosines die ruimte kunnen benutten. Dit resultaat
verwerpt de geteste rankerconfiguratie, niet elke spectrale isomeermethode.

Een inhoudelijk volgende hypothese moet nieuw onderscheidend bewijs toevoegen,
zoals energieafhankelijke fragment- of neutral-loss-residuen. Dat vraagt eerst
beschikbare piekvoorspellingen en herkomst-/aliascontrole, gevolgd door één nieuw
vooraf vastgelegde proef. De aanvullende-kandidatenarm en de 2x2-combinatie zijn
in deze run niet uitgevoerd. De bevestigingsset blijft behouden voor een kandidaat
die voorafgaande ontwikkeltoetsen wel doorstaat.

Bewijs: `reports/isomer_residual_oof_20261202/{validation.json,result/isomer_residual_oof.json}`;
protocol en uitvoerbare code in `experiments/isomer_residual_oof_20261202`.
De paperbron is aangevuld; de bestaande PDF is niet opnieuw opgebouwd.
