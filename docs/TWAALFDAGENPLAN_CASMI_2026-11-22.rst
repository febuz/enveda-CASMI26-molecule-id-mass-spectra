CASMI | Herzien twaalfdagenplan: sterke voorspelling, weinig leaderboard-overfit
===============================================================================

**Periode:** 22 november–3 december 2026. Dit plan vervangt de eerste versie van
22 november. Het publieke doel van 0,600 blijft een stretchdoel, geen voorspelling
of harde belofte. Het primaire doel voor deze twaalf dagen is een aantoonbaar
betere, reproduceerbare pijplijn met kandidaatdekking voor onbekende stoffen en
een vooraf vastgelegde meting op het publieke klassement. De wedstrijd sluit op
14 december; 3 december is een tussenmijlpaal, geen einddatum.

## Uitvoerbaar amendement hybride methoden — 23 november 2026

De oorspronkelijke periode blijft **22 november–3 december**. Het onderstaande
experimentprogramma HYBRID-12D-20261123-v1 is leidend voor de nieuwe hybride
methoden; de oorspronkelijke dagtabel blijft bewaard als historische planning.
Het doel is een onafhankelijk aangetoonde kwaliteitswinst of een expliciet
kwaliteitsbehoud met lagere end-to-end kosten. **Geen dagelijkse 1%-garantie.**
De gebruiker heeft officiële inzendingen al geautoriseerd: een herhaalde
akkoordvraag is niet nodig; inhoudelijke gates, quota en buscoördinatie wel.

**Actuele uitgangspunten.** V10 = 0,334; V11 = 0,328; V12 = 0,341; V13 = 0,335
in het laatst opgehaalde officiële lineage-register. V12 is publiek het hoogst,
maar miste de eigen vooraf vastgelegde promotiegrens. De basisketen voor nieuwe
attributie is daarom een expliciet bevroren B; niet stilzwijgend de nieuwste
of hoogste leaderboardvariant. De oude PENDING-regels en rangpositie verderop
zijn historische snapshots, geen actuele uitslagen.

**Reeds verworpen.** Vaste LambdaRank/XE-NDCG-menging: conservatiefste MRR-proxy
schoon −0,021802 en stress −0,015839. R+fp bevat reeds drie LambdaRank-seeds.
De eenvoudige context-router gaf evenmin winst. De bekende catalogusmetadata-
beperking van NP DEV blokkeert promotie ongeacht een eventuele gunstige score.

**Bestaand versus voorgesteld.** OOF-student MLP64/32, acht epochs en vaste
80/20-menging is als diagnostische Kaggle-GPU-proef aangevraagd. Dit is geen
nieuwe onafhankelijke bevestiging. CASMI2022-Colab is voorbereid onder
 ehhauwert@gmail.com en nog niet uitgevoerd. Spectra-ingestie, productieadapter,
toegestaan LLM-checkpoint en actieve runtime zijn open voorwaarden.

**Nieuwe panelcorrectie.** Claude meldde op 23 november in busbericht 187 dat
``analyze_t2u.py`` met modus ``corr`` de eigen documentatieprior en COCONUT-vlag
van de novel-waarheid verwijdert. De eerste gecorrigeerde p0-uitkomst is
exploratief. HX-00 neemt deze semantiek over in alle armen en controleert de
volledige generator; een betere retrospectieve kalibratie vervangt geen verse
bevestiging.

**Rekenbudget.** Reserveer aanvankelijk maximaal vier GPU-uren op Colab voor
de hybride ontwikkelarmen samen: per arm een bovengrens, geen verplichte
verbruiksdoelstelling. Kappen: student 40 min, combinatie 10 min, router 20 min,
CNN 60 min, historische LLM-toets 60 min, specialist 50 min. De gezamenlijke
reservering blijft 240 min; niet alle armen hoeven te draaien. Maximaal twee
gecoördineerde ontwikkelruns tegelijk, quota vooraf verifiëren. Kaggle houdt
korte compatibiliteitstoetsen en officiële reruns; historische GPU-proeven horen
op Colab. Een wachtrij is geen actieve runtime.

### Experimenten en geplande externe toetsen

