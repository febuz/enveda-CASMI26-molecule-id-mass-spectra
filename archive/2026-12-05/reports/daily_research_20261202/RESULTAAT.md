# M4-P1 dagelijkse onderzoeksfase — 2 december 2026 (#19)

Afgerond: nieuwe vooraf geregistreerde remote pathwayprototypediagnose. Uitgevoerde Git-commit40358e3d1eb526dc64749079511343abd3017416; bron-SHA efa3bd3319c00455b0724f88ca6b5df635254930ccba718460207c0bd2c01bc4. Geen nieuwe wedstrijdinzending door deze worker. Diagnose faalt de vooraf vastgelegde vervolgpoort en blijft buiten productie.

## Nieuwe meting

8.402 singleton-metricidentiteiten, 4.214 pathways; alle603 multibron-metricgroepen uitgesloten om stereospecifieke annotaties niet samen te voegen. Vijf vooraf vastgelegde SHA256-folds; vocabulairemasker en prototypes alleen uit training. RDKit2026.03.3, stereo vóór tautomeercanonicalisatie in eerder gehashte input. Morganradius2/1024bits, vast protocol, geen sweep. Geen CASMI-labels, spectra, NIST, hergebruikt DEV of vaste holdout gelezen.

| Arm | Gemiddelde pathway-recall@10 | Eerste relevante pathway RR | Pathway top1 |
| --- | ---: | ---: | ---: |
| Train-only pathwaycentroid | 0,287284 | 0,549777 | 0,443466 |
| Exact-degree annotatiepermutatie | 0,017452 | 0,050932 | 0,017377 |
| Chemische dichtstebuur + trainingsfrequentie | 0,687431 | 0,919128 | 0,892883 |
| Alleen trainingsfrequentie | 0,350626 | 0,842543 | 0,773744 |

Centroid minus dichtstebuur: -0,400147 recall@10, identiteit-bootstrap90%[-0,405542;-0,394961]. Centroid minus permutatie +0,269832 [0,265405;0,274452]; minus frequentie -0,063342 [-0,068518;-0,057576]. Alle8402 identiteiten blijven in de noemer; niet-ondersteunde waarheden blijven tellen. De +0,01-poort tegen zowel dichtstebuur als permutatie faalt. Geen alternatieve radius/weging/cohort gezocht na deze uitkomst.

Dit bewijst geen algemene onbruikbaarheid van MetaCyc of het auteursmodel. Het is een eenvoudige structuur-naar-pathwayvoorwaarde, geen reproductie van hun MLP/MCC en geen molecuul-MRR@25. De querystructuur is bekend in deze proef. Een spectra-naar-pathwaybrug, conditionele meerwaarde boven M1/M2/M3, onafhankelijke bevestiging en CASMI-rangschikking ontbreken. De eenvoudige chemische controle is sterk; alleen beter zijn dan geschudde annotaties is onvoldoende bewijs voor een nieuwe biologische rangschikfeature.

## Uitvoering en verificatie

Node2 CPU, twee BLAS/Polars-threads, nice15, timeout300s, virtueel geheugenplafond4GiB. Runtime18,8378s; geen GPU of ander werk gestopt/gewijzigd. Bestaande auditomgeving had een incomplete NumPy-namespace: eerste poging stopte vóór fit/score met AttributeError. Foutlog behouden; nieuwe afzonderlijke omgeving met numpy2.3.5, polars1.33.1 en RDKit2026.03.3, pandas afwezig. Geen auteurscode uitgevoerd. De tweede uitvoering gebruikt byte-identieke proefcode en hetzelfde preregister; alleen omgeving hersteld.

Afzonderlijke remote Parquet-readback herberekent12 armmaten en3 delta's, controleert8402 unieke sleutels en alle foldtoewijzingen; geen afwijkingen. Dit is uitvoerverificatie door dezelfde worker, geen onafhankelijke wetenschappelijke review. Remote per-identity Parquetsha112316d991ddb4dbc0c8aeaf346804b3da41f244b8eea4a13edf9d218e860de7; blijft research-only op node2. Lokaal reportsha5c24c924c2673a952feba71a168814ba1d0eb463bd87e9b0de6068de2afabfd1 komt overeen met remote verificatie.

Remote pad: /mnt/pmem1/casmi26/research_ext/metacyc_20261202/{checkout,env,prototype_results,verification.json}. Reproductieopdracht staat in run.sh. Geen Kaggle-/Colab-test van deze methode, geen dual-platformclaim.

## Bronnen, theorie en rechten

