# Centrale resultaten en onafhankelijke bevestiging

**De uitkomst in gewone woorden**

De hoogste voltooide openbare score is 0,341 voor V12. De livecontrole op 24 november toont V14, V15, V16 en V17 als PENDING; zij hebben nog geen openbare score. Nieuwe ontwikkelresultaten kunnen daarom nog niet als verdere officiële vooruitgang worden beschreven.

De belangrijkste praktische les is dat we drie vragen apart moeten beantwoorden. Vinden we het juiste molecuul? Zetten we het voldoende hoog? En blijft dat voordeel bestaan wanneer de oefenidentiteiten en rekentijd veranderen? De tabellen hieronder geven per resultaat aan welke van deze vragen daadwerkelijk is onderzocht.

## Welke vraag deze synthese beantwoordt

De centrale empirische vraag is of nieuwe informatie de juiste moleculaire connectiviteit hoger rangschikt op ongeziene moleculen. De officiële wedstrijdscore, een ontwikkelvergelijking en een uitvoercontrole beantwoorden elk een deel van die vraag. Dit hoofdstuk brengt de meetresultaten samen, maakt hun onderlinge grenzen expliciet en beschrijft de nog benodigde onafhankelijke bevestiging. De gegevens zijn op 24 november 2026 opnieuw via de geauthenticeerde Kaggle-API gecontroleerd.

Voor de competitie zijn V9–V13 voltooide inzendingen met een publieke MRR@25; daarnaast zijn op 23 november V14 (`58794398`, H1-PCP300) en V15 (`58795195`, H1-PCP150) officieel ingediend en nog in beoordeling (`PENDING`); ook V16 (`58801148`) en V17 (`58801152`) zijn inmiddels ingediend en staan op `PENDING`. Zie ook het versieregister. De verborgen referenties en molecuulgebonden scores zijn daarbij niet beschikbaar voor de eigen analyse. De openbare totaalscore kan daarom niet achteraf naar polariteit of stofklasse worden uitgesplitst. Zulke uitsplitsingen vragen een eigen gelabeld validatiepaneel met aantoonbare uitsluiting uit training en modelkeuze.

## Centrale tabel van officiële inzendingen

| Versie | Inzendingsreferentie | Publieke MRR@25 | Verandering tegenover vermelde referentie | Eerste wijziging die de vergelijking onderzoekt |
|---|---|---|---|---|
| V9 | 58699932 | 0,313 | Referentie | R+fp met eigen documentatieprior zonder harde bibliotheekpoort |
| V10 | 58714147 | 0,334 | +0,021 tegenover V9 | Eenstaps biosynthetische uitbreiding met ouderprior |
| V11 | 58726472 | 0,328 | −0,006 tegenover V10 | Uitbreiding alleen onder een bibliotheekgelijkenisdrempel |
| V12 | 58734466 | 0,341 | +0,007 tegenover V10 | Toevoeging van de eigen PubChem-kandidatenlaag |
| V13 | 58745805 | 0,335 | +0,001 tegenover V10 | Nulprior voor de uitbreiding in plaats van de ouderprior |

De status van alle vijf inzendingen is COMPLETE. De decimalen zijn de door Kaggle gerapporteerde openbare waarden. Kleine verschillen, waaronder V13 minus V10, worden niet geïnterpreteerd alsof de volledige onzekerheid uit drie decimalen afleesbaar is. Een vergelijking op één openbaar deel kan een richting aanwijzen, maar levert geen molecuulgebonden betrouwbaarheidsinterval op.

V12 heeft de hoogste waargenomen publieke score. De vooraf vastgelegde X7-adoptieregel eiste echter ten minste V10 plus 0,020, dus 0,354. De uitkomst 0,341 voldoet daar niet aan. Voor modelselectie moeten we daarom de begrippen hoogste waargenomen score en door de eigen validatiepoort gekomen kandidaat afzonderlijk blijven gebruiken. Een nieuw gekozen drempel na de uitslag zou de oorspronkelijke toets veranderen.

Een eenvoudige berekening geeft de praktische omvang. De stijging V9→V10 is 0,021/0,313 = ongeveer 6,7% relatief. V10→V12 voegt 0,007/0,334 = ongeveer 2,1% toe. Deze percentages beschrijven de openbare scoreverhouding. Zij zijn geen percentages extra correct geïdentificeerde moleculen, omdat MRR meerdere rangen gewogen meetelt.

## Centrale tabel van eigen ontwikkelproeven

