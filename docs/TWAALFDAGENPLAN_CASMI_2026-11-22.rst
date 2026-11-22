CASMI | Herzien twaalfdagenplan: sterke voorspelling, weinig leaderboard-overfit
===============================================================================

**Periode:** 22 november–3 december 2026. Dit plan vervangt de eerste versie van
22 november. Het publieke doel van 0,600 blijft een stretchdoel, geen voorspelling
of harde belofte. Het primaire doel voor deze twaalf dagen is een aantoonbaar
betere, reproduceerbare pijplijn met kandidaatdekking voor onbekende stoffen en
een vooraf vastgelegde meting op het publieke klassement. De wedstrijd sluit op
14 december; 3 december is een tussenmijlpaal, geen einddatum.

## Startpunt en eerlijke prognose

| Versie | Publieke MRR@25 | Status |
|---|---:|---|
| Productie | 0,177 | Gescoord |
| V4 | 0,263 | Gescoord |
| V5 / V5b | 0,284 | Gescoord; V5b-vlaggen voegden niets toe |
| V6 | 0,298 | Gescoord |
| V7, R+fp zonder V4-poort | 0,303 | Gescoord; beste eigen score tot nu toe |
| V8, R+fp+V4+eigen prior | Verwachting 0,315 (gevoeligheidswaarde 0,312) | Kaggle-ref 58691314 is COMPLETE, publieke MRR@25 0,294 |
| V9-kandidaat, R+fp+eigen prior zonder V4-poort | Verwachting 0,317; vooraf vastgelegd venster 0,29–0,35 | Private Kaggle-kernel v1 geslaagd; niet ingediend |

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
* V9-kandidaat: ``R+fp + 0.15 × eigen NCBI-prior``, zonder harde V4-poort.
  Kaggle-v1-commit: 400 rijen, waarvan 24 volledige keten en 376 commit-fallback;
  T4 gezien, eigen prior geladen, zero-trustchecks geslaagd, 1.358 s. Dit bewijst
  de commitmodus en het uitvoerformaat, niet een volledige 400-query-keten.
* Kaggle-v2 bevat alleen documentatie en prognose; de codecellen zijn gelijk aan
  gevalideerde v1. V2 is niet opnieuw uitgevoerd. Er is geen officiële V9-
  inzending gedaan.
* Claude meldde een JEPA-voorfilter als nieuwe theorie. Nog geen recall- of
  snelheidsevidence; het zit niet in de V9-scorer.

## Twaalf dagen

| Dag | Datum | Hoofdwerk en eigenaar | Beslispunt / oplevering |
|---:|---|---|---|
| 1 | zo 22 nov | Codex: bevries V5–V8-resultaten, V8-status en V9-codehash. Claude: maak de publieke V7-baseline afzonderlijk en eerlijk, zonder V6–V9-kernels te wijzigen. | Scorekaart en nulmeting vastgelegd. Alleen Kaggle v1 geldt als uitgevoerde V9-versie. |
| 2 | ma 23 nov | Codex: maak manifest voor nieuw validatiepaneel van minimaal 1.000, liefst 1.450 identiteiten. Sluit alle eerder gebruikte identiteiten uit; splits ook op scaffold, bron en waar mogelijk instrument. Registreer blootstelling aan fpnet/rankertraining. | Vastgelegd panel, SHA, selectiecode, gebruikte bronnen en effectieve steekproef. Bij n=1.000 is MDE ongeveer 0,006; effecten rond 0,005 blijven onbeslist. |
| 3 | di 24 nov | Codex: voltooi de vooraf geregistreerde labelblinde botsingsenergie-confound-audit (A): CE versus adduct, massa, aantal spectra, modus en bron; verschillen tussen energie-reeksen en enkelvoudige spectra. | Pas de vooraf vastgelegde grens toe: bij correlatie >0,3 of materieel subgroepverschil alleen energiekenmerken met covariaatcorrectie testen. Anders geen T4-modelwijziging. |
| 4 | wo 25 nov | Codex: toets op het verse paneel bevroren R+fp, R+fp+eigen prior en V5-basis. Geen gewichtzoektocht. Rapporteer MRR, top-1, recall@25, foutklassen, stress-MRR en fingerprint-RMSE afzonderlijk. | Prior promotie alleen bij positieve gepaarde MRR-ondergrens, geen klasseverlies <−0,01 en geen top-1/stressverlies >0,005. Oude DEV-resultaten gelden niet als bevestiging. |
| 5 | do 26 nov | Codex: meet kandidaatrecall met een niet op COCONUT-lidmaatschap geselecteerde populatie. Vergelijk eigen NCBI/PubChem-laag, bibliotheek en fusiebron; beoordeel volledige kandidaatdekking en nieuwe afleiders samen. | Geen uitbreiding beoordelen op alleen de 23 bekende COCONUT-missers. Alleen doorgaan als extra juiste doelen ook na herordening niet worden verdrongen. |
| 6 | vr 27 nov | Codex/Colab: train of herstel JEPA-wereldmodel op toegestane trainingsgroepen, met scaffold- en identiteitsuitsluiting. Log bron, licentie, blootstelling, hashes en GPU. | Geen wedstrijdcomponent totdat de artefacten en reproduceerbare inferentie bestaan. Geen Kaggle-GPU-uren voor lange training. |
| 7 | za 28 nov | Codex: evalueer JEPA-prefilter op dezelfde verse panelen voor K=50/100/200/500. Meet target recall@K, MRR-verlies, top-1, latency en RAM/VRAM; vergelijk ook exacte volledige scorering. | Alleen promotie bij recall@200 ≥0,99 voor klasse 1/2, MRR-noninferioriteit ≥−0,005 en ≥5× gemeten versnelling. Anders blijft het een verworpen runtimehypothese. |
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
* **Primaire twaalfdaagse uitkomst:** een volledig reproduceerbare finalist die op
  verse identiteiten/skeletten beter presteert dan V7 (0,303) in de vooraf bepaalde
  ontwikkelvertaling, met aantoonbare kandidaatrecall voor klasse 3 en geen
  robuustheidsregressie.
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
