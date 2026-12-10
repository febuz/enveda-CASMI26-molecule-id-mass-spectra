# 11. Casusanalyses en de Antigravity-verbeterpunten

## 11.1 Doel en meetstatus

Op 8 december zijn casussen uit de R3DEV-reviewset stap voor stap uitgewerkt, als controle op de rangschikking en als bron van verbeterpunten. Antigravity stelde in human-review-notebooks twintig verbeterpunten voor, uitgaande van C1-04 en vier andere detailcasussen: C1-03, C2-02, C3-06 en C3-12. Codex maakte rangdiagnoses van die vier casussen en van 30 extra casussen, verdeeld over taxonomische categorieën. Dit hoofdstuk legt vast wat daarvan gemeten is, wat alleen diagnose is en wat nog ontwerp is. De referentierang is een evaluatieveld: de positie van de gelabelde metrische identiteit na een bepaalde stap, vastgelegd per casus, poolversie, stap, model-SHA, identiteitsbeleid en run. Het label is nooit invoer voor een rangbeslissing. Een rang groter dan 25 blijft bewaard, maar telt als RR25 = 0.

Claim C23. Van de twintig Antigravity-punten is op 8 december alleen de bibliotheekmarge tegen T2- en expansiekandidaten (punt 5) als rangwinst gemeten. De bevroren C104-rangwissel, getraind op R3TRAIN, verhoogt MRR@25 op de 750 R3DEV-views van 0,5068 naar 0,5283 en top-1 van 0,4067 naar 0,44. Dat zijn 25 nieuwe juiste koplopers zonder verlies; het gepaarde 95%-interval van het verschil loopt van 0,0126 tot 0,0321. Punt 14 en de spec-weging N1 zijn vooraf geregistreerd getoetst en afgeraden. De overige punten zijn ontwerp, diagnose of infrastructuur zonder gemeten rangwinst.

## 11.2 Vijf casussen stap voor stap

De vijf-casussen-PDF volgt C1-04, C1-10, C1-01, C2-08 en C3-04 van trainingsspectrum tot SMILES. Per casus beschrijft zij de meetcontext, de neutrale massa en het zoekvenster, de kandidaatroute en de bronnen, de E5-ontleding, de BIO-replay naar E0, de C104-wissel en de features per stap. Elke rekencel toetst zichzelf tegen de opgeslagen scores; de BIO-replay reproduceert de opgeslagen E0 in alle vijf casussen exact. Codex vulde de PDF daarna aan met de Antigravity-status en de massadiagnose uit 11.6.

| Casus | Oorzaak | Gevolg |
| --- | --- | --- |
| C1-04 (klasse 1, rang E0 2) | de gegenereerde isomeer k500 (expansie en T2, zonder bibliotheekmatch) staat boven de waarheid k350, de enige directe match (dmax 0,557); beide hebben formule C52H80O24 en dus dezelfde ppm-fout | C104-wissel: rang 1 |
| C1-10 (klasse 1, rang E0 1) | directe bibliotheekmatch (dmax 0,997) | blijft rang 1 |
| C1-01 (klasse 1, niet in de pool) | drie van de vier acquisities hebben een nominale QQ-precursor; de mediaan van de massa wijkt −220,397 ppm af | massadiagnose −0,101 ppm; rang niet opnieuw gemeten |
| C2-08 (klasse 2, rang E0 2) | vier van de vijf rangschikkers kiezen de waarheid; pop_e1 (9,00 tegen 13,85) geeft het isomeer de voorsprong | demping afgeraden (11.5) |
| C3-04 (klasse 3, rang E0 7) | TG-positie-isomeren met gelijke spectrale evidence; de COCONUT-vlag van de klasse-3-waarheid staat bewust op 0 | spec-weging afgeraden (11.5) |

