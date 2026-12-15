# 12. Actueel bewijs uit Safe, RiskOn en molecuulcategorieën

## 12.1 Officiële scores en reproduceerbare vergelijkingen

Claim C26. De geauthenticeerde Kaggle-uitlezing van 10 december 2026 houdt de eigen Safe- en RiskOn-recepten gescheiden van Track B, dat een gecrediteerde openbare pijplijn reproduceert. De geselecteerde rijen hieronder zijn voltooide inzendingen. De score is publieke MRR@25. Een numeriek verschil tussen samengestelde recepten isoleert geen individueel onderdeel.

| Recept | Inzending | Publieke MRR@25 |
| --- | --- | --- |
| V39cb-Safe-PopW | 59636882 | 0,385 |
| Finalist-1-Safe-060 | 59573514 | 0,382 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0,377 |
| Finalist-1-Safe-L2Lead | 59597225 | 0,179 |
| TB-base-kozykappa-repro | 59513297 | 0,527 |
| TB-531-sanpier-repro | 59537462 | 0,531 |
| TB-531-fix-extlib | 59546601 | 0,531 |

### 12.1b Private uitlezing na de deadline (toegevoegd 15 december 2026)

Claim C30. De wedstrijd sloot op 14 december 2026 om 23:59 UTC. De geauthenticeerde uitlezing van 15 december geeft naast elke publieke score ook de private score. De publieke tabel hierboven blijft ongewijzigd als de stand van 10 december.

| Recept | Inzending | Publiek | Privé | Privé − publiek |
| --- | --- | ---: | ---: | ---: |
| V39cb-Safe-PopW | 59636882 | 0,385 | 0,327 | −0,058 |
| Finalist-1-Safe-060 | 59573514 | 0,382 | 0,330 | −0,052 |
| Finalist-2-RiskOn-RC9-10 | 59576145 | 0,377 | 0,331 | −0,046 |
| Finalist-1-Safe-L2Lead | 59597225 | 0,179 | 0,175 | −0,004 |
| TB-base-kozykappa-repro | 59513297 | 0,527 | 0,362 | −0,165 |
| TB-531-sanpier-repro | 59537462 | 0,531 | 0,364 | −0,167 |
| TB-531-fix-extlib | 59546601 | 0,531 | 0,364 | −0,167 |
| dj_slag v5 SAFE | 59882412 | 0,379 | 0,332 | −0,047 |
| dj_slag v5 RiskOn v2 (geteld) | 59882417 | 0,381 | 0,340 | −0,041 |
| dj_slag CAS9-2.5M JEV PyCaret | 59886751 | 0,377 | 0,329 | −0,048 |

Twee paren wisselen van plaats. Safe-060 lag publiek 0,003 achter op Safe-PopW en ligt privé 0,003 voor. Ook Safe-PopW en RiskOn-RC9-10 keren om: publiek lag Safe 0,008 voor, privé ligt het 0,004 achter. De voorsprong van Track B op Safe-PopW kromp van 0,146 naar 0,037. Bij de twee v5-inzendingen bleef de volgorde gelijk. Safe-L2Lead blijft ook privé onderaan, zodat de L2-fout uit 12.2 geen artefact van de publieke splitsing is. Deze verschillen tonen geen oorzaak aan; zonder gepaarde uitkomsten per molecuul is hun onzekerheid niet te bepalen.

**Omrekening voor lijnen zonder officiële score.** Op de vijf lijnen waarvan zowel set V als de private score bekend is, geldt privé $= 0{,}691 \cdot V - 0{,}047$ met $r = 0{,}944$; de omgerekende waarden wijken 0,002 tot 0,003 van de gemeten af. Dezelfde omrekening vanaf de publieke score werkt niet: binnen onze eigen lijn is $r = -0{,}36$. Publiek voorspelt privé daar dus niet, set V wel. Omgerekende cijfers worden als zodanig gemarkeerd en nooit als officiële score gepresenteerd.

## 12.2 Waarom de L2-prognose faalde

Claim C27. De gemeten verandering van Safe-L2Lead van 0,382 naar 0,179 is een verlies van 0,203 MRR op de publieke split. De vergelijking maakte L2 de leider voor rang 1. Een zeer hoge wisseldrempel hield die aangewezen leider vast. Daarmee beschermde de drempel de zwakkere ordening. De aanvankelijk gerapporteerde ontwikkelschatting van circa 0,49 gebruikte een verdeling van referenties en afleiders die afwijkt van productie. De oude berekening gebruikte 0,120 uit de LockOnly-proef als fractie queries. Het is een geaggregeerde bijdrage van reciproke rangen. De proef bepaalt op zichzelf noch het aantal vergrendelde queries, noch de rangkwaliteit daarbuiten.