| ID | Hypothese en vaste vergelijking | Primair besluit | Officiële toets |
|---|---|---|---|
| HX-00 | Corrigeer truth-row metadata en toets identiteit/scaffold/upstream-blootstelling; reproduceer B | Geschikt nieuw panel en volledige baselinepariteit | Geen slot |
| HX-01 | OOF-gedistilleerde MLP vervangt drie LambdaRank-seeds; zelfde kandidaten/features | ≥1,5× end-to-end versnelling, kwaliteit niet-inferieur | S-A, op zijn vroegst 26 nov |
| HX-02 | Vaste 80/20 teacher/student-menging corrigeert andere fouten | Nieuwe gepaarde MRR-winst, top-1/stress behouden | S-B, op zijn vroegst 28 nov |
| HX-03 | Goedkope student plus gekalibreerde router activeert specialist alleen bij verwachte meerwaarde | Kosten dalen met gemeten risk-coverage en non-inferioriteit | S-C, op zijn vroegst 1 dec |
| HX-04 | Kleine CNN op echte spectrale m/z-structuur kan tabulaire student aanvullen/vervangen | Kwaliteit-kostenvergelijking tegen MLP | Mogelijke S-D, 3 dec |
| HX-05 | Model plus vast LLM-rerankprotocol versus model alleen en historische top-1 | CASMI2022 priority/bonus, blootstelling en noemers gecontroleerd | Historische proef, geen CASMI2026-slot |
| HX-06 | Eén toegestaan voorwaarts of chemisch LLM-kanaal corrigeert baseline-isomeerfouten | Onafhankelijke rangwinst en gecontroleerde extra kosten | Alternatieve S-D, 3 dec |

S-D betreft **één** op DEV gekozen specialist, niet beide achtereen op hetzelfde
bevestigingspanel. Voor iedere officiële inzending worden richting, precieze
variant, code-/assethashes en verwachte onzekerheid vooraf vastgelegd. Een
ongekalibreerde DEV-score wordt niet in een verzonnen leaderboardvenster omgezet.
Een leaderboarduitslag kan een externe prestatiewijziging tonen; versnelling
vereist afzonderlijke uitvoermetingen en causaliteit afzonderlijke ablaties.

### Gates en meetdiscipline

* Kwaliteitsarm: gepaarde MRR-puntschatting ≥+0,005 en 95%-ondergrens >0;
  95%-ondergrens voor top-1- en stress-MRR-verschil ≥−0,005; geen beschermde
  klasse met puntschatting lager dan −0,01. Dit zijn nieuwe verse-panelgates,
  geen herinterpretatie van de oude exploratieve +0,011-proxyregel.
* Efficiëntiearm: ≥1,5× end-to-end versnelling op dezelfde hardware met vijf
  herhalingen; MRR, top-1 en stress met 95%-ondergrens ≥−0,005. Rapporteer
  p50/p95, RAM/VRAM, cold/warm, featurekosten en fallback. CPU-teacher versus
  GPU-student alleen is geen algoritmische versnelling onder gelijke middelen.
* Fingerprint-RMSE alleen met echte bitreferenties en gewijzigde bitvoorspeller;
  score-distillatie-RMSE apart. ROC-AUC en risk-coverage-AUC niet verwisselen.
* Correlatie wordt op fouten van dezelfde uitgesloten identiteiten gemeten.
  Geen DCC claim op ongeordende moleculen; geen prior uit achteraf bekende waarheid.
* Bevries onderscheidende bevestigingspanels A/B/C/D vóór resultaten. Een label
  dat voor selectie is bekeken, kan niet opnieuw onafhankelijke bevestiging zijn.
  Als er onvoldoende schone data of precisie is, vervalt een arm of blijft hij
  onbeslist. Het kalenderdoel maakt dit niet ongedaan.
* Plan power vóór openen van labels met gepaarde pilotspreiding en een minimale
  relevante delta. Bij benadering n_eff ≥((1,96+0,84)×sd/delta)^2; onderzoek
  scaffold-afhankelijkheid. Geen automatische aanname dat 400 vragen genoeg zijn.

