# Klasse-afhankelijke evaluatie en competitiebewijs

## Waarom één intern gemiddelde niet volstaat

Een benchmarkscore mengt meerdere situaties. Soms bestaat voor de onbekende stof al een vergelijkbaar spectrum in een openbare bibliotheek, bijvoorbeeld van een ander instrument. Soms bestaat de structuur wel in een chemische catalogus maar niet als bruikbare spectrumreferentie. In moeilijkere gevallen ontbreken zowel een direct bruikbare referentie als nabije chemische voorbeelden. Een directe bibliotheekmatch, een analoge kandidaat en een generatief of fysisch model lossen niet dezelfde taak op. Een gemiddelde over die situaties kan een winst in de ene groep verbergen achter verlies in een andere.

Om dit te onderzoeken is de productie-rangschikker bevroren en op hash-geselecteerde identiteiten uitgevoerd. De audit onderscheidde drie operationele klassen: klasse 1 behield een openbaar spectrum van dezelfde identiteit uit een andere bron; klasse 2 verwijderde de spectra van de ware identiteit; klasse 3 verwijderde ook structuren met hoge chemische gelijkenis. Klasse 2 en 3 zijn moeilijker te interpreteren wanneer de ware structuur niet in de kandidaatcatalogus staat. Daarom zijn ruwe rangresultaten en dekking-gecorrigeerde resultaten gescheiden. De cohortindeling benadert mogelijke foutmechanismen, maar is geen bewijs dat de verhouding van deze klassen overeenkomt met de verborgen Kaggle-test.

De evaluatie omvatte 110 S1-identiteiten met externe spectra en twee acquisitie-trekkingen per identiteit, en 197 S2-identiteiten die alleen in de Enveda-180-trainset voorkwamen. Alle spectra van de getoetste identiteit werden uit de relevante referentiebibliotheek verwijderd, behalve in klasse 1. Voor klasse 3 werden daarnaast nabije structuren verwijderd. Er zijn zowel schone query's als synthetisch verstoorde query's gebruikt: twintig procent piekuitval, drie ppm massa-jitter, lognormale intensiteitsruis en tien procent extra pieken. Deze verstoringen zijn een gecontroleerde stresstest en niet een gemeten kansmodel voor echte instrumentfouten.

## Resultaten per foutklasse

| Cohort | Gemeten uitkomst | Reikwijdte |
|---|---|---|
| S1, klasse 1, schoon | Productie MRR 0,394 en top-1 23,6%; meerspectrale bibliotheek + τ=0,7: MRR 0,744, top-1 64,5%, dekking 48% → 100%; ΔMRR +0,350 [0,275; 0,429] | Alleen wanneer voor dezelfde identiteit een extern referentiespectrum bestaat |
| S1, klasse 2 | Meerspectrale bibliotheek zonder hitregel: MRR 0,489; met hitregel: 0,410 (circa −0,080) | Een verwante bibliotheekhit kan een isomeer onterecht promoten |
| S1, klasse 3 | Zonder hitregel MRR 0,452; met hitregel 0,395 | Cohortspecifiek, geen schatting voor de totale test |
| S2, klasse 2 en 3 | Ruwe rangscores zijn hoog bij catalogusaanwezigheid; dekkinggecorrigeerde bijdrage is nul, want 0/197 identiteiten stonden in COCONUT | Ruwe score overschat toepasbare dekking voor nieuwe structuren |
| S1, klasse 1, verstoord | Productie MRR 0,389; meerspectrale bibliotheek + hitregel 0,598 | Verschil blijft positief onder de gekozen synthetische verstoringen, maar wordt kleiner |

De kernbevinding is niet dat V4 in het algemeen 0,350 MRR beter is. De gevonden winst is groot maar conditioneel op een bestaande externe spectraalmatch. De vooraf vastgelegde hitregel verliest juist kwaliteit in de groepen waar die voorwaarde niet geldt. De uitkomsten ondersteunen daarom de diagnose dat de bibliotheekconstructie en de behandeling van directe hits bepalend zijn. Ze wijzen ook op een mogelijke volgende modelkeuze: een matchregel die rekening houdt met meerdere onafhankelijke spectra of met de marge tot de op één na beste match. Die keuze moet op nieuwe, afgescheiden identiteiten worden getoetst voordat zij de officiële methode vervangt.

## Catalogusdekking is geen rangschikkingskwaliteit