Een gepaarde replay op 596 R3DEV-views van 239 unieke identiteiten scoorde dezelfde kandidaatsleutels. E5 alleen gaf 0,44523, L2 alleen 0,14710 en E5 op rang 1 met L2 voor de resterende posities 0,39193. L2 won 13 correcte eerste plaatsen en verloor er 174 tegenover E5. Dit is een rangvergelijking met een vaste pool. De folds die voor checkpointselectie zijn gebruikt en het ontbreken van een representatief timsTOF-bevestigingscohort beperken de overdraagbaarheid. Een zwakke gewogen stem uit een ensemble verwijderen is een andere ingreep dan die stem rang 1 laten bepalen. De NoL2-replay toetst de verwijdering inclusief doorwerking in latere functies. Deze replay toetst de vervanging.

## 12.3 Kandidaatverlies, rangverlies en de benodigde data

Claim C28. Vergelijk een bevroren basis en een variant met hetzelfde identiteits- en featurecontract. Registreer of de referentie behouden blijft na neutrale-massaconversie, ruwe kandidaatvereniging, voorselectie, scorerkoppeling, ontdubbeling van metrische sleutels en de ingediende top-25. Als een fout in de ionvorm of een vroege afkap een bekende catalogusstructuur verwijdert, herstel dan de zoekactie of het filter vóór hertraining. Bewaar volledige isomerische structuren met apart bewijs en ontdubbel bij export op de wedstrijdsleutel. Registreer ontbrekende kenmerken per scorer en query. Een score op connectiviteitsniveau kan een connectiviteitsgroep ondersteunen terwijl de keuze van stereoisomeer openblijft.

De benodigde data hangen af van de stap die faalt. Als een inventariscontrole aantoont dat de structuur vóór filtering ontbreekt, is externe structuurdekking of onafhankelijk geverifieerde generatie nodig. Als de referentie wel aanwezig is maar te laag scoort, krijgen standaardspectra met passend instrument, adduct, polariteit, botsingsenergie en batch voorrang. Gebruik negatieve kandidaten uit de echte productiepool, met name isomeren met gelijke massa of formule. Maak bron- en populariteitsverdelingen vergelijkbaar, zodat de rangschikker geen catalogussnelkoppeling leert. Leer massakalibratie alleen op trainings- of kalibrantidentiteiten en toets op gescheiden acquisities en batches. Bewaar onzekerheid bij ambigue stereo en gebruik onafhankelijk stereochemisch bewijs waar beschikbaar.

## 12.4 Wat het register van 500 casussen onderbouwt

Claim C29. Het bestaande register omvat 500 verschillende metrische sleutels, met 262 R3DEV- en 238 R3TRAIN-casussen. Het bevat 125, 175 en 200 casussen in respectievelijk klasse 1, 2 en 3 en telt 1.658 bewijsrijen voor kandidaten. Het bevat nul beschermde holdoutcasussen. Het levert referenties en bronnen voor gepaarde foutdiagnose. Voor een schatting van generalisatie moet de kandidaatroute onder de echte productie-instellingen opnieuw draaien. Houd R3TRAIN buiten het DEV-aggregaat en score geleerde onderdelen op R3TRAIN out of fold met uitsluiting per identiteit. Rapporteer eerste verliesstap, conditionele rangkwaliteit, MRR@25 per klasse en gepaarde intervallen op identiteitsniveau. Het register dateert van vóór een nieuwe volledige Safe/RiskOn-run op deze casussen.

## 12.5 Wat de categorieproef meet

Claim C30. G27 is een geordende regeltoewijzing vanuit een bekende structuur. S27 verdeelt de evaluatie in 9 domeinen gekruist met de 3 CASMI-klassen. De structuurhiërarchie heeft 27 wortels en 100.000 bladeren. Zij kan als prior over kandidaatfamilies dienen als een spectrale classifier generaliseert naar ongeziene identiteiten en zijn onzekerheid gekalibreerd is. Een hard categoriefilter kan de juiste tak al vóór de spectrale ranking verwijderen.

