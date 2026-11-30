# 120. V28: van vaste scoremengsels naar betrouwbaarheidsbewuste rangschikking

## 120.1 Van één gewicht naar een toetsbare keuze

Een kandidaat-rangschikker combineert vaak meerdere signalen: overeenkomst met een spectra-bibliotheek, een fragment-ranker, een fingerprintmodel en biologische of chemische context. Een vaste gewichtscombinatie is eenvoudig te reproduceren, maar veronderstelt dat elk signaal voor elk spectrum even betrouwbaar is. Die aanname is zwak wanneer de kandidaatdekking, het aantal bruikbare pieken en de ondersteunde modelkanalen per query verschillen.

V28 behandelt de versiegeschiedenis daarom als een reeks afzonderlijke hypothesen. De bestaande V26e-uitvoering blijft de controle. Een wijziging uit V27 wordt pas opgenomen wanneer zij op dezelfde queries en dezelfde kandidaatverzamelingen een verbetering laat zien, met behoud van expliciete uitval- en runtime-informatie. Een module die geen verbetering levert, wordt uitgeschakeld; het feit dat zij theoretisch zinvol klinkt, telt niet als resultaat.

De praktische analogie is een panel van deskundigen. Een deskundige die voor een bepaald spectrum geen relevante informatie heeft, hoort weinig gewicht te krijgen. Het gewicht moet worden afgeleid uit eigenschappen die vóór kennis van het antwoord beschikbaar zijn: bijvoorbeeld de marge tussen de eerste twee scores, de spreiding van kandidaat-scores, de piekkwaliteit en het aantal toepasbare modellen.

## 120.2 Wat V27 wel en niet heeft aangetoond

De openbare resultaten laten zien waarom V28 modules gescheiden houdt.

| Signaal of variant | Geobserveerd resultaat | Interpretatie voor V28 |
|---|---:|---|
| V27c netwerk, tegenover V26a | 0,376 tegenover 0,377 | De vaste netwerkbijdrage wordt niet als standaardgewicht overgenomen. |
| V27e netwerk, tegenover V26e | 0,378 tegenover 0,381 | Het signaal blijft hoogstens een afzonderlijke feature-ablatietoets. |
| V27f E5-herweging, FRESHDEV cross-fit | totaal +0,01200; 90%-interval [+0,00601, +0,01823] | Veelbelovend totaalresultaat, maar niet uniform robuust: klasse 2 −0,02155, klasse 3 +0,02965. |
| V27f exacte gewichten | gefit op de volledige FRESHDEV-set | Vereist een onafhankelijke, bevroren evaluatie voordat die vaste gewichten worden gepromoveerd. |
| V27f cache-first identiteitssleutel (F1a) | bytegelijkheid gemeld op 12 moleculen; circa 40% kortere tijd | Alleen een runtimehypothese. Nodig: bredere outputpariteit; geen MRR-winst claimen. |
| Testquery-netwerkprecisie | 3,4% analoge randen volgens de geregistreerde diagnose | Geen vaste netwerkboost. Een labelvrije buurfeature is alleen toetsbaar met een shuffled-neighbor-controle. |
| V27b ICEBERG/GLACIER | modelherkomst van publieke checkpoints gecontroleerd; geen overtuigende leaderboardwinst aangetoond | Alleen optioneel en met expliciete ondersteunde/ontbrekende gevallen. |

Deze tabel onderscheidt een officiële leaderboardscore van een ontwikkelmeting en een implementatiemeting. De FRESHDEV-delta is geen leaderboardverbetering. De V27f-kernel stond tijdens de review op `RUNNING`; de Kaggle-inzendingslijst bevatte nog geen V27f-receipt. Daarom beschrijft deze monografie V27f als een kandidaat en niet als een voltooid resultaat. De projectregistratie en de onafhankelijkheidsbeperkingen staan in `docs/AUDIT_2026-11-19.rst` en GitHub-issues #12 en #14.

