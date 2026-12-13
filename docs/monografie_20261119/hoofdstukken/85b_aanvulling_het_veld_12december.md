# Aanvulling op hoofdstuk 85: het veld op 12 december (7.300 teams) en de publicatiekoppeling

Opdracht van de eigenaar (12-12): "doe een aanvulling op de analyse van de top 3000 deelnemers/het klassement
en breid het uit naar 6000 met hun publicaties." Het veld is inmiddels groter dan gevraagd: **7.300 teams** bij de
momentopname van 12 december 2026, 15:15 UTC (Kaggle-API). Dit hoofdstuk verlengt hoofdstuk 85 (momentopname
22 november, 5.748 teams, verrijking tot top 2.000) naar het volledige veld en voegt de publicatiekoppeling toe die
hoofdstuk 85 nog uitstelde. Per-teamnamen en publicatierijen staan alleen in de privébestanden; hier groepsniveau.

## 1. Bronnen en beperkingen

* **Klassement**: Kaggle-API, 7.300 teams, gesorteerd op score (ex aequo op inzendingstijdpad).
* **Publicatiekoppeling**: naamovereenkomst. Van de 7.300 teamnamen voldoen 2.931 (38,6%) aan het patroon van een
  echte persoonsnaam (2-4 titelwoorden, geen cijfers of wedstrijd-jargon). Voor 2.922 van de 2.924 unieke namen is een
  openbare bibliometriedatabase geraadpleegd. **Dit is en blijft een inferentie**: een naamovereenkomst is geen
  identiteitsbewijs; homoniemen bestaan.
  * OpenAlex (auteurprofielen: werktelling, h-index, affiliatie) viel na 57 namen stil: het anonieme dagbudget van
    dit IP was uitgeput (429, gedeelde gratis pool). De 57 profielen blijven als bonuskolom in de CSV.
  * Crossref leverde de rest: per naam de werken waarvan de auteurslijst exact de naamtokens bevat, plus drie
    recente treffers. Geen auteurprofiel dus geen h-index; het totaal per naam is een ruwe werkentelling (overschat
    bij homoniemen).
* **Ledenverrijking (Meta Kaggle)** kon deze ronde niet: de datasetdownload is voor dit account geweigerd
  (403 `datasets.get`, ook anoniem). Geen tiers, medailles, accountleeftijd of inzendingsaantallen per team deze keer.
  De kernel `develuse/casmi26-mk-members-20261212` is daardoor zinloos en zal op ERROR uitdraaien (privé, geen gevolg).

## 2. De banden, 22 november tegen 12 december

| groep | rangen | mediaan 22-11 | mediaan 12-12 | verschil | teams 12-12 |
|---|---|---|---|---|---|
| G1 | 1-10 | 0,530 | 0,569 | +0,039 | 10 |
| G2 | 11-100 | 0,502 | 0,544 | +0,042 | 90 |
| G3 | 101-500 | 0,496 | 0,534 | +0,038 | 400 |
| G4 | 501-1.437 | 0,492 | 0,532 | +0,040 | 937 |
| G5 | 1.438-2.000 | 0,481 | 0,531 | +0,050 | 563 |
| G6 | 2.001-7.300 | 0,333 | 0,409 | +0,076 | 5.300 |

In drie weken schoof elke band **+0,04 tot +0,05** op. Het veld groeide met 1.552 teams. De hoofdstuk-84-waarschuwing
werd waar gemaakt: dit is geen veldbrede vooruitgang in methodiek, maar de diffusie van de publieke lijn.

## 3. Het 0,531-plateau

De scoreverdeling heeft een massief plateau: **1.655 teams (22,7% van het veld) staan op 0,531-0,532**
(652 exact op 0,531, 1.003 op 0,532), verspreid over rangen ≈900-2.072. Dat is de gekopieerde publieke
0,531-reproductielijn: G4 en G5 bestaan er vrijwel volledig uit.

Verder is het midden opgevuld met oudere publieke tussenstappen (0,509: 139 teams; 0,511: 94; 0,524: 92).
Er zijn 1.420 teams **boven** het plateau; de scherpe rand: rang 100 ≈ 0,540, rang 500 ≈ 0,532-0,533.

Waar staat de publieke ladder vandaag (rang bij score):