Twee details keren terug in de punten hieronder. In C1-04 is de entropiefeature emax 0, omdat entropie alleen voor de 32 beste bibliotheekrijen per acquisitie wordt berekend (ENT_ROWS = 32). Het kanaal zelf werkt: C1-10 bereikt emax 1,0. In C3-04 zijn beide DAG-ionen voor een sn-2-intensiteitsregel aanwezig, met een verhouding van 2,3 op de orbitrap en 1,1 op de ion trap. Die regel is niet gebouwd.

## 11.3 Extra casussen van Codex en Antigravity

Codex maakte rangdiagnoses van de vier andere casussen uit het Antigravity-voorstel. De rangen voor massa, E5, E0 en E1U komen uit de historische casusbon. Nieuw berekend zijn de E5-termen per expert, de BIO-term, de bibliotheekgetuigen en de C104-beslissing.

| Casus | Rang massa / E5 / E0 / E1U / C104 | Oorzaak |
| --- | --- | --- |
| C1-03 (klasse 1, schimmel) | 15 / 1 / 1 / 1 / 1 | directe MoNA-match met cosinus 0,980, ruim boven de grens van 0,70 |
| C2-02 (klasse 2, bacterie) | 40 / 1 / 1 / 1 / 1 | geen directe match; structuurfeatures, fingerprint en fragmentovereenkomst beslissen |
| C3-06 (klasse 3, onbepaald) | afwezig in alle stappen | drie QQ-acquisities op 231,000000 m/z (−426,853 ppm) leggen het zoekvenster naast de waarheid; een afrondingsvenster verhoogt het aantal kandidaten van 15 naar 954 |
| C3-12 (klasse 3, plant) | 152 / 3 / 2 / 2 / 2 | BIO tilt de waarheid van 3 naar 2; de pluskal-match (cosinus 0,662) hoort bij k526 |

Daarnaast maakte Codex 30 rangdiagnoses voor klasse 2 en 3: per klasse vijf casussen met alleen een schimmelannotatie, vijf met alleen een plantannotatie en vijf zonder eenduidige annotatie. De selectie gebeurde vóór het lezen van rangen, deterministisch op een hash van de sleutel, met voorrang voor views met historische rangbonnen. Vooraf zijn 58 views (29 sleutels) uitgesloten waarvan bronstructuur en benchmarksleutel onder de vastgezette metriek niet overeenkomen; die zijn vastgelegd, maar niet gerepareerd. De taxonomie is een catalogusannotatie en bewijst niet welk organisme werkelijk gemeten is.

| Klasse en categorie | N | Pool-recall | Top-1 | Top-25 | MRR@25 |
| --- | --- | --- | --- | --- | --- |
| 2, schimmel | 5 | 1,00 | 0,80 | 1,00 | 0,9000 |
| 2, plant | 5 | 0,80 | 0,40 | 0,80 | 0,5400 |
| 2, onduidelijk | 5 | 1,00 | 0,80 | 1,00 | 0,8667 |
| 3, schimmel | 5 | 1,00 | 0,00 | 0,80 | 0,3067 |
| 3, plant | 5 | 1,00 | 0,00 | 0,60 | 0,0976 |
| 3, onduidelijk | 5 | 1,00 | 0,20 | 1,00 | 0,3579 |

Met vijf casussen per cel zijn dit beschrijvende historische E0-waarden, geen schatting van de competitieverdeling. Klasse 3 met een plantannotatie scoort het laagst: de waarheid zit in alle vijf pools, maar komt in drie van de vijf in de top 25 en nooit op rang 1.