Dezelfde uitvoer laat zien dat de geschatte gewichten niet volledig stabiel waren tussen de twee trainingshelften: het gewicht van component `B` was 0,10 in de ene helft en 0,30 in de andere; component `S` verschoof van 0,15 naar 0,25. Het fit op alle FRESHDEV kiest vervolgens 0,10 en 0,15. Dit kan een echt verschil tussen querygroepen weergeven, maar kan ook uit beperkte steekproefomvang en modelkeuze volgen. De beschikbare gegevens maken die verklaringen niet van elkaar los. De verschuiving motiveert de vooraf beschreven betrouwbaarheidsgate; zij bewijst niet dat de gate beter zal werken.

## 120.3 De V28-meta-rangschikker

V28 houdt de V26e-kandidaatpool vast. Zo meet een rangschikkingsarm primair of kandidaten beter worden geordend; zij kan haar winst niet verhullen achter een andere kandidaatgenerator. Voor query `q` en kandidaat `c` bevat de invoer onder andere de V26e-rang, de componenten van de V27f E5-score, CAS9-compatibiliteit, eventuele labelvrije buursteun en optionele voorwaartse spectra-scores. Ontbrekende of niet-ondersteunde waarden krijgen zowel een expliciete reden als een beschikbaarheidsindicator.

De primaire score kan door een LambdaRank-meta-model worden geschat:

$$
\hat{s}(q,c)=f_\theta\bigl(x_{V26e},x_{E5},x_{CAS9},x_{graph},x_{forward},m\bigr),
$$

waar `m` de toepasbaarheidsmaskers bevat. Het model ziet uitsluitend features die op het moment van voorspellen beschikbaar zijn. Iedere score- en featuretransformatie wordt binnen de ontwikkelvouw bepaald, zodat een querygroep haar eigen antwoord niet kan beïnvloeden via normalisatie, rangschikking of modeltraining.

De hoofdvergelijking is gepaard: elke arm krijgt dezelfde identiteiten, dezelfde queryspectra, dezelfde kandidaat-ID's en dezelfde vooraf vastgelegde volgorde. Een aparte kandidaatdekkingstabel meldt of het juiste antwoord beschikbaar was. Een dekkingstoename en een rangverbetering zijn verschillende effecten en worden niet samengevoegd.

## 120.4 Voorwaardelijk gebruik van de V27f-score

Het V27f-resultaat suggereert dat een E5-mengsel gemiddeld kan helpen, maar dat de richting per groep verschilt. Daarom onderzoekt V28 een query-afhankelijke betrouwbaarheids-gate in plaats van één nieuw globaal gewicht.

Noem het verschil tussen E5 en de V26e-score:

$$
d(q,c)=s_{E5}(q,c)-s_{V26e}(q,c).
$$

Een gate `g(q)` tussen nul en één bepaalt hoeveel van dat verschil wordt gebruikt:

$$
s_{V28}(q,c)=s_{V26e}(q,c)+g(q)d(q,c),\qquad
g(q)=\sigma\bigl(w_0+w^\top u(q)\bigr).
$$

De vector `u(q)` bevat uitsluitend antwoordvrije meetkenmerken: de marge tussen de hoogste V26e-scores, de genormaliseerde entropie van de E5-kandidaatverdeling, piekaantal en intensiteitskwaliteit, en het aandeel toepasbare scorekanalen. Voor de entropie geldt `p(q,c)=softmax(z_q(s_E5)/τ)` en `H(q)=−Σ_c p(q,c)log p(q,c)/log(n_q)`. De temperatuur `τ` en gateparameters worden uitsluitend binnen de binnenste identiteitssplits gekozen.

De gate is geen aangenomen verbetering. Zij wordt vergeleken met twee vaste eindpunten (`g=0` en `g=1`) en met dezelfde gate-features die per querygroep zijn geschud. Als zij de eindpunten niet buiten de trainingsvouwen verslaat, wordt de gate verworpen. Dit voorkomt dat een flexibele module alleen de reeds bekeken ontwikkelgevallen memoriseert.