| Proef | Populatie en maat | Waargenomen resultaat | Bewijsstatus |
|---|---|---|---|
| T9-E1 | 300 hergebruikte NP DEV-identiteiten; echte novel-conditie | MRR novel 0,128; top-1 ongeveer 9,7%; gemapte winst +0,066. Dit is de ongecorrigeerde behandeling: de teruggevonden waarheid hield eigen documentatieprior en COCONUT-vlag. Gecorrigeerd, zoals productie het doet: MRR novel 0,037 en vertaalde winst ongeveer +0,017, overeenkomend met de officiële +0,021 | Ontwikkelbewijs, geen verse bevestiging (correctie 23-11, zcode). *Correctie 24-11:* rk en fusion droegen nog de COCONUT-vlag van de waarheid. De herberekening in HX-00b verandert klasse 3 met hoogstens 0,003 en de conclusie blijft staan. Het gaat wel om hergebruikte DEV-panelen zonder onafhankelijke bevestiging (AUDIT, "HX-00 result"; bus #282) |
| X2 unieke toewijzing | Dezelfde NP DEV-bron; twintig pseudo-testtrekkingen | Gemiddelde MRR-winst +0,001667 | Doorgangsdrempel 0,011 niet gehaald |
| X4 gelijk kanaalgemiddelde | Hergebruikte NP DEV; minimum van vooraf vastgelegde mengproxies | Schoon −0,06408; verstoord −0,06626 | Verworpen in deze evaluatie |
| X5 rang-1-bescherming | Gekruiste selectie over DEV-helften | Minimum schone proxy +0,002278; verstoord 0,00000 | Doorgangsdrempel niet gehaald |
| Fingerprint-staart | Hergebruikte NP DEV; rang 1 en top-25-lidmaatschap behouden | Minimum schone proxy −0,02486; verstoord −0,03028 | Verworpen in deze evaluatie |
| Fragment-staart | Dezelfde uitgangslijst en populatie | Minimum schone proxy −0,02188; verstoord −0,02432 | Verworpen in deze evaluatie |
| Begrensde tweede generatiestap | Eerder gebruikte held-out NP-identiteiten; kandidaatdekking | Eén extra geregenereerde structuur bij 3.521.789 extra kandidaten | Verkennende dekking, ranking niet gemeten |

Voor deze tabel zijn de resultaten direct gelezen uit `docs/AUDIT_2026-11-19.rst`, `reports/competitor_checks_20261123/out/x_experiments.json`, `reports/tail_reorder_20261123/out/tail_reorder.json` en `reports/two_step_probe/np_expansion_manifest.json`. De laatste rij meet de kandidaatgenerator en heeft geen MRR-uitkomst. Het ontbreken van een rankingmeting krijgt daarom geen numerieke nul.

In gewone woorden leverde de grote tweede generatie vrijwel geen extra antwoorden op. De twee staartproeven behielden de eerste keuze, maar zetten sommige juiste antwoorden op lagere vervolgposities. De negatieve MRR-verandering volgt daaruit zonder dat top-1 hoeft te veranderen. Deze mechanische verklaring moet in een molecuulgebonden foutanalyse worden getoetst voordat specifieke chemische oorzaken worden aangewezen.

## Voorspelling tegenover realiteit

De prospectieve scoreverwachting voor T9 gebruikte een mengmodel. Laat $\Delta m_1$ en $\Delta m_2$ de verandering in bekende en catalogusgedekte groepen zijn, en $m_3$ de MRR in de nieuwe, door generatie teruggevonden groep. De gebruikte vertaling was

$$
\Delta\widehat L=0.25\Delta m_1+0.20\Delta m_2+0.55m_3.
$$

Deze gewichten zijn aannamen voor een leaderboardproxy. Zij zijn geen waargenomen aandelen van de verborgen evaluatiepopulatie. Iedere voorspellingsfout kan dus voortkomen uit een andere groepsmix, lagere kandidaatdekking, lagere conditionele rangschikking of een combinatie daarvan.

| Versie | Vooraf geregistreerde verwachting | Officiële uitkomst | Afwijking of venstercontrole |
|---|---|---|---|
| V9 | Oorspronkelijk 0,317; bijgewerkt vóór indiening naar circa 0,305; venster 0,29–0,35 | 0,313 | +0,008 tegenover bijgewerkte verwachting; binnen venster |
| V10 | Middelpunt 0,369; venster 0,349–0,389 | 0,334 | −0,035 tegenover middelpunt; 0,015 onder ondergrens |
| V11 | Middelpunt 0,371; venster 0,351–0,391 | 0,328 | −0,043 tegenover middelpunt; 0,023 onder ondergrens |
| V12 | Alleen breed venster 0,30–0,45 | 0,341 | Binnen venster; geen nauwkeurige puntvoorspelling |
| V13 | Alleen breed venster 0,30–0,39 | 0,335 | Binnen venster; geen nauwkeurige puntvoorspelling |

De T9-vensters volgen uit 0,303 plus de gemapte DEV-winst van 0,066 of 0,068, met een marge van 0,020. De bron is de vóór indiening beschreven regel in `docs/AUDIT_2026-11-19.rst`. Het V9-voorspellingsverloop staat in `docs/LEADERBOARD_MODEL_CALIBRATION_2026-11-22.md`. Een prognose bijwerken op basis van een eerdere inzending is adaptieve kalibratie en moet als zodanig worden gerapporteerd. De oorspronkelijke en aangepaste waarden blijven beide zichtbaar.

De twee gemiste T9-vensters wijzen op overschatting van overdracht naar de publieke competitiepopulatie. Ze bewijzen niet welk mechanisme de afwijking veroorzaakte. Voor een gerichte diagnose moeten we de totale score ontleden op een eigen externe populatie met bekende labels. Een nauwkeurige fit van deze vijf historische punten zou juist weinig overtuigen, omdat de varianten sterk verwant zijn en de gegevens al bekend zijn.

Een bruikbare decompositie is

$$
L=\sum_{g=1}^{G}w_g\,c_g\,a_g,
$$

waar $w_g$ het groepsaandeel is, $c_g$ de kans dat de juiste identiteit in de kandidaatset zit en $a_g$ de verwachte wederkerige rang is, gegeven aanwezigheid. Deze vergelijking laat drie verschillende onderzoeksvragen zien. Een andere meetbron verandert mogelijk $w_g$; een nieuwe catalogus verandert $c_g$; een betere scorer verandert $a_g$. Een verandering in totale MRR alleen kan deze factoren niet identificeren.

## Bewijsregister per hoofdclaim

| Claim | Primaire projectbron | Wat de bron ondersteunt | Open begrenzing |
|---|---|---|---|
| V10 behaalt 0,334 en V12 0,341 | Kaggle-ref 58714147 en 58734466; officiële API-readback op 23 november | Openbare score en status van concrete inzendingen | Geen beschikbare verborgen molecuullabels of onafhankelijke externe effectschatting |
| Inzendingsvensters bestonden in de gebruikte receipts | `reports/hindsight_audit_20261123/evidence.json` en daarin genoemde `v1_request_receipt.json`-bestanden | Vastgelegde vensters, referenties, indieningstijden en huidige receipthashes | Zelfgeschreven bestanden en huidige hashes leveren op zichzelf geen onafhankelijke historische tijdsverankering |
| X4-fusie schaadt deze DEV-evaluatie | `reports/competitor_checks_20261123/out/x_experiments.json` | Gemeten gepaarde verschillen en klasse-2-interval | Ontwikkeldata zijn hergebruikt en de uitkomst is geen universeel oordeel over ensembles |
| Behoud van top-1 garandeert geen MRR-winst | `reports/tail_reorder_20261123/out/tail_reorder.json` en de vaste scoreconstructie in de worker | Negatieve MRR-uitkomst onder behoud van eerste keuze | Dit is een brede staartproef, geen exacte formuleblokkenreproductie |
| Meer eenstapsouders leverden geen extra regeneratie op | X8-sectie van `docs/AUDIT_2026-11-19.rst` | 81/324 in beide armen van dezelfde run | Andere reacties, bronnen of meerstapsroutes zijn hiermee niet uitgesloten |
| De NAS-uitvoer biedt nog geen onafhankelijke NP-bevestiging | `reports/nas_colab_review/fpnet_report.json`, `nas_report.json` en `review.json` | Productiestatus, interne scores en blootstellingsbeperkingen | De uitsluitlijst is leeg en de rapporthelft beïnvloedde checkpointselectie |
| Herkomstbeleid is in de nieuwe generator ingebouwd | `experiments/final_notebook/source_policy.py` en `reports/source_policy_20261123/README.md` | Validatie van gedeclareerde bronafhankelijkheden en negatieve fixtures | Documentaire bronverklaring controleert niet automatisch alle feitelijke assetbytes |

De claim krijgt in de machineleesbare uitbreiding bij voorkeur de velden claim-ID, formulering, bronpad of openbare URL, bronhash, datasetmanifest, modelhash, evaluatiesplit, metriek, noemer, onzekerheid, status en datum. Een bron die ontbreekt krijgt een expliciete ontbreekreden. De status van een claim wordt bij nieuwe gegevens aangepast zonder de oorspronkelijke meting te overschrijven.

## Onafhankelijke bevestiging als hoofdexperiment

Het volgende hoofdexperiment begint met een definitief baseline-artefact en één challenger. De keuze welke variant die rollen krijgt, gebeurt uitsluitend op ontwikkelgegevens en wordt vóór het openen van de bevestiging vastgelegd. De keuze kan de hoogste publieke score betreffen, maar dan moet het openbare resultaat als selectie-informatie worden geregistreerd. Het bevestigingspaneel moet daar onafhankelijk van zijn.

De steekproefeenheid is de molecuulidentiteit onder de gepinde RDKit-metric. Alle spectra en bekende canonieke aliassen van een identiteit vallen samen in training of evaluatie. Daarnaast worden de relevante scaffolds, bronnen en waar mogelijk instrumentcampagnes gegroepeerd. De beoogde populatie wordt vooraf benoemd, zodat een evaluatie op catalogusgedekte natuurproducten niet als volledige de-novo-identificatie wordt gepresenteerd.

De positieve trainingslijst, fingerprintpretraining, rangschikkertraining, bronbibliotheek en kandidaatcatalogus krijgen afzonderlijke blootstellingsvelden. Een model met onbekende externe pretraining kan niet zonder voorbehoud als ongezien worden aangemerkt. Voor de huidige productie-NAS moeten eerst expliciete evaluatie-uitsluitingen worden toegepast tijdens een nieuwe training. Het best presterende checkpoint mag daarna uitsluitend op het ontwikkeldeel worden gekozen. Het bevestigingsdeel blijft gesloten tot de uiteindelijke kandidaat en alle drempels vaststaan.

Laat voor identiteit $i$ de wederkerige rang van challenger en baseline respectievelijk $u_i^C$ en $u_i^B$ zijn. De gepaarde verandering is

$$
\widehat\Delta_{\mathrm{MRR}}=\frac{1}{N}\sum_{i=1}^{N}(u_i^C-u_i^B).
$$

Bootstrapresampling trekt identiteiten, met alle bijbehorende spectra en condities gezamenlijk. Een tweede gevoeligheidsanalyse trekt scaffoldclusters. Het bevestigingsinterval beschrijft de gekozen externe populatie en corrigeert geen eerder adaptief hergebruik van datzelfde panel. Een kleine steekproef kan een klein effect onbeslist laten. De benodigde omvang wordt daarom op basis van de variatie van gepaarde verschillen en een vooraf gekozen minimaal relevant effect berekend, niet met een universele MDE-aanname.

De vooraf te bevriezen promotiegrenzen sluiten aan op de bestaande onderzoeksafspraken. De ondergrens van het gepaarde 95%-interval voor MRR-winst moet boven nul liggen. De ondergrenzen voor top-1 en stress-MRR moeten ten minste −0,005 zijn. Voor beschermde groepen wordt een verlies van meer dan 0,010 vooraf als onaanvaardbaar vastgelegd. Voor kleine groepen wordt onzekerheid expliciet gerapporteerd; brede intervallen rechtvaardigen geen uitspraak van behoud.

Fingerprint-RMSE wordt alleen berekend als beide varianten dezelfde bitdefinitie en de benodigde probabilistische uitvoer bieden. Voor een rangschikkingswijziging met identieke fingerprints is die foutmaat gelijk gebleven. Een stijging van MRR kan dan worden toegeschreven aan de gewijzigde volgorde binnen de gecontroleerde vergelijking, terwijl de fingerprintmodule zelf geen nieuwe voorspellingswinst heeft laten zien.

## Wat het hoofdexperiment moet opleveren

De oplevering bestaat uit een bronmanifest, een uitsluitmanifest, de twee vastgezette modelconfiguraties, een complete molecuulgebonden scoretabel en een kort besluit. Die tabel bewaart ook mislukte of niet-ondersteunde inputs, met reden en dezelfde oorspronkelijke noemer. Voor iedere relevante subgroep worden aantallen, gemiddelde verschillen en onzekerheid getoond. De officiële competitie-uitkomst wordt daarna als afzonderlijke externe meetbron toegevoegd.

In gewone woorden krijgen beide modellen precies dezelfde nieuwe toets, nadat alle ontwikkelkeuzes zijn gemaakt. Het antwoord op die toets bepaalt of de challenger voldoende bewijs heeft voor verbetering. Als de uitslag onbeslist is, blijft het resultaat onbeslist. Dat levert een sterker onderzoeksverslag op dan achteraf de gunstigste groepen, checkpointversies of drempels uitzoeken.
