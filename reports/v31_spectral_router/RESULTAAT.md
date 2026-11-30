# V31 aanvullende kandidaten en bronpatch

Vier aanvullingen op V27g zijn op ontwikkeldata onderzocht. Geen ervan gaf voldoende grond voor een verbeteringsclaim of officiële inzending.

| Variant | FRESHDEV verschil tegenover V27g | 90%-interval | Besluit |
|---|---:|---|---|
| A, brede spectrale router | -0,00622 | -0,01356 tot +0,00096 | afgewezen |
| B, sterke oorspronkelijke winnaar | 0,00000 | geen gewijzigde query | afgewezen |
| C, één geleerde beslisregel met identiteitgescheiden folds | -0,00557 | -0,01053 tot -0,00102 | afgewezen |
| D, A2-gewichten opnieuw gefit met identiteitgescheiden folds | -0,00092 | -0,00540 tot +0,00347 | afgewezen |

Bij D is de basisproxy 0,37055. De cross-fitted proxy is 0,36963. De afstelling op alle 300 identiteiten geeft 0,37401 op dezelfde data. De negatieve cross-fitted uitkomst voorkomt dat deze trainingswinst als onafhankelijke verbetering wordt gebruikt.

De berekeningen gebruikten de bestaande node2-panelen, zonder het downloadbare voorbeeldtestbestand voor modelselectie te gebruiken. De cijfers zijn ontwikkelproxies. Voor deze kandidaten is geen officiële score beschikbaar. Er is geen R3-selectie of nieuwe Kaggle-run gestart voor de afgewezen varianten. De normale bronpatch kan onafhankelijk van deze score-experimenten worden gebruikt.

Build.py produceert de brede router A met een complete runtimebronlijst. Build_refit.py produceert kandidaat D uitsluitend als de ontwikkelgate slaagt. Deze gate weigert de huidige negatieve uitslag. Beide builders vergelijken de runtimebronlijst met alle dataset-, kernel- en competitionreferenties uit de metadata. De afgeleide notebook registreert ook de A2-rangschikkers en hun bronafhankelijkheden. Een functionele Kaggle-validatie van mijn gewijzigde routerdriver is niet uitgevoerd, omdat de scoregate is afgewezen.

De herbouw van de panelscores heeft dezelfde beperking als het V30-onderzoek. De historische fingerprintprior nam een steekproef na een ongesorteerde deduplicatie. Hierdoor kunnen de absolute proxies licht afwijken van oudere rapporten. Elke hier getoonde vergelijking gebruikt dezelfde scores en kandidaten binnen de betreffende proef.

Code en meetresultaten zijn vastgelegd onder issue #16 op de branch research/v31-spectral-router.