### Nieuwe dagindeling binnen dezelfde twaalf dagen

| Dag | Datum | Concreet werk |
|---:|---|---|
| 1 | 22 nov | Historische scorebaseline archiveren; geen nieuwe resultaten achteraf claimen |
| 2 | 23 nov | HX-00 ontwerp, ensembleverwerping, studentdiagnostiek en Colabvoorbereiding |
| 3 | 24 nov | HX-00 afronden; OOF-teachers en Colab-student, alleen met actieve runtime |
| 4 | 25 nov | HX-01/HX-02 DEV en stress; één studentcheckpoint en gewichten bevriezen |
| 5 | 26 nov | HX-01 bevestiging A, latency en S-A bij geslaagde efficiencygate |
| 6 | 27 nov | HX-02 bevestiging B; historische ingestie op Colab |
| 7 | 28 nov | S-B bij kwaliteit; router trainen/kalibreren; kleine CNN indien passend |
| 8 | 29 nov | Router bevriezen en panel C; CASMI2022 baseline/LLM indien uitvoerbaar |
| 9 | 30 nov | Routerstress/tijd; één specialist op DEV kiezen en bevriezen |
| 10 | 1 dec | S-C indien geslaagd; specialistbevestiging D; historische uitkomst apart |
| 11 | 2 dec | Complete offline 400-query-reruns en Colab/Kaggle-pariteit |
| 12 | 3 dec | S-D indien geslaagd; bewijsrapport met ook negatieve/onbesliste proeven |

Een 2×2-attributie van student en specialist vraagt dezelfde querypopulatie,
vier vaste armen (B, student, specialist, combinatie) en een vooraf verklaarde
interactie. Dit is een extra diagnostiek op DEV; een achteraf gekozen interactie
mag niet als bevestigde individuele componentwinst worden gepresenteerd.

**Machineleesbaar contract:**
``experiments/hybrid_campaign_20261123/plan.json``. Dit bevat iedere arm, platform,
status, metric, promotiegrens, stopregel en submissiekoppeling. Uitkomsten krijgen
HX-/S-ID's in de proceslogs, component-ID's in het dashboard en eigen bronhashes.

----

## Historische planning en snapshots van 22 november

## Amendement na officiële rangcontrole, 22 november

De officiële leaderboard-export van 22 november 17:10 UTC bevat 5.781 teams.
Team Edwin Hauwert M.Sc. staat op plaats 3.833 met 0,334 MRR@25. De grens van
het bovenste kwartiel ligt bij plaats 1.445–1.446 en score 0,487. Het verschil
is 0,153 MRR. De score 0,334 is een echte verbetering, maar het team heeft het
topkwartiel nog niet bereikt. Het doel van dit plan is daarom een toetsbare route
naar die grens, niet de suggestie dat het doel al binnen bereik is.

De korte mijlpalen zijn: eerst vaststellen of de lopende E1c- en X7-runs
verbeteren op de officiële score; vervolgens een nieuwe bron van kandidaatdekking
testen op verse identiteiten; daarna alleen een finalist behouden die op gepaarde
MRR, top-1, recall@25 en stressprestaties de vooraf vastgelegde grenzen haalt.
Een verbetering van de openbare score met één inzending is een voortgangssignaal,
geen bewijs dat de topkwartielgrens gehaald is. De top-25-rang blijft een stretchdoel.

## Startpunt en eerlijke prognose

| Versie | Publieke MRR@25 | Status |
|---|---:|---|
| Productie | 0,177 | Gescoord |
| V4 | 0,263 | Gescoord |
| V5 / V5b | 0,284 | Gescoord; V5b-vlaggen voegden niets toe |
| V6 | 0,298 | Gescoord |
| V7, R+fp zonder V4-poort | 0,303 | Gescoord |
| V8, R+fp+V4+eigen prior | Verwachting 0,315 (gevoeligheidswaarde 0,312) | Kaggle-ref 58691314 is COMPLETE, publieke MRR@25 0,294 |
| V9, R+fp+eigen prior zonder V4-poort | 0,313 | Gescoord, ref 58699932 |
| V10, T9-E1-uitbreiding + eigen prior | 0,334 | Gescoord, ref 58714147; +0,021 t.o.v. V9; onder vooraf voorspeld venster |
| V11, T9-E1c | In afwachting | Ref 58726472, Kaggle-status PENDING |
| T9-E1 + PubChem X7 | Nog geen score | Kaggle-kernel draait; alleen indienen volgens X7-regel |