[Huckvale en Moseley](https://link.springer.com/article/10.1186/s12859-025-06358-z) aggregeren chemische buurtschapsfeatures tot pathwayrepresentaties en classificeren compound-pathwayparen. Hun gerapporteerde MCC is een andere taak/maat dan CASMI-MRR. Het oorspronkelijke archive is niet opnieuw gedownload; Figshareversie1/file50042001 metadata opnieuw gelezen en bronhashes behouden. [Figshare-item](https://api.figshare.com/v2/articles/27317163/versions/1) vermeldt CC BY4.0. [Actueel SRI-formulier](https://bioinformatics.ai.sri.com/ptools/licensing/all-reg.shtml) staat gebruik/wijziging onder voorwaarden toe en sluit redistributie van Limited Databases uit. De toepasselijke onderliggende overeenkomst voor dit afgeleide materiaal is niet vastgesteld; geen wedstrijdexport of afgeleid model gepubliceerd. Research-only is geen juridische vrijwaring. Geen formulier geaccepteerd of licentieverzoek verstuurd.

H2e featurebestanden opnieuw rechtstreeks van node2 gelezen:57/55, verschil coconut/rk. Namen alleen bewijzen geen biologische onafhankelijkheid; BIO-priors kunnen na de rangschikker worden toegevoegd. V33-builder controleert M2-enzyme/orthology en M3-molecule/AlphaFold Parquethashes. Dit is een code-/registratiecontrole, geen nieuwe volledige join-/rechtenreplay. Eiwitstructuur, compoundidentiteit, orthologie, pathwayannotatie en gemeten/voorspeld spectrum blijven verschillende bewijstypen. Een AlphaFold-vouw is geen gemeten MS/MS-spectrum. M4-P1 gebruikt uitsluitend compoundstructuur en gecureerde pathwayannotaties; geen eiwitbewijs.

## Actuele wedstrijd- en releasestatus

Geauthenticeerd: V33a/ref59219019 COMPLETE/public0.385; V26e/ref59042373 COMPLETE0.381. Nieuwe officiële referentie0.385, relatief2%-dagdoel0.3927. V34a/ref59218818 COMPLETE0.379, V35a/ref59227154 COMPLETE0.381, V32c/ref59209792 COMPLETE0.344. V28b/ref59232085 PENDING bij eerste readback. Geen private scores ingevuld. V17/V22 historische controles; V22-M2/M3-vergelijking blijft gekwalificeerd door376/400 library-only terugvallen en byte-identieke outputs, niet als sluitend biologisch nulresultaat gepresenteerd.

Live submission-limits:1 vandaag,4 resterend,48 lifetime; geen DAILY-CODEX-20261202 receipt in de uitgelezen20 recentste inzendingen. De1 huidige daginzending staat in die lijst. Geen reservering; vóór echte submit opnieuw live quota controleren. V36/V37 en CAS9-dose blijven Claude-eigendom. Geen dry-run/GO/API-submit door deze worker; deze M4-proef levert geen geldige gerangschikte kandidaat en gebruikt geen slot.

HIGH release-risico issue17 blijft OPEN: canonical node2 submit_own SHA bf1453deda73bb944ec22dc6d61970eb8d2138011d700895e6e8f0c9b51b86ae en helper9ba8893d verschillen van main17b9d62b; niets overschreven. Positieve actuele exacte-SHA-review en gedeelde releaseguard blijven verplicht. GitNexus nieuwe standalone code: fresh index, staged risk low; FTS404/scope-extractiewaarschuwingen begrenzen dekking. Geen bestaande productieklasse/functie gewijzigd.

Relevantie: geen CASMI-kandidaatdekking gemeten. Accuratie: nieuwe negatieve pathwaydiagnose en bijgewerkte officiële scores, geen eigen molecuulwinst. Tijdigheid:18,84s diagnostic CPU, geen wedstrijdthroughput.

## Handoff

Nieuwe manuscriptbron als ongenummerde research note; exacte bronhash ter beoordeling aan bestaande AgentBus-reviewer. Laatste complete lokale editie v74 DOCX5573f135/PDFcd61e029 onveranderd; feitencontrole issue27 actief. Geen nieuw boek/render/behoudclaim tijdens deze onderzoeksfase. Bij paperfase alleen reviewed bewijs via appendpublisher aan de dan actuele complete versie, met render/visuele QA en behoudcontrole.

Volgende wetenschappelijke stap is een afzonderlijk vooraf geregistreerde query-afhankelijke spectra-naar-pathwaybrug met held-out identiteit-/aliasuitsluitingen en conditionele controles boven de actuele V33a-basis. De nu verworpen centroidvariant niet stilzwijgend heractiveren of op dezelfde data tunen. Onderliggende bronrechten eerst oplossen voor enige wedstrijdrelease. Releasefase16:00Amsterdam: claims/receipts/quota/guardreview vernieuwen; geen geldig eigen alternatief betekent dagdoel eerlijk als niet gehaald rapporteren, geen afgewezen component of andermans notebook herlabelen.