In de aparte Cat27-analyse behoren alle 14.500 geselecteerde identiteiten al tot de structuurverzameling. Met de ware structuur en categorie als invoer hebben 312 casussen precies één bladtreffer. Daarvan wijzen er 249 naar het juiste blad. Het aandeel unieke koppelingen is 2,15%. Het aandeel correcte unieke koppelingen onder alle casussen is 1,72%. De conditionele juistheid onder unieke koppelingen is 79,8%. Deze waarden hebben verschillende noemers en beschrijven de procedure aan de structuurkant. De retrospectieve G27-analyse van het geselecteerde kanaal heeft labels voor 35 van 71 records, verdeeld over 14 categorieën. Met 36 niet-gekoppelde records gelden de categoriegemiddelden alleen voor het gekoppelde deel. Beide resultaten laten de kwaliteit van spectrale routering en de mogelijke inzendingswinst open. De koppelresultaten en casustoewijzingen blijven in het interne reviewpakket.

## 12.6 Voorwaarden voor hogere scores

Claim C31. Meet recall@25 en de gemiddelde reciproke rang onder treffers op dezelfde querypopulatie. Hun product is MRR@25. Bij 95% recall@25 vraagt 0,70 om een conditionele gemiddelde reciproke rang van circa 0,737, en 0,80 om circa 0,842. Een recall van 95% in de ruwe vereniging laat verlies toe in voorselectie en eindranking. Toets daarom eerst kandidaatherstel met een bevroren rangschikker. Houd daarna de vereniging vast en toets rangschikking met adductafhankelijke fragmentatie, negatieve kandidaten met dezelfde formule en onafhankelijke spectra. Meet na beide armen hun interactie. Toets het gezamenlijke recept op onaangeraakte identiteiten en rapporteer rekentijd afzonderlijk. Klassegebonden doelen vereisen bekende klassenstrata in de evaluatieset.

```python
def mrr_decomposition(ranks, k=25):
    hits = [1 / rank for rank in ranks if rank is not None and 1 <= rank <= k]
    recall = len(hits) / len(ranks)
    conditional_rr = sum(hits) / len(hits) if hits else None
    return recall, conditional_rr, sum(hits) / len(ranks)
```

[Officiële CASMI-evaluatie](https://www.kaggle.com/competitions/enveda-CASMI26-molecule-id-mass-spectra/overview/evaluation) · [Bewijs Safe-L2Lead](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/dcf255e69dfa054fb16ff84361bb8c1d51b5679d/reports/official_submission/finalist-1-safe-l2lead/v1_request_receipt.json) · [NoL2-voorafregistratie en hernoeming](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/weaklinks_20261210/PREREG_V39CH_V39CI_NOL2.md) · [Herkomst Track B](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/0931bf8fef157d9df4c3a8294ee2936ac0f17a08/experiments/trackb_sanpier_20261207/PREREG_TRACKB.md)

## 12.7 AlphaFill en de audit van ontbrekende referenties

Claim C32. AlphaFill draagt ligandposes over uit verwante structuren. De CASMI-audit gebruikte de ligandlijst en referentiegrafen voor chemische componenten. Zij leidde geen ligandidentiteiten af uit eiwitcoördinaten en stelde geen nieuwe evenwichtsposes vast. In de replay met 455 casussen bevatte de gearchiveerde E0-pool 379 juiste sleutels en ontbraken er 76. Het AlphaFill-woordenboek matchte 28 metrische referentiesleutels en 8 volledige isomerische referentie-SMILES. Na het filter op gemeten massa bleven 22 referentiesleutels over. De referentie stond eerste in 20 AlphaFill-lijsten bij massaordening en in 20 bij ordening op theoretische fragmenten. Deze tellingen gelden binnen de betreffende korte lijsten. De vereniging door toevoeging bevatte nog steeds 379 juiste sleutels. Stereochemie voegde in deze audit nul ontbrekende referenties toe en geen van de 76 werd teruggevonden. Onder ontbrekende casussen hadden er retrospectief 20 een overeenkomstig skelet. Een gedeeld skelet geeft een zoekrichting en stelt de juiste structuur niet vast. Toets volgende kandidaatbronnen op uniek herstel bij dezelfde 76 casussen en rapporteer apart welke volledige structuren zijn geverifieerd. [AlphaFill](https://doi.org/10.1038/s41592-022-01685-y)