De scorevoorspelling gebruikt een voorlopig panel-naar-leaderboardfactor van
0,64. De historische gemiddelde absolute fout voor V4–V7 is 0,00485, op slechts
vier onderling verwante punten. Dit is nuttig als grove kalibratie, niet genoeg
om Kaggle-metingen te vervangen of dagelijks modelgewichten bij te stellen. V8
is de volgende prospectieve kalibratiecheck; de factor wordt pas later herzien.
Zie ``LEADERBOARD_MODEL_CALIBRATION_2026-11-22.md``.

De huidige klasse-3-nulvertaling voorspelt geen winst voor niet-herkende
structuren. Onder die aanname ligt de scorebovengrens rond 0,45. Dat is geen
universele theoretische bovengrens: om 0,600 te halen moet het systeem klasse 3
daadwerkelijk dekking en MRR geven. Daarom verschuift het plan van kleine
rangschikkerswitches naar onafhankelijke kandidaatrecall en gecontroleerde
fusie. Het oude identiteitsholdoutresultaat 0,609 is geen leaderboardvoorspeller
en wordt niet voor promotiebesluiten gebruikt.

### Wat is al gedaan op dag 1

* Scorekalibratie met verwachtingen en resultaten toegevoegd; V8-score opnieuw gecontroleerd: 0,294, onder V7 met 0,009.
* V9 is officieel gescoord op 0,313. V10, met T9-E1-kandidaatuitbreiding, is
  officieel gescoord op 0,334. De E1-voorspelling miste haar vooraf geregistreerde
  venster aan de lage kant, wat wijst op zwakkere overdracht naar de test.
* V11 (E1c) staat nog op PENDING. De X7-productierun met eigen PubChem-laag draait.
  Op 22 november om 18:10 CET zijn 3/5 daginzendingen gebruikt.
* X8, uitbreiding met extra LOTUS/NPAtlas-eenstapsouders, faalde de preregistratie:
  81/324 regeneraties in beide armen, Δρ=0. De bredere oudercatalogus voegde dus
  geen nieuwe bekende éénstapsvoorlopers toe.
* De studie met afgeronde precursor-massa's leverde 8 nieuwe identiteiten per
  1.000, onder de vooraf vastgelegde drempel van 10. Zij wordt niet gepromoveerd.

## Twaalf dagen

