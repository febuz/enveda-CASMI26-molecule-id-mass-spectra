# Voting panels richting >0,45 en registratie per submissie

Werkitem #36. Eigenaarsdoel: de extra bronnen en modellen uit de plannen van
Claude en Antigravity laten samenwerken voor netto meer dan +0,065 boven de
huidige officiële 0,385. Dit document maakt de stemstructuur uitvoerbaar; het
claimt geen reeds behaalde 0,45-score. De bronplannen blijven leidend voor hun
reeds vastgelegde individuele tests en budgetten.

## De panelen

| Raad | Experts | Te leveren bewijs | Belangrijkste toepassing |
|---|---|---|---|
| Bibliotheekraad | Empirische spectrale cosine, entropy, DreaMS SSL-buren | Directe treffers en overeenkomst met onafhankelijke referentiespectra | Klasse1-achtige situaties en analoge families |
| Structuurraad | FPNet-v7 (MLP+TF samen één familie), CAS9, JESTR | Compatibiliteit tussen gemeten spectrum en kandidaatstructuur | Klasse2 en aanwezige klasse3-kandidaten |
| Fragmentatieraad | ICEBERG, GLACIER, FraGNNet; FIORA na de gewichtscontrole | Voorspeld versus gemeten fragmentatie, energie en polariteit | Structuurselectie en isomeren |

Vooraf gaat een **kandidaatunie** uit huidige catalogi, aanvullende toegestane
NP-bronnen, spectrumgestuurde retrieval en generatie. Dat is een voorstelronde,
geen extra kwaliteitsstem. Catalogusvermeldingen uit meerdere databases tellen
niet als onafhankelijke bevestigingen. BIO5, formule/adduct en biologische
plausibiliteit leveren ondersteunende kenmerken, geen meerderheid van databanken.

De elf armen A0–A10 van Antigravity staan in
`experiments/five_atlases_ofat_20261204/PREREGISTRATION.md`: JESTR; FraGNNet;
DreaMS/Atlas; ISDB-LOTUS/COCONUT2; FIORA; ICEBERG Atlas/MARINA; TCM-MS2Link/
MassKG/MetDNA3; RIKEN/PlaSMA/MS-FINDER/KNApSAcK; SNU/KMAP; Indonesische
NP-bronnen; IMPPAT/KG. Dit is een inventaris uit het plan, geen verklaring dat
elke bron al verkregen, toegestaan, geïntegreerd of als waardevol getest is.
Elke daadwerkelijk geactiveerde bron krijgt herkomst, versie, hashes en tellers
voor toegevoegde kandidaten, gescoorde queries en runtime. Bestaande individuele
OFAT-runs worden niet gedupliceerd door deze replay van reeds bestaande scores.

## Stemregel en drie onderzoeksvarianten

`voting.py` implementeert een hiërarchie met reciprocal-rank fusion, k=30:

1. Combineer varianten binnen één modelfamilie met gelijk gewicht. MLP/TF van
   FPNet-v7 delen één familiebudget; live ICEBERG en zijn atlas delen eveneens
   één familiebudget wanneer zij dezelfde voorspeller vertegenwoordigen.
2. Combineer families binnen hun raad met gelijk gewicht.
3. Combineer de ranglijsten van de actieve raden. De primaire nieuwe hypothese
   is gelijke raadgewichten. Lege experts en constante scorevectoren onthouden
   zich in de replay; ontbrekende ondersteuning is geen gemeten nulcompatibiliteit.
4. Bewaar de volledige kandidaatunie. Top60 is een diagnostische export en geen
   automatische harde grens in deze stemmodule. Alleen de einduitvoer heeft 25
   kandidaten. Chemische normalisatie/validatie met de officiële metric gaat
   hieraan vooraf; de stemmodule ontvangt reeds genormaliseerde sleutels.