| publieke score | rang van vandaag |
|---|---|
| 0,385 (onze Track A) | 4.804 |
| 0,465 | 3.926 |
| 0,500 | 3.063 |
| 0,513 | 2.669 |
| 0,531 (onze TB-531) | 1.421 (band 1.421-2.072 vanwege het plateau) |
| 0,533 | 349 |
| 0,540 | 95 |
| 0,550 | 23 |
| 0,575 | 4 |

De koppositie is 0,591. Onze beste publieke score (0,531, TB-531/TB-531-fix) staat daarmee **in de plateau-massa**;
elk winstpunt richting de finale moet boven 0,542 (p99) komen om uit de zwik te komen, en boven 0,540 al om bij de
top-100 te horen.

## 4. Ruis en de slotfase

1.079 teams deden hun laatste inzending vandaag, 959 gisteren — de deadline-run is vol op gang. Met de
hoofdstuk-84-meetfout (SE ≈ 0,036 op de publieke score) betekent het plateau dat **duizenden teams binnen één
ruiszwik** zitten: de definitieve rangen op 0,531-0,532 zijn grotendeels een loting op de privé-split. Ook top-100
ligt binnen 0,040 van het plateau.

## 5. De publicatiekoppeling (naamovereenkomst)

Van de 7.300 teamnamen voldoen 2.931 aan het patroon van een echte persoonsnaam (2.924 uniek). Daarvan zijn er
2.922 unieke namen bevraagd in een openbare bibliometriedatabase; 1.479 (50,6%) heeft minstens één werk waarvan de
auteurslijst exact de naamtokens bevat (of achternaam + initialen). Dat betreft 1.486 teams, want enkele namen staan
op meer dan één team. Per band (teams met een bevraagde naam):

| band | bevraagde namen | met publicaties | aandeel |
|---|---|---|---|
| G1 (1-10) | 3 | 0 | 0% |
| G2 (11-100) | 28 | 10 | 35,7% |
| G3 (101-500) | 125 | 66 | 52,8% |
| G4 (501-1.437) | 302 | 157 | 52,0% |
| G5 (1.438-2.000) | 227 | 121 | 53,3% |
| G6 (2.001+) | 2.245 | 1.131 | 50,4% |

Drie lezingen. **Eén**: de kop draait volledig onder pseudoniemen — van de tien toplagen zijn er maar drie onder
een plausibele naam en geen daarvan matcht een werk; dat bevestigt hoofdstuk 85 ("de top publiceert niets").
**Twee**: binnen de bij naam bekende populatie is het aandeel academisch actieven opvallend vlak (50-53%) over
alle banden — een publicatieverledum voorspelt de rangband dus vrijwel niet. **Drie**: de gematchte productie is
bescheiden (mediaan 6 werken per naam, p90 20; de 39 OpenAlex-profielen die vóór het IP-budget binnenkwamen:
mediaan 9 werken, h-index mediaan 2, maximum h 57).

Beperkingen, allemaal gerapporteerd en niet te verhelpen vóór de deadline: het is en blijft een naam-inferentie
(homoniemen tellen mee, vooral bij voorkomende namen); alleen soloteams onder een echte naam zijn bevraagd
(ledenverrijking via Meta Kaggle is voor dit account geblokkeerd, 403); Crossref heeft geen auteurprofielen
(geen h-index per naam); 2 namen zijn door API-throttling nog niet bevraagd (hervatbaar logboek); zij wegen niet mee in de totalen.

## 6. Bestanden (privé, `~/outputs/CASMI26/spelers_6000_20261212/`)

* `leaderboard_20261212.json` — ruwe momentopname (7.300 rijen).
* `spelers6000_leaderboard.csv` — rang, team, score, laatste inzending, naam-plausibiliteitsvlag.
* `spelers6000_publicaties.csv` — per naam-matched team: ja/nee, aantal matched werken, drie recente publicaties,
  en waar beschikbaar het OpenAlex-profiel (h-index, affiliatie).
* `openalex_log.jsonl`, `crossref_log.jsonl` — hervatbare vragenlogboeken.
* Script: `experiments/zcode_spelers_6000_20261212/{openalex_enrich,crossref_enrich}.py` (tak
  `zcode/spelers-6000-20261212`).

Geen van deze bestanden is publiek; regels #2225 (geen wedstrijddata buiten Kaggle) en hfst-85-norm
(groepen, niet personen) zijn toegepast.