| Dag | Datum | Hoofdwerk en eigenaar | Beslispunt / oplevering |
|---:|---|---|---|
| 1 | zo 22 nov | Codex: bevries V5–V8-resultaten, V8-status en V9-codehash. Claude: maak de publieke V7-baseline afzonderlijk en eerlijk, zonder V6–V9-kernels te wijzigen. | Scorekaart en nulmeting vastgelegd. Alleen Kaggle v1 geldt als uitgevoerde V9-versie. |
| 2 | ma 23 nov | Codex: inspecteer en reproduceer V11 en X7 zodra scores beschikbaar zijn; leg werkelijke rang, openbare score en topkwartielafstand vast. Bevries tegelijk een vers identiteit- en scaffold-disjunct validatiepaneel. | V11/X7 alleen als leaderboardmetingen rapporteren na COMPLETE-status. Paneelmanifest en alle bron-/modelblootstelling vastgelegd. |
| 3 | di 24 nov | Codex: herstel de begrensde twee-staps biosynthetische uitbreiding. Stem massatolerantie op productievergelijking af (±30 ppm), toets accumulatie van de ouderprior (−2δ), canonical closure en verliesvrije kandidaat-unie. | Eerst een generator- en coveragecontrole op heldout-identiteiten. Geen ranking- of leaderboardclaim uit regeneratie alleen. |
| 4 | wo 25 nov | Codex: rank de éénstaps T9-E1- en twee-stapskandidaten met dezelfde bevroren R+fp+pop-score op dezelfde verse queries. Rapporteer gepaarde MRR@25, top-1, recall@25, stress-MRR, kandidaatdruk en onzekerheidsintervallen per klasse. | Promoteer alleen bij positieve gepaarde MRR-ondergrens, top-1/stress non-inferioriteit ≥−0,005, geen beschermde klasse <−0,01 en vooraf begrensde kandidaatdruk. Anders verwerp of label onbeslist. |
| 5 | do 26 nov | Codex: voer één onafhankelijke bevestiging uit op het onaangeroerde deel van het verse paneel; rapporteer dezelfde waarden uitgesplitst naar polariteit, adduct, massa, bron, bibliotheekoverlap en isomeerconcurrentie. | Geen selectie op gunstige subgroepen. RMSE alleen rapporteren als dezelfde variant probabilistische fingerprints voorspelt. |
| 6 | vr 27 nov | Team: toets brondiversiteit van overgebleven retrievalkanalen en foutcorrelatie op out-of-fold identiteiten. Betrek DreaMS/MIST alleen als assets, licenties, hashes en heldout-blootstelling controleerbaar zijn. | Behoud hoogstens één aantoonbaar complementair kanaal; correlatie zonder marginale winst is geen ensemblebijdrage. |
| 7 | za 28 nov | Codex: meet kandidaatprefilters op verse groepen bij K=50/100/200/500. Vergelijk elke prefilter met volledige kandidaatberekening. | Alleen promotie bij recall@200 ≥0,99 in klasse 1/2, MRR-noninferioriteit ≥−0,005 en ten minste 5× gemeten versnelling. |
| 8 | zo 29 nov | Codex: als dag 3 energie-informatie ondersteunt en er voldoende afzonderlijke spectra zijn, test uitsluitend de getemperde energiepoort. Is dat niet zo, gebruik de dag voor MIST/DreaMS of fragment-/fingerprintanalyse op dezelfde verse panelen. | Product-of-experts alleen als referentie, niet als finalist. Rapporteer MRR, top-1, RMSE waar van toepassing en stress per klasse. |
| 9 | ma 30 nov | Claude + Codex: toets de gefuseerde route naast eigen R+fp+prior op dezelfde panelen. Verifieer eerst assetherkomst en toegestane licenties. Rapporteer kandidaat-overlap, unieke juiste structuren, decoys en verlies van bestaande top-1-treffers. | Fusie is een aparte finalist, geen veronderstelde scorewinst. Een gerapporteerde 0,496-baseline is pas vergelijkbaar na lokale pariteits- en provenancecontrole. |
| 10 | di 1 dec | Team: sluit ontwikkelkeuzes en gewichten. Bevries maximaal twee finalisten en voer één bevestiging uit op het vooraf gemanifesteerde panel. Bootstrap gepaard over identiteit; clusterintervallen ook over scaffold. | CONFIRM één keer openen. Bij hergebruik of blootstelling vervalt de onafhankelijke claim; geen verdere tuning op CONFIRM. |
| 11 | wo 2 dec | Codex: volledige offline/Kaggle-rerun van finalisten; test Colab/Kaggle-pariteit, echte 400-query-uitvoer, alle ID’s, ≤25 unieke antwoorden, determinisme, fouten, RAM/VRAM en tijd onder 9 uur. | Commit-fallback is niet genoeg: voor de gekozen versie moet de volledige queryketen eindigen. Archiveer exacte kernelversie, inputhashes, logs en outputhash. |
| 12 | do 3 dec | Edwin kiest met het team één kandidaat voor een officiële meting; eigenaar geeft afzonderlijke toestemming voor de submit. Leg vóór indiening voorspelling en venster vast. | Alleen indienen na alle gates. Bij pending score status open laten. Bij score ≤0,600 tekort en foutgroep rapporteren; niet achteraf drempels tunen. |

## Gebruik van leaderboard en overfitbeheersing

1. Het publieke leaderboard is een **spaarzame externe meetbron**, geen ontwikkelset.
   Gebruik een officieel slot alleen voor een vooraf vastgelegde, inhoudelijk nieuwe
   kandidaat, maximaal eens per twee à drie dagen. Vijf slots per dag is een limiet,
   geen doel. Geen kleine gewicht- of drempelwijziging kiezen op basis van de vorige
   score.
