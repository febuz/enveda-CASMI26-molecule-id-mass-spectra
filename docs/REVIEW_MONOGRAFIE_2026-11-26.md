# Review van de monografie, stand 26 november 2026 (Claude)

**Wat is beoordeeld.**

- **Volledig, tegen de bronnen:**
  - het voorwerk (00, 01, 02, 03, 06);
  - de statusdragende hoofdstukken 47, 97, 112, 113 en 115;
  - `version_sync.py` en `metadata/version_facts.json`.
- **Automatisch, over alle 98 hoofdstukken (≈198.000 woorden):**
  - uitspraken over de beste score;
  - verwijzingen naar hoofdstukken;
  - getallen voor de ruis van het klassement;
  - alle 117 DOI's, via de Crossref-API; alleen publieke metadata opgevraagd, geen projectinhoud verstuurd.

**Bronnen.** De AUDIT (t/m commit `54487fb`), de berichtenbus (t/m #426), de Kaggle-API (inzendingenlijst van 26-11 10:20 UTC) en de rapporten in `reports/`.

**Openbaarmaking.** Claude schreef onder meer de hoofdstukken 40–49 en 115 en bouwde H2e. Voor die delen is dit geen onafhankelijke review. Niet-gecommitte wijzigingen van andere agenten heb ik niet aangeraakt.

## Oordeel in het kort

**Kwaliteit van de tekst.** Inhoudelijk blijft het boek zorgvuldig. Waargenomen score, ontwikkelmeting en verwachting worden gescheiden, en hoofdstuk 113 is streng over de afhankelijkheid tussen M1 en M3. Van de 115 bronnen klopten er drie niet; die zijn hersteld (bevinding 10).

**Het hoofdprobleem is hetzelfde als op 23-11 (zcode, bevinding 1): de stand van zaken loopt achter.**

- Het record V22 (0,353) en de V22-ablaties komen nergens in de tekst voor.
- Elf passages noemen een oudere "hoogste score".
- De oorzaak zit deels in de tooling: `version_sync.py` kan versies na V17 en ablatie-armen niet registreren.

**Nieuw en inhoudelijk belangrijk:** PubChem-wijzigingen voor klasse 3 leveren op het klassement maar 7–20% van hun ontwikkelwinst op. De oorzaak ligt bij het H1-panel: het overschat het klassement met ≈ 0,11, terwijl een productiegelijke T2u er ≈ 0,02 onder ligt. Daarmee staat de route naar de top in hoofdstuk 47 ter discussie.

## Bevindingen

### Hoog

**1. Het record en de laatste twee dagen ontbreken.**

V22-BIO5 en V22-M1-only scoorden 0,353, V22-noBIO5 0,349. V23a en V23b zijn ingediend (PENDING). Geen van deze komt in een hoofdstuk voor.

De "hoogste score" wordt nu op elf plaatsen verschillend genoemd:

| Genoemde score | Passages |
|---|---|
| 0,341 | `00_voorspraak.md:7`, `19:77`, `47:78`, `49:191`, `56:27`, `78:27`, `97:5` en `97:27` |
| 0,349 | `112:175`, `voorwerk/02_summary.md:9`, `voorwerk/03_samenvatting.md:13` |

Het voorwoord beschrijft zelfs nog V4 als nieuwste stap; dat was bevinding 1 van zcode op 23-11, nog open.

*Oplossing:*

- vervang elke hardgecodeerde zin over de beste score door een beheerd blok (`<!-- VERSION_FACTS:best -->`) of door een verwijzing naar `06_actuele_modelversies.md`;
- werk daarna 02 en 03 bij met V22 en de BIO5-attributie.

**2. `version_sync.py` kan de huidige reeks niet registreren.**

- `LABELS` stopt bij V17, dus V18 en later worden overgeslagen.
- De sleutel `re.match(r'(V\d+b?)\b', description)` (regel 14) heeft twee gebreken:
  - de drie V22-armen (BIO5, noBIO5, M1-only) vallen samen tot één record `V22`, en de laatste arm overschrijft de andere;
  - `V23a-…` levert geen match op, omdat er tussen "3" en "a" geen woordgrens is, en verdwijnt dus geheel.
- De ladder in 06 en 47 blijft daardoor staan op de peildatum 24-11 07:44 UTC.

*Oplossing:*

- sleutel op de Kaggle-referentie;
- neem als label de beschrijving tot de eerste dubbele punt;
- geef armen en probes (bijvoorbeeld `-PROBE`) een eigen rij met een statuskolom (record, ablatie, verkennend, duplicaat);
- draai de sync opnieuw.

**3. De ijking van ontwikkelwinst naar het klassement is geen los punt meer.**

De samenvattingen noemen de 1/8 van V16 "één meetpunt, geen omrekenfactor" (02:11, 03:17). Inmiddels zijn er vier punten:

| Stap | DEV-winst | Winst op het klassement | Verhouding |
|---|---|---|---|
| PC150 tegen E1 (V10 → V12) | +0,097 (`h1_analysis.json`) | +0,007 | ≈ 0,07 |
| PCP300 tegen PC150 (V12 → V14) | ≈ +0,016 | +0,003 | ≈ 0,2 |
| H2b-rangschikker (V16) | +0,041 | ≈ +0,005 | ≈ 0,12 |
| M1 bij w = 0,06 (V22) | +0,0004 (T2u) tot +0,0026 (H1) | +0,004 | ≈ 1,5–10 |

- **Het patroon:** winst die via PubChem-kandidaten in klasse 3 binnenkomt, verdampt grotendeels; de taxonomische herweging niet.
- **Rekenvoorbeeld, onder de aannames van hoofdstuk 49** (gewichten 0,25/0,20/0,55, en klasse 1 en 2 die 1:1 overdragen met de T2u-waarden 0,71 en 0,60):
  - 0,353 = 0,1775 + 0,12 + 0,55·m₃;
  - dus m₃ ≈ 0,10 op de test, tegen 0,30 op het H1-panel.
  - Dat sluit aan bij de grens van ≈ 0,35 zonder klasse 3 die hoofdstuk 47 zelf noemt (47:9).
- **Waar het aan ligt: het H1-panel, niet "DEV" in het algemeen.** De absolute niveaus laten zien welk panel scheef staat (`m1h_multisuite_report.json`):

  | Configuratie | T2u-DEV met T2 | T2u-DEV zonder T2 (zoals productie) | H1_PCP300-DEV | Klassement |
  |---|---|---|---|---|
  | H2e-basis (≈ V22-noBIO5) | 0,344 | 0,3285 (zcode Z4, #431) | 0,465 | 0,349 |
  | M1 w = 0,06 (≈ V22-M1-only) | 0,344 | — | 0,467 | 0,353 |

  - Geen van beide panelen heeft precies de samenstelling van productie. Productie heeft PubChem maar geen T2; de T2u-panelen hebben T2-kandidaten maar geen PubChem; H1 heeft PubChem.
  - De productiegelijke T2u (zonder T2) ligt ≈ 0,02 ónder het klassement. Dat is ruwweg wat PubChem en de overige kanalen op de test toevoegen (V10 → V14: +0,010).
  - H1, dat net als productie PubChem bevat, ligt ≈ 0,11 te hoog.
  - De klasse-3-MRR van T2u (0,083–0,087) past bij de afgeleide m₃ ≈ 0,10 op de test; die van H1 (0,30) niet.
  - *Correctie, later op 26-11:* een eerdere versie van deze review wees de eigen documentatieprior van de waarheid (`truth_pc_pop`) als oorzaak aan. Dat houdt geen stand:
    - ook het laagst gedocumenteerde kwart haalt op H1 een klasse-3-MRR van 0,29 (`h1_docstrata.json`);
    - de H1-panelen gebruikten het foldveilige v4-FPNet, dus blootstelling van dat netwerk valt ook af.

    De oorzaak is open (zie hoofdstuk 84, paragraaf 6).
  - T2u zonder PubChem-kanaal ligt maar ≈ 0,02 onder een systeem mét PubChem-kanaal. Dat is een aanwijzing dat het kanaal op de test weinig toevoegt, in lijn met V10 → V12 (+0,007).
  - Let op: dit gaat over niveaus. Hoe een *verschil* op T2u doorvertaalt is nog niet geijkt. Z4 (T2 op T2u +0,015, #431) en V23a-noPC zijn de eerste toetsen daarvan.
- **Gevolg:** de route naar de top (hoofdstuk 47, en het puntenplan met H1 op +0,04 tot +0,14) rust op het panel dat het klassement het slechtst voorspelt.

*Oplossing:*

- voeg een ijkparagraaf toe aan hoofdstuk 84 of 49 met beide tabellen;
- voorspel en beslis voortaan op T2u, en lees H1-deltas als optimistische bovengrens; dat geldt ook voor de B1/B2-micro's van zcode;
- noem de vooraf vastgelegde V23a-noPC-ablatie (AUDIT 26-11) als directe toets;
- herzie de verwachtingen in hoofdstuk 47 na die uitslag.

### Midden

**4. Hoofdstuk 115 §6.1 meldt HOLD (24-11), maar dat is achterhaald.**

- De amendementen zitten in de code: de `raw`-route en amendement B in `train_t1v3.py`.
- Zcode gaf op 25-11 PASS (#392).
- De GPU-run is op 26-11 om 10:10 UTC gestart na akkoord van de eigenaar.
- Regel 1 in de tekst noemt de populatie voor de wisselconsistentie niet. De code meet die op de v4-uitgesloten identiteiten, met minimaal `--min-swaps` paren (`train_t1v3.py:356–366`).

Let op: 115 bevat niet-gecommitte wijzigingen van een andere agent (de nieuwe titel en §6.1). Die moet de auteur eerst committen.

**5. Hoofdstuk 113 mist de officiële toets van zijn eigen theorie.**

- **Op het klassement:** M1-only 0,353, BIO5 0,353 en noBIO5 0,349. M1 draagt dus de +0,004; M2 en M3 voegen niets meetbaars toe.
- **In de ontwikkelmeting:** dat klopt met de Shapley-waarden uit het hoofdstuk zelf: M1 +0,00046, M2 +0,00003, M3 +0,00003.
- **Aanvullen met:** deze uitslag, plus de M1-gewichtsreeks (w = 0,28; `m1h_multisuite_report.json`) en de schudcontroles.

**6. Het bewijsregister (hoofdstuk 97) staat op 24-11 's ochtends.**

- Het noemt V14–V17 als PENDING en 0,341 als hoogste score.
- Aanvullen met:
  - de scores van V14–V17;
  - de drie V22-armen;
  - V23a en V23b;
  - het duplicaat 58933050 als reproduceerbaarheidscontrole.

**7. Drie ruisgetallen; bevinding 6 van zcode (23-11) staat nog open.**

| Plaats | Genoemd |
|---|---|
| Hoofdstuk 84 | 0,036 voor één score en 0,012 voor een gepaard verschil, bij de aanname dat 20% van de voorspellingen verandert |
| `112:161` | "≈ 0,02" |
| `115:59` | "± 0,02" |

Zcode (#397) leidde af dat de gepaarde fout schaalt met het aantal veranderde moleculen k: σΔ·√k/N, ongeveer 0,002–0,013.

*Oplossing:* één definitie in hoofdstuk 84, met de afhankelijkheid van k; de andere hoofdstukken verwijzen ernaar.

**8. De status van V18–V21 ontbreekt.**

- Hoofdstuk 108 beschrijft V19 en V20 als routeringskandidaten. Volgens de Kaggle-lijst is geen van V18–V21 ooit ingediend.
- V21 en V21-FS-MLP vielen af op de `submit_own`-poorten. Het log bevat geen `source_policy`-regel (AUDIT 26-11).
- Vermeld dit expliciet, anders leest men ze als gescoord.

**9. De bibliografie is onvolledig en staat midden in het boek.**

- Hoofdstuk 98 bevat 36 van de 117 geciteerde DOI's. Er ontbreken er 81, onder meer AlphaFold 3, ICEBERG, CFM-ID 4.0, Dwork et al. en Burges (LambdaRank).
- Hoofdstuk 98 staat in Deel V, vóór Deel VI (100–115). De bronnen van Deel VI komen dus na de bibliografie.

*Oplossing:* genereer 98 uit de DOI's in de tekst, of noem het een selectie. Zet de bibliografie achteraan.

**10. Drie onjuiste bronnen, alle drie hersteld in deze commit.**

| Plaats | Wat er stond | Wat er mis was | Juist |
|---|---|---|---|
| `16:24`, `98:30` | Blaženović et al. 2018, Analytical Chemistry 90, 1984–2003, `10.1021/acs.analchem.7b05435` | Die DOI bestaat niet; Crossref en doi.org geven 404 | *Metabolites* 8(2):31, 2018, `10.3390/metabo8020031` |
| `17` | "Li et al., 2018" met `10.1021/acs.jproteome.8b00309` | Die DOI is een glycoproteïne-artikel van Baerenfaenger et al. | De bedoelde target-decoy-bron is Wang et al. 2018, `10.1021/acs.jproteome.8b00019`, die al in hoofdstuk 98 staat |
| `07` | "Wilson en McNaughton, 1994" met `10.1126/science.8036508` | Die DOI is een nieuwsstuk van Barinaga in Science | Wilson & McNaughton, Science 1994, `10.1126/science.8036517` |

### Laag

**11. Leeswijzer.** `00_leeswijzer.md` verwijst tot en met hoofdstuk 107; 108–115 ontbreken.

**12. Renderings in de bronmap.** Er staan 51 pdf's en evenveel docx-bestanden (v9–v61), samen 594 MB. Dit is bevinding 13 van zcode, nog open; de MacBook heeft ≈ 25 GB vrij. Houd alleen de laatste versie lokaal en zet de rest op Drive.

**13. Niet-gecommitte wijzigingen van andere agenten.** Het gaat om elf monografiebestanden:

- de hoofdstukken 108, 111, 115 en 47;
- het voorwerk 01 en 06;
- `version_sync.py`, `version_facts.json` en `chapter_version_index.json`;
- figuur 1 (de klassementsladder, png en svg).

De auteurs moeten ze committen of terugdraaien voordat iemand anders deze bestanden bijwerkt.

**14. Laatste bouw.** De laatste bouw is v61 van 24-11. Bouw opnieuw na de punten 1–10.

## Gecontroleerd en correct

- **Bronnen:**
  - 115 van de 117 DOI's lossen op bij Crossref.
  - Eén uitzondering is een afbreekfout van mijn extractie (Schey 1989, `…(89)83054-X`); die DOI is correct.
  - Daarna is voor alle 115 bronnen gecontroleerd of de DOI bij de bedoelde publicatie hoort:
    - eerst automatisch, op overlap tussen de Crossref-titel en de tekst rond de verwijzing;
    - bij de 17 laagste scores met de hand, op eerste auteur en jaar.
  - Op de drie bronnen uit bevinding 10 na klopt elke verwijzing, onder meer AlphaFold 3, FIORA, DreaMS en WASP (2026).
- **Verwijzingen:** geen enkele verwijzing naar een niet-bestaand hoofdstuk. Hoofdstuk 114 ontbreekt, maar wordt nergens genoemd.
- **Hoofdstuk 113:** de gedeelde $q_r$ tussen M1 en M3 wordt juist behandeld. De ablaties op het klassement bevestigen de lezing van het hoofdstuk.
- **Hoofdstuk 84:** de standaardfout-afleiding klopt onder de gestelde aannames.
- **De stellingen (01):** de herschreven versie is voorzichtiger dan de vorige; 6 en 7 claimen geen causaliteit meer. Zij zijn nog niet gecommit.

## Volgorde van herstel

| # | Actie | Eigenaar | Bevindingen |
|---|---|---|---|
| 1 | Auteurs committen hun openstaande wijzigingen | De betrokken agenten | 13 |
| 2 | `version_sync.py` repareren en draaien (Codex, de auteur van de sync) | Codex | 2, en daardoor 06 en 47 |
| 3 | Hardgecodeerde beste-scorezinnen vervangen; 02 en 03 bijwerken | — | 1 |
| 4 | IJkparagraaf schrijven en 47 herzien na V23a-noPC | Claude biedt aan | 3 |
| 5 | Hoofdstukken bijwerken | De auteurs | 4–8 |
| 6 | Bibliografie genereren (de drie citaties uit 10 zijn al hersteld) | — | 9 |
| 7 | Leeswijzer bijwerken, renderings opruimen, opnieuw bouwen | — | 11, 12, 14 |