Antigravity werkte de casussen uit in drie human-review-notebooks (v2, v3 en v4) en een rapport over twintig casussen. Alle drie de notebooks bevatten dezelfde 45 reviewcasussen. v2 voegt een analyse van C1-04 met tien fixes toe, v3 de twintig punten op de vijf detailcasussen en v4 twintig extra punten (#21–#40). Het rapport volgt die vijf casussen plus vijftien casussen die bij E0 en E1U niet op rang 1 staan of buiten de pool vallen. Een selectieregel voor die vijftien is niet vastgelegd; vijf andere casussen die aan hetzelfde criterium voldoen (C1-14, C2-15, C3-03, C3-07 en C3-13) ontbreken. Per casus geeft het rapport een inverse peel en het commentaar van een lokaal Qwen-model, maar de V4-regels hangen niet van dat commentaar af.

De notebooks en het rapport gebruiken labels als invoer: de ware rang, de features van de waarheid, gelabelde massaresiduen en het poolsucces van de waarheid. Hun V3- en V4-waarden zijn daarom contrafeitelijk, zoals het rapport ook zelf vermeldt, en geen modelmeting. De matrixcellen van v3 en v4 hebben bovendien geen opgeslagen uitvoer. Dit hoofdstuk neemt die waarden niet over. In de rangdiagnoses van Codex en in de toets van 11.5 dient het label alleen om een rang af te lezen.

## 11.4 De twintig Antigravity-punten

De tabel neemt de meetstatus per punt over uit de bijgewerkte vijf-casussen-PDF van Codex. Gemeten betekent hier: een vooraf vastgelegde vergelijking op R3DEV met een bevroren model. De V3- en V4-waarden uit 11.3 tellen daarom niet als meting.

| Punt en voorstel | Status op 8 december |
| --- | --- |
| 1. float64-massa | Nieuwe massadiagnose berekend op node2; de kandidaatmassatabel is niet opnieuw opgebouwd. |
| 2. Precisiegewogen massa | Nieuwe diagnose uit gemeten precursor, adduct en instrument; de sigma's zijn verklaarde priors, niet geleerd. |
| 3. Fysische tie-break | Ontwerp zonder gemeten rangwinst; isomeren met dezelfde formule hebben dezelfde exacte massa. |
| 4. Echte entropie herstellen | Niet gemeten; 0,5 maal dmax is geen entropie en wordt niet als herstel gebruikt. |
| 5. Marge tussen T2 en bibliotheek | Gemeten C104-wissel: C1-04 van rang 2 naar 1, bevroren model 87e7d0fa. Een andere voorgestelde guard is niet bewezen. |
| 6. Fragmenten per adduct en CE | Features en ontwerp beschikbaar; nieuwe kalibratie en winst niet gemeten. |
| 7. Aparte polariteitsfeatures | Onderzoeksroute; geen nieuwe finalistmeting voor deze vijf casussen. |
| 8. E1U-lock op rang 1 en 2 | Niet algemeen aanbevolen: kan C2-08 en C3-04 op een foute koploper vastzetten. |
| 9. BIO maal onbevestigde T2 | Nieuwe gewichtskeuze niet gevalideerd; geen labelgestuurde bonus gebruiken. |
| 10. SHA-read-back en replica | Infrastructuur zonder MRR-winst; de actualisatie heeft een eigen hash- en terugleesbon. |
| 11. Tweede venster voor QQ | QQ-precursors in C1-01 gedetecteerd; een volledige nieuwe kandidaatgeneratie is nog niet uitgevoerd. |
| 12. Uitschieters per acquisitie | C1-01: drie nominale QQ-metingen uitgesloten tegenover het nauwkeurige QFT-anker; diagnose, geen gemeten poolherstel. |
| 13. Genuanceerde dmax-lock | De bestaande C104-policy gebruikt 0,70; de voorgestelde 0,80 tot 0,85 is een andere, niet gevalideerde policy. |
| 14. Pop-demping per isomeergroep | Afgewezen voor de huidige freeze: elke geteste λ verlaagt het klassegemiddelde op R3TRAIN. |
| 15. Bredere voorbereidingsafkap | Ontwerp; C1-01 ontbreekt al in het ruwe paneel, dus dit lost haar massafilter niet op. |
| 16. RDA-, regio- en sn-2-features | Kandidaatdiagnostiek; nog geen getrainde of gevalideerde rangverbetering. |
| 17. Sterkere logP- en TPSA-prior | Kenmerken bestaan; een sterkere gewichtskeuze is niet gevalideerd. |
| 18. Ruwe UltraMS-kanalen bewaren | Nodig voor volgende runs; historische ontbrekende kanalen komen hierdoor niet terug. |
| 19. Herweging van de top-50 tot 100 | Nog geen volledige T4-meting van looptijd en score voor de nieuwe bundel. |
| 20. Adaptieve analoogweging | Ontwerp; kalibratie en klasse-effect nog niet gemeten. |

## 11.5 Vooraf geregistreerde toets van punt 14 en N1

Claim C24. Gerichte demping van de documentatieprior pop_e1 binnen isomeergroepen (punt 14) en een zwaarder gewicht voor de spec-modellen in views zonder bibliotheekmatch (N1) verbeteren de rangschikking niet. De toets is vastgelegd vóór het eerste getal, koos zijn parameters op R3TRAIN en las R3DEV één keer.

De Kaggle-CPU-kernel herberekent E5 uit de opgeslagen z-scores en past de BIO-replay exact toe. V0 reproduceert de opgeslagen E5 en E0; het grootste verschil is 8,9e-16. Een roosterpunt telde alleen mee als geen klasse meer dan 0,005 onder V0 viel.

| Variant op R3TRAIN (A en B als verschil met V0) | Klasse 1 | Klasse 2 | Klasse 3 | Klassegemiddelde |
| --- | --- | --- | --- | --- |
| V0 | 0,7851 | 0,6611 | 0,3429 | 0,5964 |
| A: demping binnen isomeergroepen, λ van 0,75 tot 0 | +0,0018 tot −0,0259 | −0,0024 tot −0,0496 | −0,0114 tot −0,0690 | 0,5923 tot 0,5482 |
| B: spec-weging zonder bibliotheekmatch, α van 0,25 tot 1 | −0,0060 tot −0,0345 | −0,0163 tot −0,1060 | +0,0174 tot +0,0618 | 0,5947 tot 0,5701 |

Geen roosterpunt voldeed, dus alleen V0 is op R3DEV gelezen: 0,7323, 0,5973 en 0,3036 voor klasse 1, 2 en 3, gemiddeld 0,5444. Ook beschrijvend haalt geen roosterpunt op R3DEV of FRESHDEV de waarde V0 + 0,005. Binnen isomeergroepen draagt de prior dus signaal; C2-08 is een minderheidsgeval. De winst van B in klasse 3 komt deels uit de harnaskeuze HX-00b, die de COCONUT-vlag van een klasse-3-waarheid op 0 zet.

```python
def e5_variant(x, lam=None, alpha=None):
    # exact shift on the stored _e5, so V0 is bit-identical to the stored input of add_m1
    s = x['_e5'].copy()
    if lam is not None:
        s = s + .15 * (iso_pop(x, lam) - x['pop_e1'])
    if alpha is not None and x['grp_dmax_max'][0] < .5:
        s = s + sum((alpha * (WS[k] - W0[k])) * x['_z' + k] for k in W0)
    return s
```

[Toetscode](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/build_kernel.py#L134-L141) · [Preregistratie](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/PREREG.md) · [Uitslag](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/RESULT.md) · [Uitslag als JSON](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/677a8add835683f18c4489bcec95d0a5410a840c/experiments/pop_coconut_20261208/result_v1.json) · [C104-meting](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/c6fc74a0d103949ed0022dac89676ff4d6b595a9/experiments/c104_context_ranking_20261208/ranking_report.json) · [Status per punt](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/build_update.py#L58-L79)

## 11.6 Labelvrije massadiagnose

Claim C25. De nieuwe massadiagnose herstelt voor C1-01 alleen de venstercompatibiliteit: de afwijking van de massaschatting daalt van −220,397 ppm naar −0,101 ppm. Kandidaatgeneratie en rangschikking zijn niet opnieuw uitgevoerd; een nieuwe pool-recall of rang volgt pas na die stappen.

Codex voerde de diagnose uit op de CPU van node2, met alleen gemeten precursor-m/z, adduct, instrument en bronrij; de invoer bevat geen labels, SMILES of theoretische massa's. Per instrumentfamilie geldt een verklaarde precisieprior: 1,5 ppm voor FT, 6 voor QTOF, 5 voor timsTOF, 250 voor QQ en ion trap en 10 voor onbekend. De variantie wordt van ion naar neutrale massa doorgerekend en een gewogen mediaan binnen 50 ppm dient als anker. In C1-01 vallen zo de drie QQ-metingen met een gehele m/z af tegenover de ene nauwkeurige FT-meting. Bij C1-04 daalt de afwijking van −0,391 naar −0,025 ppm, maar k350 en k500 hebben dezelfde formule, dus hun volgorde verandert daardoor niet. C3-06 toont hetzelfde QQ-patroon als C1-01 (11.3). [Massadiagnose](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_diagnostic.py) · [Massabon](https://github.com/febuz/enveda-CASMI26-molecule-id-mass-spectra/blob/84d2373ecddb511dd953ff87f746fb326231659c/experiments/five_case_antigravity_update_20261208/mass_receipt.json)

## 11.7 Twintig voorstellen voor gevallen als C1-01

Gevallen als C1-01 en C3-06 vragen eerst om kandidaatdekking en pas daarna om een betere rangschikking. Codex werkte daarvoor twintig onderzoeksvoorstellen uit (R01–R20). Het zijn voorstellen, geen geïmplementeerde of gemeten winst. Prioriteit P0 herstelt eerst de kandidaatdekking, P1 hoort bij de volgende modelcyclus en P2 is generatieonderzoek. Chemische klasse, producentorganisme en benchmarkklasse 1/2/3 blijven afzonderlijke voorspellingen. De waarheid van C1-01 is een geneesmiddel; R18 voorkomt dat zo'n structuur afvalt alleen omdat een natuurlijke herkomst ontbreekt.

| Voorstel | Doel | Prioriteit en meetcriterium |
| --- | --- | --- |
| R01 Nominale precursors detecteren | Herkennen dat een QQ-waarde als 247,0000 geen nauwkeurige massameting is | P0; recall van grof gemeten queries |
| R02 Massa-onzekerheid modelleren | Grove metingen als waarschijnlijkheidsinterval gebruiken in plaats van als exact punt | P0; pool-recall tegen kandidaatvolume |
| R03 Robuuste precisieweging | De nauwkeurige QFT-meting laten wegen naar haar precisie | P0; massa-MAE en pool-recall |
| R04 Gecorreleerde scans herkennen | Herhaalde scans niet als onafhankelijk bewijs tellen | P0; recall na correctie voor replicaten |
| R05 Kandidaatvensters per acquisitie | Kandidaten uit afzonderlijke acquisities verenigen, met de herkomst van elke route | P0; unie-recall en selectie-recall afzonderlijk |
| R06 Adduct- en isotoophypothesen | Alternatieve iontoewijzingen toetsen bij tegenstrijdige metingen | P1; juist adduct of isotoop in de top-k |
| R07 Instrumentkalibratie leren | Massabias en spreiding alleen op trainingsfolds schatten | P1; massafout buiten de fold en recallverschil |
| R08 Fragment-eerst zoeken | Een tweede bibliotheekroute openen als het precursorfilter onbetrouwbaar is | P0; herstel-recall en kans op een foute match |
| R09 Formule en adduct samen voorspellen | Meerdere hypotheses rangschikken met een eigen scorer naar [MIST-CF](https://doi.org/10.1021/acs.jcim.3c01082) | P1; formule in top-1 en top-k, pool-recall |
| R10 Isotopenbewijs gebruiken | Formules toetsen aan de MS1-envelop, zoals [SIRIUS](https://v6.docs.sirius-ms.io/methods-background/) | P1; formule-recall met en zonder MS1 |
| R11 Fragmentformules en neutrale verliezen | Elementbehoud gebruiken om onmogelijke structuren af te waarderen | P1; winst in de top-25 en foutieve uitsluiting |
| R12 Chemische klassen hiërarchisch voorspellen | Klassen als aminen en sulfonen met onzekerheid herkennen, zoals [CANOPUS](https://www.nature.com/articles/s41587-020-0740-8) | P1; macro-AUPRC en kalibratie per klasse |
| R13 Fingerprintgestuurde retrieval | Binnen meerdere aannemelijke formules zoeken op voorspelde substructuren | P1; recall@100 en de uiteindelijke top-25 |
| R14 Lokale graph-edits | Analogen gecontroleerd aanpassen onder massa-, element- en valentiebeperkingen | P2; nieuwe juiste structuren per rekenseconde |
| R15 Formulegestuurde SMILES-generatie | Een eigen decoder naar [MSNovelist](https://www.nature.com/articles/s41592-022-01486-3) | P2; geldigheid, formuleconsistentie en generatie-recall |
| R16 Formulegestuurde graphdiffusie | Een generator naar [DiffMS](https://arxiv.org/abs/2502.09571), vergeleken bij hetzelfde rekenbudget | P2; generatie-recall per GPU-seconde |
| R17 Voorwaartse MS/MS-terugcontrole | Gegenereerde structuren toetsen met een fragmentatievoorspeller naar [ICEBERG](https://doi.org/10.1021/acs.analchem.3c04654) | P2; winst in de top-25 en in MRR bij een vast kandidaatbudget |
| R18 Niet-natuurproducten beter trainen | Geneesmiddelen en synthetische verbindingen opnemen; een ontbrekende BIO-annotatie is geen uitsluitingsgrond | P1; MRR per bron- en domeingroep |
| R19 Realistische meetfouten trainen | QQ-afronding, adductfouten, massadrift en scanherhalingen simuleren op gescheiden trainingsidentiteiten | P1; herstel op vooraf bevroren verstoringscohorten |
| R20 Onzekerheidsgestuurde herstelcascade | Extra vensters, formulezoektocht of generatie inzetten binnen het tijdsbudget | P1; recall en MRR per tijdsbudget |

## 11.8 Finalisten van Antigravity en vervolg

Antigravity bouwde twee finalisten uit één gedeelde codebasis: Finalist-1-Safe-060 met alleen door de host toegestane bronnen en een eigen neuraal ensemble, en Finalist-2-RiskOn-RC9-10 met daarnaast externe checkpoints en vt0. Op de peildatum van deze casusreview had geen van beide een leaderboardscore. De latere officiële resultaten staan in het laatste hoofdstuk. De eerste Kaggle-run van Finalist-1 (v1) stopte na 218 s in stage 3: een ongebruikte import van shadow_prune_cascade op het hoogste niveau laadde via catboost pandas, en de ZeroPandas-guard hield dat tegen. De stages 0 tot en met 2 slaagden. Finalist-2 was toen nog niet op Kaggle gestart.

De lokale v2 van Antigravity laadt die module pas in stage 8, en alleen als die stage gewicht heeft. Verder voegt zij de L2_tims-stage 8b, een timsTOF-driftcorrectie en een consensus van cross-library en inverse peel toe. Volgens Antigravity verlaagt de driftcorrectie de m/z-RMSE van hits op FRESHDEV met 22,5 %; dat is hier niet geverifieerd. Een vooraf-review van de lokale notebooks, herbouwd op 8 december om 21:46 UTC, vond geen labelgebruik, geen 0,5·dmax als entropie, geen pop-demping en geen N1. De gemeten C104-ranker zat er toen nog niet in: de notebooks gebruiken een handgezette, ongemeten guard.

Vervolg: Codex kondigde aan de 45 reviewcasussen opnieuw af te spelen met de bevroren C104-ranker, zonder labels bij de inferentie, en de importfix en de adapter voor de twintig punten te leveren. Alleen gemeten verbeteringen gaan in de finalisten; punt 14 en N1 blijven eruit. Voor de kandidaatdekking van C1-01 en C3-06 zijn R01–R05 en R08 de eerste stap.