Vooraf beschreven varianten: **gebalanceerd** (bibliotheek/structuur/fragmentatie
1/1/1), **bibliotheekgericht** (2/1/1) en **ontdekkingsgericht** (1/2/2). Dit zijn
onderzoeksconfiguraties; er wordt geen beste variant op leaderboard- of
voorbeeldtestmoleculen gekozen. Een latere router leert op identiteitsgescheiden
OOF welk bewijs betrouwbaar is. Hij krijgt geen ware klasse, doelstructuur of
public/private-lidmaatschap. Een onzekere voorafclassificatie sluit geen zoekroute
hard uit. Het doel is winst over alle drie klassen, met behoud van kandidaatdekking.

## Uitgevoerd: functionele test en eerste beperkte replay

Kaggle CPU `casmi26-voting-panels-contract-20261204/1` slaagt voor tien tests:
volledige unie behouden, top25-limiet, geen dubbele familiestem, unanieme volgorde,
ontbrekende experts, onbekende modellen en duplicaten. Dit is softwarevalidatie,
geen validatie van alle voorgestelde experts.

De vooraf bevroren replay `/casmi26-voting-council-replay-20261204/1` gebruikt
uitsluitend bestaande V26e-, ICEBERG- en GLACIER-scores. Hij test twee raden:
de bevroren V26e-cache als anker en de forwardraad, beide gewicht1. Hij omvat
108 hergebruikte non-MSG-identiteiten met 216 klassegroepen; klasse1 ontbreekt.
Er zijn geen kandidaten gegenereerd, geen nieuwe forward-inferenties uitgevoerd
en geen gewichten afgestemd. De gegevens zijn geen onafhankelijke bevestiging;
canonieke aliases en bronscoreblootstelling blijven beperkingen van deze cache.

| Arm | Klasse2 MRR | Klasse3 MRR |
|---|---:|---:|
| Basis | 0,503516 | 0,231510 |
| Stemmen per raad | 0,448908 | 0,226298 |
| Ieder model afzonderlijk een stem | 0,427227 | 0,217554 |
| Raden met vaste geschudde forwardcontrole | 0,411046 | 0,186856 |

Raad minus losse stemmen is +0,009145 W_COMP, descriptief CI90
[+0,001981;+0,017726]. Raad minus basis is echter −0,013788
[−0,036638;+0,007886]; klasse2 verliest −0,054607
[−0,095402;−0,015112]. Daarom wordt deze gelijke anker/forwardweging afgewezen.
Dit is geen toets van de nog niet toegevoegde JESTR/DreaMS/FraGNNet-experts of
van de volledige drie-radencombinatie. Alle kandidaatsets zijn gelijk gebleven;
96 groepen hebben geen informatieve forwardstem,16 één en104 twee.

## Gemeten foutgevallen en wat nog niet vaststaat

Op hetzelfde non-MSG-paneel:

| Uitkomst | Klasse1 | Klasse2 | Klasse3 |
|---|---:|---:|---:|
| Waarheid buiten de onderzochte top60 | niet gemeten | 18 | 38 |
| Waarheid op rang26–60 | niet gemeten | 5 | 8 |
| Waarheid op rang2–25 | niet gemeten | 44 | 48 |
| Waarheid op rang1 | niet gemeten | 41 | 14 |
| Kandidaatdekking binnen onderzochte top60 | niet gemeten | 83,33% | 64,81% |
| MRR@25 conditioneel op aanwezigheid | niet gemeten | 0,604219 | 0,357188 |
| MRR@25 totaal | niet gemeten | 0,503516 | 0,231510 |

De klasse1-verdeling 5/3/20/80 bij108 en MRR circa0,80 is uitsluitend een
planningsscenario. Het staat apart in `class1_planning_scenario.json` en vult
nooit gemeten klasseregels. De echte public33%/private67%-testverdeling is geen
train/validatiesplit; de verdeling over noveltyklassen is hiermee niet bekend.