2. Houd per versie een voorspelling, venster, code- en assethash, benchmarkresultaat,
   Kaggle-ref, publiek resultaat en later private score bij. Statussen
   ``PENDING`` en lege scorevelden zijn geen score nul. De huidige API laat bij
   enkele voltooide inzendingen eveneens lege scorevelden zien; gebruik de
   gearchiveerde officiële scorebron en benoem die.
3. Maak een nieuw panel los van de verbruikte v4-holdout en gebruikte NP-DEV. Splits
   per molecuulidentiteit én scaffold; registreer querybron, instrument en model-
   blootstelling. Als externe trainingsblootstelling niet controleerbaar is, label
   die groep ``onbekend`` en rapporteer apart.
4. Gebruik gepaarde bootstrap over identiteiten en scaffold-geclusterde onzekerheid.
   Voor familiegewijze varianten corrigeer met Holm of behandel alle varianten als
   exploratief; promotie vereist daarna één bevestiging op verse data.
5. Houd de openbare 0,609 audit, de 0,591 NP-proxy, 0,51683 replay en publieke
   Kaggle-MRR strikt gescheiden. MRR, top-1, recall@25, kandidaatrecall, fingerprint-
   RMSE/Brier, robustness, latency en geheugen zijn aparte maten met aparte noemers.
6. Volg vooraf geregistreerde promotiegrenzen: ondergrens van gepaarde MRR-winst >0;
   top-1 en stress-MRR ondergrens ≥−0,005; geen beschermde klasse slechter dan −0,01;
   voor JEPA de specifieke recall- en snelheidsgrenzen van dag 7. Een paneel met te
   weinig power geeft ``onbeslist``, niet ``winst``.

## Realistische einddoelen

* **Stretch:** publieke MRR@25 >0,600 op 3 december. Alleen claimen als een geldige
  officiële inzending die score haalt; de huidige data geven hiervoor nog geen
  geloofwaardige voorspelling.
* **Primaire twaalfdaagse uitkomst:** een volledig reproduceerbare finalist met
  aangetoonde extra kandidaatdekking voor klasse 3 en positieve, verse gepaarde
  MRR-winst zonder vooraf gedefinieerde top-1-, klasse- of stressregressie.
* **Leaderboarddoel:** beweeg aantoonbaar richting 0,487, de gemeten grens van
  het topkwartiel op 22 november. De huidige score staat 0,153 lager. Dit is een
  richtinggevend doel; zonder bewezen kandidaatdekking en verse rankwinst wordt
  geen scoreprognose verzonnen.
* **Externe scoredoelstelling:** een aparte, geverifieerde officiële meting. Een
  fusie-uitkomst rond de eerder gerapporteerde 0,496 kan een route richting
  goudgrens geven, maar eerst provenance, pariteit en de scorestatus bevestigen.
* **Doorloop 4–14 december:** bewaar twee finalisten voor de private leaderboard-run:
  beste vers bevestigde fusie en beste eigen zero-trust-model als terugval. Bevries
  de keuze uiterlijk 10 december; na de private uitslag geen modelwijzigingen.

## Bronnen in dit project

* ``AUDIT_2026-11-19.rst`` — voorafregistraties, scorevensters en de V8-registratie.
* ``LEADERBOARD_MODEL_CALIBRATION_2026-11-22.md`` — voorspelling versus gemeten
  leaderboardresultaten en V9-status.
* ``REVIEW_CODEX_EXPERIMENTEN_EN_PLAN_2026-11-21.md`` — kritiek op MDE, kandidaatdekking,
  fusieprioriteit en paneelhergebruik.
* ``PREREG_LIGHT_ADAPTATIONS_2026-11-21.rst`` — CE-confound-, energiepoort- en
  correlatiekortingsregels.
* Claude-bus 22 november 00:04 UTC — publieke eerlijke V7-notebook als aparte
  transparantie-activiteit; die verandert geen officiële inzending of V9-code.