## 120.5 Vouwopzet en foutpreventie

Alle spectra van dezelfde molecuulidentiteit blijven in één vouw. De buitenste identiteit-vouwen schatten prestaties; de binnenste vouwen kiezen hyperparameters. Het uiteindelijke onafhankelijke holdout wordt slechts eenmaal geopend nadat model, featurelijst, drempels en interpretatieregel zijn bevroren. Panelen die eerder voor modelkeuzes zijn gebruikt, worden als ontwikkeldata aangeduid, ook als zij destijds “vers” werden genoemd.

De belangrijkste negatieve controles zijn:

1. **Spectrumwissel:** de CAS9-score wordt opnieuw berekend met een queryembedding van een andere identiteit. Een vermeende winst die blijft bestaan na deze wissel wijst niet op de juiste spectrale koppeling.
2. **Geschudde buren:** de querygraph wordt tussen identiteiten verwisseld. Een winst die niet verdwijnt, kan op prevalentie of data-ordening berusten.
3. **Geschudde gate-invoer:** de betrouwbaarheidskenmerken worden tussen query's verwisseld. De echte gate moet beter presteren dan deze controle.
4. **Rank-1-beleid:** de vastgezette bibliotheektreffers behouden hun eerste plaats in de primaire arm. Het verplaatsen van rank 1 wordt als afzonderlijke policy-ablatietoets gerapporteerd.
5. **Identiteits- en broncontrole:** query-identiteiten worden uitgesloten uit relevante trainingsfolds; alle publieke assets, licenties, hashes en modelcheckpoints worden in lineage vastgelegd. NIST-data blijven uitgesloten.

De steekproefeenheid voor onzekerheid is de molecuulidentiteit, niet de kandidaatrij. De primaire uitkomst is gepaarde verandering in MRR@25. Daarnaast worden top-1-accuraatheid, Recall@25, kandidaatdekking, klasse-/bron-/adductrobuustheid en wandtijd apart gemeld. RMSE is geen officiële CASMI-score en wordt alleen gerapporteerd als vooraf een betekenisvolle continue doelvariabele is vastgelegd.

## 120.6 Beslisregel en bewijsstatus

De huidige ontwerpgrens voor V28 is `ΔMRR@25 ≥ +0,004`, een positieve 90%-ondergrens, geen vooraf gedefinieerde groep met verlies onder `−0,010` en geen materiële daling in Recall@25. Dit is een onderzoeksdrempel, geen officiële regeling van de wedstrijd. Ook een resultaat dat de drempel haalt, blijft voorlopig totdat de onafhankelijke holdout en een latere officiële score afzonderlijk zijn gelezen.

CAS9-featuregebruik is bovendien afhankelijk van een afzonderlijke CPU-pariteitspoort voor zowel de bi-encoder als de JEPA-score. Het uitschakelen van de PyTorch-MHA-fastpath is op zichzelf geen pariteitsbewijs. Tot een bewaarde vergelijking van trainingsreferentie en productie-inferentie bestaat, blijft CAS9 uit de rangschikking. Hetzelfde geldt voor R3-panelen met een strikte `pass:false` in het ruwe pariteitsrapport: een aparte acceptatie van kandidaat-/labelpariteit verandert die status niet in exacte numerieke pariteit.

V28 is dus geen verzameling van alle aantrekkelijke modellen. Het is een vooraf begrensde vergelijking waarin V27-signalen expliciet aanwezig zijn, maar alleen op basis van reproduceerbare, gepaarde en lekvrije uitkomsten mogen bijdragen. De eerste technische mijlpaal is niet een hogere score, maar een betrouwbare experimentele tabel die voor elke component laat zien: welke informatie zij gebruikt, op welke query's zij toepasbaar is, welke verandering zij veroorzaakt en hoeveel rekentijd daarvoor nodig is.
