Biologielaag en voorwaartse modellen: vaste interactieproef
=========================================================

De vooraf bevroren proef is op Kaggle CPU COMPLETE:
develuse/casmi26-biology-ice-fixed-pool-interaction/1. De broncel is exact
teruggelezen. Bron-SHA256 f188d2e7dbf3ca1e339df9d34a7c56a686f7f1582888bb931a5034e7ad412b75.
BIO M2+M3=0,28, ICE=0,5 en GL=0,5; geen afstemming van gewichten.

Op de 108 identiteiten met exact-key-MSG-vlag false, gezamenlijk getrokken
over 216 klassegroepen, is de primaire extra W_COMP-winst van ICE boven
BIO +0,003772, CI90 [-0,004882; +0,012870]. De extra winst van ICE+GL
boven BIO is +0,002073 [-0,009740; +0,013950]. Beide omvatten nul.
De klasse-2-delta is respectievelijk +0,010549 en -0,010613.

Het contrast joint - BIO - forward + base is voor ICE -0,002737
[-0,005495; -0,000060] en voor ICE+GL -0,002170 [-0,004463; -0,000296].
Op deze proef zijn de losse effecten dus niet optelbaar. Dit zijn
verkennende contrasten zonder correctie voor meerdere vergelijkingen.

BIO+ICE versus base geeft +0,013613 [0,002610; 0,025557], maar BIO alleen
geeft al +0,009840 [0,003207; 0,018138]. De eerste uitkomst bewijst daarom
geen afzonderlijke meerwaarde van ICE. De contrasten tegen een vaste shuffle
van forward-scores binnen formulegroepen blijven eveneens onzeker:
ICE +0,008988 [-0,002717; 0,021035], ICE+GL +0,008720 [-0,007386; 0,024450].
De shuffle behoudt kandidaat- en scorebudgetten; dit is geen permutatietoets.

Over alle 300 identiteiten lijken de extra forward-effecten groter:
ICE boven BIO +0,016521 en ICE+GL +0,025431. De bekende MSG-blootstelling
maakt deze grootheden ongeschikt voor een onbevooroordeelde voorspelling
van identificatie bij nieuwe structuren.

De kandidaatsets zijn vastgezet op de V26e-top60. De BIO-bonus wordt op
deze 60 toegepast; de echte pre-BIO-top150-poort en eventuele veranderingen
in de top60 zijn niet uit deze cache te reconstrueren. Dit is dus een
interactieproxy, geen volledige V33/V36-replay. Klasse 1, nieuwe kandidaat-
dekking, alle canonieke/tautomere uitsluitingen, een ongeopend cohort en
volledige inferentietijd blijven buiten deze proef.

Praktische gevolgtrekking: geef de volledige gepaarde V33a+ICE-toets
voorrang bij de volgende controle. Tel losse DEV-winsten niet op tot een
officiële scorevoorspelling. De bestaande builder en V36-bestanden zijn
door deze proef niet gewijzigd; er is geen extra competitief slot gebruikt.
Kaggle bevestigt apart V33a/ref59219019=0,385 en V34a/ref59218818=0,379
op 22:28 UTC. De M6-toevoeging van V34a blijft daarom uit de volgende basis.