Alle acht klasse3-waarheden op rang26–60 hebben hun formule al op rang1. Er
staan samen320 kandidaten met dezelfde formule vóór hen en maar één met een
andere formule. Exacte scoreties verklaren deze acht fouten niet. Vijf van deze
acht queries hebben helemaal geen ICE/GL-logrecords; één heeft nul ICE-signaal
en geen GL-records; twee hebben niet-nulle scores. Geen van de eerder vaste of
geleerde correcties haalt een van deze acht terug in top25. Ontbrekende records
bewijzen nog geen technische modelfout: de upstreamselectie of adductdekking
moet afzonderlijk worden getraceerd.

Een belangrijk onderscheid: ontbreken uit een **geëxporteerde top60** is nog
geen bewijs dat de oorspronkelijke generator de waarheid niet heeft gevonden.
De bevroren V26e-driver a0436cf7 rangschikt zijn records en kiest daaruit direct
25. De exportgrens en de latere forwardpoort moeten daarom apart worden gemeten:
ruwe kandidaatunie, bronselectie, gerangschikte top60, top25. Voor de18/38
ontbrekende waarheden kan deze cache geen volledige upstreamoorzaak vaststellen.
De nieuwe `stage_recall.py` uit fase0.2 is daarvoor voorbereid, maar niet door
onze replay uitgevoerd.

## Bronactivatie en netto winst

De bekeken voorbereide V39q-notebook, hash fc376ef0…, laadt de atlasindex en
registreert zijn lengte. De waargenomen modulecalls voeren NLC uit; er is in
het notebook geen call naar `generate_biotransform_analogs` en geen atlas-scorecall.
Dit is een versiegebonden code-inventaris, geen algemene beoordeling van die
bronnen of van een latere notebookversie. Het onderstreept waarom per bron
werkelijk gescoorde queries en kandidaatbijdrage in de stemtrace moeten staan.

Volgende integratietoets: op dezelfde volledige kandidaatunie en exact dezelfde
referentie meten we basis, alleen extra kandidaten, alleen nieuwe stemexperts
en beide. Rapporteer nieuwe waarheden én schade op eerder goede ranglijsten,
per klasse, instrument en blootstelling. Gebruik een nieuwe, canoniek
identiteitsgescheiden bevestiging voordat een combinatie voor de finale wordt
gekozen. Het doel blijft netto >0,45; de beperkte replay is geen scorevoorspelling.

## Automatische registratie

`experiments/registry/class_metrics/registry.py` synchroniseert alle officiële
inzendingen via de read-only Kaggle-API. Elke inzending krijgt drie klasseregels.
Een meting wordt alleen gekoppeld als kernel, notebookversie en notebookhash
exact overeenkomen. Cohort, stratum, bronhash, de vier rangcategorieën,
kandidaatrecall, conditionele MRR, MRR en verliesdelen blijven samen bewaard.
Ontbrekende metingen zijn null, met reden. De officiële totaalscore blijft apart.

De cursorgebaseerde synchronisatie is live op61 inzendingen gecontroleerd; de
registratie heeft nul evidencefouten. Het platform negeert in deze API het
oude `page_number`; de code gebruikt daarom `next_page_token` en weigert een
herhaalde cursor. Veertien contracttests zijn op Kaggle CPU geslaagd.

De LaunchAgent `eu.ehmac.casmi26.class-metrics` ververst elke600 seconden op
de Mac zolang deze wakker en online is. Node2 was bij de controle onbereikbaar.
De actuele views staan in `reports/submission_class_metrics/registry.json` en
`registry.csv`. Geautomatiseerd worden nieuwe officiële rijen en ontbrekende
metingen bijgehouden; nieuwe klassemetingen vereisen nog steeds een gelabelde
panelrun voor die exacte modelversie. Een verborgen score onthult geen klassen.

Bronnen: de drie scripts/protocollen onder `experiments/registry/class_metrics`,
`experiments/rank_error_audit_20261202`, `experiments/voting_panels_20261204`;
uitvoer onder gelijknamige `reports`-mappen. Paperbron aangevuld; PDF niet herbouwd.