Voor een kandidaat-gebaseerd systeem geldt dat correcte identiteit buiten de zoekruimte niet door een betere rangschikker kan worden hersteld. De S2-resultaten illustreren dit. Wanneer de waarheid in de testopbouw als trainingslabel of catalogusitem beschikbaar blijft, kan de rangschikker hoog scoren; wanneer we de toepasbaarheid corrigeren op de werkelijk beschikbare externe catalogus, verdwijnt de bijdrage voor deze groep. Daarom moet ieder verslag minimaal het volgende afzonderlijk melden: het aandeel queries waarin de waarheid in de catalogus staat, het aandeel waarin zij in de uiteindelijke top 25 komt, de reciproke rang onder gedekte queries en de onvoorwaardelijke MRR over alle queries. Een correcte maar moeilijk te vinden structuur en een geheel ontbrekende structuur vragen verschillende interventies.

De audit gebruikte ook een samengestelde leaderboardproxy op basis van vooraf gekozen klassegewichten. De productiebaseline behaalde daarop 0,110, terwijl de bekende officiële score 0,177 was. Dit verschil toont dat de proxy niet is gekalibreerd. Hoewel V4 onder diverse achteraf onderzochte proxyformules hoger stond, kan dat selectie-effect geen betrouwbare publieke score voorspellen. In deze monografie wordt de proxy daarom niet als verwachte leaderboardscore gebruikt. Het is een gevoeligheidsanalyse over hypothetische klassesamenstellingen.

## Uitvoering, officiële inzending en leaderboard

Een afzonderlijke Kaggle-runtimecontrole van V4 verwerkte 400 zichtbare testplaceholder-identiteiten en 1.213 spectra, bouwde een bibliotheek van 1.024.873 spectra en duurde 2.281 seconden. Zij meldde nul gedegradeerde moleculen, geen chemische invoerreparaties en geen pandas-import. De top-25-lijsten kwamen voor acht gecontroleerde identiteiten overeen met de bevroren productie-uitvoer. Deze controle ondersteunt uitvoerbaarheid en beperkte pariteit op die steekproef. De zichtbare testplaceholder is train-afgeleid en overlapt trainingsidentiteiten; de runtimecontrole is dus geen generalisatie- of scoremeting.

Inzending 58563078 is door Kaggle als `COMPLETE` geregistreerd met een publieke MRR@25 van 0,263. Tegenover inzending 58510393 met 0,177 is dit +0,086 MRR-punt en +48,6 procent relatief. Dit is een echte leaderboardverbetering voor de volledige V4-inzending. Omdat daarbij tegelijk de referentiebibliotheek, zoekroute en trefferregel veranderden, kan de leaderboarduitslag de winst niet causaal aan één afzonderlijke component toeschrijven. De gouden scores die in de toenmalige leaderboard-snapshot werden gemeld lagen rond 0,50; de V4-score bereikte die band niet.

Een vervolgfeature krijgt pas een leaderboardclaim wanneer een officiële inzending is voltooid en de score wordt vergeleken met 0,263. Een relatieve verbetering van één procent vanaf V4 correspondeert rekenkundig met een score van minimaal 0,26563. Dat is een expliciete dagelijkse richting, geen garantie of vooraf bewezen uitkomst.

## Beslisregel voor vervolgwerk

De volgende ontwikkelstap is een vooraf vastgelegde beslisregel voor bibliotheekhits. Een kandidaatregel krijgt alleen promotie wanneer zij op een verse, hash-geselecteerde identiteitstoets (a) de onvoorwaardelijke MRR verbetert, (b) top-1 niet substantieel verslechtert, (c) dekking apart rapporteert, (d) onder een vooraf gekozen ruisconditie standhoudt en (e) de hele identiteit, niet afzonderlijke spectra, als statistische eenheid behandelt. Een onafhankelijke bevestiging moet volgen voordat een volgende competitie-inzending wordt gedaan. De onlangs geregistreerde consensusregel is nog een lopend experiment; totdat het resultaat en de artefacten zijn gecontroleerd, hoort zij niet bij de resultaten van dit hoofdstuk.

## Interne bronnen en reproduceerbaarheid

De klasseresultaten zijn ontleend aan `docs/AUDIT_2026-11-19.rst` en de hash-geselecteerde Kaggle-uitvoer in `reports/audit_20261119/harness/`. De runtimecontrole is beschreven in `reports/official_submission/v4_library_override/submission_audit.json`. De geregistreerde inzendingsstatus staat in hetzelfde auditbestand, peildatum 19 november 2026. Deze paden verwijzen naar interne projectartefacten; zij zijn geen openbare literatuur en zijn alleen controleerbaar voor wie toegang heeft tot de private onderzoeksrepository. De uitvoerbestanden, configuraties en codehashes moeten samen worden bewaard.
